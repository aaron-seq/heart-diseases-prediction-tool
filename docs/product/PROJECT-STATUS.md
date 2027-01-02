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

## Merged work

- **On `main` since 2027-01-01:** [PR #24](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24) (Milestone 1), [PR #25](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25) (Milestone 2), and [PR #30](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/30) (Milestone 3), merged in that order. Main commits in PR `#30`:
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
- **Dependency updates:** PRs `#31`, `#32`, `#33`, and `#35` (CI actions and Playwright) were merged after PR `#30`.
- **No release or deployment has occurred.**

## Live GitHub tracking (verified 2027-01-02)

- **Repository posture:** public; Apache-2.0 license (`#22`, owner decision 2027-01-02); branch protection HTTP 404 (not protected); secret scanning disabled; Dependabot version updates run monthly; GitHub sidebar `description` and `topics` await owner update.
- **Private Project #13:** `https://github.com/users/aaron-seq/projects/13` (21 items, `public: false`, last checked 2026-12-28).
- **Milestones:**
  - Milestone 1: PR #24 merged, `#5` closed.
  - Milestone 2: PR #25 merged, `#12` closed.
  - [Milestone 3](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/3): PR #30 merged; `#9`, `#10`, and `#18` are still open, no due date.
- **New issues created:** `#26` (Honest non-clinical framing, degraded UI state, and contract alignment — M3), `#27` (Harden legacy CI workflow and ignore rules — M3), `#28` (Spike: leak-free `scikit-learn` and `skops` serving baseline — `FEAT-003`, `Spike first`, Next), `#29` (Later: interactive synthetic-example research prediction form UI — `FEAT-001`, `Later`). No issue opened for rejected `FEAT-005`.
- **Issues closed on `main` (verified `2027-01-02`):** `#1`–`#8`, `#12`, `#15`, `#22` (Apache-2.0), `#23` (ESLint 10), `#26`, `#27`, `#28`. **Open (`4`):** `#9`, `#10`, `#18`, `#29`.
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

1. Inspect state: `git status --short --branch`, `git log -8 --oneline`, and start from an up-to-date `main`.
2. Re-run integrated verification (one line per command for Windows PowerShell 5.1 compatibility):
   - From `backend/` (Python 3.11/3.13 API-only venv):
     `python -m pip install --require-hashes -r requirements-api-test.txt`
     `python -m pip check`
     `python -m pytest tests -q`
     `python tests/smoke_api.py`
     *(Separate linter install: `python -m pip install ruff==0.16.0 black==23.11.0`, then `python -m ruff check --select E9,F app scripts tests` and `python -m black --check tests`.)*
   - From `frontend/` (Node 22/24):
     `npm ci`
     `npm run lint`
     `npm run type-check`
     `npm run build`
     `npm test`
     `npm audit --omit=dev`
     `npm audit --audit-level=moderate`
3. Inspect hosted Linux CI on `main` (all 3 workflows: `api-startup.yml`, `model-baseline.yml`, and `ci.yml` — `frontend-tests`, `code-quality`, `security-scan` Trivy `0.36.0`, and `docker-build` smoke + Trivy image scan).
4. Pick work from the 4 remaining open issues (`#9`, `#10`, `#18`, `#29`), one issue and one small PR at a time. Milestones 1 and 2 were closed on `2027-01-02` (`open_issues: 0`).

## Remaining delivery queue

1. **`#9`:** Verify hosted Docker smoke test and Trivy image scan in CI on the follow-up PR; decide API-only vs optional ML image layer and digest pinning.
2. **`#10`:** Execute the notebook in a pinned TensorFlow runtime (or explicitly archive it in favor of `train_baseline.py`). URL/redirect guards were aligned with `dataset_fetch.py` on `2027-01-02`.
3. **`#18`:** Decide edge vs in-app rate limiting and confirm deployed CSP/HSTS headers (baseline headers added in `frontend/vercel.json` and `render.yaml`; unused `DATABASE_URL`/`SECRET_KEY` removed).
4. **`#29` (`FEAT-001`, Later):** Consider synthetic-example research prediction form UI only after owner approval, deployed CSP, and ML deployment decision.
5. **Repository settings (maintainer-only):** Fix About `description` typo (`"state-of-the- art"`), add GitHub topics, and consider enabling Private Vulnerability Reporting, `secret_scanning`, `dependabot_security_updates`, and branch protection on `main` (do **not** mark path-filtered `model-baseline.yml` as required).

Completed items retained for reference: `#28` (`FEAT-003`, PR `#47`), `#4` (PR `#49`), `#6` mapping (PR `#50`, [ADR 0003](../adr/0003-chest-pain-codes.md)), `#7` (closed `2027-01-02`), `#22` (Apache-2.0, PR `#46`), `#23` (ESLint 10, PR `#30`).
