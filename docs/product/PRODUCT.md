# Product requirements document and roadmap

Status: engineering requirements derived from repository evidence on 2026-12-31
(Asia/Kolkata). No stakeholder, regulatory, or clinical approval is implied.
Execution tracking: [Private Project #13](https://github.com/users/aaron-seq/projects/13) ·
[PROJECT-STATUS.md](PROJECT-STATUS.md).

## Positioning statement

> No differentiating product claim holds today. The repository currently ships a
> reproducible React API-health probe and an offline-capable FastAPI contract
> shell without a locked ML runtime, verified model artifact, or repository code
> license.
>
> **Conditional target (unproven):** a reproducible, non-clinical heart-disease
> research sandbox demonstrating explicit preprocessing, leak-free evaluation,
> honest failure states, and non-clinical framing on UCI Cleveland (DOI
> `10.24432/C52P4X`), **only after** `#4`, `#6`, `#7`, `#22`, and `#28` produce
> verified evidence.

Related context: [USERS.md](USERS.md) · [LANDSCAPE.md](LANDSCAPE.md) ·
[GAP-AUDIT.md](GAP-AUDIT.md) · [DECISIONS.md](DECISIONS.md) ·
[THREAT-MODEL.md](../security/THREAT-MODEL.md) ·
[ADR 0001](../adr/0001-m3-security-and-contract-hardening.md).

## Functional requirements

| ID | Requirement | Acceptance / current state | Issue(s) |
| --- | --- | --- | --- |
| FR-001 | Health probe uses configured API origin or same-origin `/api`; shows pending, `ok`, `degraded`, `error`, and recovery without overlapping requests | Implemented in M1/M3 (`App.tsx` incl. status shape guard at lines 18–20, `api.ts`); 18 Playwright tests pass against synthetic local APIs | `#5`, `#26` |
| FR-002 | Missing ML dependencies/artifacts, failed reloads, or incomplete metadata leave `/api/v1/health` degraded (200), `/api/v1/ready` and `/api/v1/predict` returning 503, with zero startup training | Implemented in M2/M3 (`ml_service.py`, `main.py`, `heart_disease_predictor.py`, UTC timestamps in `health.py`); 108 backend tests (incl. `test_dataset_fetch.py`, `test_request_limits.py`) + Uvicorn smoke pass | `#12`, `#26` |
| FR-003 | Request validation rejects undeclared keys (`extra="forbid"`), non-finite floats, and `major_vessels_colored > 3`; non-clinical responses return `[]` recommendations and disclose ignored `explain_prediction` | Implemented in M3 (`schemas.py`, `ml_service.py`, optional `explain_prediction?: boolean` in `frontend/src/types/index.ts`); verified via `test_prediction.py` | `#26` |
| FR-004 | Explicit categorical preprocessing (`PREPROCESSING_VERSION = "2.0.0-explicit-categorical"`), `NaN` target rejection, split-first notebook order, verified HTTPS/SHA-256 dataset fetch, seeded SHAP sampling, and continuous-probability ROC-AUC | Implemented in M3 + OSS pass (`data_preprocessing.py`, `Enhanced2025_Heart_Disease_Prediction.ipynb`); notebook unexecuted | `#6`, `#10`, `#26` |
| FR-005 | Spike a leak-free `scikit-learn` + `skops` serving baseline evaluated on UCI Cleveland before committing to neural-stack locks | Scratch spike completed 2026-12-31 (conditional **Go** on `LogisticRegression(max_iter=1000)`, `skops==0.16.0`, `0` runtime CVEs; code not merged; implementation pending) | `#28` |
| FR-006 | Interactive synthetic-example research prediction form UI | Deferred (`Later`); gated on verified backend/model contract and explicit product decision | `#29` |

## Non-functional requirements

| ID | Requirement | Acceptance / current state | Issue(s) |
| --- | --- | --- | --- |
| NFR-001 | Clean frontend lockfile install, zero-warning lint, type-check, sourcemap-free build, production-bundle Playwright tests, and `npm audit --audit-level=moderate` | Verified on Node 22.18.0/Windows (CI covers Node 22/24 Linux): ESLint 10 flat config (`0` total vulnerabilities, `200` audited packages) | `#5`, `#23`, `#26` |
| NFR-002 | Documentation distinguishes tested prototype behavior from unverified ML quality, security, licensing, and clinical claims; zero hype or restricted details | Docs updated 2026-12-31; licensing remains unresolved by owner decision in `#22` | `#5`, `#22`, `#26` |
| NFR-003 | API-only hash-locked install (`requirements-api*.txt`), `pip check`, Ruff `E9,F`, Black on `tests/`, `pip-audit`, and real loopback Uvicorn smoke | Verified on Python 3.11.9/Windows (CI matrix Python 3.11/3.13); 0 alerts on API-only locks | `#12`, `#26` |
| NFR-004 | Fail-closed config (`ALLOWED_HOSTS`, `ALLOWED_ORIGINS`, `ENABLE_CREDENTIALS=false`, stdout-default JSON logs with rollback), sanitized 422/500 handlers with baseline security headers, error-type logging (`prediction.py:101`), and non-root container / `sync: false` Render / PR-gated CI templates | Implemented in PR `#30` (`config.py`, `logging.py`, `main.py`, `prediction.py`, `dataset_fetch.py`, `Dockerfile`, `docker-compose.yml`, `render.yaml`, `ci.yml`); Docker runtime unverified locally (`#9`) | `#9`, `#10`, `#15`, `#18`, `#27` |
| NFR-005 | Legacy ML dependency manifests reconciled or retired before enabling automatic ML tests or unskipping them in Trivy | Open; CVE counts retained in [engineering-evidence.md](../engineering-evidence.md#legacy-ml-dependency-scans) | `#4`, `#27` |

## Guiding principles

1. **Honest states over fake readiness:** report `degraded`/503 instead of silently training or fabricating outputs.
2. **Non-clinical boundary:** never emit diagnosis, treatment, or hard-coded health advice strings; keep FDA CDS final guidance (Jan 2026) and EU MDR MDCG 2019-11 Rev. 1 (June 2025) boundaries explicit.
3. **Minimal dependency surface:** keep API-only hash locks isolated from unverified ML stacks.
4. **Evidence before claims:** tie every test count, advisory, and status note in this repo to its exact command, commit, and date.

## Quality targets (not yet all met)

- **API-only CI:** pass `pip check`, pytest, Uvicorn smoke, Ruff `E9,F`, and Black (`tests/`) on Python 3.11/3.13. (Met locally on 3.11.9; hosted head check required after push.)
- **Frontend CI:** pass `npm ci`, lint (`--max-warnings 0`), type-check, build (`sourcemap: false`), Playwright, `npm audit --omit=dev` (0 alerts), and `npm audit --audit-level=moderate` (0 alerts) on Node 22/24. (Met locally on Node 22.18.0 and hosted Linux CI on PR `#30`.)
- **ML evaluation (unmet):** locked environment, leak-free split, multi-seed / CV uncertainty intervals, calibration check, and explicit `cp` review under `#6`/`#28`.
- **Container execution (unmet):** build and health-probe the API image under Docker (`#9`).
- **Redistribution rights (unmet):** authoritative code license decision in `#22`.

## Roadmap (Now / Next / Later)

| Horizon | Scope | Issues / milestones |
| --- | --- | --- |
| **Done (merged 2027-01-01)** | M1 frontend probe (`8ab0e12`, PR #24) and M2 offline API startup (`1a37691`, PR #25) | Milestones 1–2 (`#5`, `#12`) |
| **Done (M3, merged 2027-01-01)** | Security, config, contract, notebook, container, CI (`main` pushes + all PRs), community health files, dead-code/Tailwind cleanup, ESLint 10 (`#23`), and README overhaul in [PR #30](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/30) | Closed: `#1, #8, #15, #23, #26, #27`. Still open: `#9, #10, #18` ([Milestone 3](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/3)) |
| **Next** | Spike leak-free `scikit-learn` + `skops` baseline (`FEAT-003`); resolve ML dependency stack (`#4`), real-model API contract (`#7`), Docker runtime (`#9`), held-out evaluation (`#6`), and license (`#22`) | `#4, #6, #7, #9, #22, #28` |
| **Later** | Consider interactive synthetic-example research prediction form UI (`FEAT-001`) only after verified model/API contracts and explicit owner sign-off | `#29` |

No due dates, staffing assignments, risk acceptances, or release commitments are
set. Rejected candidate `FEAT-005` has no issue; see [DECISIONS.md](DECISIONS.md).
