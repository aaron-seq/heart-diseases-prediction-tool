# ADR 0003: Reverse the chest pain labels

- **Status:** Accepted 2027-01-02 by the repository owner
- **Issue:** `#6`

## Context

UCI's `heart-disease.names` documents the chest pain column `cp` as 1 typical angina,
2 atypical angina, 3 non-anginal pain, and 4 asymptomatic. In the Cleveland data that
makes patients without chest pain the sickest group: 72.9% of code 4 have heart disease,
against 30.4% of code 1.

Three other hospitals in the same collection also recorded the symptoms: pain in the
chest, brought on by effort, and relieved by rest. Typical angina means all three,
atypical angina two, and non-anginal pain one. This is how many patients had each number
of symptoms (Hungary, Switzerland, and Long Beach together, 613 patients):

| Code | UCI's label | None | One | Two | Three | Label that fits |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Typical angina | **22** | 0 | 0 | 1 | Asymptomatic |
| 2 | Atypical angina | 13 | **105** | 6 | 0 | Non-anginal pain |
| 3 | Non-anginal pain | 4 | 35 | **72** | 3 | Atypical angina |
| 4 | Asymptomatic | 1 | 3 | 13 | **335** | Typical angina |

To repeat the count, from `backend/`:

```bash
python -m scripts.check_chest_pain_codes
```

A preprint, [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248), reaches the same
conclusion.

## Decision

`chest_pain_type` keeps its four names. The API now sends `typical_angina` to the model
as 4, `atypical_angina` as 3, `non_anginal_pain` as 2, and `asymptomatic` as 1. The
notebook's selector uses the same order.

## Consequences

- The same request can return a different risk than before. Callers don't change anything.
- Training data, scores, and saved models stay the same, because training reads the
  stored codes and never the labels.
- Code that sends the numeric codes straight to the model is not affected.

## Limits

- UCI has not confirmed the error, and the preprint is not peer reviewed.
- The Cleveland data doesn't include the three symptom columns. Applying the result
  to it assumes that it uses the same codes as the other hospitals.
- Codes 2 and 3 fit less cleanly than 1 and 4.

## Rollback

Revert the merge commit. No retraining is needed.
