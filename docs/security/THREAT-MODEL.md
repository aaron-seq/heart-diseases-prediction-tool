# Threat model (publication-safe)

Last updated: 2027-01-02 (Asia/Kolkata). Applies to `main` (`a2f6328`) plus
branch `fix/oss-sync-hardening-and-ci`. **This document is a bounded
threat model, not a penetration test or compliance attestation.** No claim is
made that the repository is secure, vulnerability-free, or production-ready.
Sensitive items are represented only as opaque `[RESTRICTED-ONLY]` placeholders
(`R-01`, `R-02`) without endpoint paths, component specifics, or exploit detail.

## Architecture and trust boundaries

```mermaid
flowchart LR
  subgraph Client["Untrusted Browser / Client"]
    UI["React API Health Probe"]
  end
  subgraph Edge["Edge / Reverse Proxy (Optional)"]
    Host["Host + Origin Policy"]
  end
  subgraph API["FastAPI API-Only Runtime"]
    MW["SecurityHeaders + TrustedHost + CORS + body limit"]
    Val["Pydantic v2 Schemas (extra=forbid)"]
    Svc["HeartDiseaseMLService"]
    Logs["JSON Logs (stdout default)"]
  end
  subgraph Artifacts["Operator Local Filesystem (Read-Only Mount)"]
    Model["Model + Preprocessor + model_metadata.json"]
  end
  subgraph Ext["External / Offline Pipeline"]
    UCI["UCI Cleveland HTTPS + SHA-256"]
    NB["Exploratory Notebook (offline)"]
    GH["GitHub Actions CI (contents: read)"]
  end

  UI -- "HTTP(S) JSON (TB-1)" --> Host
  Host --> MW
  MW --> Val
  Val --> Svc
  Svc -- "diagnose=False" --> Logs
  Svc -- "Local Load (TB-2)" --> Model
  UCI -- "Offline Fetch (TB-3)" --> NB
  GH -- "Build/Test/Audit (TB-4)" --> API
```

## Assets and actors

- **Assets:** API availability (health/readiness/prediction probes), model artifact integrity and metadata provenance, host/origin configuration, synthetic request payloads, repository supply chain/CI integrity, and GitHub Actions tokens / Render/Vercel deployment env vars.
- **Actors:** anonymous HTTP clients, browser users running the health probe, operators mounting `MODEL_PATH`, notebook users fetching UCI data, upstream PyPI/npm package maintainers, GitHub Actions runners.
- **Explicit non-assets:** no user accounts, authentication/session database, billing/payment subsystem, tenant isolation layer, or real patient records exist in implemented workflows.

## Threat register (`TM-01`–`TM-10`)

| ID | Threat / boundary | Mitigation in M3 (`5f9fc45` + polish + `466d355` OSS/cleanup + PR `#30` head) | Residual status |
| --- | --- | --- | --- |
| `TM-01` | Host-header poisoning / permissive CORS (`TB-1`) | Fail-closed `ALLOWED_HOSTS` (strips entries, rejects empty, any `"*"`/partial wildcard, ASCII controls, scheme, path, backslash, userinfo, query/fragment, whitespace, non-IP port), strict `ALLOWED_ORIGINS` (incl. ASCII controls and trailing `?`/`#`/`:`), `ENABLE_CREDENTIALS=false`, outermost `SecurityHeadersMiddleware` + `_security_headers` covering exact `/api/v1` and `/api/v1/` ([`config.py:39-121`](../../backend/app/core/config.py#L39), [`main.py:29-120`](../../backend/app/main.py#L29)) | Deployed TLS/CORS untested (OWASP WSTG CLIENT-07 open) |
| `TM-02` | Malformed/injected/extra request fields or `NaN`/`Inf` (`TB-1`) | `extra="forbid"` on DTOs, `ca: 0–3` (rejecting JSON `bool`), `allow_inf_nan=False`, `classify_risk_level` finiteness check, sanitized `RequestValidationError` 422 omitting raw `input`, 64 KiB body limit (413, checked before buffering chunks, rejecting invalid/conflicting framing headers with 400), and at most 20 errors per 422 ([`schemas.py:19-27,61-175`](../../backend/app/models/schemas.py#L61), [`main.py:26,131-144`](../../backend/app/main.py#L131), [`request_limits.py`](../../backend/app/core/request_limits.py)) | Rate limiting open (`#18`) |
| `TM-03` | Unsafe browser API base URL / XSS / leaked error details (`TB-1`) | `normalizeAPIBaseURL` (HTTPS outside loopback, no userinfo/path/query/hash), `formatErrorDetail`, `App.tsx` status shape guard, inline style moved to `index.css`, `sourcemap: false`, baseline CSP (incl. `form-action 'none'`) and HSTS in [`vercel.json`](../../frontend/vercel.json) and [`render.yaml`](../../render.yaml) | Deployed CSP headers not yet tested on Vercel/Render; synthetic API mocks only |
| `TM-04` | Secret/PHI/stack-trace leakage via logs or exceptions (`TB-1`) | Stdout-default structured JSON logs (`LOG_FILE=None`), `diagnose=False`, `backtrace=False`, `(OSError, ValueError)` + handler rollback, `prediction.py:76,101,115` error-type logging; `global_exception_handler` logs exception class name only and returns generic `"Internal server error"` + UTC timestamp with baseline security headers ([`logging.py:13-69`](../../backend/app/core/logging.py#L13), [`main.py:131-157`](../../backend/app/main.py#L131)) | Runtime log aggregation/retention depends on host operator |
| `TM-05` | Untrusted or incomplete model artifacts reporting ready (`TB-2`) | Strict `_build_model_health_status` rejects `{}`, non-dict, `"unknown"` version, bad ISO-8601 date, invalid accuracy ([`ml_service.py:205-250`](../../backend/app/services/ml_service.py#L205)); [`logistic_baseline.py`](../../backend/app/models/logistic_baseline.py) checks archive size/member count (`64`), strict JSON metadata (no `NaN`/`Inf`), SHA-256, versions, and direct-caller finiteness before loading with `skops` and a fixed type list | The SHA-256 sits beside the model, so it catches damage, not someone who can write to the model folder |
| `TM-06` | Dataset tampering / SSRF during offline fetch (`TB-3`) | Stdlib-only allowlisted HTTPS, port 443, no userinfo/control chars, canonical UCI query/fragment rejection on initial requests and redirects, malformed-URL log guard, 1 MiB byte cap, and 64-char hex `hmac.compare_digest` SHA-256 verification in [`dataset_fetch.py`](../../backend/app/utils/dataset_fetch.py) (tested in `test_dataset_fetch.py`); matching inline guards in [`Enhanced2025_Heart_Disease_Prediction.ipynb:79-175`](../../Enhanced2025_Heart_Disease_Prediction.ipynb#L79) | Notebook unexecuted; no pinned TF runtime (`#10`) |
| `TM-07` | Vulnerable dependencies in API/frontend/ML supply chain (`TB-4`) | Hash-locked `requirements-api*.txt` (`pip-audit`: 0 alerts); `axios@1.23.0` + ESLint 10 flat config / `minimatch@11.0.31` + React 19 / Vite 8 (`npm audit`: 0 alerts across all severities); Trivy `0.36.0` failing on HIGH/CRITICAL (`fs` and built Docker `image`); `requirements-ml.txt` (`pip-audit`: 0 alerts) | Notebook packages are unpinned and unscanned; new advisories appear after a lock is built |
| `TM-08` | Container privilege escalation / exposed mounts (`TB-2`) | Multi-stage `python:3.11-slim` (tag unpinned by digest), non-root `appuser`, `:ro` models mount, loopback port bind, `cap_drop: [ALL]`, `no-new-privileges:true` ([`Dockerfile`](../../backend/Dockerfile), [`docker-compose.yml`](../../backend/docker-compose.yml)); CI `docker-build` runs runtime smoke test and Trivy image scan | Local Docker daemon unavailable; hosted smoke run pending PR CI (`#9`) |
| `TM-09` | CI privilege abuse / leaked secrets in git (`TB-4`) | `permissions: contents: read`, SHA-pinned actions, `persist-credentials: false`, `ci.yml` triggers on `main` pushes and all PRs, `SECURITY.md` + aligned `.github/` templates, `.github/dependabot.yml` ([`ci.yml`](../../.github/workflows/ci.yml)), aligned `.gitignore`/`.dockerignore` | Branch protection HTTP 404; secret scanning, Dependabot alerts, and Private Vulnerability Reporting disabled in GitHub settings; specialist secret scanners unavailable locally |
| `TM-10` | Clinical misuse / fabricated medical advice | Non-clinical disclaimers in UI/API/notebook; `_generate_recommendations` returns `[]` ([`ml_service.py:179-185`](../../backend/app/services/ml_service.py#L179)) | External misuse cannot be technically prevented by disclaimers alone |

## Restricted-only placeholders

| Placeholder | Public disposition |
| --- | --- |
| **`R-01`** | `[RESTRICTED-ONLY]` Private advisory retained outside public docs and issues. **No endpoint, function, or exploit details are disclosed here.** |
| **`R-02`** | `[RESTRICTED-ONLY]` Secondary private review item retained outside public checkout pending maintainer triage. |

## Domain coverage matrix (`18.1`–`18.12`)

| Domain | Topic | Status | Evidence / gap |
| --- | --- | --- | --- |
| `18.1` | Authentication & sessions | **N/A** | No user auth/login subsystem implemented |
| `18.2` | Authorization & tenant isolation | **N/A** | No roles, accounts, or multi-tenant data model |
| `18.3` | Input validation & serialization | **Partial** | Pydantic v2 `extra="forbid"`, `ca: 0–3`, finite floats, body and error-count limits tested; model files load through `skops` with a fixed type list, not `joblib` or Keras |
| `18.4` | Output encoding & browser security | **Partial** | Security headers, `normalizeAPIBaseURL`, `sourcemap: false`; CSP/live CORS untested |
| `18.5` | Cryptography & secrets management | **Partial** | Limited regex scan across 62 HEAD files / 129 commits at `1a37691` (0 confirmed secrets); Gitleaks/TruffleHog unavailable; secret scanning disabled |
| `18.6` | Error handling & logging | **Verified (local)** | `diagnose=False`, `backtrace=False`, stdout JSON default, rollback, sanitized 422/500 with security headers, `prediction.py:76,101,115` error-type logging |
| `18.7` | Configuration & hardening | **Verified (post-polish local)** | Fail-closed `ALLOWED_HOSTS`/`ALLOWED_ORIGINS`/`VALID_LOG_LEVELS`, `ENABLE_CREDENTIALS=false`, Render `sync: false`; deployed config untested |
| `18.8` | Dependency & supply-chain security | **Partial** | API-only locks & full frontend `npm audit --audit-level=moderate` clean (`0` alerts); legacy ML manifests removed |
| `18.9` | Container & infrastructure security | **Not run** | Templates hardened; Docker daemon unavailable locally (`#9`); `actionlint`/`zizmor`/local Trivy unavailable |
| `18.10` | CI/CD & repository governance | **Partial** | SHA-pinned `contents: read` workflows; branch protection HTTP 404; Dependabot version updates on |
| `18.11` | ML/AI & data integrity | **Partial** | Split-first, explicit categoricals, SHA-256 dataset fetch, and a baseline scored by repeated cross-validation in CI; no outside validation |
| `18.12` | Privacy, safety & regulatory boundary | **Partial** | Non-clinical framing & empty advice `[]`; no real patient data processed; Apache-2.0 license |

## Security standard references (accessed 2026-12-23 and 2026-11-04 baseline)

- [OWASP ASVS 5.0.0 — Frontend Security (V3)](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x12-V3-Web-Frontend-Security.md) (e.g., 3.4.2 CORS origins)
- [OWASP ASVS 5.0.0 — Security Logging and Error Handling (V16)](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x25-V16-Security-Logging-and-Error-Handling.md) (e.g., 16.5.2–16.5.3)
- [OWASP WSTG v4.2 — Testing CORS (CLIENT-07)](https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/11-Client-side_Testing/07-Testing_Cross_Origin_Resource_Sharing/) (not completed on live deployment)
- [OWASP Top 10](https://owasp.org/Top10/) (referenced for Top 10:2025 category framing; no conformance claim made)
- Related records: [ADR 0001](../adr/0001-m3-security-and-contract-hardening.md), [engineering-evidence.md](../engineering-evidence.md), [GAP-AUDIT.md](../product/GAP-AUDIT.md), [PROJECT-STATUS.md](../product/PROJECT-STATUS.md).
