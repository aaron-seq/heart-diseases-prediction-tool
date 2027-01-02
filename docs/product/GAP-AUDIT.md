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
| Gaps tracked | 32 (`GAP-001`–`GAP-032`) | Resolved through PRs `#30` and `#46`–`#51`, 4 remaining open GitHub issues (`#9, #10, #18, #29`), and restricted items (`R-01`, `R-02`) |

## Verified mismatches fixed in Milestone 3 (`5f9fc45` + polish + `466d355` + PR `#30` head)

| Area | Prior mismatch / gap | M3 fix & source reference |
| --- | --- | --- |
| Host & CORS config | Permissive defaults / missing explicit host enforcement | Fail-closed `ALLOWED_HOSTS` (strips outer spaces; rejects empty, wildcards, ASCII controls, schemes, paths, backslashes, userinfo, query/fragment, internal whitespace, non-IP ports), strict `ALLOWED_ORIGINS` (incl. ASCII controls and trailing `?`/`#`/`:`), `ENABLE_CREDENTIALS=false`, `VALID_LOG_LEVELS` without `"SUCCESS"`, `extra="forbid"` for `.env` keys, unused `DATABASE_URL`/`SECRET_KEY` removed ([`config.py:14-16,26,39-121`](../../backend/app/core/config.py#L39)); `render.yaml` `sync: false` ([`render.yaml:22-25`](../../render.yaml#L22)) |
| Logging defaults | Disk log file enabled unconditionally; stack trace exposure risk | Stdout-only JSON logging by default (`LOG_FILE=None`), `diagnose=False`, `backtrace=False`, `(OSError, ValueError)` file fallback with `teardown_logging` rollback ([`config.py:51`](../../backend/app/core/config.py#L51), [`logging.py:13-69`](../../backend/app/core/logging.py#L13)); `prediction.py:76,101,115` log `type(error).__name__` |
| Security headers & errors | Missing baseline headers on API and static config, including HTTP 400 host / 422 / 500 errors; raw JSON `NaN`/`Infinity` 500s | Outermost `SecurityHeadersMiddleware` (Starlette LIFO) with `nosniff`, `DENY`, `no-referrer`, `Cache-Control: no-store` on `/api/v1` and `/api/v1/`; sanitized `RequestValidationError` 422 omitting raw `input`; headers attached on global 500 ([`main.py:29-60,120,131-157`](../../backend/app/main.py#L29)); static headers incl. CSP (`form-action 'none'`) and HSTS in [`frontend/vercel.json`](../../frontend/vercel.json) and [`render.yaml`](../../render.yaml) |
| Request validation | Undeclared fields dropped; `ca=4` accepted despite 0 rows in UCI Cleveland; non-finite floats not excluded everywhere | `extra="forbid"` on request DTOs ([`schemas.py:61-66,163-167`](../../backend/app/models/schemas.py#L61)), `major_vessels_colored` `ge=0, le=3` rejecting JSON `bool` ([`schemas.py:109-121`](../../backend/app/models/schemas.py#L109)), `allow_inf_nan=False`, `classify_risk_level` `math.isfinite` guard ([`schemas.py:19-27`](../../backend/app/models/schemas.py#L19)) |
| Request limits & API surface | No request-size or error-count limit | 64 KiB body limit (HTTP 413, checked before buffering chunks; invalid/conflicting framing headers return 400) in [`request_limits.py`](../../backend/app/core/request_limits.py), at most 20 errors per 422, and training kept offline; covered by `test_request_limits.py` |
| Readiness metadata | Missing `model_metadata.json` initialized `{}` could bypass readiness assumptions | `_build_model_health_status` rejects `{}`, non-dict, empty/`"unknown"` version, invalid ISO-8601 date, and non-finite/bool/out-of-range accuracy ([`ml_service.py:205-250`](../../backend/app/services/ml_service.py#L205)) |
| Non-clinical outputs | Hard-coded threshold-keyed lifestyle/medical advice strings; unnoted ignored `explain_prediction` | `_generate_recommendations` returns `[]` ([`ml_service.py:179-185`](../../backend/app/services/ml_service.py#L179)); deprecated empty arrays and `explain_prediction` note in [`schemas.py:147-175`](../../backend/app/models/schemas.py#L147) |
| Frontend framing & errors | Degraded HTTP 200 displayed like healthy OK; raw error array/timeout messages poorly formatted; outdated `axios` / dev deps | Explicit `'degraded'` state, strict `'healthy' | 'degraded'` guard, inline style moved to `index.css`, and research disclaimer ([`App.tsx`](../../frontend/src/App.tsx)); `normalizeAPIBaseURL` & `formatErrorDetail` ([`api.ts:10-75`](../../frontend/src/services/api.ts#L10)); `sourcemap: false` ([`vite.config.ts:17`](../../frontend/vite.config.ts#L17)); React 19, Vite 8, `axios@1.23.0` lockfile resolution, ESLint 10 flat config (`0` npm vulnerabilities) |
| Backend preprocessing | Dtype auto-detection treated integer-coded categoricals as numeric; `NaN` targets not guarded; raw `pd.read_csv(url)` lacked fetch guards | Historical `data_preprocessing.py` was replaced in PR `#47` by [`logistic_baseline.py`](../../backend/app/models/logistic_baseline.py) and [`train_baseline.py`](../../backend/scripts/train_baseline.py) (explicit categoricals, non-finite target guard, archive member cap, strict JSON metadata, direct-call finiteness); stdlib-only [`dataset_fetch.py`](../../backend/app/utils/dataset_fetch.py) enforces allowlisted HTTPS, port 443, no userinfo/control chars, canonical query/fragment rejection on initial requests and redirects, malformed-URL log guard, 1 MiB cap, and SHA-256 verification |
| Notebook & dataset integrity | Unverified HTTP dataset URL, broken repo Colab link, binary labels passed to `roc_auc_score`, unsampled SHAP (`#10`), mismatched slider bounds | Inline fetch cell aligned with `dataset_fetch.py` guards ([`Enhanced2025_Heart_Disease_Prediction.ipynb:79-175`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L79)), seeded SHAP background/explain sampling + warning cell, widget bounds aligned with `schemas.py` and ADR 0003, continuous `y_pred_proba` ROC-AUC, fixed RNG seeds, `numeric_only=True` heatmap, CC BY 4.0 / `cp` / Kaggle warnings |
| CI, containers, ignore rules | Legacy ML CI ran automatically; `ci.yml` skipped stacked PRs; root container / weak ignore rules; missing community templates | Legacy ML manifests and manual job removed in PR `#49` (`#4`); `ci.yml` runs on `main` pushes and all PRs, gates `npm audit --audit-level=moderate`, gates `docker-build` on `[code-quality, security-scan]` with runtime smoke test + SHA-pinned Trivy `0.36.0` (`fs` and `image`) ([`ci.yml`](../../.github/workflows/ci.yml)); `.github/dependabot.yml`, YAML issue forms/PR template aligned with `SECURITY.md`; non-root [`Dockerfile`](../../backend/Dockerfile); `./mlruns` and `mlflow` profile removed from [`docker-compose.yml`](../../backend/docker-compose.yml); aligned [`.gitignore`](../../.gitignore) & [`backend/.dockerignore`](../../backend/.dockerignore) |

## Explicit correction to prior notebook audit notes

Two earlier draft concerns about `Enhanced2025_Heart_Disease_Prediction.ipynb`
were checked directly against source lines and corrected:

1. **Split-first order was already present:** `train_test_split(..., test_size=0.2, random_state=42, stratify=y_binary)` runs at line [`206`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L206) **before** `preprocessor.fit_transform(X_train)` at line [`220`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L220).
2. **`sparse_output=False` was already present in backend preprocessing (not notebook):** `backend/app/utils/data_preprocessing.py` (pre-M3 line `112`) already set `OneHotEncoder(handle_unknown='ignore', sparse_output=False)`; prior to M3 commit `ddb705e`, notebook Cell 7 omitted `sparse_output=False` (now added at line [`179`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L179)).

## Open and recently closed gaps

| Issue / ID | Current status (`2027-01-02`) |
| --- | --- |
| `#4` | **Closed** (`PR #49`): legacy ML manifests and manual CI job removed; earlier scans in [engineering-evidence.md](../engineering-evidence.md#legacy-ml-dependency-scans). |
| `#6` | **Closed** (`PR #50`): `cp` mapping reversed ([ADR 0003](../adr/0003-chest-pain-codes.md)); notebook execution remains open under `#10`. |
| `#7` | **Closed** (`2027-01-02`): real-model loading, inference, and version checks tested with `logistic_baseline.py` (`test_logistic_baseline.py`). |
| `#9` | **Open:** Docker runtime smoke test and Trivy `image` scan added to `ci.yml`; digest pinning and API-only vs ML image layer decision remain. |
| `#10` | **Open:** Fetch cell aligned with `dataset_fetch.py` guards; notebook remains unexecuted without a pinned TensorFlow runtime. |
| `#18` | **Open:** Baseline CSP/HSTS added and unused `DATABASE_URL`/`SECRET_KEY` removed; rate limiting (edge vs in-app) and deployed header testing remain. |
| `#22` | **Closed** (`PR #46`): Apache-2.0 `LICENSE` and `NOTICE` added. |
| `#23` | **Closed** (`PR #30`): ESLint 10 flat config, `minimatch@11.0.31`, `0` vulnerabilities. |
| `#28` | **Closed** (`PR #47`): `logistic_baseline.py`, `scripts/train_baseline.py`, `model-baseline.yml`. |
| `#29` | **Open (`Later`):** synthetic-example prediction form UI pending owner approval, deployed CSP, and ML deployment decision. |
| `R-01`, `R-02` | `[RESTRICTED-ONLY]` placeholders tracked privately; no public endpoint, component, or exploit detail disclosed here. See [THREAT-MODEL.md](../security/THREAT-MODEL.md). |
| Repo settings | Branch protection HTTP 404; secret scanning, Dependabot alerts, and Private Vulnerability Reporting disabled; About `description` typo and empty `topics`. |

## Empirical UCI Cleveland check (2026-12-24, in memory)

Canonical bytes, SHA-256, row counts, and `cp` contingency rates are recorded
in [engineering-evidence.md](../engineering-evidence.md#empirical-uci-cleveland-check-2026-12-24-in-memory-zero-files-saved).
Rates align with non-peer-reviewed preprint
[`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026). The mapping in
`ml_service.py` was reversed on 2027-01-02 ([ADR 0003](../adr/0003-chest-pain-codes.md)).
