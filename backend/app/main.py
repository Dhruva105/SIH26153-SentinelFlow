from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import (
    ALLOWED_ORIGINS, ARTIFACT_PATH, MAX_UPLOAD_BYTES, MAX_UPLOAD_ROWS, METRICS_PATH
)
from app.ml.pipeline import load_model, normalise_columns, normalise_label, predict_frame
from app.ml.evaluation import evaluate_labels
from app.ml.temporal import analyse_temporal
from app.schemas.traffic import BatchRequest, FlowRequest
from app.services.alerts import get_alerts, record_alerts

app = FastAPI(
    title="SentinelFlow API",
    version="1.0.0",
    description="Research prototype for multiclass network-flow classification.",
    docs_url="/docs",
    redoc_url="/redoc",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_bundle: dict[str, Any] | None = None
_bundle_error: str | None = None


def get_bundle() -> dict[str, Any]:
    global _bundle, _bundle_error
    if _bundle is None:
        try:
            _bundle = load_model(ARTIFACT_PATH)
            _bundle_error = None
        except Exception as exc:
            _bundle_error = str(exc)
            raise HTTPException(status_code=503, detail=_bundle_error)
    return _bundle


@app.get("/health")
def health() -> dict:
    model_ready = ARTIFACT_PATH.exists()
    return {
        "status": "ok",
        "service": "sentinelflow-api",
        "model_ready": model_ready,
        "model_error": _bundle_error,
    }


@app.get("/model-info")
def model_info() -> dict:
    bundle = get_bundle()
    return {
        "model_name": bundle.get("model_name", "LightGBM classifier"),
        "model_version": bundle.get("model_version", "1.0.0"),
        "feature_count": len(bundle["features"]),
        "class_count": len(bundle["labels"]),
        "classes": bundle["labels"],
        "training_rows": bundle.get("training_rows"),
        "dataset": "CIC-IDS2017",
        "evaluation_note": (
            "Metrics are from a stratified record-level holdout. They are not a substitute "
            "for duplicate-grouped, session-grouped, or chronological external validation."
        ),
    }


@app.post("/predict")
def predict(request: FlowRequest) -> dict:
    bundle = get_bundle()
    frame = pd.DataFrame([request.features])
    prediction = predict_frame(frame, bundle).iloc[0].to_dict()
    result = {
        "predicted_label": str(prediction["predicted_label"]),
        "confidence": float(prediction["confidence"]),
        "is_malicious": bool(prediction["is_malicious"]),
        "severity": str(prediction["severity"]),
        "top_alternative": str(prediction["top_alternative"]),
    }
    record_alerts([result])
    return result


@app.post("/predict/batch")
def predict_batch(request: BatchRequest) -> dict:
    bundle = get_bundle()
    frame = pd.DataFrame(request.rows)
    frame.columns = normalise_columns(frame.columns.tolist())
    if len(frame) > 5000:
        raise HTTPException(status_code=413, detail="Batch limit is 5,000 flow records.")
    predictions = predict_frame(frame, bundle)
    output = predictions.reset_index(drop=True).to_dict(orient="records")
    output = [
        {
            "predicted_label": str(row["predicted_label"]),
            "confidence": float(row["confidence"]),
            "is_malicious": bool(row["is_malicious"]),
            "severity": str(row["severity"]),
            "top_alternative": str(row["top_alternative"]),
        }
        for row in output
    ]
    record_alerts(output)
    return {
        "count": len(output),
        "malicious_count": sum(item["is_malicious"] for item in output),
        "benign_count": sum(not item["is_malicious"] for item in output),
        "predictions": output,
        "temporal_analysis": analyse_temporal(frame, predictions),
    }


@app.post("/analyze/file")
async def analyze_file(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a CSV file.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Upload exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit."
        )
    try:
        frame = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")
    frame.columns = normalise_columns(frame.columns.tolist())
    if len(frame) == 0:
        raise HTTPException(status_code=400, detail="CSV contains no data rows.")
    if len(frame) > MAX_UPLOAD_ROWS:
        raise HTTPException(
            status_code=413,
            detail=f"File contains {len(frame):,} rows; the current limit is {MAX_UPLOAD_ROWS:,}."
        )
    bundle = get_bundle()
    predictions = predict_frame(frame, bundle)
    output = predictions.reset_index(drop=True)
    temporal = analyse_temporal(frame, output)
    response = output.join(frame.reset_index(drop=True), rsuffix="_input")
    evaluation = {
        "available": False,
        "reason": "No Label column was found. Predictions are available, but accuracy cannot be calculated.",
    }
    if "Label" in frame.columns:
        try:
            evaluation = evaluate_labels(
                frame["Label"],
                output["predicted_label"],
                model_labels=bundle.get("labels", []),
            )
        except ValueError as exc:
            evaluation = {"available": False, "reason": str(exc)}
    export_frame = pd.DataFrame({
        "flow_id": [f"FLW-{index + 1:05d}" for index in range(len(output))],
        "actual_label": (
            frame["Label"].map(
                lambda value: None if pd.isna(value) else normalise_label(value)
            ).tolist()
            if "Label" in frame.columns
            else [None] * len(output)
        ),
        "predicted_label": output["predicted_label"].astype(str).tolist(),
        "confidence": output["confidence"].astype(float).tolist(),
        "status": output["is_malicious"].map(
            lambda value: "Malicious" if bool(value) else "Benign"
        ).tolist(),
        "severity": output["severity"].astype(str).tolist(),
        "top_alternative": output["top_alternative"].astype(str).tolist(),
    })
    record_alerts(output.to_dict(orient="records"))
    return {
        "filename": file.filename,
        "count": len(output),
        "malicious_count": int(output["is_malicious"].sum()),
        "benign_count": int((~output["is_malicious"]).sum()),
        "class_distribution": output["predicted_label"].value_counts().to_dict(),
        "predictions": response.head(500).to_dict(orient="records"),
        "truncated_preview": len(response) > 500,
        "export_row_count": len(export_frame),
        "predictions_csv": export_frame.to_csv(index=False),
        "evaluation": evaluation,
        "temporal_analysis": temporal,
    }


def _read_metrics() -> dict:
    if not METRICS_PATH.exists():
        raise HTTPException(status_code=503, detail="Evaluation metrics are not available yet.")
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not read metrics: {exc}")


@app.get("/analytics")
def analytics() -> dict:
    metrics = _read_metrics()
    return {
        "dataset_profile": metrics.get("dataset_profile", {}),
        "selected_model": metrics.get("selected_model"),
        "summary": metrics.get("summary", {}),
        "class_metrics": metrics.get("class_metrics", []),
        "comparison": metrics.get("comparison", []),
        "top_features": metrics.get("top_features", []),
        "confusion_matrix": metrics.get("confusion_matrix", {}),
        "evaluation_caveat": metrics.get("evaluation_caveat"),
    }


@app.get("/metrics")
def metrics() -> dict:
    return _read_metrics()


@app.get("/alerts")
def alerts(limit: int = Query(default=100, ge=1, le=250)) -> dict:
    return {"count": len(get_alerts(limit)), "alerts": get_alerts(limit)}
