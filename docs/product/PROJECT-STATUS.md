# Project status and continuation

Last updated: 2027-01-02, Asia/Kolkata.
[Repository](https://github.com/aaron-seq/heart-diseases-prediction-tool) ·
[Private Project #13](https://github.com/users/aaron-seq/projects/13) ·
[PRODUCT.md](PRODUCT.md) ·
[GAP-AUDIT.md](GAP-AUDIT.md) ·
[DECISIONS.md](DECISIONS.md) ·
[THREAT-MODEL.md](../security/THREAT-MODEL.md) ·
[ADR 0001](../adr/0001-m3-security-and-contract-hardening.md) ·
[engineering-evidence.md](../engineering-evidence.md).

## Current branch and commit stack

- **Active branch:** `fix/milestone-3-hardening-contracts` ([Draft PR #30](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/30), stacked on Draft PR #25 → Draft PR #24 → `main` `3583203`).
  - `ac42ed4` (`m3/frontend`, 9 files): degraded UI state, disclaimer, `normalizeAPIBaseURL`, `formatErrorDetail`, `sourcemap: false`, `vercel.json`, `axios@1.23.0` (lockfile only; `package.json` stays `^1.6.2`) / `vite@6.4.6` / `cross-spawn@7.1.2` / `postcss-selector-parser@6.1.6`, 16 Playwright tests at slice commit.
  - `9c499bb` (`m3/backend`, 14 files): fail-closed `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`/`extra="forbid"`, stdout-default JSON logs, outermost security headers, `ca: 0–3`, strict `/ready` metadata checks, `[]` recommendations, explicit categorical `PREPROCESSING_VERSION`, 74 backend tests at slice commit.
  - `ddb705e` (`m3/infra-nb`, 8 files): notebook HTTPS/SHA-256/continuous-probability ROC-AUC/seeds/disclaimers, non-root multi-stage `Dockerfile`, hardened `docker-compose.yml`, `render.yaml` `sync: false`, `.gitignore`/`.dockerignore`, CI hardening (`ci.yml` + `api-startup.yml`).
  - `8c71eba` + `08b4d30` (post-review polish & M3 docs): sanitized `RequestValidationError` 422 handler omitting raw `input` (fixes raw JSON `NaN`/`Infinity` 500s) + baseline security headers on 422/500 and exact `/api/v1`; tightened `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`/`VALID_LOG_LEVELS`; `logging.py` `(OSError, ValueError)` + rollback; `classify_risk_level` finiteness check; `prediction.py:104` error-type logging; `App.tsx` strict `'healthy'|'degraded'` guard; notebook HTTPS-only redirect/1 MiB cap/`hmac.compare_digest`. Hosted `api-startup.yml` run [`52127402307`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/52127402307) passed on Linux Python 3.11 and 3.13.
  - **OSS readiness & cleanup pass (`466d355`, combining `956cef0` + `791938f` + `438c50d`):**
    - `ci.yml` now runs on all PRs and `main` pushes; `docker-build` gated on `[code-quality, security-scan]`; unconfigured `codecov-action` removed; `.github/dependabot.yml`, YAML issue forms, `PULL_REQUEST_TEMPLATE.md` added; `./mlruns` mount dropped from `docker-compose.yml`; `.gitignore`/`.dockerignore` aligned.
    - `data_preprocessing.py` fetch hardened (HTTPS, redirect guard, 1 MiB cap, `hmac.compare_digest` UCI SHA-256, redacted error type), dead `get_feature_importance_mapping()` deleted, stale docstring fixed; `health.py` switched to UTC ISO timestamps; `heart_disease_predictor.py` SHAP warnings redact raw error strings; notebook `#10` adds seeded SHAP background/explain sampling, warning cell, and aligned widget bounds (outputs cleared).
    - Unused frontend Tailwind/PostCSS/Autoprefixer stack (direct devDependencies; `postcss` stays transitive under `vite`; `-40` npm pkgs, `-10.16 MB / 9.69 MiB` `node_modules`, `-4.74 kB` built CSS), 6 dead UI prop types, and 4 unused `api.ts` methods removed; `explain_prediction?: boolean` aligned + `@deprecated` JSDoc added. Local unused `.mypy_cache` (`32.4 MB`) and empty `logs/` deleted.
    - Community files added (`SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`); `README.md` rewritten with Mermaid diagrams, verified 3-step Quick Start, directory map, comparison table, and collapsible config/troubleshooting.
    - Post-review hardening & ESLint 10 pass (`#23`): stdlib-only `dataset_fetch.py` (allowlisted HTTPS, port 443, no userinfo/query/fragment on canonical UCI, malformed-port/control-char/`timeout` guards, 64-char hex SHA-256 validation, sanitized redirect/log strings), lazy `app/utils/__init__.py`, permanent `test_dataset_fetch.py`, `ci.yml` deduplicated (`main` push + all PRs, `--audit-level=moderate`), `dependabot.yml` `pip` ungrouped with ESLint 10 comment updated, `.gitignore` `/build/` & `/data/` anchors, ESLint 10 flat config (`eslint@10.17.0`, `typescript-eslint@8.79.0`, `minimatch@11.0.31`, `200` audited pkgs, `0` vulnerabilities at `--audit-level=moderate`).
    - Integrated checks: **`101 passed, 2 warnings`** backend (`smoke_api.py`, Ruff `E9,F`, Black `tests/` passed), **`18 passed`** Playwright (`200` audited npm pkgs, `npm audit --audit-level=moderate`: `0` vulnerabilities).
    - Request limits & docs pass (2027-01-02): 64 KiB body limit, at most 20 errors per 422, model training kept offline (no HTTP route), corrected host-settings and `explain_prediction` wording; **`108 passed, 2 warnings`** backend on Python 3.11 and 3.13.
    - **Spike `#28` (`FEAT-003`, executed in scratch only — not merged):** conditional **Go** for `scikit-learn` + `skops==0.16.0` + `LogisticRegression(max_iter=1000)` (`11` runtime pkgs, `0` CVEs, `182,212 B`, static `trusted=("numpy.dtype",)`, 5×10 CV ROC-AUC `0.9145 ± 0.0325`, Brier `0.1152 ± 0.0240`); see [engineering-evidence.md](../engineering-evidence.md).
- **Stacked base chain:** `1a37691` (`codex/12-offline-api-startup`, [Draft PR #25](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25), Milestone 2) → `8ab0e12` (`codex/5-frontend-verification`, [Draft PR #24](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24), Milestone 1) → `main` `3583203`.
- **No default-branch merge, release, or deployment has occurred.**

## Live GitHub tracking (verified 2026-12-28)

- **Repository posture:** public; `community/profile` is `28%` on `main` (rises once PR `#30` merges, except `LICENSE`); no license file (`#22` owner explicitly kept unresolved on 2026-11-04); branch protection HTTP 404 (not protected); Dependabot and secret scanning disabled; GitHub sidebar `description` and `topics` await owner update.
- **Private Project #13:** `https://github.com/users/aaron-seq/projects/13` (21 items, `public: false`).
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
| Parent integrator | Integration merges `5f9fc45` → `08b4d30` → `466d355` → `d7b8f88` → `f741488` → `d0dc71e` + final polish pass + request-limits pass | `108 passed, 2 warnings`, `18 passed` Playwright, `0` npm vulnerabilities (`--audit-level=moderate`) |

## Resume here

1. Inspect state: `git status --short --branch`, `git log -8 --oneline`, and confirm `fix/milestone-3-hardening-contracts` sits on PR `#30` (`d7b8f88` + review/ESLint 10 commit) → `466d355` → `08b4d30` → `1a37691` → `8ab0e12` → `3583203`.
2. Re-run integrated verification (one line per command for Windows PowerShell 5.1 compatibility):
   - From `backend/` (Python 3.11/3.13 API-only venv):
     `python -m pip install --require-hashes -r requirements-api-test.txt`
     `python -m pip check`
     `python -m pytest tests -q`
     `python tests/smoke_api.py`
     *(Separate linter install: `python -m pip install ruff==0.16.0 black==23.11.0`, then `python -m ruff check --select E9,F app tests` and `python -m black --check tests`.)*
   - From `frontend/` (Node 22/24):
     `npm ci`
     `npm run lint`
     `npm run type-check`
     `npm run build`
     `npm test`
     `npm audit --omit=dev`
     `npm audit --audit-level=moderate`
3. Inspect hosted Linux CI on PR `#30` (both `api-startup.yml` and `ci.yml` — `frontend-tests`, `code-quality`, `security-scan` Trivy `skip-files`, and `docker-build`).
4. Review and merge PRs `#24` → `#25` → `#30` in order, then close eligible issues (`#1, #3, #5, #8, #12, #15, #23, #26, #27` once `ci.yml` is green on the new head). Do not close `#4, #6, #7, #9, #10, #18, #22, #28, #29` until their unmet criteria are resolved.

## Remaining delivery queue

1. **`#28` (`FEAT-003`, Next — scratch spike complete 2026-12-31):** conditional **Go** on `scikit-learn` + `skops==0.16.0` + `LogisticRegression` (not merged); pending owner go/no-go to implement `#4`/`#6`/`#7` serving slice and verify cross-version `.skops` load on Linux CI.
2. **`#4`:** reconcile or retire legacy ML manifests (`requirements-runtime.txt`, `requirements.txt`).
3. **`#6`:** execute locked evaluation notebook with variance/calibration and explicit owner decision on `cp` mapping (`arXiv:2611.33248`).
4. **`#7`:** real-model artifact loading, `PREPROCESSING_VERSION` enforcement in `load_model`, and live inference/SHAP verification.
5. **`#9`:** Docker image build, non-root runtime, and `HEALTHCHECK` verification in an environment with a Docker daemon.
6. **`#22`:** authoritative repository code license decision before redistribution.
7. **`#23`:** resolved in PR `#30` (`eslint@10.17.0`, `minimatch@11.0.31`, `0` vulnerabilities on `npm audit --audit-level=moderate`); awaiting merge to close.
8. **`#29` (`FEAT-001`, Later):** consider synthetic-example prediction form UI only after verified model/API contract and owner approval.
