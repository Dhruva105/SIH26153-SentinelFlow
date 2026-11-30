from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

ARTIFACT_PATH = Path(__file__).resolve().parents[3] / "models" / "model.joblib"
LABEL_COLUMN = "Label"
DUPLICATE_FEATURES = {"Fwd Header Length.1"}
NON_FEATURE_COLUMNS = {
    "Label", "Timestamp", "Flow ID", "Source IP", "Destination IP",
    "Source Port", "Protocol", "SimillarHTTP", "Inbound",
}


def normalise_columns(columns: list[str]) -> list[str]:
    """Trim CIC-IDS2017's inconsistent leading spaces from field names."""
    return [str(col).replace("\ufeff", "").strip() for col in columns]


def normalise_label(value: Any) -> str:
    """Repair common mojibake in Web Attack labels without changing class meaning."""
    if pd.isna(value):
        return "Unknown"
    value = str(value).strip()
    value = value.replace("\ufffd", "-")
    value = re_sub_spaces(value)
    value = value.replace("Web Attack -", "Web Attack")
    value = value.replace("Web Attack  ", "Web Attack ")
    return value


def re_sub_spaces(value: str) -> str:
    import re
    return re.sub(r"\s+", " ", value).strip()


def select_feature_columns(frame: pd.DataFrame) -> list[str]:
    numeric = frame.select_dtypes(include=[np.number]).columns.tolist()
    return [
        col for col in numeric
        if col not in NON_FEATURE_COLUMNS and col not in DUPLICATE_FEATURES
    ]


def prepare_features(frame: pd.DataFrame, expected_features: list[str]) -> pd.DataFrame:
    """Align incoming rows to training schema; absent fields become NaN."""
    clean = frame.copy()
    clean.columns = normalise_columns(clean.columns.tolist())
    clean = clean.loc[:, ~clean.columns.duplicated()]
    aligned = pd.DataFrame(index=clean.index)
    for column in expected_features:
        if column in clean.columns:
            aligned[column] = pd.to_numeric(clean[column], errors="coerce")
        else:
            aligned[column] = np.nan
    aligned = aligned.replace([np.inf, -np.inf], np.nan)
    return aligned


def load_model(artifact_path: Path | str = ARTIFACT_PATH) -> dict[str, Any]:
    path = Path(artifact_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact not found at {path}. Run `python scripts/train_model.py` first."
        )
    bundle = joblib.load(path)
    required = {"pipeline", "features", "labels", "metrics"}
    missing = required.difference(bundle)
    if missing:
        raise ValueError(f"Model artifact is missing required keys: {sorted(missing)}")
    # Preserve feature names after median imputation so LightGBM inference
    # receives the same named schema it saw during training.
    imputer = getattr(bundle["pipeline"], "named_steps", {}).get("imputer")
    if imputer is not None and hasattr(imputer, "set_output"):
        imputer.set_output(transform="pandas")
    return bundle


def predict_frame(frame: pd.DataFrame, bundle: dict[str, Any]) -> pd.DataFrame:
    features = prepare_features(frame, bundle["features"])
    predictions = bundle["pipeline"].predict(features)
    probabilities = bundle["pipeline"].predict_proba(features)
    classes = list(bundle["pipeline"].classes_)
    confidence = probabilities.max(axis=1)
    result = pd.DataFrame({
        "predicted_label": predictions,
        "confidence": confidence,
        "is_malicious": np.asarray(predictions) != "BENIGN",
    }, index=frame.index)
    result["severity"] = [
        severity_for(str(label), float(conf))
        for label, conf in zip(predictions, confidence)
    ]
    result["top_alternative"] = [
        classes[int(np.argsort(row)[-2])] if len(classes) > 1 else str(classes[0])
        for row in probabilities
    ]
    return result


def severity_for(label: str, confidence: float) -> str:
    if label == "BENIGN":
        return "none"
    if confidence >= 0.85:
        return "critical"
    if confidence >= 0.65:
        return "high"
    return "medium"
