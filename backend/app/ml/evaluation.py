from __future__ import annotations

from typing import Any, Sequence

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from app.ml.pipeline import normalise_label


def evaluate_labels(
    actual: Sequence[Any] | pd.Series,
    predicted: Sequence[Any] | pd.Series,
    model_labels: Sequence[str] | None = None,
) -> dict[str, Any]:
    """
    Evaluate predictions against a labelled upload.

    Missing/blank ground-truth labels are excluded. Labels are normalised using
    the same CIC-IDS2017 label normaliser used by the inference pipeline.
    The result is a batch evaluation, not automatically an independent test score.
    """
    actual_series = pd.Series(actual).reset_index(drop=True)
    predicted_series = pd.Series(predicted).reset_index(drop=True)

    if len(actual_series) != len(predicted_series):
        raise ValueError("Actual and predicted labels must have the same length.")

    valid = actual_series.notna() & actual_series.astype("string").str.strip().ne("")
    rows_excluded = int((~valid).sum())
    y_true = actual_series.loc[valid].map(normalise_label).tolist()
    y_pred = predicted_series.loc[valid].map(normalise_label).tolist()

    if not y_true:
        raise ValueError("No non-empty ground-truth labels were found in the uploaded file.")

    observed = set(y_true) | set(y_pred)
    preferred_labels = list(dict.fromkeys(
        normalise_label(label) for label in (model_labels or [])
    ))
    labels = [label for label in preferred_labels if label in observed]
    labels.extend(sorted(observed.difference(labels)))

    report = classification_report(
        y_true,
        y_pred,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    macro = report["macro avg"]
    weighted = report["weighted avg"]

    model_label_set = {normalise_label(label) for label in (model_labels or [])}
    actual_classes_outside_model = sorted(set(y_true).difference(model_label_set))

    actual_counts = pd.Series(y_true).value_counts().to_dict()
    predicted_counts = pd.Series(y_pred).value_counts().to_dict()

    class_metrics = []
    for label in labels:
        item = report[label]
        class_metrics.append(
            {
                "label": label,
                "precision": float(item["precision"]),
                "recall": float(item["recall"]),
                "f1_score": float(item["f1-score"]),
                "support": int(item["support"]),
                "actual_count": int(actual_counts.get(label, 0)),
                "predicted_count": int(predicted_counts.get(label, 0)),
            }
        )

    correct_predictions = sum(actual_label == predicted_label for actual_label, predicted_label in zip(y_true, y_pred))

    return {
        "available": True,
        "target_column": "Label",
        "rows_evaluated": len(y_true),
        "correct_predictions": int(correct_predictions),
        "incorrect_predictions": int(len(y_true) - correct_predictions),
        "rows_excluded_missing_label": rows_excluded,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(macro["precision"]),
        "macro_recall": float(macro["recall"]),
        "macro_f1": float(macro["f1-score"]),
        "weighted_f1": float(weighted["f1-score"]),
        "class_metrics": class_metrics,
        "confusion_matrix": {"labels": labels, "matrix": matrix},
        "actual_classes_outside_model": actual_classes_outside_model,
        "evaluation_note": (
            "These metrics compare predictions with the Label column in this uploaded file. "
            "Treat them as an independent test result only if these records were excluded "
            "from model training, tuning, and model selection."
        ),
    }
