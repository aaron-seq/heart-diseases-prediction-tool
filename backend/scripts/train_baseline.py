"""Train the scikit-learn baseline offline. The API never runs this.

Usage, from backend/ with requirements-ml.txt installed:

    python -m scripts.train_baseline

It downloads the UCI Cleveland file over HTTPS, checks its SHA-256, reports
repeated cross-validation, then saves a model fitted on 80% of the rows.
"""

import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np
from sklearn.model_selection import (
    RepeatedStratifiedKFold,
    cross_validate,
    train_test_split,
)

from app.models.logistic_baseline import FEATURE_NAMES, build_pipeline, save_artifact
from app.utils.dataset_fetch import (
    UCI_CLEVELAND_SHA256,
    UCI_CLEVELAND_URL,
    fetch_verified_csv_bytes,
)

SEED = 42
SCORERS = {
    "roc_auc": "roc_auc",
    "pr_auc": "average_precision",
    "brier": "neg_brier_score",
    "log_loss": "neg_log_loss",
    "accuracy": "accuracy",
}


def parse_dataset(payload: bytes) -> Tuple[np.ndarray, np.ndarray]:
    """Return features in FEATURE_NAMES order and a 0/1 target. '?' means missing."""
    rows = [row for row in csv.reader(io.StringIO(payload.decode("ascii"))) if row]
    if not rows or any(len(row) != len(FEATURE_NAMES) + 1 for row in rows):
        raise ValueError("Every dataset row must have 13 features and a target")
    table = np.array(
        [[np.nan if cell.strip() == "?" else float(cell) for cell in r] for r in rows]
    )
    if not np.isfinite(table[:, -1]).all():
        raise ValueError("Target column contains missing or non-finite values")
    return table[:, :-1], (table[:, -1] > 0).astype(int)


def evaluate(features: np.ndarray, target: np.ndarray, repeats: int = 10) -> Dict:
    """Repeated stratified 5-fold scores. Each fold refits the whole pipeline."""
    scores = cross_validate(
        build_pipeline(),
        features,
        target,
        cv=RepeatedStratifiedKFold(n_splits=5, n_repeats=repeats, random_state=SEED),
        scoring=SCORERS,
    )
    return {
        name: {
            "mean": round(
                -float(scores[f"test_{name}"].mean())
                if SCORERS[name].startswith("neg_")
                else float(scores[f"test_{name}"].mean()),
                4,
            ),
            "std": round(float(scores[f"test_{name}"].std()), 4),
        }
        for name in SCORERS
    }


def train(
    features: np.ndarray,
    target: np.ndarray,
    directory: Path,
    dataset_sha256: str,
    repeats: int = 10,
) -> Dict[str, Any]:
    """Evaluate, fit on 80% of the rows, and save that fit with its held-out accuracy."""
    cross_validation = evaluate(features, target, repeats)
    train_x, test_x, train_y, test_y = train_test_split(
        features, target, test_size=0.2, random_state=SEED, stratify=target
    )
    pipeline = build_pipeline().fit(train_x, train_y)
    now = datetime.now(timezone.utc)
    return save_artifact(
        pipeline,
        {
            "model_version": f"logistic-baseline-{now:%Y%m%d%H%M%S}",
            "training_date": now.isoformat(),
            "dataset_sha256": dataset_sha256,
            "training_rows": len(train_y),
            "test_rows": len(test_y),
            "test_accuracy": float(pipeline.score(test_x, test_y)),
            "cross_validation": {
                "folds": 5,
                "repeats": repeats,
                **cross_validation,
            },
        },
        directory,
    )


def main(arguments: Optional[Sequence[str]] = None) -> None:
    """Download, train, save, and print the metadata."""
    parser = argparse.ArgumentParser(description="Train the research baseline offline.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Folder for the model files. Default: the API's MODEL_PATH setting.",
    )
    output = parser.parse_args(arguments).output
    if output is None:
        from app.core.config import app_settings

        output = Path(app_settings.model_path)
    features, target = parse_dataset(fetch_verified_csv_bytes(UCI_CLEVELAND_URL))
    metadata = train(features, target, output, UCI_CLEVELAND_SHA256)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
