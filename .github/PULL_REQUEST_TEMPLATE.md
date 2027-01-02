## Summary

<!-- Describe what this PR changes and link the focused issue(s): Refs #N or Closes #N. -->

- Linked issue(s): Refs #

## Before / after behavior

<!-- Describe API, UI, notebook, or workflow contract changes. Note "No runtime behavior change" for docs/CI-only PRs. -->

- **Before:**
- **After:**

## Verification

<!-- Paste exact commands run and summarize outcomes. Separate API-only checks from model and Docker checks and list any checks not run or still failing. -->

- Commands run:
  - ``
- Not run / limitations:
  - ``

## Non-clinical framing & confidentiality

<!-- Confirm this PR preserves educational/non-clinical framing and contains no secrets, .env values, model artifacts, real patient data, logs, browser traces, or confidential security details (for vulnerabilities, use Private Vulnerability Reporting / draft security advisories when enabled; otherwise follow SECURITY.md and do not disclose details publicly). -->

## Rollback note

<!-- How can this change be reverted safely (e.g., revert commit, remove config file)? -->

## Checklist

- [ ] No `.env` values, secrets, model artifacts, real patient data, logs, browser traces, or build outputs committed.
- [ ] Non-clinical / educational framing preserved where user-facing text or docs changed.
- [ ] Regression tests and affected docs updated with code changes (where applicable).
- [ ] API-only lockfiles stay free of the model packages in `requirements-ml.txt`.
- [ ] Agent review is **not** independent human approval; do not merge, release, or deploy without explicit maintainer authorization.
