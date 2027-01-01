"""Data models and schemas."""

from .schemas import (
    PatientHealthData,
    HeartDiseaseRiskPrediction,
    ModelHealthStatus,
    PredictionRequest,
)


def __getattr__(name):
    if name == "LogisticBaselinePredictor":
        from .logistic_baseline import LogisticBaselinePredictor

        return LogisticBaselinePredictor
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "PatientHealthData",
    "HeartDiseaseRiskPrediction",
    "ModelHealthStatus",
    "PredictionRequest",
    "LogisticBaselinePredictor",
]
