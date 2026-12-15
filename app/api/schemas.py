from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Model = Literal["fp32", "int8", "pytorch"]
Decision = Literal["VERIFIED", "REJECTED"]


class Verification(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    verification_id: str = Field(validation_alias="id")
    model: Model = Field(validation_alias="model_type")
    timestamp: datetime
    similarity_score: float
    threshold: float
    decision: Decision
    inference_latency_ms: float
    experiment_id: str | None
    pair_id: str | None
    ground_truth: int | None
    is_correct: int | None


class History(BaseModel):
    total: int
    items: list[Verification]


class Summary(BaseModel):
    attempts: int
    labeled: int
    acceptance_rate: float | None
    accuracy: float | None
    mean_ms: float | None


class Catalog(BaseModel):
    available: list[Model]
    threshold: float


class Benchmark(BaseModel):
    config: dict
    models: list[dict]
