"""
Advanced data preprocessing utilities for heart disease prediction.
Handles data cleaning, feature engineering, and transformation.
"""

import hashlib
import hmac
import io
import urllib.request
from typing import Tuple, Dict, Any, Optional
from urllib.parse import urlsplit

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from loguru import logger


PREPROCESSING_VERSION = "2.0.0-explicit-categorical"
NUMERIC_FEATURES = ['age', 'trestbps', 'chol', 'thalach', 'oldpeak']
CATEGORICAL_FEATURES = ['sex', 'cp', 'fbs', 'restecg', 'exang', 'slope', 'ca', 'thal']
UCI_CLEVELAND_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/"
    "heart-disease/processed.cleveland.data"
)
UCI_CLEVELAND_SHA256 = (
    "a74b7efa387bc9d108d7d0115d831fe9b414b29ae7124f331b622b4efa0427c8"
)


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirects that leave the HTTPS scheme or lack a hostname."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlsplit(newurl)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"Refusing non-HTTPS redirect target: {newurl!r}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch_verified_csv_bytes(
    data_url: str,
    expected_sha256: Optional[str] = None,
    max_bytes: int = 1_048_576,
    timeout: int = 30,
) -> bytes:
    """Fetch a CSV over HTTPS with redirect, size, and optional SHA-256 verification."""
    if max_bytes < 1:
        raise ValueError("max_bytes must be positive")

    parsed = urlsplit(data_url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(
            f"Dataset URL must use https:// with a host, got scheme: {parsed.scheme!r}"
        )

    resolved_sha256 = expected_sha256
    if resolved_sha256 is None and data_url == UCI_CLEVELAND_URL:
        resolved_sha256 = UCI_CLEVELAND_SHA256

    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler())
    with opener.open(data_url, timeout=timeout) as response:
        payload = response.read(max_bytes + 1)

    if len(payload) > max_bytes:
        raise ValueError(f"Dataset download exceeded {max_bytes} bytes limit")

    if resolved_sha256 is not None:
        actual_sha256 = hashlib.sha256(payload).hexdigest()
        expected_digest = resolved_sha256.lower()
        if not hmac.compare_digest(actual_sha256, expected_digest):
            raise ValueError(
                f"SHA-256 mismatch: expected {expected_digest}, got {actual_sha256}"
            )

    return payload


class HeartDiseaseDataPreprocessor:
    """Advanced preprocessing pipeline for heart disease data."""
    
    def __init__(self):
        """Initialize the preprocessor."""
        self.feature_column_names = [
            'age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 
            'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal'
        ]
        
        self.target_column_name = 'class'
        
        self.preprocessing_pipeline: Optional[ColumnTransformer] = None
        self.feature_names_after_encoding: Optional[list] = None
        
        logger.info("Heart disease data preprocessor initialized")
    
    def load_raw_dataset(
        self,
        data_url: str,
        expected_sha256: Optional[str] = None,
        max_bytes: int = 1_048_576,
    ) -> pd.DataFrame:
        """
        Load and perform initial cleaning of the heart disease dataset.

        Args:
            data_url: HTTPS URL to the dataset
            expected_sha256: Optional expected SHA-256 hex digest (defaults to
                UCI_CLEVELAND_SHA256 for UCI_CLEVELAND_URL)
            max_bytes: Maximum allowed download size in bytes

        Returns:
            Cleaned DataFrame
        """
        try:
            parsed = urlsplit(data_url)
            safe_target = (
                f"{parsed.scheme}://{parsed.hostname}{parsed.path}"
                if parsed.scheme and parsed.hostname
                else "<invalid-url>"
            )
            logger.info(f"Loading dataset from: {safe_target}")

            payload = _fetch_verified_csv_bytes(
                data_url=data_url,
                expected_sha256=expected_sha256,
                max_bytes=max_bytes,
                timeout=30,
            )

            # Load verified bytes with proper column names
            raw_data = pd.read_csv(
                io.BytesIO(payload),
                names=self.feature_column_names + [self.target_column_name],
                na_values=['?'],
                dtype=float,
            )

            logger.info(f"Dataset loaded successfully. Shape: {raw_data.shape}")

            # Basic data quality checks
            self._perform_data_quality_checks(raw_data)

            return raw_data

        except Exception as error:
            logger.error(f"Failed to load dataset: {type(error).__name__}")
            raise
    
    def _perform_data_quality_checks(self, dataframe: pd.DataFrame) -> None:
        """Perform basic data quality validation."""
        
        logger.info("Performing data quality checks...")
        
        # Check for missing values
        missing_data_summary = dataframe.isnull().sum()
        if missing_data_summary.any():
            logger.warning(f"Missing values detected:\n{missing_data_summary[missing_data_summary > 0]}")
        
        # Check data types
        logger.info(f"Data types:\n{dataframe.dtypes}")
        
        # Check target distribution
        target_distribution = dataframe[self.target_column_name].value_counts()
        logger.info(f"Target distribution:\n{target_distribution}")
    
    def create_preprocessing_pipeline(self, dataframe: pd.DataFrame) -> ColumnTransformer:
        """
        Create an unfitted preprocessing pipeline using explicit feature lists.

        Args:
            dataframe: Unused legacy parameter retained for caller compatibility.

        Returns:
            Unfitted ColumnTransformer pipeline (call fit or prepare_training_data).
        """
        
        logger.info("Creating preprocessing pipeline...")

        # Use explicit numeric/categorical lists so integer-coded categories are one-hot encoded.
        numeric_feature_names = NUMERIC_FEATURES
        categorical_feature_names = CATEGORICAL_FEATURES
        
        logger.info(f"Numeric features: {numeric_feature_names}")
        logger.info(f"Categorical features: {categorical_feature_names}")
        
        # Create preprocessing pipelines for different feature types
        numeric_preprocessing_pipeline = Pipeline([
            ('missing_value_imputer', SimpleImputer(strategy='median')),
            ('feature_scaler', StandardScaler())
        ])
        
        categorical_preprocessing_pipeline = Pipeline([
            ('missing_value_imputer', SimpleImputer(strategy='most_frequent')),
            ('one_hot_encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
        ])
        
        # Combine preprocessing steps
        self.preprocessing_pipeline = ColumnTransformer([
            ('numeric_features', numeric_preprocessing_pipeline, numeric_feature_names),
            ('categorical_features', categorical_preprocessing_pipeline, categorical_feature_names)
        ])
        
        logger.info("Preprocessing pipeline created successfully")
        return self.preprocessing_pipeline
    
    def prepare_training_data(self, dataframe: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, list[str]]:
        """
        Prepare data for model training.
        
        Args:
            dataframe: Raw dataset
            
        Returns:
            Tuple of (processed_features, binary_target, feature_names)
        """
        
        logger.info("Preparing training data...")
        
        # Separate features and target
        feature_data = dataframe.drop(self.target_column_name, axis=1)
        target_data = dataframe[self.target_column_name]
        if target_data.isna().any():
            raise ValueError("Target column contains missing values")
        
        # Convert multi-class target to binary (0: no disease, 1: disease)
        binary_target = (target_data > 0).astype(int)
        
        # Create and fit preprocessing pipeline
        preprocessing_pipeline = self.create_preprocessing_pipeline(dataframe)
        processed_features = preprocessing_pipeline.fit_transform(feature_data)
        
        # Get feature names after preprocessing
        self.feature_names_after_encoding = self._extract_feature_names_after_encoding(
            preprocessing_pipeline, feature_data
        )
        
        logger.info(f"Training data prepared. Features shape: {processed_features.shape}")
        logger.info(f"Target distribution: {np.bincount(binary_target)}")
        
        return processed_features, binary_target, self.feature_names_after_encoding
    
    def _extract_feature_names_after_encoding(
        self, 
        pipeline: ColumnTransformer, 
        original_features: pd.DataFrame
    ) -> list:
        """Extract feature names after one-hot encoding."""
        
        try:
            feature_names = pipeline.get_feature_names_out()
            return list(feature_names)
        except Exception as error:
            logger.warning(f"Could not extract feature names: {error}")
            return [f"feature_{i}" for i in range(pipeline.transform(original_features).shape[1])]
    
    def transform_single_prediction_input(self, patient_data: Dict[str, Any]) -> np.ndarray:
        """
        Transform single patient data for prediction.
        
        Args:
            patient_data: Dictionary containing patient information
            
        Returns:
            Processed feature array
        """
        
        if self.preprocessing_pipeline is None:
            raise ValueError("Preprocessing pipeline not fitted. Call prepare_training_data first.")
        
        # Convert to DataFrame with proper column names
        input_dataframe = pd.DataFrame([patient_data])
        
        # Apply preprocessing
        processed_input = self.preprocessing_pipeline.transform(input_dataframe)
        
        return processed_input
