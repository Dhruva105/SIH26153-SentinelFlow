from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ARTIFACT_PATH = Path(os.getenv("MODEL_PATH", PROJECT_ROOT / "models" / "model.joblib"))
METRICS_PATH = PROJECT_ROOT / "reports" / "metrics.json"
ALERT_LIMIT = int(os.getenv("ALERT_LIMIT", "250"))
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(50 * 1024 * 1024)))
MAX_UPLOAD_ROWS = int(os.getenv("MAX_UPLOAD_ROWS", "100000"))
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]
