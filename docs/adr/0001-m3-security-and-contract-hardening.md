# ADR 0001: Milestone 3 security and contract hardening

- **Status:** Accepted for implementation on branch `fix/milestone-3-hardening-contracts` (integration merge `5f9fc45` plus post-review polish, `466d355`, `d7b8f88`, and current PR `#30` head; pending PR review and main-branch merge)
- **Date:** 2026-12-24 (Asia/Kolkata)
- **Related issues:** `#8`, `#9`, `#10`, `#12`, `#15`, `#18`, `#23`, `#26`, `#27`
- **Related records:** [DECISIONS.md](../product/DECISIONS.md), [THREAT-MODEL.md](../security/THREAT-MODEL.md), [engineering-evidence.md](../engineering-evidence.md#milestone-3-hardening-and-contracts)

## Context

Milestone 1 (`8ab0e12`, Draft PR #24) established reproducible frontend health
checks, and Milestone 2 (`1a37691`, Draft PR #25) enabled offline API startup
with explicit readiness. Code and claim review before Milestone 3 found six
contract and configuration gaps where permissive defaults or heuristic outputs
created misleading API behavior, host-header risk, or silent artifact drift.

## Decisions

Six one-way-door decisions are recorded here. Each changes validation, runtime
defaults, or wire behavior in a way that callers or older artifacts may observe.

### 1. Fail-closed `ALLOWED_HOSTS` (and strict `ALLOWED_ORIGINS` / `extra="forbid"`)

- **Change:** `ApplicationSettings.allowed_hosts` defaults to `["localhost", "127.0.0.1"]`, strips entries, and rejects empty lists, any `"*"` (including partial wildcards such as `*.example.com`), schemes, paths, backslashes, userinfo, query/fragment, whitespace, and non-IP ports ([`config.py:43,99-126`](../../backend/app/core/config.py#L43)). `allowed_origins` rejects wildcards, userinfo, non-`http(s)` schemes, paths, queries, fragments, and trailing `?`/`#`/`:` ([`config.py:72-97`](../../backend/app/core/config.py#L72)). `VALID_LOG_LEVELS` excludes `"SUCCESS"` to match `uvicorn.config.LOG_LEVELS` ([`config.py:14-16`](../../backend/app/core/config.py#L14)). `SettingsConfigDict(extra="forbid")` rejects unknown keys in the `.env` file; unknown process environment variables are ignored ([`config.py:26`](../../backend/app/core/config.py#L26)). `ENABLE_CREDENTIALS` defaults to `false` ([`config.py:44`](../../backend/app/core/config.py#L44)). `render.yaml` requires `ALLOWED_HOSTS` and `ALLOWED_ORIGINS` via `sync: false` ([`render.yaml:22-25`](../../render.yaml#L22)).
- **Alternatives rejected:** Allowing `["*"]` by default (defeats `TrustedHostMiddleware` host validation); falling back silently to permissive defaults when env vars are unset.
- **Consequences:** If `ALLOWED_HOSTS` and `ALLOWED_ORIGINS` are unset, the API still starts, but on the localhost-only defaults, so a deployed host gets HTTP 400 until they are set. Invalid values fail startup. A misspelled process variable is not reported. Outermost `SecurityHeadersMiddleware` (Starlette LIFO) covers HTTP 400 host errors, `_security_headers` covers exact `/api/v1` and `/api/v1/`, the custom `RequestValidationError` handler omits raw `input` (preventing payload echoes and `NaN`/`Inf` 500s), and `global_exception_handler` attaches baseline security headers ([`main.py:29-60,119-120,131-157`](../../backend/app/main.py#L29)).
- **Rollback:** Revert `9c499bb` (and `ddb705e` for `render.yaml`); doing so restores wildcard-host exposure and is not recommended for networked hosts.

### 2. `extra="forbid"` on request DTOs

- **Change:** `PatientHealthData` and `PredictionRequest` both declare `ConfigDict(extra="forbid")` ([`schemas.py:66,158`](../../backend/app/models/schemas.py#L66)). `st_depression_exercise` disallows `NaN`/`Inf` (`allow_inf_nan=False`, [`schemas.py:98-104`](../../backend/app/models/schemas.py#L98)), and `classify_risk_level` rejects non-finite values via `math.isfinite` ([`schemas.py:21-22`](../../backend/app/models/schemas.py#L21)).
- **Alternatives rejected:** Default Pydantic `extra="ignore"`, which silently drops misspelled clinical fields (for example `cholesterol` instead of `serum_cholesterol`) while returning a prediction.
- **Consequences:** Clients sending undeclared keys now receive HTTP 422 with field location details.
- **Rollback:** Revert `ConfigDict(extra="forbid")` in `schemas.py`; misspelled fields would again be silently dropped.

### 3. Restrict `major_vessels_colored` (`ca`) to `0`–`3`

- **Change:** `PatientHealthData.major_vessels_colored` changed from `le=4` to `ge=0, le=3` ([`schemas.py:108-110`](../../backend/app/models/schemas.py#L108)).
- **Evidence:** Empirical check of official UCI Cleveland (`processed.cleveland.data`, 303 rows, SHA-256 `a74b7efa387bc9d108d7d0115d831fe9b414b29ae7124f331b622b4efa0427c8`, verified 2026-12-24): `ca` counts are `0`: 176, `1`: 65, `2`: 38, `3`: 20, `?`: 4, and **zero** rows have `ca=4`.
- **Alternatives rejected:** Keeping `le=4` to accommodate Kaggle derivative CSVs that remap missing `?` values to `4` (misrepresenting missingness as a valid vessel count).
- **Consequences:** Payloads with `major_vessels_colored: 4` now return HTTP 422.
- **Rollback:** Restore `le=4` only if a new training dataset explicitly defines `4` as a clinically valid fluoroscopy count.

### 4. Strict `/ready` metadata rejection of `{}` and incomplete dicts

- **Change:** `HeartDiseaseMLService._build_model_health_status` rejects non-dict metadata, empty or `"unknown"` `model_version`, missing or non-ISO-8601 `training_date`, and non-finite, boolean, or out-of-`[0, 1]` `test_accuracy` ([`ml_service.py:200-245`](../../backend/app/services/ml_service.py#L200)). Because `EnhancedHeartDiseasePredictor.load_model` initializes `loaded_metadata = {}` when `model_metadata.json` is missing ([`heart_disease_predictor.py:445-449`](../../backend/app/models/heart_disease_predictor.py#L445)), artifacts without complete metadata cannot pass readiness.
- **Alternatives rejected:** Treating missing `model_metadata.json` as ready with placeholder `"unknown"` version and `0.0` accuracy, which hides provenance gaps from `/api/v1/ready`.
- **Consequences:** `/api/v1/ready` returns HTTP 503 and `/api/v1/health` returns `status: "degraded"` until complete artifact metadata is present.
- **Rollback:** Revert `initialize_service` / `_build_model_health_status` checks in `ml_service.py`; doing so re-allows unversioned artifacts to report ready.

### 5. Explicit categorical `PREPROCESSING_VERSION` invalidating v1 artifacts

- **Change:** `HeartDiseaseDataPreprocessor.create_preprocessing_pipeline` now uses explicit `NUMERIC_FEATURES` and `CATEGORICAL_FEATURES` lists instead of dtype inference, with `PREPROCESSING_VERSION = "2.0.0-explicit-categorical"` ([`data_preprocessing.py:33-35,119-157`](../../backend/app/utils/data_preprocessing.py#L33)). `prepare_training_data` raises `ValueError` on `NaN` target values ([`data_preprocessing.py:175-176`](../../backend/app/utils/data_preprocessing.py#L175)). Training metadata records `'preprocessing_version': PREPROCESSING_VERSION` ([`heart_disease_predictor.py:278`](../../backend/app/models/heart_disease_predictor.py#L278)).
- **Alternatives rejected:** Keeping dtype auto-detection, which treats integer-coded categoricals (`cp`, `restecg`, `slope`, `ca`, `thal`) as continuous numeric features with arbitrary ordinal spacing.
- **Consequences:** Output feature width changes (synthetic check: `(3, 26)`), making any older v1 preprocessor/model artifact incompatible with v2 preprocessing pipelines. Note: `load_model` does not yet enforce a version match against saved artifacts (`#4`/`#7`).
- **Rollback:** Revert `data_preprocessing.py` and retrain; old numeric-treated encodings would reintroduce ordinal distortion on nominal categories.

### 6. Delete threshold-keyed recommendation generation (return `[]`)

- **Change:** `HeartDiseaseMLService._generate_recommendations` returns `{"lifestyle": [], "medical": []}` ([`ml_service.py:174-180`](../../backend/app/services/ml_service.py#L174)). `HeartDiseaseRiskPrediction` retains `lifestyle_recommendations` and `medical_recommendations` as empty deprecated arrays for wire compatibility ([`schemas.py:147-152`](../../backend/app/models/schemas.py#L147)).
- **Alternatives rejected:** Keeping hard-coded threshold-based lifestyle and medical advice strings (`FEAT-002` initial proposal); removing the JSON fields outright (breaking change for typed clients expecting those keys).
- **Consequences:** Non-clinical prototype responses never fabricate medical or lifestyle advice strings, while existing JSON parsers keep working. See [DECISIONS.md](../product/DECISIONS.md#feat-002-honest-non-clinical-api-outputs).
- **Rollback:** Do not reintroduce clinical/lifestyle recommendation copy without clinical review, regulatory classification assessment, and explicit owner approval.

## Not decided in this ADR

- Flipping `cp` label-to-integer mappings in `ml_service.py:137-145` remains deferred pending owner review of [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026).
- Repository code license remains unresolved by explicit owner choice in `#22`.
- Migrating from Keras/`joblib` to `scikit-learn`/`skops` is tracked as a spike in `#28` (`FEAT-003`).
