# Heart Disease Prediction Tool

A non-clinical research prototype with a FastAPI backend, an exploratory
model-development notebook, and a React screen for checking API health. The
current frontend does not submit patient predictions. It is **not** a medical
device and must **not** be used for diagnosis, screening, triage, or treatment.
No trained-model accuracy or clinical suitability has been established.

## Frontend quickstart

Use Node.js 22 or 24 and npm. From the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open [the local frontend](http://localhost:5173) and select **Ping API**. During
development, `/api` is proxied to `http://localhost:8000`
([`frontend/vite.config.ts`](frontend/vite.config.ts)). For a separately hosted
backend, set `VITE_API_BASE_URL` to its origin before building, for example
`https://api.example.com`; see [frontend/.env.example](frontend/.env.example).
`normalizeAPIBaseURL` in [frontend/src/services/api.ts](frontend/src/services/api.ts)
accepts only HTTP on loopback hosts or HTTPS elsewhere, with no embedded
credentials, non-root paths, query strings, or fragments. This value is public
and compiled into the browser bundle. The backend must allow the frontend origin
through `ALLOWED_ORIGINS`.

```sh
npm run lint
npm run type-check
npm run build
npx playwright install chromium
npm test
npm audit --omit=dev
npm audit --audit-level=high
```

*(Note: `npm audit --audit-level=high` exits 0 while printing 6 moderate dev-only `minimatch` / `@typescript-eslint` advisories tracked under [#23](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/23); `--audit-level=high` and `--omit=dev` gate CI.)*

Browser tests build production bundles (`sourcemap: false`) against synthetic
local API responses for same-origin and configured-origin modes, including
degraded HTTP 200, HTTP 422, HTTP 500, HTTP 503, network failure, and timeout
handling. They do not verify a live backend, CORS, or model predictions.

## Backend API-only quickstart

Use Python 3.11 or 3.13 for API-only diagnostics. From the repository root:

```sh
cd backend
python -m venv .venv-api
# Windows PowerShell: .venv-api\Scripts\Activate.ps1
# (If execution policy blocks Activate.ps1, invoke .venv-api\Scripts\python.exe directly.)
# Linux/macOS: . .venv-api/bin/activate
python -m pip install --require-hashes -r requirements-api.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Configuration defaults are defined in
[`backend/app/core/config.py`](backend/app/core/config.py) and documented in
[`backend/.env.example`](backend/.env.example):

- `ALLOWED_ORIGINS`: JSON array of explicit `http(s)` origins (no wildcards,
  userinfo, paths, queries, fragments, or trailing `?`/`#`/`:`). Default:
  `["http://localhost:3000","http://localhost:5173"]`.
- `ALLOWED_HOSTS`: required non-empty JSON array of bare hostnames or IPs for
  `TrustedHostMiddleware`; entries are stripped, and empty lists, any `"*"`
  (including partial wildcards such as `*.example.com`), schemes, paths,
  backslashes, userinfo, query/fragment, whitespace, and non-IP ports fail
  startup validation. Default: `["localhost","127.0.0.1"]`.
- `ENABLE_CREDENTIALS`: default `false`.
- `LOG_FILE`: unset (`None`) by default so application request and lifespan logs
  emit structured JSON to stdout only (`diagnose=False`, `backtrace=False`; two
  import/init messages emit plain text to stderr before lifespan setup). Set
  `LOG_FILE` to also write rotated logs to disk.
- `MODEL_PATH`: path to operator-supplied artifacts (default
  `models/saved_models`; note legacy Keras/`joblib` loading does not yet verify
  artifact integrity — see [#4](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/4)
  and [#7](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/7)).

Observed API-only behavior without ML packages or artifacts:
`/api/v1/health` returns HTTP 200 with `status: "degraded"`, `/api/v1/ready`
returns HTTP 503 with `ready: false`, and valid `/api/v1/predict` requests
return HTTP 503. Startup never trains a model or downloads a dataset. A failed
reload or missing/incomplete `model_metadata.json` leaves the service degraded.
[Swagger UI](http://localhost:8000/docs) serves the schema while running;
[`backend/examples/prediction-request.json`](backend/examples/prediction-request.json)
is a synthetic schema example, not a patient record.

## Backend API verification

From `backend/` in a Python 3.11 or 3.13 environment:

```sh
python -m pip install --require-hashes -r requirements-api-test.txt
python -m pip check
python -m pytest tests -q
python tests/smoke_api.py
```

Optional lint/format checks (requires separately installed `ruff==0.16.0` and
`black==23.11.0`, matching CI — not included in `requirements-api-test.txt`):

```sh
python -m ruff check --select E9,F app tests
python -m black --check tests
```

`tests/smoke_api.py` runs real Uvicorn over loopback HTTP with ML packages
absent. Contract tests inject a controlled predictor into the real app and
lifespan; they do not execute Keras training, real neural inference, or Docker.

## Notebook and known limitations

[`Enhanced2025_Heart_Disease_Prediction.ipynb`](Enhanced2025_Heart_Disease_Prediction.ipynb)
contains exploratory training and evaluation code with cleared outputs (`null`).
It fetches the UCI Cleveland dataset (`DOI: 10.24432/C52P4X`, CC BY 4.0,
Detrano et al., 1989) over HTTPS only (HTTPS-only redirects, 1 MiB byte cap)
with `hmac.compare_digest` SHA-256 verification.

Known limitations and open issues:

- Legacy ML manifests (`backend/requirements.txt`,
  `backend/requirements-runtime.txt`) contain unpinned or vulnerable packages
  and are **not** used by API-only startup or CI; see
  [#4](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/4) and
  [evidence](docs/engineering-evidence.md#milestone-3-hardening-and-contracts).
- Real-model loading, inference, and calibration remain unverified
  ([#7](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/7)),
  as do Docker execution
  ([#9](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/9))
  and held-out evaluation
  ([#6](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/6)).
- `major_vessels_colored` accepts `0`–`3` matching observed UCI Cleveland data
  (zero rows have `4`). Nominal `cp` labels in `ml_service.py` are unchanged
  pending owner review of an empirical reversal documented in non-peer-reviewed
  preprint [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026); see
  [GAP-AUDIT](docs/product/GAP-AUDIT.md).
- `lifestyle_recommendations` and `medical_recommendations` return `[]` in
  non-clinical mode; `explain_prediction` is currently ignored unless the loaded
  predictor has an initialized explainer.
- Security posture is partial: no claim is made that the repository is secure,
  vulnerability-free, compliant, production-ready, or clinically validated.

## Documentation and tracking

- [Contributing checks](CONTRIBUTING.md)
- [ADR 0001: M3 security and contract hardening](docs/adr/0001-m3-security-and-contract-hardening.md)
- [Product requirements and roadmap](docs/product/PRODUCT.md)
- [Users and hypotheses](docs/product/USERS.md)
- [Landscape comparison](docs/product/LANDSCAPE.md)
- [Claim and gap audit](docs/product/GAP-AUDIT.md)
- [Product and technical decisions](docs/product/DECISIONS.md)
- [Project status checkpoint](docs/product/PROJECT-STATUS.md)
- [Threat model](docs/security/THREAT-MODEL.md)
- [Engineering evidence](docs/engineering-evidence.md)
- [Draft PR #24 (M1 frontend)](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/24) ·
  [Milestone 1](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/1)
- [Draft PR #25 (M2 API startup)](https://github.com/aaron-seq/heart-diseases-prediction-tool/pull/25) ·
  [Milestone 2](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/2)
- [Milestone 3 issues](https://github.com/aaron-seq/heart-diseases-prediction-tool/milestone/3)
  (working branch `fix/milestone-3-hardening-contracts`)
- [Private Project #13](https://github.com/users/aaron-seq/projects/13)
  (maintainer access) ·
  [Repository issues](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues)

## Licensing

The earlier README mentioned MIT, but no authoritative license file is tracked.
In [issue #22](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/22)
(2026-11-04), the repository owner explicitly kept licensing unresolved pending
redistribution evidence. This repository does not grant a code license or alter
any existing rights.
