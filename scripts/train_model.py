from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.base import clone
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score, precision_score, recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.pipeline import normalise_columns, normalise_label, select_feature_columns

SEED = 42


def read_profile(path: Path) -> dict:
    file_path = ROOT / "reports" / "dataset_profile.json"
    if file_path.exists():
        return json.loads(file_path.read_text(encoding="utf-8"))
    return {}


def make_stratified_sample(data_dir: Path, per_class_cap: int, per_chunk_cap: int) -> pd.DataFrame:
    sampled_parts: list[pd.DataFrame] = []
    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CIC-IDS2017 CSV files found in {data_dir}. Copy the eight daily CSVs there."
        )
    feature_columns: list[str] | None = None
    rng = np.random.default_rng(SEED)
    for file_index, path in enumerate(csv_files):
        print(f"[sample] {path.name}", flush=True)
        for chunk_index, chunk in enumerate(pd.read_csv(
            path, encoding="utf-8-sig", chunksize=100_000, low_memory=False
        )):
            chunk.columns = normalise_columns(chunk.columns.tolist())
            if "Label" not in chunk.columns:
                raise ValueError(f"{path.name} has no Label target column.")
            chunk["Label"] = chunk["Label"].map(normalise_label)
            features = select_feature_columns(chunk)
            if feature_columns is None:
                feature_columns = features
            else:
                missing = set(feature_columns) - set(features)
                extra = set(features) - set(feature_columns)
                if missing or extra:
                    raise ValueError(
                        f"Feature schema mismatch in {path.name}; missing={missing}, extra={extra}"
                    )
            keep = feature_columns + ["Label"]
            chunk = chunk.loc[:, keep].copy()
            for col in feature_columns:
                chunk[col] = pd.to_numeric(chunk[col], errors="coerce").replace(
                    [np.inf, -np.inf], np.nan
                ).astype("float32")
            # Per-chunk class sampling bounds memory; a final cap below controls class balance.
            for label, group in chunk.groupby("Label", sort=False):
                if len(group) > per_chunk_cap:
                    group = group.sample(n=per_chunk_cap, random_state=SEED + file_index * 1009 + chunk_index)
                sampled_parts.append(group)
    sample = pd.concat(sampled_parts, ignore_index=True)
    final_parts = []
    for label, group in sample.groupby("Label", sort=False):
        if len(group) > per_class_cap:
            group = group.sample(n=per_class_cap, random_state=SEED)
        final_parts.append(group)
    result = pd.concat(final_parts, ignore_index=True)
    result = result.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    print(f"[sample] selected {len(result):,} rows across {result['Label'].nunique()} labels", flush=True)
    return result


def make_pipeline(estimator) -> Pipeline:
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", estimator),
    ])


def evaluate_model(name: str, pipe: Pipeline, x_train, x_test, y_train, y_test, labels):
    started = time.perf_counter()
    pipe.fit(x_train, y_train)
    train_seconds = time.perf_counter() - started
    started = time.perf_counter()
    pred = pipe.predict(x_test)
    prediction_seconds = time.perf_counter() - started
    report = classification_report(
        y_test, pred, labels=labels, output_dict=True, zero_division=0
    )
    metrics = {
        "model": name,
        "accuracy": float(accuracy_score(y_test, pred)),
        "macro_f1": float(f1_score(y_test, pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_test, pred, average="weighted", zero_division=0)),
        "macro_precision": float(precision_score(y_test, pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_test, pred, average="macro", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, pred)),
        "training_seconds": round(train_seconds, 3),
        "prediction_seconds": round(prediction_seconds, 3),
    }
    return pipe, pred, report, metrics


def save_figures(metrics, labels, y_test, y_pred, feature_names, pipe):
    reports = ROOT / "reports"
    figures = ROOT / "research" / "figures"
    visualizations = ROOT / "visualizations"
    for folder in (reports, figures, visualizations):
        folder.mkdir(parents=True, exist_ok=True)

    cm = confusion_matrix(y_test, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(12, 10))
    image = ax.imshow(cm, interpolation="nearest", aspect="auto")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(len(labels)), yticks=np.arange(len(labels)),
        xticklabels=labels, yticklabels=labels,
        xlabel="Predicted label", ylabel="True label",
        title="CIC-IDS2017 holdout confusion matrix"
    )
    plt.setp(ax.get_xticklabels(), rotation=55, ha="right", rotation_mode="anchor", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    fig.tight_layout()
    fig.savefig(figures / "confusion_matrix.png", dpi=180, bbox_inches="tight")
    fig.savefig(visualizations / "confusion_matrix.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    classifier = pipe.named_steps["classifier"]
    importances = getattr(classifier, "feature_importances_", None)
    if importances is not None:
        order = np.argsort(importances)[-20:][::-1]
        fig, ax = plt.subplots(figsize=(10, 7))
        ax.barh([feature_names[i] for i in order][::-1], importances[order][::-1])
        ax.set_title("Top 20 model feature importances")
        ax.set_xlabel("Split importance")
        fig.tight_layout()
        fig.savefig(figures / "feature_importance.png", dpi=180, bbox_inches="tight")
        fig.savefig(visualizations / "feature_importance.png", dpi=180, bbox_inches="tight")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data" / "raw" / "CIC-IDS2017")
    parser.add_argument("--per-class-cap", type=int, default=12000)
    parser.add_argument("--per-chunk-cap", type=int, default=1800)
    args = parser.parse_args()

    started = time.perf_counter()
    sample = make_stratified_sample(args.input_dir, args.per_class_cap, args.per_chunk_cap)
    labels = sorted(sample["Label"].unique().tolist())
    feature_names = [c for c in sample.columns if c != "Label"]
    X = sample[feature_names].replace([np.inf, -np.inf], np.nan)
    y = sample["Label"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=SEED, stratify=y
    )
    estimators = [
        ("Decision Tree", DecisionTreeClassifier(
            max_depth=18, min_samples_leaf=2, class_weight="balanced", random_state=SEED
        )),
        ("Extra Trees", ExtraTreesClassifier(
            n_estimators=100, max_depth=None, min_samples_leaf=1,
            max_features="sqrt", class_weight="balanced", n_jobs=4,
            random_state=SEED
        )),
        ("LightGBM", LGBMClassifier(
            objective="multiclass", n_estimators=140, learning_rate=0.07,
            num_leaves=31, max_depth=-1, min_child_samples=10,
            subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
            class_weight="balanced", n_jobs=4, random_state=SEED, verbosity=-1
        )),
    ]

    comparisons = []
    fitted = {}
    for name, estimator in estimators:
        print(f"[train] {name}", flush=True)
        pipe, pred, report, item = evaluate_model(
            name, make_pipeline(estimator), X_train, X_test, y_train, y_test, labels
        )
        comparisons.append(item)
        fitted[name] = (pipe, pred, report)
        print(f"[result] {name}: macro-F1={item['macro_f1']:.4f}, weighted-F1={item['weighted_f1']:.4f}", flush=True)

    best = max(comparisons, key=lambda item: (item["macro_f1"], item["weighted_f1"]))
    selected_name = best["model"]
    selected_pipe, selected_pred, selected_report = fitted[selected_name]
    class_metrics = []
    for label in labels:
        row = selected_report.get(label, {})
        class_metrics.append({
            "label": label,
            "precision": float(row.get("precision", 0)),
            "recall": float(row.get("recall", 0)),
            "f1_score": float(row.get("f1-score", 0)),
            "support": int(row.get("support", 0)),
        })

    profile = read_profile(args.input_dir)
    class_distribution = sample["Label"].value_counts().to_dict()
    dataset_counts = profile.get("class_distribution", {})
    if not dataset_counts:
        dataset_counts = {k: int(v) for k, v in class_distribution.items()}

    bundle = {
        "model_name": selected_name,
        "model_version": "1.0.0",
        "pipeline": selected_pipe,
        "features": feature_names,
        "labels": labels,
        "training_rows": int(len(X_train)),
        "sample_rows": int(len(sample)),
        "metrics": best,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset": "CIC-IDS2017",
    }
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(bundle, ROOT / "models" / "model.joblib", compress=3)

    classifier = selected_pipe.named_steps["classifier"]
    feature_importances = getattr(classifier, "feature_importances_", np.zeros(len(feature_names)))
    top = sorted(
        [{"feature": f, "importance": float(v)} for f, v in zip(feature_names, feature_importances)],
        key=lambda row: row["importance"], reverse=True
    )[:20]
    metrics_json = {
        "project": "SIH26153 Network Attack Progression Classification",
        "dataset_profile": {
            "name": "CIC-IDS2017",
            "rows_scanned": int(profile.get("total_rows", int(sum(dataset_counts.values())))),
            "raw_feature_columns": int(profile.get("raw_feature_columns", len(feature_names))),
            "model_feature_columns": int(len(feature_names)),
            "class_count": int(len(dataset_counts)),
            "class_distribution": dataset_counts,
            "file_rows": profile.get("file_rows", {}),
            "numeric_missing_cells": int(profile.get("numeric_missing_cells", 0)),
            "numeric_infinite_cells": int(profile.get("numeric_infinite_cells", 0)),
            "timestamp_available": False,
            "note": "The supplied eight daily CSVs have no timestamp, flow ID, source IP, or destination IP column.",
        },
        "selected_model": selected_name,
        "summary": {
            **best,
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "sample_rows": int(len(sample)),
            "feature_count": int(len(feature_names)),
            "class_count": int(len(labels)),
            "split": "80/20 stratified record-level holdout; random_state=42",
            "elapsed_training_and_evaluation_seconds": round(time.perf_counter() - started, 3),
        },
        "comparison": comparisons,
        "class_metrics": class_metrics,
        "top_features": top,
        "confusion_matrix": {
            "labels": labels,
            "matrix": confusion_matrix(y_test, selected_pred, labels=labels).tolist(),
        },
        "evaluation_caveat": (
            "The holdout is stratified at record level because this CSV export omits flow identifiers, "
            "timestamps, and connection tuples needed for defensible group-aware or chronological splitting. "
            "Duplicates and closely related flows may therefore cross the split. Rare classes have low test "
            "support and their class-specific scores are unstable. These metrics are an internal benchmark, "
            "not evidence of deployment-grade generalisation."
        ),
        "temporal_status": (
            "Not empirically evaluated: the uploaded CSV feature schema does not contain timestamps or a "
            "stable flow key. The API accepts timestamp-bearing CSVs and aggregates observed predictions "
            "into windows, but does not forecast future attack stages."
        ),
        "sample_class_distribution": {k: int(v) for k, v in class_distribution.items()},
        "class_support_in_test": {item["label"]: item["support"] for item in class_metrics},
    }
    (ROOT / "reports" / "metrics.json").write_text(json.dumps(metrics_json, indent=2), encoding="utf-8")
    pd.DataFrame(class_metrics).to_csv(ROOT / "reports" / "per_class_metrics.csv", index=False)
    pd.DataFrame(comparisons).to_csv(ROOT / "reports" / "model_comparison.csv", index=False)
    pd.DataFrame(top).to_csv(ROOT / "reports" / "feature_importance.csv", index=False)
    pd.DataFrame(selected_report).T.to_csv(ROOT / "reports" / "classification_report.csv")
    save_figures(metrics_json, labels, y_test, selected_pred, feature_names, selected_pipe)
    print(json.dumps(metrics_json["summary"], indent=2), flush=True)
    print(f"[done] saved {ROOT / 'models' / 'model.joblib'}", flush=True)


if __name__ == "__main__":
    main()
