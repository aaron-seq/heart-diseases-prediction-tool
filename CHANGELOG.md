# Changelog

All notable changes to this repository are documented here using
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) formatting. No
versioned GitHub Release has been published yet.

## [Unreleased]

Changes below cover PRs `#24`, `#25`, and `#30` (merged `2027-01-01`), PRs
`#31`–`#33`, `#35`, `#44`–`#47`, `#49`–`#51` (merged `2027-01-01` to
`2027-01-02`), and the follow-up hardening/docs sync branch.

### Added
- **Small research model (`#28`, PR `#47`):** `backend/app/models/logistic_baseline.py`
  (scikit-learn pipeline saved with `skops`, with archive member limit,
  standard-JSON constant check, and direct-caller finiteness validation),
  offline training with `python -m scripts.train_baseline` (rejects non-finite
  targets; negates `neg_*` scorers only), `backend/scripts/check_chest_pain_codes.py`,
  the `requirements-ml.{in,txt}` lock, and `.github/workflows/model-baseline.yml`.
- **License (`#22`, PR `#46`):** `LICENSE` (Apache-2.0) and `NOTICE` with the Packt and UCI
  credits.
- **OSS readiness & community files (PR `#30`):** `SECURITY.md`,
  `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `.github/dependabot.yml` (monthly
  updates with 7-day cooldown, at most 2 open PRs per area),
  `.github/ISSUE_TEMPLATE/` YAML forms
  (`bug_report.yml`, `feature_request.yml`, `config.yml`), and
  `.github/PULL_REQUEST_TEMPLATE.md` (aligned with `SECURITY.md` Private
  Vulnerability Reporting fallback wording).
- **Architecture & evidence docs (PRs `#30`, `#47`, `#50`):**
  `docs/adr/0001-m3-security-and-contract-hardening.md`,
  `docs/adr/0002-scikit-learn-baseline.md`,
  `docs/adr/0003-chest-pain-codes.md`,
  `docs/security/THREAT-MODEL.md`, `docs/engineering-evidence.md`, and
  `docs/product/{PRODUCT,USERS,LANDSCAPE,GAP-AUDIT,DECISIONS,PROJECT-STATUS}.md`.
- **Reproducible frontend health workflow (PR `#24`, Milestone 1, `#5`):**
  `frontend/package-lock.json`, configured `VITE_API_BASE_URL` origin handling,
  and Playwright production-bundle tests against synthetic local API responses.
- **Offline API startup & hash-locked API manifests (PR `#25`, Milestone 2, `#12`):**
  `backend/requirements-api*.{in,txt}`, lazy ML imports, explicit `degraded`
  health / HTTP 503 readiness, `backend/tests/smoke_api.py`, and
  `.github/workflows/api-startup.yml` (Linux Python 3.11/3.13).

### Removed
- **Old ML files (`#4`, PR `#49`):** `backend/requirements.txt`,
  `backend/requirements-runtime.txt`, the manual legacy CI job, the `mlflow`
  Compose profile, and the `DATA_URL` and `MLFLOW_*` settings. If your
  `backend/.env` still has those settings, delete the lines, or the API won't
  start.
- **Unused backend config keys (follow-up branch):** removed unused
  `DATABASE_URL` and `SECRET_KEY` from `backend/app/core/config.py` and
  `backend/.env.example`.

### Changed
- **Dependencies (PRs `#31`–`#33`, `#35`, `#45`, `#51`):** React and React DOM 19,
  Vite 8 with `@vitejs/plugin-react` 6, Starlette 1.11.2, `pydantic-settings`
  2.16.4, Playwright 1.66.1, and SHA-pinned GitHub Actions updates.
- **Chest pain labels (`#6`, PR `#50`):** `chest_pain_type` now maps to the dataset's codes in the
  opposite order to UCI's documentation, so the same request can return a different
  risk. See `docs/adr/0003-chest-pain-codes.md`.
- **API & contract hardening (PR `#30`, Milestone 3, plus follow-up branch):**
  fail-closed `ALLOWED_HOSTS` / `ALLOWED_ORIGINS` (ASCII control-char checks) /
  `ENABLE_CREDENTIALS=false` / `extra="forbid"` env config, `VALID_LOG_LEVELS`
  aligned with Uvicorn, stdout-default structured JSON logging
  (`diagnose=False`, `backtrace=False`, rollback on handler error), outermost
  `SecurityHeadersMiddleware`, sanitized `RequestValidationError` 422 (prevents
  payload echo and raw JSON `NaN`/`Inf` 500s), generic 500 with UTC ISO
  timestamp + headers, UTC ISO timestamps on `/api/v1/{health,ready,live}`,
  `extra="forbid"` request DTOs, `ca: 0–3` (rejecting JSON booleans),
  `allow_inf_nan=False`, empty `[]` non-clinical recommendation arrays, and
  `explain_prediction` default changed from `True` to `False` and documented as
  having no effect.
- **Request limits (PR `#30` plus follow-up branch):** request bodies over
  64 KiB return HTTP 413 (checked before buffering chunks), invalid/conflicting
  `Content-Length` or combined `Content-Length` + `Transfer-Encoding` return
  HTTP 400, and a 422 response lists at most 20 validation errors
  (`backend/app/core/request_limits.py`, `backend/tests/test_request_limits.py`).
- **Frontend hardening & cleanup (PR `#30` plus follow-up branch):** explicit
  `'degraded'` UI state, runtime response-shape guard, `<p role="note">`
  non-clinical disclaimer, `normalizeAPIBaseURL`, `formatErrorDetail`,
  `sourcemap: false`, inline style moved from `App.tsx` to `index.css`, baseline
  `Content-Security-Policy` (incl. `form-action 'none'`) and
  `Strict-Transport-Security` headers in `frontend/vercel.json` and
  `render.yaml`, `cross-spawn@7.1.2`, `axios@1.23.0` lockfile resolution,
  optional `explain_prediction?: boolean` (`@deprecated` on recommendation
  arrays in `frontend/src/types/index.ts`), and ESLint 10 flat config
  (`eslint@10.17.0`, `typescript-eslint@8.79.0`, `minimatch@11.0.31`, `0`
  vulnerabilities across `npm audit`, `#23`).
- **Notebook & dataset fetch hardening (PR `#30` plus follow-up branch):**
  stdlib-only `backend/app/utils/dataset_fetch.py` (allowlisted HTTPS, port
  443, no userinfo/control chars, canonical UCI query/fragment rejection on both
  initial requests and redirects, malformed-URL log guard, 1 MiB cap, 64-char
  hex `hmac.compare_digest` SHA-256 verification) + `backend/tests/test_dataset_fetch.py`,
  matching URL/redirect guards in `Enhanced2025_Heart_Disease_Prediction.ipynb`,
  seeded SHAP background/explain sampling + warning cell (`#10`), aligned widget
  bounds, continuous-probability ROC-AUC, fixed seeds, and cleared outputs
  (`null`).
- **CI, container templates & ignores (PR `#30` plus follow-up branch):**
  `.github/workflows/ci.yml` runs on `main` pushes and all PRs, gates
  `npm audit --audit-level=moderate`, uses SHA-pinned actions and
  `permissions: contents: read`, runs Trivy `0.36.0` on both filesystem (`.`) and
  built Docker image (`heart-disease-backend:test`), gates `docker-build` on
  `[code-quality, security-scan]` with a runtime smoke test (`appuser`,
  `/api/v1/live`, `/api/v1/health` degraded, `/api/v1/ready` 503), non-root
  multi-stage `backend/Dockerfile`, `backend/docker-compose.yml` (`127.0.0.1`
  binds, `:ro` models, `cap_drop: [ALL]`, `no-new-privileges`), Render
  `sync: false` env config, and aligned `.gitignore` (`/build/`, `/data/`) /
  `backend/.dockerignore` (excl. `requirements-ml.*`, `scripts/`).

### Removed
- **Unused frontend Tailwind stack, EOL ESLint 8 & dead exports (PR `#30`):**
  removed direct devDependencies `tailwindcss`, `autoprefixer`, `postcss`
  (`postcss` remains transitively under `vite`), `tailwind.config.js`,
  `postcss.config.js`, `.eslintrc.cjs`, and `postcss-selector-parser` /
  `minimatch@9.0.7` overrides (`-10.16 MB / 9.69 MiB` `node_modules` from
  Tailwind drop, `-4.74 kB` built CSS), 6 unused UI prop types, and 4 unused
  `api.ts` methods.
- **Model retraining over HTTP (PR `#30`):** removed the
  `/api/v1/retrain-model` route and its unused `api.ts` client method. Training
  is an offline step; the API only loads operator-supplied artifacts at startup.
- **Dead backend/CI items (PR `#30`):** removed unused
  `get_feature_importance_mapping()`, unused `./mlruns` bind mount from
  `backend/docker-compose.yml`, and unconfigured `codecov/codecov-action` step.
  Legacy `data_preprocessing.py` and `heart_disease_predictor.py` were later
  removed in PRs `#47`/`#49` (`#28`/`#4`).
