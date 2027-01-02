# Engineering evidence and test strategy

Last updated: 2026-12-31 (Asia/Kolkata). Prior milestones verified 2026-11-04
(Asia/Kolkata). Baseline `3583203526f414cdeab50b81bdf1851bc6d32d3a`.
Delivery state and continuation: [PROJECT-STATUS.md](product/PROJECT-STATUS.md).
This is a bounded engineering record, **not** clinical validation, a complete
security audit, or independent human approval. No deployed/shared service was
tested.

Sections: [Baseline and M1 frontend](#baseline-and-m1-frontend-2026-11-04) ·
[API startup milestone](#api-startup-milestone) ·
[Milestone 3 hardening and contracts](#milestone-3-hardening-and-contracts).

## Baseline and M1 frontend (2026-11-04)

- **Baseline `3583203`:** `pytest` exited 4 before collection (TensorFlow unavailable); `npm ci` / `type-check` / `build` exited 1 (missing lockfile/deps); [published main CI run 20487450254](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/20487450254) showed frontend/backend failures and skipped Docker.
- **M1 frontend (`8ab0e12`, Draft PR #24, Milestone 1):** Node 22.18.0, npm 11.6.2, Vite 6.4.5, Playwright 1.64.1, Chromium 156.0.8078.4 on Windows x64. `npm ci` (277 packages), `lint`, `type-check`, `build`, `npm test` (6 Chromium tests, no retries), `npm audit --omit=dev` (0 alerts), and `npm audit --audit-level=high` (15 moderate dev-only `minimatch` paths, 0 high/critical) exited 0.
- **Baseline Bandit / pip-audit:** Bandit 1.9.4 flagged one medium `B104` bind-address alert on backend source (not a demonstrated vulnerability). Initial `pip-audit 2.10.1 --no-deps --disable-pip -r backend/requirements-runtime.txt` exited 1 (21 raw rows across 4 direct packages).
- **Baseline limited regex secret scan:** 0 candidate files across HEAD and 97 revisions reachable from `3583203`. Does not replace Gitleaks/TruffleHog.
- **Red/Green summary:** Red observed the button staying enabled during an in-flight request; fixed in `App.tsx`. Agent review is delegated same-system perspective, not independent human approval.

## API startup milestone

Verified 2026-11-04 on `codex/12-offline-api-startup` (`1a37691`, Draft PR #25,
stacked on `8ab0e12` / PR #24; Milestone 2, issue `#12`).

- **Problem & fix:** Deferred scientific-stack imports (`6341b68`), initialized readiness `false`, returned HTTP 503 on `/api/v1/ready` and `/api/v1/predict` without training on startup, and rejected invalid/null metadata (`6a5bb3f`).
- **M2 verification (Windows x64, Python 3.11.9):** Red showed 5 startup/readiness failures and later 10 metadata failures. Final clean install (`requirements-api.txt`, `requirements-api-test.txt`), `pip check`, **29 passed** (13 warnings), `tests/smoke_api.py` (real loopback Uvicorn, ML packages absent), Ruff `E9,F`, and Black (`tests/`) exited 0.
- **Lock provenance & audit:** Compiled with `pip-tools` 7.5.2; initial `pytest 8.3.4` advisory (`GHSA-6w46-j5rx-g56g`) patched to `9.0.3`. Both final flattened API locks passed `pip-audit 2.10.1` with 0 alerts. Hosted Linux Python 3.11/3.13 jobs passed at `171531d` in [CI run 41780315242](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/41780315242).

```sh
python -m piptools compile --generate-hashes --strip-extras --no-header --no-emit-index-url --no-emit-trusted-host --pip-args=--only-binary=:all: --output-file requirements-api.txt requirements-api.in
python -m piptools compile --generate-hashes --strip-extras --no-header --no-emit-index-url --no-emit-trusted-host --pip-args=--only-binary=:all: --output-file requirements-api-test.txt requirements-api-test.in
```

On Linux and macOS, `pip-tools` drops the Windows-only `colorama` and
`win32-setctime` entries from both files. Put them back before committing, or
`pip install --require-hashes` fails on Windows.

## Milestone 3 hardening and contracts

Date: 2026-12-24 (Asia/Kolkata). Working branch
`fix/milestone-3-hardening-contracts`, stacked on `1a37691` (Draft PR #25) →
`8ab0e12` (Draft PR #24) → `main` `3583203`. Integration merge commit
`5f9fc45` combines:

- `ac42ed4` (`m3/frontend`: 9 files)
- `9c499bb` (`m3/backend`: 14 files)
- `ddb705e` (`m3/infra-nb`: 8 files)

All M3 slice test and scan results below are agent-run on their slice commits;
the **Post-polish integrated run** subsection records the integrated tree after
review fixes (parent-run + fresh adversarial retest). Agent review is not
independent human approval. Related decisions:
[ADR 0001](adr/0001-m3-security-and-contract-hardening.md) ·
[DECISIONS.md](product/DECISIONS.md) ·
[THREAT-MODEL.md](security/THREAT-MODEL.md) ·
[GAP-AUDIT.md](product/GAP-AUDIT.md).

### Backend results (Windows x64, Python 3.11.9, API-only hash locks)

| Check | Result |
| --- | --- |
| Baseline (pre-M3) | `29 passed, 13 warnings` |
| RED (new M3 assertions vs pre-M3 code) | `40 failed, 34 passed` |
| GREEN (`pytest`, 3x repeat on slice `9c499bb`) | `74 passed, 2 warnings` (0 warnings from repo code; 2 upstream Starlette/anyio warnings) |
| **Post-polish integrated `pytest` (parent + walkthrough)** | **`83 passed, 2 warnings`** (0 warnings from repo code; 2 upstream Starlette/anyio warnings) |
| `python tests/smoke_api.py` (2x) | Exit 0 (real loopback Uvicorn, ML packages absent) |
| `python -m pip check` | Clean (exit 0) |
| `python -m ruff check --select E9,F app tests` | Exit 0 |
| `python -m black --check tests` | Exit 0 |
| `pip-audit 2.10.1` (`requirements-api.txt` & `requirements-api-test.txt`) | 0 alerts |
| `data_preprocessing.py` synthetic check (Python 3.13 / sklearn 1.7.2) | Output shape `(3, 26)` with explicit categoricals; raised `ValueError` on `NaN` target |

Key test-matrix highlights: fail-closed `ALLOWED_HOSTS` / `ALLOWED_ORIGINS` /
`extra="forbid"` env config (`test_config_and_logging.py`), stdout-default JSON
logging (`diagnose=False`, `backtrace=False`), outermost `SecurityHeadersMiddleware`
covering HTTP 400 host errors, `extra="forbid"` request DTOs and `ca: 0–3`
(`test_prediction.py`), strict `/ready` rejection of `{}`/incomplete metadata
(`test_startup.py`, `test_health.py`), and empty recommendation lists `[]`.

### Legacy ML dependency scans

Tool: `pip-audit 2.10.1 --no-deps --disable-pip`.

| Manifest | Scope | Result |
| --- | --- | --- |
| `backend/requirements-runtime.txt` | 4 direct packages | 21 raw / 11 unique IDs / 10 unique CVEs |
| `backend/requirements.txt` | 19/21 exact-pinned subset (`numpy` & `protobuf` unpinned ranges skipped) | 154 raw / 80 unique IDs / 78 unique CVEs (incl. `mlflow==2.8.1`: 68 unique IDs / 67 CVEs; `python-multipart==0.0.6`: 8 CVEs) |

These manifests are **not** installed by API-only startup or `.github/workflows/api-startup.yml`,
and are skipped in Trivy CI until `#4` resolves them. Both files were removed on
2027-01-02, and Trivy now scans the whole repository.

### Frontend results (Windows x64, Node v22.18.0, npm 11.6.2, Vite 6.4.6, Playwright 1.64.1)

| Check | Result |
| --- | --- |
| RED (new M3 specs vs pre-M3 code) | `14 failed, 2 passed` |
| `npm run lint` (`--max-warnings 0`) | Exit 0 (0 warnings) |
| `npm run type-check` | Exit 0 |
| `npm run build` | Exit 0 (`MAP_COUNT=0`, `sourcemap: false`) |
| `npm test` (slice `ac42ed4`) | `16 passed` (same-origin + configured-origin projects) |
| `npm test -- --repeat-each=2 --retries=0` (slice `ac42ed4`) | `32 passed` |
| **Post-polish integrated `npm test` (parent)** | **`18 passed`** (adds unexpected HTTP 200 payload guard test on both projects) |
| `npm audit --omit=dev` | 0 alerts (`axios` resolved `1.21.0` → `1.23.0` in `package-lock.json` only; `package.json` stays `^1.6.2`, fixing `GHSA-26pv-57r2-4g6r` / `CVE-2026-144616`) |
| `npm audit --audit-level=high` | Exit 0 (6 moderate dev-only `minimatch` paths retained for ESLint 8 compatibility under `#23`) |

Additional frontend patches in `package.json` / `package-lock.json`: `vite@6.4.6`
(`GHSA-p4f5-76q4-ffq7`), `cross-spawn@7.1.2` (`GHSA-ghv9-86vm-4v8m`,
`GHSA-m6qr-m48x-3xhh`, `GHSA-w3gc-668g-rf8f`), and `postcss-selector-parser@6.1.6`
(`GHSA-67xj-gfww-g738`).

### Post-polish review fixes (integrated tree after `5f9fc45`)

Fresh adversarial retest, code diff review, and security diff review caught and
verified fixes for: custom `RequestValidationError` 422 handler omitting raw
`input` (fixes raw JSON `NaN`/`Infinity`/`-Infinity` 500s) + baseline security
headers on 422/500 and exact `/api/v1`; `VALID_LOG_LEVELS` aligned with
`uvicorn.config.LOG_LEVELS` (removed `SUCCESS`); tightened `ALLOWED_HOSTS`
(strip whitespace, reject partial wildcards/schemes/paths/backslashes/userinfo/query/fragment/non-IP
ports) and `ALLOWED_ORIGINS` (trailing `?`/`#`/`:`); `logging.py`
`(OSError, ValueError)` fallback with rollback; `classify_risk_level` finiteness
guard; `prediction.py:104` error-type logging; `App.tsx` strict
`'healthy' | 'degraded'` guard; and notebook `fetch_verified_csv` HTTPS-only
redirect handler, 1 MiB byte cap, and `hmac.compare_digest`. Fresh retest
passed **10/10** independent probes.

### Secret scan and unavailable tools

- **Limited regex secret scan (at `1a37691`):** 62 HEAD files / 129 commits scanned; 0 confirmed real secrets. Does **not** replace Gitleaks or TruffleHog.
- **Unavailable local tools (not run):** Docker, Gitleaks, TruffleHog, Semgrep, Trivy (local), Safety, Syft, Grype, OSV-Scanner, `actionlint`, `zizmor`.

### Empirical UCI Cleveland check (2026-12-24, in memory, zero files saved)

- URL: `https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.cleveland.data` (`DOI: 10.24432/C52P4X`, CC BY 4.0, Detrano et al. 1989).
- Size: 18,461 bytes; SHA-256 `a74b7efa387bc9d108d7d0115d831fe9b414b29ae7124f331b622b4efa0427c8`.
- 303 rows (`sex`: 97 F / 206 M; `ca`: `0`:176, `1`:65, `2`:38, `3`:20, `?`:4 — zero `4`s; `thal`: `3`:166, `6`:18, `7`:117, `?`:2).
- Empirical `cp` disease rates (`num > 0`): `cp=1.0`: 30.4% (`n=23`), `cp=2.0`: 18.0% (`n=50`), `cp=3.0`: 20.9% (`n=86`), `cp=4.0`: 72.9% (`n=144`) — consistent with non-peer-reviewed preprint [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026). The `cp` mapping was left alone at this check and reversed on 2027-01-02 ([ADR 0003](adr/0003-chest-pain-codes.md)).

### Deliberately untested / out-of-scope areas

- Real trained-model loading, Keras training, neural inference, calibration, and SHAP explanation execution (`#4`, `#6`, `#7`, `#28`). The small model added later is covered [below](#small-scikit-learn-baseline-28-2027-01-02).
- Full execution of `Enhanced2025_Heart_Disease_Prediction.ipynb` (outputs intentionally `null`).
- Docker image build, non-root execution, Compose startup, and container `HEALTHCHECK` (`#9`).
- Deployed TLS, live CORS (WSTG CLIENT-07), CSP headers, Render/Vercel runtime behavior, load/latency scaling, and recovery drills.
- Screen-reader/mobile/cross-browser frontend testing beyond Chromium landmark/keyboard/busy-state assertions.
- Hosted `ci.yml` on `d7b8f88` passed in PR run [`52304923141`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/52304923141) and `api-startup.yml` run [`52304923121`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/52304923121); inspect fresh run on the post-review ESLint 10 head after push.

## OSS readiness, PR review fixes, and cleanup (`466d355`, 2026-12-28)

Integrated cleanly onto PR `#30` (`08b4d30` → `466d355` combining `956cef0` CI/templates/ignores, `791938f` backend/notebook, `438c50d` frontend cleanup). Hosted `api-startup.yml` run [`52127402307`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/52127402307) previously passed on Linux Python 3.11 and 3.13 at `08b4d30`.

### Measured cleanup before / after

| Metric | Before (`08b4d30`) | After (`466d355`) | Scope & measurement |
| --- | --- | --- | --- |
| `frontend/package-lock.json` entries (excl. root) | 326 (163,959 B) | 286 (143,632 B) | -40 entries / -20,327 B (removed unused Tailwind/PostCSS/Autoprefixer + `postcss-selector-parser` override) |
| `frontend/node_modules` | 113,963,540 B (276 audited) | 103,807,097 B (236 audited) | -10,156,443 B (-9.69 MiB / -40 packages) |
| `frontend/dist/` CSS / JS | 4,979 B / 212,876 B | 239 B / 212,458 B | -95.2% CSS / -418 B JS (0 `.map` files) |
| Local disposable dirs removed | `.mypy_cache` (32,407,954 B) + `logs` (0 B) | Deleted locally | Unused local cache & empty leftover log dir |

### Integrated verification (Windows x64, 2026-12-28)

- **Backend (Python 3.11.9, API-only hash locks, parent run):** `pytest tests -q -p no:cacheprovider` → **`84 passed, 2 warnings in 5.80s`** (RED→GREEN for UTC ISO timestamps on `/health`, `/ready`, `/live`); `smoke_api.py` PASS; `ruff check --select E9,F app tests` PASS; `black --check tests` PASS (`7 files would be left unchanged`).
- **Backend `data_preprocessing.py` & notebook (Python 3.13, agent-run):** 7 mocked HTTPS fetch/hash/redirect/cap/pipeline checks PASS (`pandas 2.2.3`, `scikit-learn 1.7.2`); notebook valid JSON, 25 code cells AST-parsed, 3 markdown cells (incl. SHAP runtime warning), all outputs `null`.
- **Frontend (Node 22.18.0, npm 11.6.2, parent run):** `npm ci` (`235 added, audited 236`), `lint` (0 warnings), `type-check`, `build`, `npm test` → **`18 passed (19.0s)`**; `npm audit --omit=dev` → `0` vulnerabilities; `npm audit --audit-level=high` → exit 0 (`6` moderate dev-only `minimatch` advisories under `#23`).
- **YAML validation (Python 3.13 PyYAML 6.0.3, agent-run):** all 6 YAML files (`.github/workflows/ci.yml`, `.github/dependabot.yml`, `.github/ISSUE_TEMPLATE/{bug_report,feature_request,config}.yml`, `backend/docker-compose.yml`) passed `yaml.safe_load` and invariant checks.
- **Not run locally:** `actionlint`, Docker runtime/Compose CLI (`#9`), live UCI download inside unit tests, and full TensorFlow notebook execution (`#6`).

## Post-review security, ESLint 10 (`#23`), and Spike `#28` (`FEAT-003`) (2026-12-31)

- **Backend & fetch verification (Windows Python 3.11.9, parent run):** extracted stdlib-only `backend/app/utils/dataset_fetch.py` (host allowlist `archive.ics.uci.edu`, port `443`, no userinfo/query/fragment on canonical UCI, `bool` rejected for `max_bytes`, 64-char ASCII hex `expected_sha256` validated pre-download, sanitized redirect/log strings), made `backend/app/utils/__init__.py` lazy, added permanent `backend/tests/test_dataset_fetch.py`, sanitized `_extract_feature_names_after_encoding`, fixed `config.py:131` docstring. Initial `pytest` pass: `95 passed, 2 warnings in 7.73s`.
- **Final polish pass on `d0dc71e` (Windows Python 3.11.9, parent run):** addressed 3 fresh-context review findings — fixed `README.md` sample `/api/v1/health` JSON (`null` → `0.0` for `model_accuracy` and `average_response_time_ms` to match live Uvicorn), hardened `dataset_fetch.py` against malformed ports (`:secret`/`:99999`), pre-`urlsplit` outer whitespace/control chars, invalid `timeout`, bare trailing `?`/`#`, and unbracketed IPv6, updated `.github/dependabot.yml` ESLint 10 comment, and synced stale doc wording. Re-run: `pytest tests -q -p no:cacheprovider` → **`101 passed, 2 warnings in 34.65s`**; `smoke_api.py`, Ruff `E9,F`, Black (`8` test files), `yaml.safe_load` on `.github/dependabot.yml`, and doc/Mermaid checks passed (`0` errors across `15` docs).
- **Frontend ESLint 10 flat config (`#23`, Windows Node 22.18.0, parent run):** removed `.eslintrc.cjs` and `@typescript-eslint/typescript-estree` override, upgraded to `eslint@^10.17.0`, `@eslint/js@^10.0.1`, `globals@^17.15.1`, `typescript-eslint@^8.79.0`, `eslint-plugin-react-hooks@^7.1.1`, `eslint-plugin-react-refresh@^0.5.8` (single `minimatch@11.0.31`; `axios@1.23.0`, `vite@6.4.6`, `cross-spawn@7.1.2` preserved). `frontend/package-lock.json` shrank to `250` entries (`129,345 B`, `31` prod). `npm ci` (`199 added, audited 200`), `lint`, `type-check`, `build`, `npm test` (`18 passed (29.4s)`), `npm audit --omit=dev` (`0` vulnerabilities), and `npm audit --audit-level=moderate` (**`0` vulnerabilities**) all exited `0`.
- **Spike `#28` (`FEAT-003`, executed in scratch only — code not merged):** UCI Cleveland fetched in memory (`18,461 B`, SHA-256 exact match, `(303, 14)`, `139` pos / `164` neg). On Python 3.11.9 (`scikit-learn==1.9.1`, `skops==0.16.0`) and 3.13.7 (`scikit-learn==1.10.0`, `skops==0.16.0`), the 11-package runtime closure had **`0` `pip-audit 2.10.1` vulnerabilities** (note: Python 3.11.9 pre-seeded `setuptools==65.5.0` flagged 5 unique IDs / 4 CVEs in `--local` audit — upgrade/remove in Python 3.11 images). Repeated 5×10 stratified CV winner: **`LogisticRegression(max_iter=1000)`** (ROC-AUC `0.9145 ± 0.0325`, PR-AUC `0.9126 ± 0.0335`, Brier `0.1152 ± 0.0240`, Log Loss `0.3726 ± 0.0671`, Accuracy `0.8531 ± 0.0463`; `182,212 B` `.skops`, `0` pickle members, static `trusted=("numpy.dtype",)`, `16.3 ms` load-only median, `parity_max_abs_diff=0.0`), ahead of `RandomForestClassifier` (ROC-AUC `0.9087`, `6.12 MiB`, unchecked C `Tree` caveat) and `MLPClassifier` (ROC-AUC `0.8639`, Log Loss `1.0816`). Cross-version `3.11→3.13` `.skops` load was blocked on this Windows host by Application Control (`_liblinear.pyd`) and must be verified on Linux CI. Recommendation: conditional **Go** for `#28`/`#4` with pinned wheels, artifact SHA-256 check, and static `("numpy.dtype",)` allowlist.

## Request limits and API surface (2027-01-02)

- **Change:** 64 KiB request-body limit returning HTTP 413 (declared and chunked bodies), at most 20 errors per 422, model training kept offline (no HTTP route), and corrected host-settings and `explain_prediction` wording.
- **Red/Green:** with the limits not yet wired in, 4 of the 7 tests in `test_request_limits.py` failed (size limit for declared and chunked bodies, error count, and POST routes); all 7 pass once they are.

## Small scikit-learn baseline (`#28`, 2027-01-02)

- **Tests (Linux, Python 3.11 and 3.13):** 129 passed with `requirements-ml.txt` installed; 108 passed and 1 module skipped without it, plus the API-only Uvicorn smoke check. The 21 model tests train on made-up rows.
- **Scores on UCI Cleveland ([CI run](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/53205611222), same on 3.11 and 3.13):** 5-fold cross-validation repeated 10 times gave ROC-AUC `0.9145 ± 0.0325`, PR-AUC `0.9126 ± 0.0335`, Brier `0.1152 ± 0.0240`, log loss `0.3726 ± 0.0671`, and accuracy `0.8531 ± 0.0463`. These equal the December trial's scores. The saved model got 54 of 61 held-out records right.
- **Across Python versions:** a model trained on 3.11 loaded and answered on 3.13, with the same scikit-learn version.
- **Dependency audit:** `pip-audit` found no known vulnerabilities in `requirements-ml.txt` (11 packages).
- **Lock:** built on Python 3.11 with `pip-tools` 7.5.2, from `backend/`:

```sh
python -m piptools compile --generate-hashes --strip-extras --no-header --no-emit-index-url --no-emit-trusted-host --pip-args=--only-binary=:all: --output-file requirements-ml.txt requirements-ml.in
```

## Baseline audit on `main` (`a2f6328`) and follow-up hardening (`2027-01-02`)

- **Baseline on `a2f6328` (Windows, fresh Python 3.11.9 hash-locked venvs & Node 22.18.0):** API-only `pytest` `109 passed, 1 skipped, 1 warning`; `smoke_api.py` PASS; ML-locked `pytest` `130 passed, 1 warning`; `ruff==0.16.0` / `black==23.11.0` (`11` test files) PASS; `pip-audit 2.10.1 --no-deps --disable-pip` clean on all 3 backend locks (PyPI & OSV; note `--no-deps` caveat); frontend `npm ci` (`189` pkgs), `lint`, `type-check`, `build` (`dist/` `284,723 B`, `0` `.map`), Playwright `18 passed`, `npm audit` `0` alerts across all severities; `main` CI runs [`53265110639`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/53265110639), [`53265110493`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/53265110493), [`53265110531`](https://github.com/aaron-seq/heart-diseases-prediction-tool/actions/runs/53265110531) all `success`.
- **Follow-up hardening branch (`fix/oss-sync-hardening-and-ci`):** removed unused `DATABASE_URL`/`SECRET_KEY`, added ASCII control-char rejection on `ALLOWED_ORIGINS` and `ALLOWED_HOSTS`, rejected invalid/conflicting framing headers (`400`) and checked chunk bounds before buffering (`413`), rejected JSON `bool` on `major_vessels_colored`, added `MAX_ARCHIVE_MEMBERS = 64` + strict JSON metadata + direct-call finiteness in `logistic_baseline.py`, negated `neg_*` scorers only and checked `np.isfinite` targets in `train_baseline.py`, aligned notebook fetch/redirect guards with `dataset_fetch.py` (incl. malformed-URL log guard and canonical query/fragment redirect ban), moved `App.tsx` inline style to `index.css`, added matching CSP (`form-action 'none'`) + HSTS headers to `frontend/vercel.json` and `render.yaml`, aligned `.github/` templates with `SECURITY.md`, tightened `backend/.dockerignore`, and added Docker smoke testing + Trivy `0.36.0` image scanning to `ci.yml`.
- **Verified locally (`2027-01-02`, Python 3.11.9 & Node 22.18.0):** API-only `pytest` → **`140 passed, 1 skipped, 1 warning in 2.70s`**; `smoke_api.py` PASS; ML-locked `pytest` → **`172 passed, 1 warning in 7.43s`**; `ruff` PASS; `black --check tests` PASS (`11 files would be left unchanged`); frontend `npm test` → **`18 passed`** (`dist/index.html` inline-free). Hosted Docker smoke + Trivy image scan pending PR CI.
