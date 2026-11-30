from typing import Any
from pydantic import BaseModel, Field


class FlowRequest(BaseModel):
    features: dict[str, float | int | None] = Field(
        ..., description="CIC-IDS2017-compatible numeric flow features."
    )


class BatchRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(..., min_length=1, max_length=5000)


class PredictionResponse(BaseModel):
    predicted_label: str
    confidence: float
    is_malicious: bool
    severity: str
    top_alternative: str


class BatchPredictionResponse(BaseModel):
    count: int
    malicious_count: int
    benign_count: int
    predictions: list[dict[str, Any]]
    temporal_analysis: dict[str, Any] | None = None
