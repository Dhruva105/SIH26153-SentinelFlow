from fastapi.testclient import TestClient
from app.main import app


def test_health_endpoint():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_alerts_empty_or_list_endpoint():
    response = TestClient(app).get("/alerts")
    assert response.status_code == 200
    assert isinstance(response.json()["alerts"], list)


def test_model_info_endpoint_loads_saved_artifact():
    response = TestClient(app).get("/model-info")
    assert response.status_code == 200
    payload = response.json()
    assert payload["model_name"] == "LightGBM"
    assert payload["feature_count"] == 77
    assert payload["class_count"] == 15


def test_batch_prediction_with_saved_artifact():
    from app.ml.pipeline import load_model

    bundle = load_model()
    row = {feature: 0.0 for feature in bundle["features"]}
    response = TestClient(app).post("/predict/batch", json={"rows": [row, row]})
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 2
    assert len(payload["predictions"]) == 2
    assert all(0.0 <= item["confidence"] <= 1.0 for item in payload["predictions"])


def test_csv_upload_returns_prediction_preview_and_temporal_boundary():
    from io import BytesIO
    from app.ml.pipeline import load_model

    bundle = load_model()
    row = {feature: 0.0 for feature in bundle["features"]}
    csv_text = ",".join(row.keys()) + "\n" + ",".join(str(value) for value in row.values()) + "\n"
    response = TestClient(app).post(
        "/analyze/file",
        files={"file": ("smoke.csv", BytesIO(csv_text.encode("utf-8")), "text/csv")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["temporal_analysis"]["available"] is False


def test_labelled_csv_returns_ground_truth_evaluation(monkeypatch):
    import pandas as pd
    import app.main as main_module

    monkeypatch.setattr(main_module, "get_bundle", lambda: {"labels": ["BENIGN", "DDoS"]})

    def fake_predict(frame, bundle):
        return pd.DataFrame({
            "predicted_label": ["BENIGN", "DDoS", "BENIGN"],
            "confidence": [0.98, 0.91, 0.62],
            "is_malicious": [False, True, False],
            "severity": ["none", "critical", "none"],
            "top_alternative": ["DDoS", "BENIGN", "DDoS"],
        }, index=frame.index)

    monkeypatch.setattr(main_module, "predict_frame", fake_predict)
    csv_text = (
        "Flow Duration,Total Fwd Packets,Label\n"
        "10,2,BENIGN\n"
        "20,4,DDoS\n"
        "30,6,DDoS\n"
    )
    response = TestClient(app).post(
        "/analyze/file",
        files={"file": ("labelled.csv", csv_text.encode("utf-8"), "text/csv")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 3
    assert payload["evaluation"]["available"] is True
    assert payload["evaluation"]["rows_evaluated"] == 3
    assert payload["evaluation"]["accuracy"] == 2 / 3
    assert payload["evaluation"]["confusion_matrix"]["labels"] == ["BENIGN", "DDoS"]
    assert payload["export_row_count"] == 3
    assert "actual_label,predicted_label,confidence,status,severity,top_alternative" in payload["predictions_csv"]
    assert "DDoS,DDoS" in payload["predictions_csv"]


def test_unlabelled_csv_still_predicts_without_accuracy(monkeypatch):
    import pandas as pd
    import app.main as main_module

    monkeypatch.setattr(main_module, "get_bundle", lambda: {"labels": ["BENIGN", "DDoS"]})
    monkeypatch.setattr(
        main_module,
        "predict_frame",
        lambda frame, bundle: pd.DataFrame({
            "predicted_label": ["BENIGN"],
            "confidence": [0.99],
            "is_malicious": [False],
            "severity": ["none"],
            "top_alternative": ["DDoS"],
        }, index=frame.index),
    )
    csv_text = "Flow Duration,Total Fwd Packets\n10,2\n"
    response = TestClient(app).post(
        "/analyze/file",
        files={"file": ("unlabelled.csv", csv_text.encode("utf-8"), "text/csv")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 1
    assert payload["evaluation"]["available"] is False
    assert "No Label column" in payload["evaluation"]["reason"]
    assert payload["export_row_count"] == 1
    assert ",BENIGN,0.99,Benign,none,DDoS" in payload["predictions_csv"]
