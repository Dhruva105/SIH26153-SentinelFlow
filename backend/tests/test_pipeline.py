import numpy as np
import pandas as pd

from app.ml.pipeline import normalise_columns, prepare_features, severity_for
from app.ml.temporal import analyse_temporal


def test_column_normalisation():
    assert normalise_columns([" Flow Duration", "Label "]) == ["Flow Duration", "Label"]


def test_feature_alignment_and_nonfinite_values():
    source = pd.DataFrame({" Flow Duration ": [12, np.inf], "unused": [1, 2]})
    aligned = prepare_features(source, ["Flow Duration", "Total Fwd Packets"])
    assert list(aligned.columns) == ["Flow Duration", "Total Fwd Packets"]
    assert aligned.loc[0, "Flow Duration"] == 12
    assert pd.isna(aligned.loc[1, "Flow Duration"])
    assert aligned["Total Fwd Packets"].isna().all()


def test_severity_rules():
    assert severity_for("BENIGN", 0.99) == "none"
    assert severity_for("DDoS", 0.90) == "critical"
    assert severity_for("PortScan", 0.70) == "high"
    assert severity_for("Bot", 0.61) == "medium"


def test_temporal_analysis_refuses_unstamped_flows():
    result = analyse_temporal(pd.DataFrame({"Flow Duration": [1]}), pd.DataFrame({
        "predicted_label": ["BENIGN"], "is_malicious": [False]
    }))
    assert result["available"] is False
    assert "No timestamp" in result["reason"]
