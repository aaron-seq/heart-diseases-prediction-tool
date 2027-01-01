# Product and technical decisions

Date: 2026-12-24 (Asia/Kolkata). Tribunal records below synthesize delegated
agent perspectives (advocate, skeptic, verifier) and repository evidence.
**Agent review is not independent human approval.** Only the entries under
[Human owner decisions](#human-owner-decisions) record explicit decisions by the
repository owner. Technical one-way-door records are in
[ADR 0001](../adr/0001-m3-security-and-contract-hardening.md).

## Feature Tribunal records

### `FEAT-001`: Interactive synthetic-example research prediction form UI

- **Decision:** **Later** — tracked in [#29](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/29).
- **Rationale (as of 2026-12-24):** Backend has no verified ML artifact (`#4`, `#7`), evaluation (`#6`), or code license (`#22`). Building a prediction form now would either mock predictions or expose non-functional 503 workflows.
- **Revisit gate:** Verified backend/model contract (`#28` or `#4`/`#7`), explicit non-clinical UX review, and owner go-ahead.

### `FEAT-002`: Honest non-clinical API outputs

- **Decision:** **Build now** (implemented in `9c499bb` / `ac42ed4`, `#26`).
- **Skeptic prevailed:** An initial draft kept threshold-keyed lifestyle and medical advice strings. The skeptic rejected hard-coded health advice as unsafe and unsupported on a non-clinical research prototype. `_generate_recommendations` now returns `{"lifestyle": [], "medical": []}` ([`ml_service.py:174-180`](../../backend/app/services/ml_service.py#L174)), keeping empty arrays on the wire for compatibility ([`schemas.py:147-152`](../../backend/app/models/schemas.py#L147)).
- **Frontend alignment:** `App.tsx` renders an explicit `degraded` state (rejecting unexpected 200 payloads) and `<p role="note">` non-clinical disclaimer ([`App.tsx:4,18-20,22,34-36`](../../frontend/src/App.tsx#L4)).

### `FEAT-003`: Leak-free `scikit-learn` and `skops` serving baseline

- **Decision:** **Spike first** — tracked in [#28](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/28) (Next). **Scratch spike completed `2026-12-31` (code not merged):** conditional **Go** on `LogisticRegression(max_iter=1000)` + `skops==0.16.0` (`0` runtime CVEs across 11 packages, static `trusted=("numpy.dtype",)`, 5×10 CV ROC-AUC `0.9145 ± 0.0325`); see [engineering-evidence.md](../engineering-evidence.md).
- **Rationale:** Legacy ML manifests carry known CVEs (canonical counts in [engineering-evidence.md](../engineering-evidence.md#legacy-ml-dependency-scans)), dominated by `mlflow==2.8.1`. [`skops`](https://pypi.org/project/skops/) `0.16.0` (MIT, PyPI Sept 23, 2026; `CVE-2025-54412`, `CVE-2025-54413` fixed `0.12.0`, `CVE-2025-54886` fixed `0.13.0`) avoids arbitrary `joblib` deserialization for `scikit-learn` models, though it has no native Keras support. Time-boxed spike evaluates fit quality, artifact safety, and dependency scan count before replacing or fixing `#4`.

### `FEAT-004`: Strict Pydantic v2 request/response contracts

- **Decision:** **Build now** (implemented in `9c499bb` + post-review polish, `#26`).
- **Scope:** `ConfigDict(extra="forbid")` on `PatientHealthData` and `PredictionRequest` ([`schemas.py:66,158`](../../backend/app/models/schemas.py#L66)), `major_vessels_colored` `ge=0, le=3` ([`schemas.py:108-110`](../../backend/app/models/schemas.py#L108)), `allow_inf_nan=False` on float metrics/inputs, `classify_risk_level` finiteness check ([`schemas.py:21-22`](../../backend/app/models/schemas.py#L21)), and explicit disclosure that `explain_prediction` has no effect ([`schemas.py:161-167`](../../backend/app/models/schemas.py#L161)).

### `FEAT-005`: Rejected candidate (failed 8/8 Anti-Gimmick Screen)

- **Decision:** **Reject** — **no GitHub issue opened.**
- **Result:** Scored 8/8 rejections on the Anti-Gimmick Screen (lacked verified user evidence, risked misleading clinical framing or unnecessary surface area without solving an existing blocker).

### `FEAT-006`: Explicit categorical preprocessing and notebook integrity

- **Decision:** **Build now** (implemented in `9c499bb` backend + `ddb705e` notebook, `#6` / `#26`).
- **Scope:** Explicit `NUMERIC_FEATURES` / `CATEGORICAL_FEATURES` and `PREPROCESSING_VERSION = "2.0.0-explicit-categorical"` plus `NaN` target `ValueError` in `data_preprocessing.py:33-35,119-176`; stdlib-only allowlisted HTTPS + 64-char hex SHA-256 verification in [`dataset_fetch.py`](../../backend/app/utils/dataset_fetch.py); HTTPS-only fetch (HTTPS-only redirects, 1 MiB cap, `hmac.compare_digest` SHA-256 verification), seeded SHAP sampling + warning cell, continuous-probability ROC-AUC, fixed RNG seeds, `numeric_only=True` heatmap, and CC BY 4.0 / Kaggle / `cp` caveats in [`Enhanced2025_Heart_Disease_Prediction.ipynb`](../../Enhanced2025_Heart_Disease_Prediction.ipynb) (lines `81-107`).

## Human owner decisions

| Issue | Date | Decision | Source |
| --- | --- | --- | --- |
| `#22` — Licensing & redistribution | 2026-11-04 | Explicitly keep repository code licensing **unresolved** pending redistribution evidence. No license file added; no grant or consent inferred. | Owner decision recorded in [issue #22](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/22) |
| `#22` — Licensing & redistribution | 2027-01-02 | License the repository under **Apache-2.0**, replacing the 2026-11-04 decision. Packt (MIT) and UCI (CC BY 4.0) are credited in [`NOTICE`](../../NOTICE). | Owner decision, recorded in the pull request that adds [`LICENSE`](../../LICENSE) |

| `#28` — Small model | 2027-01-02 | **Build** the scikit-learn logistic regression baseline and give up the planned backend neural network with its SHAP explanations. | Owner decision, recorded in the pull request that adds `backend/app/models/logistic_baseline.py` |

## Deferred decisions

- **`cp` mapping in `ml_service.py:137-145`:** Empirical UCI Cleveland check (2026-12-24) aligns with preprint [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248), but label-to-integer mapping is unchanged until an explicit owner decision reviews downstream training/compatibility impacts.
- **Branch protection / Dependabot / secret scanning:** Disabled/404 on GitHub as of 2026-12-24; enabling repository settings requires maintainer action outside this branch.
