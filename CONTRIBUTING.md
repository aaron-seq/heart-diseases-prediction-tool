# Contributing

Link a focused GitHub issue (`#5`, `#12`, `#26`–`#29`, etc.), keep unrelated
worktrees/branches untouched, and keep code fixes, regression tests, and
affected documentation in the same change. Keep API-only lockfiles separate from
legacy ML manifests (`#4`).

## Frontend checks

Use Node.js 22 or 24. From `frontend/`:

```sh
npm ci
npm run lint
npm run type-check
npm run build
npx playwright install chromium
npm test
npm audit --omit=dev
npm audit --audit-level=high
```

Commit `package-lock.json` with dependency changes. Review new package
provenance, licenses, and install scripts. Never commit `.env` values, model
artifacts, health data, logs, browser traces, or build outputs.

## Backend API checks

Use Python 3.11 or 3.13 in an isolated environment. From `backend/`:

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

Application logging defaults to structured JSON on stdout (`LOG_FILE` unset);
do not commit log files. Contract tests inject a controlled predictor into the
real FastAPI app/lifespan, while `tests/smoke_api.py` runs real Uvicorn over
loopback HTTP with ML packages absent. Keep those results separate from
real-model inference and evaluation tracked in
[#4](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/4),
[#6](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/6), and
[#7](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/7).

Regenerate API hash locks from their `.in` files using the `pip-tools` commands
in [docs/engineering-evidence.md](docs/engineering-evidence.md#api-startup-milestone).
For M3 verification context, see
[Milestone 3 hardening and contracts](docs/engineering-evidence.md#milestone-3-hardening-and-contracts).

## Pull requests and review

State in each PR:

- Linked issue(s), before/after API/UI contract behavior, and non-clinical framing check.
- Exact commands run (separating API-only checks from ML/Docker gaps), remaining failures, and rollback steps.

Agent review is not independent human approval. Do not merge, release, or deploy
without explicit maintainer authorization.

## Security reporting

Do not post confidential security details in public issues or pull requests.
Public vulnerability reporting is disabled on this repository; maintainers use
draft repository security advisories. Restricted items are tracked only by
opaque placeholder IDs (such as `R-01`) in public docs. No external contact
address or response-time SLA is established here.
