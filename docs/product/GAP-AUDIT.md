# Claim and gap audit summary

Date: 2026-12-31 (Asia/Kolkata). Scope: public summary of the Milestone 3
claim audit (`CLM-001`–`CLM-087`, 87 claims checked against repository source,
GitHub state, and primary references) and gap ledger (`GAP-001`–`GAP-032`, 32
gaps). **Itemized 87-claim / 32-gap working tables are non-auditable session notes
retained outside this public checkout**, and confidential entries are redacted
to opaque IDs (`R-01`, `R-02`) with zero endpoint or exploit detail.

## Inventory overview

| Set | Count | Disposition summary |
| --- | --- | --- |
| Claims audited | 87 (`CLM-001`–`CLM-087`) | Cross-checked against HEAD source, live GitHub metadata, UCI Cleveland bytes, and primary citations; overstated/stale framing corrected in M3 docs and UI |
| Gaps tracked | 32 (`GAP-001`–`GAP-032`) | Split across M3 code/infra/doc fixes, open GitHub issues (`#4, #6, #7, #9, #22, #23, #28, #29`), and restricted items (`R-01`, `R-02`) |

## Verified mismatches fixed in Milestone 3 (`5f9fc45` + polish + `466d355` + PR `#30` head)

| Area | Prior mismatch / gap | M3 fix & source reference |
| --- | --- | --- |
| Host & CORS config | Permissive defaults / missing explicit host enforcement | Fail-closed `ALLOWED_HOSTS` (strips whitespace; rejects empty lists, partial wildcards, schemes, paths, backslashes, userinfo, query/fragment, whitespace, and non-IP ports), strict `ALLOWED_ORIGINS` (incl. trailing `?`/`#`/`:`), `ENABLE_CREDENTIALS=false`, `VALID_LOG_LEVELS` without `"SUCCESS"`, `extra="forbid"` for `.env` keys ([`config.py:14-16,26,39-126`](../../backend/app/core/config.py#L26)); `render.yaml` `sync: false` ([`render.yaml:22-25`](../../render.yaml#L22)) |
| Logging defaults | Disk log file enabled unconditionally; stack trace exposure risk | Stdout-only JSON logging by default (`LOG_FILE=None`), `diagnose=False`, `backtrace=False`, `(OSError, ValueError)` file fallback with `teardown_logging` rollback ([`config.py:65`](../../backend/app/core/config.py#L65), [`logging.py:13-69`](../../backend/app/core/logging.py#L13)); `prediction.py:101` logs `type(error).__name__` |
| Security headers & errors | Missing baseline headers on API and static config, including HTTP 400 host / 422 / 500 errors; raw JSON `NaN`/`Infinity` 500s | Outermost `SecurityHeadersMiddleware` (Starlette LIFO) with `nosniff`, `DENY`, `no-referrer`, `Cache-Control: no-store` on `/api/v1` and `/api/v1/`; sanitized `RequestValidationError` 422 omitting raw `input`; headers attached on global 500 ([`main.py:29-60,119-120,131-145,157`](../../backend/app/main.py#L29)); static headers in [`frontend/vercel.json:14-35`](../../frontend/vercel.json#L14) |
| Request validation | Undeclared fields dropped; `ca=4` accepted despite 0 rows in UCI Cleveland; non-finite floats not excluded everywhere | `extra="forbid"` on request DTOs ([`schemas.py:66,158`](../../backend/app/models/schemas.py#L66)), `major_vessels_colored` `ge=0, le=3` ([`schemas.py:108-110`](../../backend/app/models/schemas.py#L108)), `allow_inf_nan=False` ([`schemas.py:98-104`](../../backend/app/models/schemas.py#L98)), `classify_risk_level` `math.isfinite` guard ([`schemas.py:21-22`](../../backend/app/models/schemas.py#L21)) |
| Request limits & API surface | No request-size or error-count limit | 64 KiB body limit (HTTP 413) in [`request_limits.py`](../../backend/app/core/request_limits.py), at most 20 errors per 422, and training kept offline; covered by `test_request_limits.py` |
| Readiness metadata | Missing `model_metadata.json` initialized `{}` could bypass readiness assumptions | `_build_model_health_status` rejects `{}`, non-dict, empty/`"unknown"` version, invalid ISO-8601 date, and non-finite/bool/out-of-range accuracy ([`ml_service.py:200-245`](../../backend/app/services/ml_service.py#L200)) |
| Non-clinical outputs | Hard-coded threshold-keyed lifestyle/medical advice strings; unnoted ignored `explain_prediction` | `_generate_recommendations` returns `[]` ([`ml_service.py:174-180`](../../backend/app/services/ml_service.py#L174)); deprecated empty arrays and `explain_prediction` note in [`schemas.py:147-167`](../../backend/app/models/schemas.py#L147) |
| Frontend framing & errors | Degraded HTTP 200 displayed like healthy OK; raw error array/timeout messages poorly formatted; outdated `axios` / dev deps | Explicit `'degraded'` state, strict `'healthy' | 'degraded'` guard, and research disclaimer ([`App.tsx:4,18-20,22,34-36`](../../frontend/src/App.tsx#L4)); `normalizeAPIBaseURL` & `formatErrorDetail` ([`api.ts:10-75`](../../frontend/src/services/api.ts#L10)); `sourcemap: false` ([`vite.config.ts:17`](../../frontend/vite.config.ts#L17)); `axios` resolved to `1.23.0` in `package-lock.json` only (`package.json` remains `^1.6.2`); ESLint 10 flat config (`0` npm vulnerabilities) |
| Backend preprocessing | Dtype auto-detection treated integer-coded categoricals as numeric; `NaN` targets not guarded; raw `pd.read_csv(url)` lacked fetch guards | Explicit `NUMERIC_FEATURES` / `CATEGORICAL_FEATURES`, `PREPROCESSING_VERSION = "2.0.0-explicit-categorical"`, `NaN` target `ValueError`, stdlib-only [`dataset_fetch.py`](../../backend/app/utils/dataset_fetch.py) (allowlisted HTTPS, port 443, no userinfo/query on canonical UCI, 1 MiB cap, 64-char hex `hmac.compare_digest` SHA-256), dead `get_feature_importance_mapping()` removed, stale docstring fixed (`data_preprocessing.py`) |
| Notebook & dataset integrity | Unverified HTTP dataset URL, broken repo Colab link, binary labels passed to `roc_auc_score`, unsampled SHAP (`#10`), mismatched slider bounds | HTTPS + `_HttpsOnlyRedirectHandler`, 1 MiB cap, `hmac.compare_digest` SHA-256 verification ([`Enhanced2025_Heart_Disease_Prediction.ipynb:81-107`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L81)), seeded SHAP background/explain sampling + warning cell, widget bounds aligned with `schemas.py`, continuous `y_pred_proba` ROC-AUC, fixed RNG seeds, `numeric_only=True` heatmap, CC BY 4.0 / `cp` / Kaggle warnings |
| CI, containers, ignore rules | Legacy ML CI ran automatically; `ci.yml` skipped stacked PRs; root container / weak ignore rules; missing community templates | Manual-only `backend-tests`, `ci.yml` runs on `main` pushes and all PRs, `--audit-level=moderate`, `docker-build` gated on `[code-quality, security-scan]`, unconfigured `codecov-action` removed, Ruff `E9,F` + Black `tests/`, SHA-pinned Trivy (skipping legacy ML manifests) ([`ci.yml`](../../.github/workflows/ci.yml)); `.github/dependabot.yml`, YAML issue forms, PR template; non-root [`Dockerfile`](../../backend/Dockerfile); `./mlruns` mount dropped from `heart-disease-api` service in [`docker-compose.yml`](../../backend/docker-compose.yml); aligned [`.gitignore`](../../.gitignore) & [`backend/.dockerignore`](../../backend/.dockerignore) |

## Explicit correction to prior notebook audit notes

Two earlier draft concerns about `Enhanced2025_Heart_Disease_Prediction.ipynb`
were checked directly against source lines and corrected:

1. **Split-first order was already present:** `train_test_split(..., test_size=0.2, random_state=42, stratify=y_binary)` runs at line [`206`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L206) **before** `preprocessor.fit_transform(X_train)` at line [`220`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L220).
2. **`sparse_output=False` was already present in backend preprocessing (not notebook):** `backend/app/utils/data_preprocessing.py` (pre-M3 line `112`) already set `OneHotEncoder(handle_unknown='ignore', sparse_output=False)`; prior to M3 commit `ddb705e`, notebook Cell 7 omitted `sparse_output=False` (now added at line [`179`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L179)).

## Open gaps (not closed by Milestone 3)

| Open issue / ID | Unresolved gap |
| --- | --- |
| `#4` | Legacy ML manifests removed on 2027-01-02; the earlier scans are in [engineering-evidence.md](../engineering-evidence.md#legacy-ml-dependency-scans). The Docker image installs only the API packages. |
| `#6` | Notebook remains unexecuted (cleared outputs `null`); held-out evaluation, multi-seed variance, and calibration remain open. The `cp` mapping was reversed on 2027-01-02 ([ADR 0003](../adr/0003-chest-pain-codes.md)). |
| `#7` | Real-model loading, inference, and version checks are tested with the scikit-learn baseline (`test_logistic_baseline.py`). The neural network and its SHAP explainer were removed. |
| `#9` | Docker daemon unavailable locally; container build, non-root runtime, and healthcheck execution are unverified locally. |
| `#22` | License file added: Apache-2.0, chosen by the owner on 2027-01-02, with third-party credits in `NOTICE`. |
| `#23` | Resolved in PR `#30` (ESLint 10 flat config, `minimatch@11.0.31`, `0` total vulnerabilities on `npm audit --audit-level=moderate`); closed 2027-01-01. |
| `#28` | Scratch spike completed `2026-12-31` (conditional **Go** on `scikit-learn` + `skops==0.16.0` + `LogisticRegression`; `0` CVEs). Built on 2027-01-02: `logistic_baseline.py`, `scripts/train_baseline.py`, and `model-baseline.yml`. |
| `R-01`, `R-02` | `[RESTRICTED-ONLY]` placeholders tracked privately; no public endpoint, component, or exploit detail disclosed here. See [THREAT-MODEL.md](../security/THREAT-MODEL.md). |
| Repo settings | Branch protection returns HTTP 404 (not protected); secret scanning remains disabled. Dependabot version updates run since 2027-01-01. |

## Empirical UCI Cleveland check (2026-12-24, in memory)

Canonical bytes, SHA-256, row counts, and `cp` contingency rates are recorded
in [engineering-evidence.md](../engineering-evidence.md#empirical-uci-cleveland-check-2026-12-24-in-memory-zero-files-saved).
Rates align with non-peer-reviewed preprint
[`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026). The mapping in
`ml_service.py` was reversed on 2027-01-02 ([ADR 0003](../adr/0003-chest-pain-codes.md)).
