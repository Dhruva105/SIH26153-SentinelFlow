from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.pipeline import normalise_columns, normalise_label, select_feature_columns  # noqa: E402

SEED = 42
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def capture_day(filename: str) -> str:
    """Return the CIC-IDS2017 capture day encoded in an original source filename."""
    match = re.match(r"^(Monday|Tuesday|Wednesday|Thursday|Friday)-", Path(filename).name, re.I)
    if not match:
        raise ValueError(
            f"Cannot identify a CIC-IDS2017 capture day from {filename!r}. "
            "Use the original Monday-Friday source filenames."
        )
    return match.group(1).title()


def duplicate_feature_groups(features: pd.DataFrame) -> np.ndarray:
    """Fingerprint exact numeric feature rows; the target label is deliberately excluded."""
    clean = features.replace([np.inf, -np.inf], np.nan)
    return pd.util.hash_pandas_object(clean, index=False, categorize=True).astype("uint64").astype(str).to_numpy()


def make_group_folds(y, groups, n_splits: int = 5) -> list[tuple[np.ndarray, np.ndarray]]:
    """Make stratified folds while ensuring an exact feature fingerprint never crosses a split."""
    y_values = np.asarray(y)
    group_values = np.asarray(groups)
    unique_groups = np.unique(group_values)
    if n_splits < 2 or n_splits > len(unique_groups):
        raise ValueError(f"n_splits must be between 2 and the number of groups ({len(unique_groups)}).")
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    splits = list(splitter.split(np.zeros(len(y_values)), y_values, group_values))
    tested = np.concatenate([test_idx for _, test_idx in splits])
    if len(tested) != len(y_values) or len(np.unique(tested)) != len(y_values):
        raise RuntimeError("StratifiedGroupKFold did not place every row in exactly one test fold.")
    for train_idx, test_idx in splits:
        if set(group_values[train_idx]).intersection(set(group_values[test_idx])):
            raise RuntimeError("Group leakage detected: a capture group appears in train and test.")
    return splits


def make_capture_day_sample(
    input_dir: Path, per_class_cap: int = 12000, per_chunk_cap: int = 1800
) -> tuple[pd.DataFrame, list[str]]:
    """
    Re-create the canonical training sample while retaining source file/day IDs.
    Sampling caps and seeds mirror scripts/train_model.py for comparability.
    """
    files = sorted(input_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No CIC-IDS2017 CSV files found in {input_dir}. "
            "Copy all eight original daily CSV files into this directory."
        )

    sampled_parts: list[pd.DataFrame] = []
    feature_columns: list[str] | None = None
    missing_target_rows_dropped = 0

    for file_index, path in enumerate(files):
        day = capture_day(path.name)
        print(f"[sample] {path.name} ({day})", flush=True)
        for chunk_index, chunk in enumerate(
            pd.read_csv(path, encoding="utf-8-sig", chunksize=100_000, low_memory=False)
        ):
            chunk.columns = normalise_columns(chunk.columns.tolist())
            if "Label" not in chunk.columns:
                raise ValueError(f"{path.name} has no Label target column.")
            chunk["Label"] = chunk["Label"].map(normalise_label)
            invalid_target = chunk["Label"].eq("Unknown")
            missing_target_rows_dropped += int(invalid_target.sum())
            chunk = chunk.loc[~invalid_target].copy()
            if chunk.empty:
                continue
            current_features = select_feature_columns(chunk)

            if feature_columns is None:
                feature_columns = current_features
            else:
                missing = set(feature_columns) - set(current_features)
                extra = set(current_features) - set(feature_columns)
                if missing or extra:
                    raise ValueError(
                        f"Feature schema mismatch in {path.name}; "
                        f"missing={sorted(missing)}, extra={sorted(extra)}"
                    )

            chunk = chunk.loc[:, feature_columns + ["Label"]].copy()
            for column in feature_columns:
                chunk[column] = pd.to_numeric(chunk[column], errors="coerce").replace(
                    [np.inf, -np.inf], np.nan
                ).astype("float32")
            chunk["__source_file"] = path.name
            chunk["__capture_day"] = day

            for _, label_group in chunk.groupby("Label", sort=False):
                if len(label_group) > per_chunk_cap:
                    label_group = label_group.sample(
                        n=per_chunk_cap,
                        random_state=SEED + file_index * 1009 + chunk_index,
                    )
                sampled_parts.append(label_group)

    if not sampled_parts or feature_columns is None:
        raise ValueError("No labelled CIC-IDS2017 rows were sampled.")

    sample = pd.concat(sampled_parts, ignore_index=True)
    final_parts = []
    for _, label_group in sample.groupby("Label", sort=False):
        if len(label_group) > per_class_cap:
            label_group = label_group.sample(n=per_class_cap, random_state=SEED)
        final_parts.append(label_group)

    sample = pd.concat(final_parts, ignore_index=True)
    sample = sample.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    sample.attrs["missing_target_rows_dropped"] = missing_target_rows_dropped
    print(
        f"[sample] selected {len(sample):,} rows, {sample['Label'].nunique()} classes, "
        f"{sample['__capture_day'].nunique()} capture days",
        flush=True,
    )
    return sample, feature_columns


def make_model() -> Pipeline:
    """Use the current SentinelFlow LightGBM configuration without retuning."""
    estimator = LGBMClassifier(
        objective="multiclass", n_estimators=140, learning_rate=0.07,
        num_leaves=31, max_depth=-1, min_child_samples=10,
        subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
        class_weight="balanced", n_jobs=4, random_state=SEED, verbosity=-1,
    )
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", estimator),
    ])


def _score(y_true, y_pred, labels: list[str]) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(precision_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0)),
    }


def run_grouped_validation(sample: pd.DataFrame, feature_columns: list[str], n_splits: int = 5) -> dict[str, Any]:
    """Run out-of-fold LightGBM predictions with exact duplicate feature rows kept together."""
    labels = sorted(sample["Label"].astype(str).unique().tolist())
    X = sample[feature_columns].replace([np.inf, -np.inf], np.nan)
    y = sample["Label"].astype(str).reset_index(drop=True)
    groups = pd.Series(duplicate_feature_groups(X), name="feature_fingerprint")
    splits = make_group_folds(y, groups, n_splits=n_splits)

    oof_prediction = np.empty(len(sample), dtype=object)
    oof_confidence = np.zeros(len(sample), dtype=float)
    oof_fold = np.zeros(len(sample), dtype=int)
    oof_unseen_class = np.zeros(len(sample), dtype=bool)
    importance_by_fold: list[np.ndarray] = []
    fold_results: list[dict[str, Any]] = []

    for fold_number, (train_idx, test_idx) in enumerate(splits, start=1):
        x_train, x_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        group_train, group_test = groups.iloc[train_idx], groups.iloc[test_idx]
        train_labels = sorted(y_train.unique().tolist())
        unseen_mask = ~y_test.isin(train_labels).to_numpy()

        pipeline = make_model()
        started = time.perf_counter()
        pipeline.fit(x_train, y_train)
        train_seconds = time.perf_counter() - started
        probabilities = pipeline.predict_proba(x_test)
        predictions = pipeline.predict(x_test)

        oof_prediction[test_idx] = predictions
        oof_confidence[test_idx] = probabilities.max(axis=1)
        oof_fold[test_idx] = fold_number
        oof_unseen_class[test_idx] = unseen_mask
        importance_by_fold.append(pipeline.named_steps["classifier"].feature_importances_.astype(float))

        fold_scores = _score(y_test, predictions, labels)
        known_mask = ~unseen_mask
        known_scores = None
        if known_mask.any():
            known_true = y_test.iloc[np.flatnonzero(known_mask)]
            known_pred = predictions[known_mask]
            known_labels = sorted(set(known_true).union(set(known_pred)))
            known_scores = _score(known_true, known_pred, known_labels)

        test_days = sorted(sample.iloc[test_idx]["__capture_day"].unique().tolist())
        train_days = sorted(sample.iloc[train_idx]["__capture_day"].unique().tolist())
        unseen_classes = sorted(set(y_test.iloc[np.flatnonzero(unseen_mask)]))
        fold_results.append({
            "fold": fold_number,
            "test_source_capture_days": test_days,
            "train_source_capture_days": train_days,
            "train_unique_feature_groups": int(group_train.nunique()),
            "test_unique_feature_groups": int(group_test.nunique()),
            "train_rows": int(len(train_idx)),
            "test_rows": int(len(test_idx)),
            "train_class_count": int(y_train.nunique()),
            "unseen_test_classes": unseen_classes,
            "unseen_test_rows": int(unseen_mask.sum()),
            "accuracy_all_test_rows": fold_scores["accuracy"],
            "macro_f1_all_classes": fold_scores["macro_f1"],
            "weighted_f1_all_classes": fold_scores["weighted_f1"],
            "known_class_accuracy": known_scores["accuracy"] if known_scores else None,
            "known_class_macro_f1": known_scores["macro_f1"] if known_scores else None,
            "training_seconds": round(train_seconds, 3),
        })
        print(
            f"[fold {fold_number}] test_source_days={','.join(test_days)} rows={len(test_idx):,} "
            f"accuracy={fold_scores['accuracy']:.4f} macro_f1={fold_scores['macro_f1']:.4f} "
            f"unseen_classes={len(unseen_classes)}",
            flush=True,
        )

    oof = sample[["__source_file", "__capture_day", "Label"]].copy()
    oof = oof.rename(columns={
        "__source_file": "source_file",
        "__capture_day": "capture_day",
        "Label": "actual_label",
    })
    oof["predicted_label"] = pd.Series(oof_prediction)
    oof["confidence"] = oof_confidence
    oof["fold"] = oof_fold
    oof["actual_class_unseen_in_training"] = oof_unseen_class
    oof["correct"] = oof["actual_label"] == oof["predicted_label"]

    overall_scores = _score(oof["actual_label"], oof_prediction, labels)
    known_rows = oof.loc[~oof["actual_class_unseen_in_training"]]
    known_labels = sorted(set(known_rows["actual_label"]).union(set(known_rows["predicted_label"])))
    known_scores = _score(known_rows["actual_label"], known_rows["predicted_label"], known_labels) if len(known_rows) else None

    report = classification_report(
        oof["actual_label"], oof["predicted_label"],
        labels=labels, output_dict=True, zero_division=0,
    )
    days_by_class = sample.groupby("Label")["__capture_day"].agg(lambda values: sorted(set(values))).to_dict()
    actual_counts = oof["actual_label"].value_counts().to_dict()
    group_labels = pd.DataFrame({"feature_group": groups, "label": y})
    label_counts_per_group = group_labels.groupby("feature_group")["label"].nunique()
    conflicting_groups = set(label_counts_per_group[label_counts_per_group > 1].index)
    conflicting_rows = group_labels["feature_group"].isin(conflicting_groups)
    conflicting_label_pairs = (
        group_labels.loc[conflicting_rows]
        .groupby(["feature_group", "label"])
        .size()
        .rename("rows")
        .reset_index()
    )
    predicted_counts = oof["predicted_label"].value_counts().to_dict()

    class_metrics = []
    for label in labels:
        item = report[label]
        days = days_by_class.get(label, [])
        class_metrics.append({
            "label": label,
            "precision": float(item["precision"]),
            "recall": float(item["recall"]),
            "f1_score": float(item["f1-score"]),
            "support": int(item["support"]),
            "actual_count": int(actual_counts.get(label, 0)),
            "predicted_count": int(predicted_counts.get(label, 0)),
            "capture_days_with_class": days,
            "capture_day_count": len(days),
            "observed_on_multiple_capture_days": len(days) >= 2,
        })

    error_rows = oof.loc[~oof["correct"]]
    if error_rows.empty:
        error_pairs = pd.DataFrame(columns=["actual_label", "predicted_label", "errors"])
    else:
        error_pairs = (
            error_rows.groupby(["actual_label", "predicted_label"])
            .size().rename("errors").reset_index()
            .sort_values("errors", ascending=False)
        )

    feature_matrix = np.vstack(importance_by_fold)
    fold_accuracy = np.asarray([item["accuracy_all_test_rows"] for item in fold_results], dtype=float)
    fold_macro_f1 = np.asarray([item["macro_f1_all_classes"] for item in fold_results], dtype=float)
    fold_weighted_f1 = np.asarray([item["weighted_f1_all_classes"] for item in fold_results], dtype=float)
    std_ddof = 1 if len(fold_results) > 1 else 0
    feature_importance = pd.DataFrame({
        "feature": feature_columns,
        "mean_split_importance": feature_matrix.mean(axis=0),
        "std_split_importance": feature_matrix.std(axis=0),
    }).sort_values("mean_split_importance", ascending=False).reset_index(drop=True)

    return {
        "oof_predictions": oof,
        "class_metrics": pd.DataFrame(class_metrics),
        "error_pairs": error_pairs,
        "feature_importance": feature_importance,
        "duplicate_label_conflicts": conflicting_label_pairs,
        "confusion_matrix": {
            "labels": labels,
            "matrix": confusion_matrix(oof["actual_label"], oof["predicted_label"], labels=labels).tolist(),
        },
        "summary": {
            "method": f"{n_splits}-fold StratifiedGroupKFold grouped by exact numeric-feature fingerprint",
            "split_unit": "hash of the complete numeric feature row; Label excluded from grouping",
            "seed": SEED,
            "sample_rows": int(len(sample)),
            "feature_count": int(len(feature_columns)),
            "class_count": int(len(labels)),
            "capture_days": sorted(sample["__capture_day"].unique().tolist()),
            "unique_feature_groups": int(groups.nunique()),
            "duplicate_rows_beyond_unique_groups": int(len(groups) - groups.nunique()),
            "feature_groups_with_conflicting_labels": int(len(conflicting_groups)),
            "rows_in_feature_groups_with_conflicting_labels": int(conflicting_rows.sum()),
            "source_files": sorted(sample["__source_file"].unique().tolist()),
            "overall_oof": overall_scores,
            "fold_accuracy_mean": float(fold_accuracy.mean()),
            "fold_accuracy_std": float(fold_accuracy.std(ddof=std_ddof)),
            "fold_macro_f1_mean": float(fold_macro_f1.mean()),
            "fold_macro_f1_std": float(fold_macro_f1.std(ddof=std_ddof)),
            "fold_weighted_f1_mean": float(fold_weighted_f1.mean()),
            "fold_weighted_f1_std": float(fold_weighted_f1.std(ddof=std_ddof)),
            "known_class_rows": int(len(known_rows)),
            "unseen_class_rows": int(oof_unseen_class.sum()),
            "known_class_only_oof": known_scores,
            "correct_predictions": int(oof["correct"].sum()),
            "incorrect_predictions": int((~oof["correct"]).sum()),
            "classes_confined_to_one_capture_day": sorted([label for label, days in days_by_class.items() if len(days) == 1]),
            "classes_present_on_multiple_capture_days": sorted([label for label, days in days_by_class.items() if len(days) >= 2]),
        },
        "folds": fold_results,
    }


def write_research_artifacts(result: dict[str, Any], output_dir: Path, figures_dir: Path, legacy_metrics_path: Path | None = None) -> None:
    """Write JSON/CSV results, figures, a Markdown report, and a PDF report."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages
    except ImportError as exc:
        raise RuntimeError("Report charts/PDF require matplotlib. Install requirements-research.txt first.") from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    summary = result["summary"]
    class_metrics: pd.DataFrame = result["class_metrics"]
    errors: pd.DataFrame = result["error_pairs"]
    feature_importance: pd.DataFrame = result["feature_importance"]
    duplicate_label_conflicts: pd.DataFrame = result["duplicate_label_conflicts"]
    oof: pd.DataFrame = result["oof_predictions"]
    confusion = result["confusion_matrix"]
    labels = confusion["labels"]
    matrix = np.asarray(confusion["matrix"])

    (output_dir / "grouped_validation.json").write_text(
        json.dumps({
            "summary": summary,
            "folds": result["folds"],
            "class_metrics": class_metrics.to_dict(orient="records"),
            "error_pairs": errors.to_dict(orient="records"),
            "feature_importance": feature_importance.to_dict(orient="records"),
            "duplicate_label_conflicts": duplicate_label_conflicts.to_dict(orient="records"),
            "confusion_matrix": confusion,
        }, indent=2),
        encoding="utf-8",
    )
    class_metrics.to_csv(output_dir / "grouped_validation_per_class.csv", index=False)
    errors.to_csv(output_dir / "grouped_validation_misclassification_pairs.csv", index=False)
    feature_importance.to_csv(output_dir / "grouped_validation_feature_importance.csv", index=False)
    duplicate_label_conflicts.to_csv(output_dir / "grouped_validation_duplicate_label_conflicts.csv", index=False)
    pd.DataFrame(result["folds"]).to_csv(output_dir / "grouped_validation_folds.csv", index=False)
    oof.to_csv(output_dir / "grouped_validation_oof_predictions.csv", index=False)

    top_features = feature_importance.head(20).sort_values("mean_split_importance")
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(top_features["feature"], top_features["mean_split_importance"])
    ax.set_title("LightGBM mean split-based feature importance")
    ax.set_xlabel("Mean split importance across grouped folds")
    fig.tight_layout()
    feature_figure = figures_dir / "grouped_feature_importance.png"
    fig.savefig(feature_figure, dpi=180, bbox_inches="tight")
    plt.close(fig)

    distribution = class_metrics.sort_values("actual_count", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 8))
    positions = np.arange(len(distribution))
    ax.barh(positions - 0.18, distribution["actual_count"], height=0.35, label="Actual")
    ax.barh(positions + 0.18, distribution["predicted_count"], height=0.35, label="Predicted")
    ax.set_yticks(positions, distribution["label"])
    ax.set_xlabel("Out-of-fold rows")
    ax.set_title("Actual vs predicted CIC-IDS2017 class distribution")
    ax.legend()
    fig.tight_layout()
    distribution_figure = figures_dir / "grouped_class_distribution.png"
    fig.savefig(distribution_figure, dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(13, 11))
    image = ax.imshow(matrix, interpolation="nearest", aspect="auto")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    ax.set_xticks(np.arange(len(labels)), labels=labels, rotation=60, ha="right")
    ax.set_yticks(np.arange(len(labels)), labels=labels)
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("Actual label")
    ax.set_title("Exact-duplicate grouped out-of-fold confusion matrix")
    fig.tight_layout()
    confusion_figure = figures_dir / "grouped_validation_confusion_matrix.png"
    fig.savefig(confusion_figure, dpi=180, bbox_inches="tight")
    plt.close(fig)

    old_reference = None
    if legacy_metrics_path and legacy_metrics_path.exists():
        try:
            old = json.loads(legacy_metrics_path.read_text(encoding="utf-8"))
            old_summary = old.get("summary", {})
            old_reference = {
                "accuracy": old_summary.get("accuracy"),
                "macro_f1": old_summary.get("macro_f1"),
                "split": old_summary.get("split"),
            }
        except (OSError, json.JSONDecodeError):
            old_reference = None

    overall = summary["overall_oof"]
    known = summary["known_class_only_oof"]
    lines = [
        "# CIC-IDS2017 grouped validation report", "",
        "## Executive summary", "",
        f"- Method: **{summary['method']}**.",
        f"- Grouping unit: **{summary['split_unit']}**.",
        f"- Rows with missing/invalid `Label` excluded before sampling: **{summary.get('missing_target_rows_dropped', 0):,}**.",
        f"- Sample: **{summary['sample_rows']:,} rows**, **{summary['feature_count']} features**, "
        f"**{summary['class_count']} labels**, across {len(summary['capture_days'])} capture days.",
        f"- Overall out-of-fold accuracy: **{overall['accuracy']:.4%}**.",
        f"- Overall out-of-fold macro F1: **{overall['macro_f1']:.4f}**.",
        f"- Overall out-of-fold weighted F1: **{overall['weighted_f1']:.4f}**.",
        f"- Mean fold accuracy: **{summary['fold_accuracy_mean']:.4%} ± {summary['fold_accuracy_std']:.4%} SD**.",
        f"- Mean fold macro F1: **{summary['fold_macro_f1_mean']:.4f} ± {summary['fold_macro_f1_std']:.4f} SD**.",
        f"- Feature groups with conflicting labels: **{summary['feature_groups_with_conflicting_labels']:,}** "
        f"({summary['rows_in_feature_groups_with_conflicting_labels']:,} rows).",
        f"- Correct / incorrect predictions: **{summary['correct_predictions']:,} / {summary['incorrect_predictions']:,}**.",
        f"- Rows whose actual class was absent from that fold's training data: **{summary['unseen_class_rows']:,}**.",
        "", "## Seen-class performance", "",
    ]
    if known:
        lines += [
            f"On the {summary['known_class_rows']:,} rows whose true class was represented in that fold's training data:",
            f"- Accuracy: **{known['accuracy']:.4%}**.",
            f"- Macro F1: **{known['macro_f1']:.4f}**.",
            f"- Weighted F1: **{known['weighted_f1']:.4f}**.",
        ]
    else:
        lines.append("No test rows had a class represented in their corresponding training fold.")
    lines += [
        "", "## Per-class performance", "",
        "| Class | Precision | Recall | F1 | Support | Capture days | Observed on multiple capture days |",
        "|---|---:|---:|---:|---:|---|:---:|",
    ]
    for row in class_metrics.to_dict(orient="records"):
        lines.append(
            f"| {row['label']} | {row['precision']:.4f} | {row['recall']:.4f} | "
            f"{row['f1_score']:.4f} | {row['support']:,} | "
            f"{', '.join(row['capture_days_with_class'])} | "
            f"{'Yes' if row['observed_on_multiple_capture_days'] else 'No'} |"
        )
    lines += [
        "", "## Fold results", "",
        "| Fold | Test source days | Train rows | Test rows | Accuracy | Macro F1 | Unseen classes |",
        "|---:|---|---:|---:|---:|---:|---|",
    ]
    for fold in result["folds"]:
        lines.append(
            f"| {fold['fold']} | {', '.join(fold['test_source_capture_days'])} | "
            f"{fold['train_rows']:,} | {fold['test_rows']:,} | "
            f"{fold['accuracy_all_test_rows']:.4%} | {fold['macro_f1_all_classes']:.4f} | "
            f"{', '.join(fold['unseen_test_classes']) or 'None'} |"
        )
    lines += [
        "", "## Most common misclassification pairs", "",
        "| Actual class | Predicted class | Incorrect rows |",
        "|---|---|---:|",
    ]
    if errors.empty:
        lines.append("| None | None | 0 |")
    else:
        for row in errors.head(15).to_dict(orient="records"):
            lines.append(f"| {row['actual_label']} | {row['predicted_label']} | {row['errors']:,} |")
    lines += [
        "", "## Exact-feature groups with conflicting labels", "",
        f"- Conflicting feature groups: **{summary['feature_groups_with_conflicting_labels']:,}**.",
        f"- Rows in those groups: **{summary['rows_in_feature_groups_with_conflicting_labels']:,}**.",
        "See `grouped_validation_duplicate_label_conflicts.csv` for each fingerprint and its label counts.",
        "", "## Feature importance", "",
        "Importance is the mean LightGBM split-count importance over grouped folds. "
        "It describes how often a feature was used for splits; it is not causal evidence "
        "or an explanation of an individual prediction.", "",
        "| Rank | Feature | Mean split importance | SD across folds |",
        "|---:|---|---:|---:|",
    ]
    for rank, row in enumerate(feature_importance.head(20).to_dict(orient="records"), start=1):
        lines.append(
            f"| {rank} | {row['feature']} | {row['mean_split_importance']:.3f} | "
            f"{row['std_split_importance']:.3f} |"
        )
    if old_reference:
        lines += [
            "", "## Previous record-level reference (not directly comparable)", "",
            f"The earlier random record-level run reported accuracy {float(old_reference['accuracy']):.4%} "
            f"and macro F1 {float(old_reference['macro_f1']):.4f} using: {old_reference['split']}. "
            "This grouped evaluation keeps exact duplicate numeric feature rows together in each fold. "
            "It reduces exact-row leakage, but is not a capture-day or unseen-network validation. "
            "Do not treat the two figures as a like-for-like comparison.",
        ]
    lines += [
        "", "## Method and interpretation limits", "",
        "- Exact duplicate numeric feature rows are assigned to one fold only; the Label target is not part of the grouping fingerprint.",
        "- The existing SentinelFlow LightGBM settings are held fixed; this script does not select a new production model.",
        "- Exact-feature grouping prevents identical numeric rows from crossing folds, but it cannot identify near-duplicates or repeated sessions with slightly different flow statistics because the export has no stable flow/session ID.",
        "- CIC-IDS2017 labels are strongly tied to capture days. The source-day audit below marks labels seen on only one day; their performance here does not establish generalisation to a new day.",
        "- Attack labels are strongly associated with capture day. Classes found on a single day can still appear in both training and test folds under duplicate-grouped splitting; the report exposes this source-day confounding.",
        "- Identical numeric feature rows with conflicting labels are counted and written to a separate diagnostic CSV.",
        "- Results describe this dataset and split design, not production-network performance.",
        "- This experiment evaluates flow classification only; it does not validate temporal attack progression.",
        "", "## Reproducibility", "",
        f"- Random seed: {SEED}.",
        f"- Per-class cap: {summary['per_class_cap']}.",
        f"- Per-chunk cap: {summary['per_chunk_cap']}.",
        "- Sampling follows scripts/train_model.py so the same deterministic sample is used.",
        "- Out-of-fold predictions, fold summaries, class error tables, duplicate-label conflicts and feature importance are included as CSV files.",
        "- Capture-day presence is reported per class to expose dataset collection confounding. It is not used as the primary split group because most attack labels occur on only one day.",
    ]
    (output_dir / "CIC-IDS2017_grouped_validation_report.md").write_text("\n".join(lines), encoding="utf-8")

    pdf_path = output_dir / "CIC-IDS2017_grouped_validation_report.pdf"
    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(11.7, 8.3))
        fig.text(0.07, 0.92, "CIC-IDS2017 Grouped Validation", fontsize=22, weight="bold")
        fig.text(0.07, 0.87, "SentinelFlow | Exact-duplicate grouped LightGBM evaluation", fontsize=11)
        y_position = 0.86
        summary_lines = [
            f"Method: {summary['method']}",
            f"Capture days represented in sample: {', '.join(summary['capture_days'])}",
            f"Unique feature groups: {summary['unique_feature_groups']:,}",
            f"Exact duplicate rows beyond unique groups: {summary['duplicate_rows_beyond_unique_groups']:,}",
            f"Rows / features / classes: {summary['sample_rows']:,} / {summary['feature_count']} / {summary['class_count']}",
            f"Rows with missing/invalid Label excluded: {summary.get('missing_target_rows_dropped', 0):,}",
            f"Overall OOF accuracy: {overall['accuracy']:.4%}",
            f"Overall OOF macro F1: {overall['macro_f1']:.4f}",
            f"Overall OOF weighted F1: {overall['weighted_f1']:.4f}",
            f"Correct / incorrect: {summary['correct_predictions']:,} / {summary['incorrect_predictions']:,}",
            f"Unseen-class test rows: {summary['unseen_class_rows']:,}",
        ]
        for line in summary_lines:
            fig.text(0.08, y_position, line, fontsize=12)
            y_position -= 0.042
        fig.text(0.08, 0.27, "Fold results", fontsize=14, weight="bold")
        fold_table = [[
            str(f["fold"]), ", ".join(f["test_source_capture_days"]),
            f"{f['train_rows']:,}", f"{f['test_rows']:,}",
            f"{f['accuracy_all_test_rows']:.3f}", f"{f['macro_f1_all_classes']:.3f}",
            str(len(f["unseen_test_classes"])),
        ] for f in result["folds"]]
        ax = fig.add_axes([0.07, 0.06, 0.86, 0.22])
        ax.axis("off")
        ax.table(
            cellText=fold_table,
            colLabels=["Fold", "Test source days", "Train", "Test", "Accuracy", "Macro F1", "Unseen"],
            loc="center",
        )
        fig.text(
            0.07, 0.015,
            "Grouped by exact numeric-feature row fingerprint. Source-day/class overlap is audited separately.",
            fontsize=8,
        )
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        for image_path in (feature_figure, distribution_figure, confusion_figure):
            image = plt.imread(image_path)
            fig, ax = plt.subplots(figsize=(11.7, 8.3))
            ax.imshow(image)
            ax.axis("off")
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)

        fig = plt.figure(figsize=(11.7, 8.3))
        fig.text(0.07, 0.92, "Error analysis and limitations", fontsize=20, weight="bold")
        fig.text(0.07, 0.86, "Most frequent actual-to-predicted class errors", fontsize=12)
        error_table = [
            [str(row.actual_label), str(row.predicted_label), f"{int(row.errors):,}"]
            for row in errors.head(12).itertuples(index=False)
        ] or [["No misclassification pairs", "-", "0"]]
        ax = fig.add_axes([0.07, 0.40, 0.86, 0.40])
        ax.axis("off")
        ax.table(cellText=error_table, colLabels=["Actual class", "Predicted class", "Rows"], loc="center")
        fig.text(
            0.08, 0.28,
            "These are out-of-fold predictions from models trained without the same exact feature rows. "
            "This prevents exact numeric duplicates crossing folds, but without flow/session IDs it cannot "
            "remove near-duplicate sessions. CIC-IDS2017 attack labels are strongly associated with capture day; "
            "the per-class day audit must be considered when interpreting generalisation. This is not a production IDS test.",
            fontsize=11, wrap=True,
        )
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

    print(f"[report] PDF: {pdf_path}", flush=True)
    print(f"[report] Markdown: {output_dir / 'CIC-IDS2017_grouped_validation_report.md'}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate SentinelFlow LightGBM with exact-duplicate grouped cross-validation.")
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data" / "raw" / "CIC-IDS2017")
    parser.add_argument("--per-class-cap", type=int, default=12000)
    parser.add_argument("--per-chunk-cap", type=int, default=1800)
    parser.add_argument("--n-splits", type=int, default=5)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--figures-dir", type=Path, default=ROOT / "research" / "figures")
    args = parser.parse_args()

    started = time.perf_counter()
    sample, feature_columns = make_capture_day_sample(
        args.input_dir, per_class_cap=args.per_class_cap, per_chunk_cap=args.per_chunk_cap
    )
    result = run_grouped_validation(sample, feature_columns, n_splits=args.n_splits)
    result["summary"]["per_class_cap"] = args.per_class_cap
    result["summary"]["per_chunk_cap"] = args.per_chunk_cap
    result["summary"]["missing_target_rows_dropped"] = int(sample.attrs.get("missing_target_rows_dropped", 0))
    result["summary"]["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    write_research_artifacts(
        result, output_dir=args.output_dir, figures_dir=args.figures_dir,
        legacy_metrics_path=ROOT / "reports" / "metrics.json",
    )
    print(json.dumps(result["summary"], indent=2), flush=True)


if __name__ == "__main__":
    main()
