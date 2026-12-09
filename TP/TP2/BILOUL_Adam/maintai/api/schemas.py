from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    model_config = ConfigDict(extra="forbid")

    temperature_c: float = Field(ge=-40, le=150)
    vibration_mm_s: float = Field(ge=0, le=50)
    load_pct: float = Field(ge=0, le=100)
    runtime_hours: float = Field(ge=0, le=100_000)


class PredictionOut(BaseModel):
    failure_probability: float
    alert: bool
    threshold: float
    model_version: str


class HealthOut(BaseModel):
    status: str
    model_loaded: bool
