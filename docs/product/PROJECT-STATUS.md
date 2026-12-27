# Project status and continuation

Last updated: 2026-12-24, Asia/Kolkata.
[Repository](https://github.com/aaron-seq/heart-diseases-prediction-tool) ·
[Private Project #13](https://github.com/users/aaron-seq/projects/13) ·
[PRODUCT.md](PRODUCT.md) ·
[GAP-AUDIT.md](GAP-AUDIT.md) ·
[DECISIONS.md](DECISIONS.md) ·
[THREAT-MODEL.md](../security/THREAT-MODEL.md) ·
[ADR 0001](../adr/0001-m3-security-and-contract-hardening.md) ·
[engineering-evidence.md](../engineering-evidence.md).

## Current branch and commit stack

- **Active branch:** `fix/milestone-3-hardening-contracts` (integration merge `5f9fc45` plus post-review polish pass; **not yet pushed/merged**).
  - `ac42ed4` (`m3/frontend`, 9 files): degraded UI state, disclaimer, `normalizeAPIBaseURL`, `formatErrorDetail`, `sourcemap: false`, `vercel.json`, `axios@1.23.0` (lockfile only; `package.json` stays `^1.6.2`) / `vite@6.4.6` / `cross-spawn@7.1.2` / `postcss-selector-parser@6.1.6`, 16 Playwright tests at slice commit.
  - `9c499bb` (`m3/backend`, 14 files): fail-closed `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`/`extra="forbid"`, stdout-default JSON logs, outermost security headers, `ca: 0–3`, strict `/ready` metadata checks, `[]` recommendations, explicit categorical `PREPROCESSING_VERSION`, 74 backend tests at slice commit.
  - `ddb705e` (`m3/infra-nb`, 8 files): notebook HTTPS/SHA-256/continuous-probability ROC-AUC/seeds/disclaimers, non-root multi-stage `Dockerfile`, hardened `docker-compose.yml`, `render.yaml` `sync: false`, `.gitignore`/`.dockerignore`, CI hardening (`ci.yml` + `api-startup.yml`).
  - Post-review polish pass (verified before final commit): sanitized `RequestValidationError` 422 handler omitting raw `input` (fixes raw JSON `NaN`/`Infinity` 500s) + baseline security headers on 422/500 and exact `/api/v1`; tightened `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`/`VALID_LOG_LEVELS` (matches `uvicorn.config.LOG_LEVELS`); `logging.py` `(OSError, ValueError)` + rollback; `classify_risk_level` finiteness check; `prediction.py:104` error-type logging; `App.tsx` strict `'healthy'|'degraded'` guard; notebook HTTPS-only redirect/1 MiB cap/`hmac.compare_digest`. Post-polish checks: **`83 passed, 2 warnings`**, **`18 passed`** Playwright, **`10/10`** independent adversarial retest probes passed.
- **Stacked base chain:** `1a37691` (`codex/12-offline-api-startup`, [Draft PR #25](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25), Milestone 2) → `8ab0e12` (`codex/5-frontend-verification`, [Draft PR #24](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24), Milestone 1) → `main` `3583203`.
- **No default-branch merge, release, or deployment has occurred.**

## Live GitHub tracking (verified 2026-12-24)

- **Repository posture:** public; no license file (`#22` owner explicitly kept unresolved on 2026-11-04); branch protection HTTP 404 (not protected); Dependabot and secret scanning disabled.
- **Private Project #13:** `https://github.com/users/aaron-seq/projects/13` (20 items, `public: false`).
- **Milestones:**
  - Milestone 1: PR #24, `#5` (frontend verification, in review).
  - Milestone 2: PR #25, `#12` (offline API startup, in review).
  - [Milestone 3](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/3): 9 open issues (`#1, #8, #9, #10, #15, #18, #23, #26, #27`), no due date.
- **New issues created:** `#26` (Honest non-clinical framing, degraded UI state, and contract alignment — M3), `#27` (Harden legacy CI workflow and ignore rules — M3), `#28` (Spike: leak-free `scikit-learn` and `skops` serving baseline — `FEAT-003`, `Spike first`, Next), `#29` (Later: interactive synthetic-example research prediction form UI — `FEAT-001`, `Later`). No issue opened for rejected `FEAT-005`.
- **Issue comments posted (2026-12-24):** `#1, #3, #4, #6, #8, #9, #10, #15, #18, #23`.
- **Confidential items:** tracked solely as opaque placeholders `R-01` and `R-02` outside public issues/docs.

## Agent roster and maker-checker coverage

All agents are delegated perspectives from the same system; **agent review is
not independent human approval**.

| Role | Slice / commit | Status |
| --- | --- | --- |
| Frontend Agent | `ac42ed4` (`m3/frontend`, 9 files) | Slice Red/Green/lint/type/build/16 Playwright tests/audit recorded |
| Backend Agent | `9c499bb` (`m3/backend`, 14 files) | Slice Red/Green/74 tests (3x)/Uvicorn smoke (2x)/Ruff/Black/`pip-audit` recorded |
| Infra & Notebook Agent | `ddb705e` (`m3/infra-nb`, 8 files) | Hardened CI/Docker/Render/ignore/notebook; Docker runtime unverified locally |
| Verifier, Diff & Security Reviewers, Slop Checker, Walkthrough | `5f9fc45` + polish pass | 10/10 polish probes passed; doc review & persona walkthrough findings applied; `ruff`/`black` optional install documented |
| Parent integrator | Integration merge `5f9fc45` + polish | Integrated suite passed (`83 passed, 2 warnings`, `18 passed` Playwright); commit/PR pending |

## Resume here

1. Inspect state: `git status --short --branch`, `git log -8 --oneline`, and confirm `fix/milestone-3-hardening-contracts` sits on `5f9fc45` → `1a37691` → `8ab0e12` → `3583203`.
2. Re-run integrated verification (one line per command for Windows PowerShell 5.1 compatibility):
   - From `backend/` (Python 3.11/3.13 API-only venv):
     `python -m pip install --require-hashes -r requirements-api-test.txt`
     `python -m pip check`
     `python -m pytest tests -q`
     `python tests/smoke_api.py`
     *(Separate linter install required for `ruff==0.16.0` / `black==23.11.0`: `python -m ruff check --select E9,F app tests` and `python -m black --check tests`.)*
   - From `frontend/` (Node 22/24):
     `npm ci`
     `npm run lint`
     `npm run type-check`
     `npm run build`
     `npm test`
     `npm audit --omit=dev`
     `npm audit --audit-level=high`
3. Verify zero restricted strings (`R-01` confidentiality boundary) and valid relative markdown links across `docs/`, `README.md`, and `CONTRIBUTING.md`.
4. Commit documentation, obtain maintainer review on PRs #24 → #25 → M3 PR, and inspect hosted Linux CI checks (Python 3.11/3.13, Node 22/24, Trivy, Code Quality, Docker build).

## Remaining delivery queue

1. **`#28` (`FEAT-003`, Next — `Spike first`):** time-boxed leak-free `scikit-learn` + `skops` baseline on UCI Cleveland (`DOI: 10.24432/C52P4X`).
2. **`#4`:** reconcile or retire legacy ML manifests (`requirements-runtime.txt`, `requirements.txt`).
3. **`#6`:** execute locked evaluation notebook with variance/calibration and explicit owner decision on `cp` mapping (`arXiv:2611.33248`).
4. **`#7`:** real-model artifact loading, `PREPROCESSING_VERSION` enforcement in `load_model`, and live inference/SHAP verification.
5. **`#9`:** Docker image build, non-root runtime, and `HEALTHCHECK` verification in an environment with a Docker daemon.
6. **`#22`:** authoritative repository code license decision before redistribution.
7. **`#23`:** revisit 6 moderate dev-only `minimatch` paths when upgrading ESLint.
8. **`#29` (`FEAT-001`, Later):** consider synthetic-example prediction form UI only after verified model/API contract and owner approval.
