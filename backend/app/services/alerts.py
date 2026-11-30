from collections import deque
from datetime import datetime, timezone
from threading import Lock

from app.core.config import ALERT_LIMIT

_alerts = deque(maxlen=ALERT_LIMIT)
_lock = Lock()


def record_alerts(predictions: list[dict]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    new_alerts = []
    for index, item in enumerate(predictions):
        if not item.get("is_malicious"):
            continue
        new_alerts.append({
            "id": f"{now}-{index}",
            "observed_at": now,
            "predicted_label": item["predicted_label"],
            "confidence": float(item["confidence"]),
            "severity": item["severity"],
            "trigger": "A flow was classified as non-benign by the trained model.",
            "source": "Uploaded flow batch",
        })
    with _lock:
        for alert in reversed(new_alerts):
            _alerts.appendleft(alert)


def get_alerts(limit: int = 100) -> list[dict]:
    with _lock:
        return list(_alerts)[:limit]
