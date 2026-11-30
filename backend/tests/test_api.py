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
