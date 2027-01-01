"""
API endpoints for heart disease prediction.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from loguru import logger

from ...models.schemas import (
    PredictionRequest, 
    HeartDiseaseRiskPrediction, 
    ModelHealthStatus
)
from ...services.ml_service import ml_service

router = APIRouter()


@router.post(
    "/predict",
    response_model=HeartDiseaseRiskPrediction,
    summary="Predict Heart Disease Risk",
    description=(
        "Non-clinical research prototype endpoint (not for medical diagnosis or "
        "treatment). Returns a model score and risk tier label. Note: "
        "`explain_prediction` is accepted for compatibility but has no effect; "
        "it does not turn explanations on or off."
    ),
)
async def predict_heart_disease_risk(
    prediction_request: PredictionRequest,
    background_tasks: BackgroundTasks
) -> HeartDiseaseRiskPrediction:
    """
    Estimate a non-clinical research risk score for a synthetic or anonymized input.

    This endpoint is a research prototype and is not intended for medical diagnosis
    or treatment. `explain_prediction` is accepted for compatibility but has no
    effect. Recommendation lists are returned empty for wire compatibility.

    Args:
        prediction_request: Input features and prediction options
        background_tasks: Background task handler for logging

    Returns:
        Risk score, tier label, confidence score, and optional explanation lists

    Raises:
        HTTPException: If prediction fails or model is unavailable
    """
    
    try:
        logger.info("Received heart disease prediction request")
        
        # Validate service availability
        if not ml_service.is_model_loaded:
            raise HTTPException(
                status_code=503,
                detail="ML model not available. Supply valid model artifacts and restart."
            )
        
        # Make prediction
        prediction_result = await ml_service.predict_heart_disease(
            prediction_request.patient_data
        )
        
        # Log prediction completion in background without payload fields
        background_tasks.add_task(log_prediction_request)
        
        logger.info("Heart disease prediction completed successfully")
        return prediction_result
        
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Prediction endpoint failed: {}", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Prediction failed"
        )


@router.get(
    "/model-status",
    response_model=ModelHealthStatus,
    summary="Get Model Health Status",
    description="Retrieve current model health, performance metrics, and version information."
)
async def get_model_health_status() -> ModelHealthStatus:
    """
    Get comprehensive model health and performance information.
    
    Returns:
        Model health status including version, accuracy, and performance metrics
    """
    
    try:
        model_status = ml_service.get_model_health_status()
        return model_status
        
    except Exception as error:
        logger.error("Failed to get model status: {}", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve model status"
        )


async def log_prediction_request() -> None:
    """Log prediction completion without patient or prediction payload fields."""
    
    try:
        logger.info("PREDICTION_LOG: completed total={}", ml_service.total_predictions)
        
    except Exception as error:
        logger.warning("Failed to log prediction request: {}", type(error).__name__)
