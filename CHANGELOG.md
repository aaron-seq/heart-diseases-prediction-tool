# Changelog

All notable changes to this repository are documented here using
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) formatting. No
versioned GitHub Release has been published yet.

## [Unreleased]

Changes below sit across the stacked, unmerged draft PRs (`#24` → `#25` → `#30`)
targeting `main`.

### Added
- **OSS readiness & community files (PR `#30`):** `SECURITY.md`,
  `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `.github/dependabot.yml` (weekly
  grouped updates with 7-day cooldown), `.github/ISSUE_TEMPLATE/` YAML forms
  (`bug_report.yml`, `feature_request.yml`, `config.yml`), and
  `.github/PULL_REQUEST_TEMPLATE.md`.
- **Architecture & evidence docs (PR `#30`):**
  `docs/adr/0001-m3-security-and-contract-hardening.md`,
  `docs/security/THREAT-MODEL.md`, `docs/engineering-evidence.md`, and
  `docs/product/{PRODUCT,USERS,LANDSCAPE,GAP-AUDIT,DECISIONS,PROJECT-STATUS}.md`.
- **Reproducible frontend health workflow (PR `#24`, Milestone 1, `#5`):**
  `frontend/package-lock.json`, configured `VITE_API_BASE_URL` origin handling,
  and Playwright production-bundle tests against synthetic local API responses.
- **Offline API startup & hash-locked API manifests (PR `#25`, Milestone 2, `#12`):**
  `backend/requirements-api*.{in,txt}`, lazy ML imports, explicit `degraded`
  health / HTTP 503 readiness, `backend/tests/smoke_api.py`, and
  `.github/workflows/api-startup.yml` (Linux Python 3.11/3.13).

### Changed
- **API & contract hardening (PR `#30`, Milestone 3):** fail-closed
  `ALLOWED_HOSTS` / `ALLOWED_ORIGINS` / `ENABLE_CREDENTIALS=false` /
  `extra="forbid"` env config, `VALID_LOG_LEVELS` aligned with Uvicorn,
  stdout-default structured JSON logging (`diagnose=False`, `backtrace=False`,
  rollback on handler error), outermost `SecurityHeadersMiddleware`, sanitized
  `RequestValidationError` 422 (prevents payload echo and raw JSON `NaN`/`Inf`
  500s), generic 500 with UTC ISO timestamp + headers, UTC ISO timestamps on
  `/api/v1/{health,ready,live}`, `extra="forbid"` request DTOs, `ca: 0–3`,
  `allow_inf_nan=False`, empty `[]` non-clinical recommendation arrays, and
  explicit `explain_prediction` default `False` disclosure.
- **Frontend hardening & cleanup (PR `#30`):** explicit `'degraded'` UI state,
  runtime response-shape guard, `<p role="note">` non-clinical disclaimer,
  `normalizeAPIBaseURL`, `formatErrorDetail`, `sourcemap: false`,
  `frontend/vercel.json` headers, dependency patches (`vite@6.4.6`,
  `cross-spawn@7.1.2`, `axios@1.23.0` lockfile resolution), optional
  `explain_prediction?: boolean` + `@deprecated` JSDoc.
- **Notebook & preprocessing hardening (PR `#30`):** explicit categorical
  encoding (`PREPROCESSING_VERSION = "2.0.0-explicit-categorical"`), `NaN`
  target `ValueError`, HTTPS-only dataset fetch with redirect guard, 1 MiB cap,
  and `hmac.compare_digest` SHA-256 verification in both notebook and
  `data_preprocessing.py`, seeded SHAP background/explain sampling + warning
  cell (`#10`), aligned widget bounds, continuous-probability ROC-AUC, fixed
  seeds, and cleared outputs (`null`).
- **CI, container templates & ignores (PR `#30`):** `.github/workflows/ci.yml`
  runs on all PRs and `fix/**` pushes, SHA-pinned actions,
  `permissions: contents: read`, manual-only legacy ML `backend-tests`, Trivy
  `0.35.0` skipping legacy manifests (`#4`), `docker-build` gated on
  `[code-quality, security-scan]`, non-root multi-stage `backend/Dockerfile`,
  hardened `backend/docker-compose.yml`, Render `sync: false` env config, and
  aligned `.gitignore` / `backend/.dockerignore`.

### Removed
- **Unused frontend Tailwind stack & dead exports (PR `#30`):** removed
  `tailwindcss`, `autoprefixer`, `postcss`, `tailwind.config.js`,
  `postcss.config.js`, and `postcss-selector-parser` override (-40 npm
  packages, -10.16 MB `node_modules`, -4.74 kB built CSS), 6 unused UI prop
  types, and 4 unused `api.ts` methods.
- **Dead backend/CI items (PR `#30`):** removed unused
  `data_preprocessing.py` `get_feature_importance_mapping()`, unused
  `./mlruns` bind mount in `backend/docker-compose.yml`, and unconfigured
  `codecov/codecov-action` step from manual `backend-tests`.
