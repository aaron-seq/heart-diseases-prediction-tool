<div align="center">

<a id="top"></a>

# Heart Disease Prediction Tool

**A non-clinical UCI Cleveland research prototype with an offline-capable FastAPI API, React health-probe UI, and reproducible tabular ML notebook.**

[![API Startup CI](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/workflows/api-startup.yml/badge.svg?branch=main)](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/workflows/api-startup.yml)
![Python 3.11 | 3.13](https://img.shields.io/badge/python-3.11%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Node 22 | 24](https://img.shields.io/badge/node-22%20%7C%2024-339933?logo=node.js&logoColor=white)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)
![Non-clinical Prototype](https://img.shields.io/badge/status-non--clinical%20prototype-orange)

[What Works](#what-works-today) · [Quick Start](#quick-start) · [Architecture](#architecture) · [Directory Map](#directory-map) · [Comparison](#comparison) · [Troubleshooting](#troubleshooting-and-limitations) · [Docs](#documentation-and-tracking) · [Contributing](#contributing)

</div>

> [!IMPORTANT]
> **Not a medical device.** This project must **not** be used for diagnosis, screening, triage, or treatment. No trained-model accuracy, clinical suitability, or production readiness has been established. Do not submit real patient data.

## What works today

- **Offline-capable FastAPI contract service (`backend/`):** hash-locked API-only startup with zero ML packages required, fail-closed `ALLOWED_HOSTS` / `ALLOWED_ORIGINS`, baseline security headers on `200`/`400`/`422`/`500` responses, sanitized `422` validation (no payload echo), stdout-default structured JSON logging, UTC ISO timestamps, strict Pydantic v2 DTOs (`extra="forbid"`, `ca: 0–3`), and explicit `degraded` / HTTP `503` readiness when no model artifact is mounted.
- **Small research model (`backend/scripts/train_baseline.py`):** one offline command trains a scikit-learn logistic regression on the public UCI Cleveland data and saves it for the API. CI trains it, serves it, and reports its scores whenever the backend changes. No trained model is committed.
- **Minimal React health-probe UI (`frontend/`):** checks `/api/v1/health` (same-origin `/api` proxy or configured `VITE_API_BASE_URL`), renders `ok` / `degraded` / `error` states (checks `data.status` is `'healthy'` or `'degraded'`) with a non-clinical disclaimer, without Tailwind or unused CSS. The UI does **not** submit patient predictions (`#29` is deferred).
- **Exploratory notebook (`Enhanced2025_Heart_Disease_Prediction.ipynb`):** cleared outputs (`null`), HTTPS-only UCI Cleveland fetch (`DOI: 10.24432/C52P4X`, CC BY 4.0) with redirect guard, 1 MiB cap, and `hmac.compare_digest` SHA-256 verification, split-first preprocessing, seeded SHAP sampling with runtime warning (`#10`), continuous-probability ROC-AUC, and aligned widget bounds.

---

## Quick Start

Goal: run the FastAPI backend and React health-probe UI locally. Steps 1 to 3 need no ML packages or model files; step 4 adds a small model.

**Prerequisites:** Python `3.11` or `3.13`, Node.js `22` or `24`, npm.

### 1. Start the API-only backend

```sh
cd backend
python -m venv .venv-api
. .venv-api/bin/activate   # Windows PowerShell: .venv-api\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements-api.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

> [!TIP]
> On Windows PowerShell, if execution policy blocks `Activate.ps1`, skip activation and invoke `.venv-api\Scripts\python.exe -m pip ...` and `.venv-api\Scripts\python.exe -m uvicorn ...` directly.

### 2. Start the React health-probe UI (second terminal)

```sh
cd frontend
npm ci
npm run dev
```

### 3. Open and verify

Open `http://localhost:5173` and click **Ping API** (dev server proxies `/api` to `http://localhost:8000`). Browse the live OpenAPI schema at `http://localhost:8000/docs`.

### 4. Optional: train the research model

Stop the backend, then from `backend/` in the same virtual environment:

```sh
python -m pip install --require-hashes -r requirements-api.txt -r requirements-ml.txt
python -m scripts.train_baseline
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Training downloads about 18 KB from UCI, takes a few seconds, and prints its scores. `/api/v1/ready` then returns `200`, and `/api/v1/predict` accepts [`examples/prediction-request.json`](backend/examples/prediction-request.json). The scores come from 303 patient records from the 1980s, so they say nothing about how well it would work for anyone today. The dataset's chest pain codes may also be labeled in reverse, which would change what `chest_pain_type` means here ([#6](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/6)).

Without ML packages or model artifacts, `/api/v1/health` returns HTTP `200` with `status: "degraded"` (startup never trains a model or downloads data), while `/api/v1/ready` and valid `/api/v1/predict` calls return HTTP `503`. Representative response shape:

```json
{
  "status": "degraded",
  "timestamp": "2026-12-31T05:42:23.628166+00:00",
  "version": "2.0.0",
  "model_status": {
    "is_model_healthy": false,
    "model_version": "unknown",
    "last_training_date": "unknown",
    "model_accuracy": 0.0,
    "total_predictions_made": 0,
    "average_response_time_ms": 0.0
  }
}
```

A synthetic schema example payload is at [`backend/examples/prediction-request.json`](backend/examples/prediction-request.json) (not a patient record).

<details>
<summary><strong>Advanced configuration &amp; environment variables</strong></summary>

Defaults live in [`backend/app/core/config.py`](backend/app/core/config.py) and [`backend/.env.example`](backend/.env.example) (and [`frontend/.env.example`](frontend/.env.example)):

| Variable | Default | Rules / Notes |
| --- | --- | --- |
| `ALLOWED_ORIGINS` | `["http://localhost:3000","http://localhost:5173"]` | JSON array of explicit `http(s)` origins; rejects wildcards, userinfo, paths, queries, fragments, and trailing `?`/`#`/`:`. |
| `ALLOWED_HOSTS` | `["localhost","127.0.0.1"]` | Non-empty JSON array of bare hostnames or IPs; strips whitespace; rejects empty lists, any `*` (incl. partial wildcards), schemes, paths, backslashes, userinfo, query/fragment, whitespace, and non-IP ports. If unset, the API starts and answers only these local hosts. |
| `ENABLE_CREDENTIALS` | `false` | CORS credentials disabled by default. |
| `LOG_FILE` | unset (`None`) | Structured JSON emits to stdout only (`diagnose=False`, `backtrace=False`; two pre-lifespan init lines emit plain text to stderr). Set a path to add rotated disk logging with rollback on handler failure. |
| `MODEL_PATH` | `models/saved_models` | Folder with the files that `scripts.train_baseline` writes. The API loads them only if the feature list, preprocessing version, scikit-learn version, and SHA-256 in `model_metadata.json` match. |
| `VITE_API_BASE_URL` | empty (same-origin `/api`) | Build-time public frontend origin; `normalizeAPIBaseURL` permits HTTP only on loopback hosts and requires HTTPS elsewhere. |

</details>

<details>
<summary><strong>Verification commands (Frontend &amp; Backend API-only)</strong></summary>

See [CONTRIBUTING.md](CONTRIBUTING.md) for the canonical verification checklist and optional `ruff==0.16.0` / `black==23.11.0` install command. Quick summary:

- **Backend (`backend/`):** `python -m pip install --require-hashes -r requirements-api-test.txt`, `python -m pip check`, `python -m pytest tests -q`, `python tests/smoke_api.py`.
- **Frontend (`frontend/`):** `npm ci`, `npm run lint`, `npm run type-check`, `npm run build`, `npx playwright install chromium`, `npm test`, `npm audit --omit=dev`, `npm audit --audit-level=moderate`.

</details>

<p align="right"><a href="#top">↑ Back to top</a></p>

---

## Architecture

### System overview

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart LR
  subgraph Client["Browser (React 18 + Vite)"]
    UI["Health Probe UI (App.tsx)"]
    API_TS["API Client (api.ts)"]
  end
  subgraph API["FastAPI API-Only Runtime"]
    SH["SecurityHeadersMiddleware (outermost)"]
    TH["TrustedHostMiddleware"]
    CORS["CORSMiddleware"]
    LIM["RequestBodyLimitMiddleware (64 KiB)"]
    R["/api/v1/health, /ready, /live, /model-status, /predict"]
    VAL["Request DTOs (extra=forbid on /predict)"]
    SVC["HeartDiseaseMLService"]
    LOG["Loguru JSON (stdout default)"]
  end
  subgraph Disk["Operator Filesystem (optional)"]
    MOD["heart_disease_baseline.skops + model_metadata.json (:ro)"]
  end
  subgraph Offline["Offline Research"]
    NB["Notebook (unexecuted, cleared outputs)"]
    UCI["UCI Cleveland HTTPS + SHA-256"]
  end

  UI --> API_TS
  API_TS -- "GET /api/v1/health" --> SH
  SH --> TH --> CORS --> LIM --> R
  R -- "/health, /ready, /model-status" --> SVC
  R -- "/live (direct UTC response)" --> R
  R -- "POST /predict" --> VAL --> SVC
  SVC -- "diagnose=False" --> LOG
  SVC -. "lazy load if ML installed" .-> MOD
  UCI -- "1 MiB cap + compare_digest" --> NB
```

### Core request flow

```mermaid
%%{init: {'theme': 'neutral'}}%%
sequenceDiagram
  participant User
  participant UI as React App (App.tsx)
  participant API as FastAPI Middleware Stack
  participant Svc as HeartDiseaseMLService

  User->>UI: Click "Ping API"
  UI->>API: GET /api/v1/health
  API->>API: Validate Host (400 + headers if invalid) & apply CORS policy
  API->>Svc: Read model health status
  alt ML packages or valid metadata absent
    Svc-->>API: ModelHealthStatus (is_model_healthy=false)
    API-->>UI: 200 OK status="degraded" + security headers (UTC timestamp)
    UI-->>User: Render "degraded" + raw JSON
  else Valid artifact & metadata loaded
    Svc-->>API: ModelHealthStatus (is_model_healthy=true)
    API-->>UI: 200 OK status="healthy" + security headers (UTC timestamp)
    UI-->>User: Render "ok" + raw JSON
  end
```

<p align="right"><a href="#top">↑ Back to top</a></p>

---

## Directory Map

```text
heart-diseases-prediction-tool/
├── .github/
│   ├── ISSUE_TEMPLATE/             # YAML bug & feature forms + config.yml
│   ├── workflows/                  # api-startup.yml, model-baseline.yml (backend changes) & ci.yml (manual legacy ML)
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── dependabot.yml              # Monthly updates, at most 2 open PRs per area; legacy ML files excluded
├── backend/
│   ├── app/
│   │   ├── api/endpoints/          # health.py (/health, /ready, /live) & prediction.py
│   │   ├── core/                   # config.py (fail-closed settings), logging.py (JSON stdout), request_limits.py
│   │   ├── models/                 # schemas.py (DTOs) & logistic_baseline.py (lazy scikit-learn)
│   │   ├── services/               # ml_service.py (readiness & prediction orchestration)
│   │   ├── utils/                  # dataset_fetch.py (stdlib SSRF/SHA-256)
│   │   └── main.py                 # App factory, LIFO middleware, sanitized 422/500 handlers
│   ├── examples/                   # Synthetic prediction-request.json schema fixture
│   ├── scripts/                    # train_baseline.py (offline training, never run by the API)
│   ├── tests/                      # 108 API-only tests, 21 model pipeline tests + smoke_api.py
│   ├── Dockerfile                  # Multi-stage non-root API-only image
│   ├── docker-compose.yml          # API service (non-root, :ro models, cap_drop: ALL) + optional mlflow profile
│   ├── requirements-api*.{in,txt}  # Hash-locked API-only & test environments (0 pip-audit alerts)
│   ├── requirements-ml.{in,txt}    # Hash-locked scikit-learn add-on for training and serving
│   └── requirements*.txt           # Legacy unhashed ML manifests (known CVEs; tracked in #4)
├── frontend/
│   ├── src/
│   │   ├── services/api.ts         # Origin validator, error formatter, health client
│   │   ├── types/index.ts          # Backend-aligned TypeScript DTO interfaces
│   │   ├── App.tsx                 # Health-probe UI with degraded state & disclaimer
│   │   └── index.css               # Minimal CSS reset (no Tailwind)
│   ├── tests/                      # 18 Playwright production-bundle tests + mock server.mjs
│   └── vercel.json                 # Static security headers (CSP pending #29)
├── docs/
│   ├── adr/                        # 0001-m3-security-and-contract-hardening.md
│   ├── product/                    # PRODUCT, USERS, LANDSCAPE, GAP-AUDIT, DECISIONS, PROJECT-STATUS
│   ├── security/THREAT-MODEL.md    # Publication-safe threat register & domain matrix
│   └── engineering-evidence.md     # Canonical test outputs, CVE scans, UCI check, cleanup metrics
├── Enhanced2025_Heart_Disease_Prediction.ipynb
├── render.yaml                     # Render blueprint (sync: false host/origin settings)
├── CONTRIBUTING.md · SECURITY.md · CODE_OF_CONDUCT.md · CHANGELOG.md
└── README.md
```

<p align="right"><a href="#top">↑ Back to top</a></p>

---

## Comparison

Snapshot as of `2026-12-24` (full citations in [docs/product/LANDSCAPE.md](docs/product/LANDSCAPE.md)):

| Capability | This repo (after PR `#30`) | `Emart29/Heart-Disease-Prediction` | `VikrantKadam028/CardioXAI` | AHA PREVENT |
| --- | --- | --- | --- | --- |
| Clinical validation / population cohort | **No** (1988 UCI, `n=303`) | No | No (297 rows) | Yes (6.6M adults) |
| Authoritative code license | Apache-2.0 | MIT | MIT | Published equations |
| Hash-locked API-only deps + CI | **Yes** (`requirements-api*.txt`) | Not audited | Not audited | N/A |
| Reproducible trained model in CI | **Yes** (`model-baseline.yml`, UCI `n=303` only) | Self-reported ~88.5% (unreproduced) | Reported (unreproduced) | Published coefficients |
| Live web prediction UI | **No** (health probe only; `#29` Later) | Streamlit | React | External calculators |
| Non-clinical framing & empty advice `[]` | **Yes** | Not audited | Verbatim disclaimer | Clinical guidance |

Open gaps not closed by PR `#30`: `#4` (legacy ML CVEs), `#6` (evaluation/`cp` review), `#7` (real-model contract), `#9` (Docker runtime unverified locally). [PR #24](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24), [PR #25](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25), and [PR #30](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/30) were merged on 2027-01-01.

<p align="right"><a href="#top">↑ Back to top</a></p>

---

## Troubleshooting and limitations

<details>
<summary><strong>Common setup errors &amp; known limitations</strong></summary>

- **PowerShell `Activate.ps1` blocked:** run `.venv-api\Scripts\python.exe` directly instead of activating the venv.
- **API returns HTTP `400 Invalid host header`:** ensure the request `Host` matches `ALLOWED_HOSTS` (defaults: `localhost`, `127.0.0.1`). Set `ALLOWED_HOSTS` explicitly as a JSON array in production.
- **API returns HTTP `413`:** request bodies are limited to 64 KiB; a complete `/predict` payload is under 1 KiB. A `422` lists at most 20 validation errors.
- **API returns `degraded` (`200`) / `503` on `/ready` and `/predict`:** expected in API-only mode. Follow step 4 of the Quick Start to train a model. If you did, the log names what did not match; train again after any scikit-learn update.
- **`npm audit --audit-level=moderate` reports `0` vulnerabilities:** upgraded from EOL ESLint 8 / `@typescript-eslint` v6 to ESLint 10 flat config (`eslint@10.17.0`, `typescript-eslint@8.79.0`, `minimatch@11.0.31`) in PR `#30` ([#23](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/23)).
- **Legacy ML manifests (`backend/requirements.txt`, `backend/requirements-runtime.txt`):** unpinned/vulnerable packages **not** installed by API-only startup or CI. Canonical scan counts live in [docs/engineering-evidence.md](docs/engineering-evidence.md#legacy-ml-dependency-scans) (`#4`).
- **Notebook unexecuted (`null` outputs) & `cp` reversal caveat:** held-out evaluation and calibration remain open (`#6`, `#7`). `major_vessels_colored` accepts `0`–`3` matching observed UCI Cleveland data; nominal `cp` labels in `ml_service.py` are unchanged pending owner review of preprint [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026).
- **Non-clinical outputs:** `lifestyle_recommendations` and `medical_recommendations` return `[]`; `explain_prediction` is accepted for compatibility but has no effect.
- **Docker runtime unverified locally (`#9`) & partial security posture:** no Docker daemon was available locally. No claim is made that the repository is secure, vulnerability-free, compliant, production-ready, or clinically validated.

</details>

<details>
<summary><strong>Roadmap &amp; open work</strong></summary>

- **Done (merged 2027-01-01):** [PR #24](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24) (M1 frontend, `#5`), [PR #25](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25) (M2 API startup, `#12`), and [PR #30](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/30) (M3 hardening, cleanup, OSS readiness).
- **Done (2027-01-02):** [#28](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/28) (small scikit-learn model, trained and served in CI).
- **Next:** [#4](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/4) (legacy ML CVEs), [#6](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/6) (evaluation & `cp` review), [#7](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/7) (real-model contract), [#9](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/9) (Docker runtime).
- **Later:** [#29](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/29) (synthetic-example research prediction form UI — gated on verified model contract and owner approval).

</details>

<p align="right"><a href="#top">↑ Back to top</a></p>

---

## Documentation and tracking

| Document | Purpose |
| --- | --- |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Setup checks, PR checklist, optional linter install |
| [SECURITY.md](SECURITY.md) | Supported branches and private vulnerability reporting |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Participation expectations (Contributor Covenant v2.1 principles) |
| [CHANGELOG.md](CHANGELOG.md) | Unreleased changes from PRs `#24`, `#25`, and `#30` |
| [docs/product/PRODUCT.md](docs/product/PRODUCT.md) | Requirements, quality targets, Now/Next/Later roadmap |
| [docs/product/PROJECT-STATUS.md](docs/product/PROJECT-STATUS.md) | Current checkpoint, merged work, and continuation instructions |
| [docs/product/USERS.md](docs/product/USERS.md) | Evidence-graded segments, regulatory boundary, open hypotheses |
| [docs/product/LANDSCAPE.md](docs/product/LANDSCAPE.md) | Comparable profiles, capability matrix, methodology literature |
| [docs/product/GAP-AUDIT.md](docs/product/GAP-AUDIT.md) | Summary of audited claims and gaps |
| [docs/product/DECISIONS.md](docs/product/DECISIONS.md) | Feature tribunal records and owner decisions |
| [docs/adr/0001-m3-security-and-contract-hardening.md](docs/adr/0001-m3-security-and-contract-hardening.md) | Six one-way-door architecture decisions |
| [docs/security/THREAT-MODEL.md](docs/security/THREAT-MODEL.md) | Publication-safe threat register and domain coverage matrix |
| [docs/engineering-evidence.md](docs/engineering-evidence.md) | Canonical test runs, cleanup metrics, CVEs, UCI Cleveland check |

Tracking: [Milestones 1–3](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestones) · [Repository Issues](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues) · [Private Project #13](https://github.com/users/aaron-seq/projects/13) (maintainer access).

## Contributing

Bug reports, reproducible setup fixes, and documentation clarifications are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our [issue forms](.github/ISSUE_TEMPLATE).

## Licensing

The code is licensed under the [Apache License 2.0](LICENSE). [NOTICE](NOTICE) credits the third-party material: a Packt notebook that is now only in the Git history (MIT), and the UCI Heart Disease dataset (CC BY 4.0, `DOI: 10.24432/C52P4X`), which the notebook downloads. Installed dependencies keep their own licenses. Background: [issue #22](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/22).
