# Users, jobs, and open hypotheses

Last updated: 2026-12-24 (Asia/Kolkata). **No user interviews, analytics, or
telemetry exist for this repository.** All segments below are inferred from
repository files, GitHub state, and comparable open-source projects, with
explicit evidence grades.

## Actor map

- **Direct repository actors:** maintainer (`aaron-seq`), external contributors, automated CI runners (GitHub Actions).
- **Indirect / consumer actors:** technical evaluators inspecting the repo, ML learners reading the notebook/API, prospective API integrators.
- **Out-of-scope actors (explicitly do not target):** clinicians, patients, caregivers, or diagnostic software buyers.

## Evidence-graded segments

| Segment | Evidence grade | Why inferred | Primary jobs to be done (JTBD) | Top observed pains |
| --- | --- | --- | --- | --- |
| **Contributor / Maintainer** | **Moderate** | Direct repo history, PRs #24/#25, Project #13, 18 open / 23 total issues (2026-12-24) | Reproduce frontend/API checks locally; keep CI honest without leaking secrets or running vulnerable legacy ML installs | Unpinned legacy `requirements*.txt`; Docker unavailable locally; no branch protection or license (`#22`); manual Project status |
| **Technical Evaluator** (hiring / reviewer) | **Weak** | Public repo framing, README/docs, non-clinical disclaimer | Quickly verify whether claims match code, run a smoke test, and inspect architectural trade-offs | Prior docs overstated readiness/MIT licensing; notebook has no saved outputs; no live demo or verified model metrics |
| **ML Learner** | **Weak** | Colab badge and interactive widget cells in `Enhanced2025_Heart_Disease_Prediction.ipynb` | Study tabular preprocessing, split-first evaluation, and FastAPI wiring on UCI Cleveland | Confusing `cp` reversal (`arXiv:2611.33248`); 1,025-row Kaggle duplicate trap in external tutorials; unexecuted notebook without locked TF runtime |
| **API Integrator** | **Hypothesis** | Typed OpenAPI schema, `prediction-request.json`, CORS/host controls | Call `/api/v1/health`, `/api/v1/ready`, and `/api/v1/predict` with predictable validation errors and wire stability | Prediction endpoint returns 503 without ML artifacts; `explain_prediction` is currently ignored unless explainer is initialized |
| **Clinician / Patient** | **Hypothesis — Do Not Target** | Only referenced by disclaimers and regulatory boundaries (FDA CDS Jan 2026; EU MDR MDCG 2019-11 Rev. 1 June 2025) | *Out of scope.* Must use regulated clinical tools (e.g., validated guidelines), never this prototype | Unvalidated 1988 cohort (`n=303`, 206 M / 97 F), zero clinical trials, no medical device clearance, zero patient data handling |

## Regulatory boundary note

- **U.S. FDA *Clinical Decision Support Software* final guidance** (issued Jan 6, 2026; re-issued Jan 29, 2026; docket [`FDA-2017-D-6569`](https://www.regulations.gov/docket/FDA-2017-D-6569), accessed 2026-12-23): this tool is **not** intended for clinical decision support, diagnosis, screening, or treatment.
- **EU MDR *MDCG 2019-11 Rev. 1*** (June 17, 2025, via [European Commission Public Health](https://health.ec.europa.eu/), accessed 2026-12-23): not classified or evaluated as Medical Device Software (MDSW).

## Open hypotheses and cheapest validation tests

| ID | Hypothesis | Cheapest test | Stop / pivot signal |
| --- | --- | --- | --- |
| **H1** | Fresh contributors can install and run frontend + API-only checks on Windows/Linux in under 10 minutes following `README.md` | Have one outside reviewer (or clean container/VM) follow `README.md` verbatim without maintainer help and time each step | Missing env var, lockfile error, or unclear degraded-state output |
| **H2** | Evaluators trust this repo more when degraded/503 states and open CVE counts are documented openly rather than showing synthetic accuracy badges | Ask 2–3 code reviewers to summarize project maturity after reading `README.md` and `PROJECT-STATUS.md` | Reviewers misread it as clinically usable or cannot find what actually runs |
| **H3** | ML learners benefit more from a locked `scikit-learn` + `skops` baseline (`#28`) than from repairing the legacy TensorFlow 2.x/MLflow 2.8.1 stack (`#4`) | Run the `#28` spike: time clean install, CV execution, serialized size, and `pip-audit` alerts vs legacy stack | `skops` cannot cover required evaluation/explainability, or `pip-audit` introduces comparable blockers |
| **H4** | Removing hard-coded health recommendations (`[]`) reduces misinterpretation risk without breaking expected OpenAPI response shape | Verify contract tests and inspect any downstream client expectations when `#29` is evaluated | Validated use case demands educational links instead (would still require legal/clinical review) |
| **H5** | External users actually want a synthetic-example web prediction form (`#29`) rather than API/notebook tooling alone | Track explicit issue reactions/requests after `#28` delivers a reproducible baseline; do not build before demand signal | Zero external interest or unresolved `#22` licensing blocks sharing |
| **H6** | Explicit `cp` documentation caveats (`arXiv:2611.33248`) prevent learners from drawing inverted conclusions about angina | Walk 2 learners through the notebook disclaimer and UCI Cleveland contingency table | Learners still assume `cp=4` means low risk or treat preprint as clinical proof |
