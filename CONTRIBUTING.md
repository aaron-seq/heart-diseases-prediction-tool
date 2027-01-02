# Contributing

Thanks for helping improve this research prototype. Lightweight non-code
contributions—reproducing setup steps, reporting documentation mismatches, or
triaging open issues—are as useful as code PRs.

Before opening an issue or PR, read [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
and [SECURITY.md](SECURITY.md). Link a focused GitHub issue (`#6`, `#9`,
`#10`, etc.), use a dedicated branch (`fix/<issue>-short-name` or
`docs/<issue>-short-name`), keep unrelated worktrees/branches untouched, and
keep code fixes, regression tests, and affected documentation in the same
change. Keep the API-only lockfiles free of the model packages in
`requirements-ml.txt`.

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
npm audit --audit-level=moderate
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

Optional lint/format checks matching CI (`requirements-api-test.txt` omits
linters):

```sh
python -m pip install ruff==0.16.0 black==23.11.0
python -m ruff check --select E9,F app scripts tests
python -m black --check tests
```

Application logging defaults to structured JSON on stdout (`LOG_FILE` unset);
do not commit log files. Contract tests inject a controlled predictor into the
real FastAPI app/lifespan, while `tests/smoke_api.py` runs real Uvicorn over
loopback HTTP with ML packages absent.

To work on the model, also install its add-on lock. The tests in
`tests/test_logistic_baseline.py` are skipped without it:

```sh
python -m pip install --require-hashes -r requirements-api-test.txt -r requirements-ml.txt
python -m pytest tests -q
python -m scripts.train_baseline --output baseline-out
```
(On POSIX shells, `/tmp/baseline` also works.)

The tests train on made-up rows. Report scores only from a run on the UCI data,
and name the run. The chest pain codes run in the opposite
order to UCI's documentation; see [ADR 0003](docs/adr/0003-chest-pain-codes.md).

Regenerate API hash locks from their `.in` files using the `pip-tools` commands
in [docs/engineering-evidence.md](docs/engineering-evidence.md#api-startup-milestone),
and regenerate `requirements-ml.txt` using the command in
[Small scikit-learn baseline](docs/engineering-evidence.md#small-scikit-learn-baseline-28-2027-01-02).
For M3 verification context, see
[Milestone 3 hardening and contracts](docs/engineering-evidence.md#milestone-3-hardening-and-contracts).

## Pull requests and review

Use [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md) and
state:

- Linked issue(s) (`Refs #N` or `Closes #N`), before/after API/UI contract behavior, and non-clinical framing check.
- Exact commands run (separating API-only checks from ML/Docker gaps), remaining failures, and rollback steps.

Agent review is not independent human approval. Do not merge, release, or deploy
without explicit maintainer authorization.

## License of contributions

This project uses the [Apache License 2.0](LICENSE). Under section 5 of that
license, what you submit is licensed on the same terms unless you say otherwise.
Submit only work you have the right to share, and name the source and license of
anything you copied or adapted.

## Security reporting

See [SECURITY.md](SECURITY.md). Do not post confidential security details in
public issues or pull requests.
