import pandas as pd
import pytest

from app.ml.evaluation import evaluate_labels


def test_evaluate_labels_returns_expected_metrics_and_confusion_matrix():
    result = evaluate_labels(
        ["BENIGN", "DDoS", "DDoS", "PortScan"],
        ["BENIGN", "DDoS", "BENIGN", "PortScan"],
        model_labels=["BENIGN", "DDoS", "PortScan"],
    )

    assert result["available"] is True
    assert result["rows_evaluated"] == 4
    assert result["accuracy"] == pytest.approx(0.75)
    assert result["confusion_matrix"]["labels"] == ["BENIGN", "DDoS", "PortScan"]
    assert result["confusion_matrix"]["matrix"] == [
        [1, 0, 0],
        [1, 1, 0],
        [0, 0, 1],
    ]
    by_label = {item["label"]: item for item in result["class_metrics"]}
    assert by_label["DDoS"]["actual_count"] == 2
    assert by_label["DDoS"]["predicted_count"] == 1
    assert by_label["BENIGN"]["actual_count"] == 1
    assert by_label["BENIGN"]["predicted_count"] == 2


def test_evaluate_labels_excludes_missing_targets_and_normalises_names():
    result = evaluate_labels(
        [" BENIGN ", None, "Web Attack - XSS", ""],
        ["BENIGN", "DDoS", "Web Attack XSS", "BENIGN"],
        model_labels=["BENIGN", "Web Attack XSS", "DDoS"],
    )

    assert result["rows_evaluated"] == 2
    assert result["rows_excluded_missing_label"] == 2
    assert result["accuracy"] == pytest.approx(1.0)


def test_evaluate_labels_reports_unknown_ground_truth_classes():
    result = evaluate_labels(
        ["BENIGN", "Unknown CIC family"],
        ["BENIGN", "BENIGN"],
        model_labels=["BENIGN", "DDoS"],
    )

    assert result["actual_classes_outside_model"] == ["Unknown CIC family"]


def test_evaluate_labels_rejects_empty_ground_truth():
    with pytest.raises(ValueError, match="No non-empty"):
        evaluate_labels([None, ""], ["BENIGN", "DDoS"])
