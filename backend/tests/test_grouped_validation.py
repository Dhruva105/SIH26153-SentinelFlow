import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT))
from scripts import evaluate_grouped_validation as grouped


def test_capture_day_extracts_day_from_original_cic_filenames():
    assert grouped.capture_day("Monday-WorkingHours.pcap_ISCX.csv") == "Monday"
    assert grouped.capture_day("Friday-WorkingHours-Afternoon-DDos.pcap_ISCX (1).csv") == "Friday"


def test_capture_day_rejects_unrecognised_filename():
    with pytest.raises(ValueError, match="Cannot identify"):
        grouped.capture_day("custom-network-export.csv")


def test_group_folds_keep_groups_separate_and_test_each_row_once():
    groups = np.repeat(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], [4, 5, 6, 7, 8])
    labels = np.array(["BENIGN", "DDoS"] * 15)
    folds = grouped.make_group_folds(labels, groups, n_splits=5)

    test_indices = []
    for train_idx, test_idx in folds:
        assert set(groups[train_idx]).isdisjoint(set(groups[test_idx]))
        test_indices.extend(test_idx.tolist())

    assert sorted(test_indices) == list(range(len(groups)))


def test_group_folds_reject_more_splits_than_capture_days():
    with pytest.raises(ValueError, match="number of groups"):
        grouped.make_group_folds(["BENIGN", "DDoS"], ["Monday", "Tuesday"], n_splits=3)


def test_grouped_validation_reports_capture_day_concentration_separately_from_fold_coverage(monkeypatch):
    rows = []
    for day_index, day in enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]):
        for i in range(30):
            rows.append({
                "F1": float(i % 5) + day_index * 0.01,
                "F2": float(i % 3),
                "Label": "BENIGN",
                "__source_file": f"{day}-sample.csv",
                "__capture_day": day,
            })
        for i in range(30):
            rows.append({
                "F1": 10.0 + float(i % 5) + day_index * 0.01,
                "F2": 10.0 + float(i % 3),
                "Label": "DDoS",
                "__source_file": f"{day}-sample.csv",
                "__capture_day": day,
            })
        if day == "Wednesday":
            for i in range(4):
                rows.append({
                    "F1": 5.0 + i * 0.01,
                    "F2": 5.0,
                    "Label": "RareAttack",
                    "__source_file": f"{day}-sample.csv",
                    "__capture_day": day,
                })

    sample = pd.DataFrame(rows)

    monkeypatch.setattr(
        grouped,
        "make_model",
        lambda: Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", DecisionTreeClassifier(random_state=42)),
        ]),
    )

    result = grouped.run_grouped_validation(sample, ["F1", "F2"], n_splits=5)

    assert result["summary"]["sample_rows"] == len(sample)
    assert result["summary"]["unseen_class_rows"] == 0
    assert result["summary"]["classes_confined_to_one_capture_day"] == ["RareAttack"]
    assert len(result["folds"]) == 5
    assert result["oof_predictions"]["fold"].nunique() == 5
    assert result["class_metrics"].set_index("label").loc["RareAttack", "capture_days_with_class"] == ["Wednesday"]
    assert not bool(result["class_metrics"].set_index("label").loc["RareAttack", "observed_on_multiple_capture_days"])
    assert result["summary"]["correct_predictions"] + result["summary"]["incorrect_predictions"] == len(sample)


def test_duplicate_numeric_feature_rows_share_one_group_even_with_conflicting_labels():
    features = pd.DataFrame({
        "F1": [1.0, 1.0, 2.0, 2.0, 3.0, 3.0],
        "F2": [10.0, 10.0, 20.0, 20.0, 30.0, 30.0],
    })
    labels = np.array(["BENIGN", "DDoS", "BENIGN", "BENIGN", "DDoS", "DDoS"])
    groups = grouped.duplicate_feature_groups(features)

    assert groups[0] == groups[1]
    assert groups[2] == groups[3]
    assert groups[4] == groups[5]
    assert len(set(groups)) == 3

    folds = grouped.make_group_folds(labels, groups, n_splits=3)
    row_fold = {}
    for fold_number, (_, test_idx) in enumerate(folds, start=1):
        for index in test_idx:
            row_fold[int(index)] = fold_number

    assert row_fold[0] == row_fold[1]
    assert row_fold[2] == row_fold[3]
    assert row_fold[4] == row_fold[5]
