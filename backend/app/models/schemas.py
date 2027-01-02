"""
Pydantic schemas for request/response models.
"""

from enum import Enum
import math
from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


RISK_DECISION_THRESHOLD = 0.5
LOW_RISK_THRESHOLD = 0.3
HIGH_RISK_THRESHOLD = 0.7

RiskLevel = Literal["Low Risk", "Moderate Risk", "High Risk"]


def classify_risk_level(risk_probability: float) -> RiskLevel:
    """Classify a risk probability into a non-clinical risk tier label."""
    if not math.isfinite(risk_probability):
        raise ValueError("risk_probability must be finite")
    if risk_probability < LOW_RISK_THRESHOLD:
        return "Low Risk"
    if risk_probability < HIGH_RISK_THRESHOLD:
        return "Moderate Risk"
    return "High Risk"


class ChestPainType(str, Enum):
    """Chest pain type enumeration."""

    TYPICAL_ANGINA = "typical_angina"
    ATYPICAL_ANGINA = "atypical_angina"
    NON_ANGINAL_PAIN = "non_anginal_pain"
    ASYMPTOMATIC = "asymptomatic"


class RestingECGType(str, Enum):
    """Resting ECG type enumeration."""

    NORMAL = "normal"
    ST_T_ABNORMALITY = "st_t_abnormality"
    LEFT_VENTRICULAR_HYPERTROPHY = "left_ventricular_hypertrophy"


class SlopeType(str, Enum):
    """ST slope type enumeration."""

    UPSLOPING = "upsloping"
    FLAT = "flat"
    DOWNSLOPING = "downsloping"


class ThalassemiaType(str, Enum):
    """Thalassemia type enumeration."""

    NORMAL = "normal"
    FIXED_DEFECT = "fixed_defect"
    REVERSIBLE_DEFECT = "reversible_defect"


class PatientHealthData(BaseModel):
    """Patient health data for heart disease prediction."""

    model_config = ConfigDict(extra="forbid")

    # Demographic Information
    age: int = Field(..., ge=18, le=100, description="Patient age in years")
    is_male: bool = Field(..., description="True if patient is male, False if female")

    # Chest Pain Information
    chest_pain_type: ChestPainType = Field(
        ..., description="Type of chest pain experienced"
    )

    # Vital Signs
    resting_blood_pressure: int = Field(
        ..., ge=90, le=200, description="Resting blood pressure in mmHg"
    )
    serum_cholesterol: int = Field(
        ..., ge=100, le=600, description="Serum cholesterol in mg/dl"
    )
    maximum_heart_rate_achieved: int = Field(
        ..., ge=60, le=220, description="Maximum heart rate achieved during exercise"
    )

    # Medical Test Results
    fasting_blood_sugar_over_120: bool = Field(
        ..., description="True if fasting blood sugar > 120 mg/dl"
    )
    resting_ecg_results: RestingECGType = Field(
        ..., description="Resting electrocardiographic results"
    )
    exercise_induced_angina: bool = Field(
        ..., description="True if exercise induced angina"
    )
    st_depression_exercise: float = Field(
        ...,
        ge=0,
        le=10,
        allow_inf_nan=False,
        description="ST depression induced by exercise relative to rest",
    )
    st_slope_peak_exercise: SlopeType = Field(
        ..., description="Slope of peak exercise ST segment"
    )
    major_vessels_colored: int = Field(
        ..., ge=0, le=3, description="Number of major vessels colored by fluoroscopy"
    )
    thalassemia_type: ThalassemiaType = Field(
        ..., description="Thalassemia test result"
    )

    @field_validator("major_vessels_colored", mode="before")
    @classmethod
    def reject_bool_major_vessels_colored(cls, value):
        """Reject boolean values instead of coercing True/False to 1/0."""
        if isinstance(value, bool):
            raise ValueError("major_vessels_colored must be an integer, not a boolean")
        return value


class HeartDiseaseRiskPrediction(BaseModel):
    """Heart disease risk prediction response."""

    has_heart_disease_risk: bool = Field(
        ..., description="Predicted heart disease risk (True if at risk)"
    )
    risk_probability: float = Field(
        ...,
        ge=0,
        le=1,
        allow_inf_nan=False,
        description="Probability of heart disease (0-1)",
    )
    risk_level: RiskLevel = Field(..., description="Risk level categorization")
    confidence_score: float = Field(
        ...,
        ge=0,
        le=1,
        allow_inf_nan=False,
        description="Model confidence in prediction",
    )

    # Risk Factors Analysis
    primary_risk_factors: List[str] = Field(
        default=[], description="Primary contributing risk factors"
    )
    protective_factors: List[str] = Field(
        default=[], description="Factors reducing risk"
    )

    # Kept empty for wire compatibility (non-clinical research prototype).
    lifestyle_recommendations: List[str] = Field(
        default=[], description="Deprecated; always empty in non-clinical mode"
    )
    medical_recommendations: List[str] = Field(
        default=[], description="Deprecated; always empty in non-clinical mode"
    )


class PredictionRequest(BaseModel):
    """Request model for heart disease prediction."""

    model_config = ConfigDict(extra="forbid")

    patient_data: PatientHealthData
    explain_prediction: bool = Field(
        default=False,
        description=(
            "Accepted for compatibility but has no effect on POST /api/v1/predict; "
            "it does not turn explanations on or off."
        ),
    )


class ModelHealthStatus(BaseModel):
    """Model health and performance metrics."""

    model_config = ConfigDict(protected_namespaces=())

    is_model_healthy: bool = Field(..., description="Overall model health status")
    model_version: str = Field(..., description="Current model version")
    last_training_date: str = Field(..., description="Last model training date")
    model_accuracy: float = Field(
        ...,
        strict=True,
        ge=0,
        le=1,
        allow_inf_nan=False,
        description="Model accuracy fraction on test set (0-1)",
    )
    total_predictions_made: int = Field(
        ..., ge=0, description="Total predictions made"
    )
    average_response_time_ms: float = Field(
        ...,
        ge=0,
        allow_inf_nan=False,
        description="Exponential moving average response time in milliseconds (alpha=0.1)",
    )


class APIHealthResponse(BaseModel):
    """API health check response."""

    model_config = ConfigDict(protected_namespaces=())

    status: Literal["healthy", "degraded"] = Field(..., description="API status")
    timestamp: str = Field(..., description="Health check timestamp")
    version: str = Field(..., description="API version")
    model_status: ModelHealthStatus
