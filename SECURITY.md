# Security Policy

This repository is a **non-clinical research prototype** (`API-only` FastAPI
service, React health-probe UI, and unexecuted exploratory notebook). It is not
a medical device, not production-hardened, and must not process real patient
data.

## Supported Versions

No tagged releases are published yet. Security and bug fixes apply only to the
active development branch stack targeting `main`:

| Branch / Revision | Supported |
| --- | --- |
| `main` and active draft PRs targeting it | Best-effort only (volunteer prototype) |
| Older branches / forks / unmaintained tags | Not supported |

Legacy ML manifests (`backend/requirements.txt`,
`backend/requirements-runtime.txt`) contain known CVEs and are **not** used by
API-only startup or CI; see
[#4](https://github.com/aaron-seq/heart-diseases-prediction-tool/issues/4) and
[docs/engineering-evidence.md](docs/engineering-evidence.md#legacy-ml-dependency-scans).

## Reporting a Vulnerability

**Do not report suspected vulnerabilities, leaked secrets, or exploit details in
public GitHub issues, pull requests, or discussions.**

- Use GitHub **Private Vulnerability Reporting** / Draft Security Advisories
  when available to you on
  [`aaron-seq/heart-diseases-prediction-tool/security/advisories`](https://github.com/aaron-seq/heart-diseases-prediction-tool/security/advisories).
- No dedicated security email address, bug bounty program, or response-time SLA
  is established for this repository.
- If private reporting is unavailable in your GitHub UI, do not post exploit
  details publicly; open a minimal issue asking the maintainer for a private
  channel without naming affected endpoints, payloads, or reproduction steps.

## What to Include (Private Reports Only)

- Affected commit SHA or branch and component path.
- Minimal non-destructive reproduction steps using synthetic data only.
- Observed vs. expected behavior and potential impact.

## Safe Scope Boundaries

- Do not test deployed/shared hosting targets, third-party services, or real
  user data. Reproduce locally against disposable synthetic fixtures only.
- For threat boundaries and known gaps, see
  [docs/security/THREAT-MODEL.md](docs/security/THREAT-MODEL.md).
