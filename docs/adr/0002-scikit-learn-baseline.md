# ADR 0002: Serve a small scikit-learn baseline

- **Status:** accepted by the repository owner on 2027-01-02 (`#28`)
- **Replaces:** the Keras network, `joblib` preprocessor, and SHAP explainer in the backend

## Context

The API had no model it could load. Its neural network needed TensorFlow, SHAP,
and MLflow, whose pinned versions conflict and carry known advisories (`#4`), and
it had never been trained or tested here (`#6`, `#7`). A trial in December 2026
compared three models on the 303 UCI Cleveland rows. Logistic regression scored
best and needed 11 packages.

## Decision

- One scikit-learn `Pipeline` holds imputation, scaling, encoding, and
  `LogisticRegression(max_iter=1000)`, so serving cannot drift from training.
- Training is an offline command. The API has no training route and never
  downloads data.
- The saved model is fitted on 80% of the rows, so the accuracy it reports is
  from rows it has not seen. Repeated cross-validation scores are stored beside it.
- The model is saved with `skops`, not `pickle`, and loaded with a fixed list of
  trusted types.
- The API refuses a model whose SHA-256, feature list, preprocessing version, or
  scikit-learn version does not match.
- Trained files are not committed. Anyone can rebuild one from public data.

## Consequences

- `/predict` can work locally and in CI. `primary_risk_factors` and
  `protective_factors` stay empty, because the SHAP explainer is gone.
- Updating scikit-learn means training again.
- The Docker image still installs only the API packages, so it stays without a
  model until `#9` is picked up.
- The results describe one small dataset from the 1980s. They are not clinical evidence.
  The chest pain codes are covered by [ADR 0003](0003-chest-pain-codes.md).

## Rollback

Revert the merge commit. No saved model from the old format exists to restore.
