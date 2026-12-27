# Landscape and comparable analysis

Accessed: 2026-12-23 (comparables, standards, literature) and 2026-12-24 (UCI
Cleveland empirical check). No claim here is endorsed clinically or indicates
production readiness.

## Comparable profiles

1. **AHA PREVENT equations** (clinical standard baseline, not a student app)
   - Source: Khan et al., *Circulation*, [`doi:10.1161/CIRCULATIONAHA.123.067626`](https://doi.org/10.1161/CIRCULATIONAHA.123.067626) (6,612,004 U.S. adults); HbA1c erratum [`doi:10.1161/CIR.0000000000001491`](https://doi.org/10.1161/CIR.0000000000001491) (Oct 14, 2026).
   - Relevance: shows the scale gap between population-derived clinical risk equations and any `n=303` 1988 UCI Cleveland prototype.
2. **`Emart29/Heart-Disease-Prediction`** (MIT open-source ML web prototype)
   - Stack: FastAPI + Streamlit + SHAP + MLflow.
   - Reported metrics: ~88.5% accuracy (self-reported, **not reproduced** here).
   - Takeaway: combines similar ML serving components, showing that raw stack overlap is not differentiation.
3. **`VikrantKadam028/CardioXAI`** (MIT open-source ML web prototype)
   - Stack: React + Flask + `LogisticRegression` on 297 complete UCI Cleveland rows, with an explicit verbatim medical disclaimer.
   - Takeaway: simpler linear baseline on complete cases with honest disclaimer; highlights why complex unverified Keras/MLflow stacks carry heavy CVE cost for little proven gain on `n=303`.
4. **`AkshatRaj00/Heart-diseaseprediction`** (anti-feature example)
   - Observed flaw pattern: illustrative counter-example of unverified prototype framing / dataset/methodology rigor gaps we explicitly avoid replicating (see anti-features below).
5. **`skops` `0.16.0`** (MIT serialization library, not a heart-disease app)
   - Released on [PyPI (`skops 0.16.0`)](https://pypi.org/project/skops/0.16.0/) Sept 23, 2026; CVEs [`CVE-2025-54412`](https://nvd.nist.gov/vuln/detail/CVE-2025-54412) and [`CVE-2025-54413`](https://nvd.nist.gov/vuln/detail/CVE-2025-54413) fixed in `0.12.0`, [`CVE-2025-54886`](https://nvd.nist.gov/vuln/detail/CVE-2025-54886) fixed in `0.13.0`. No native Keras support.
   - Relevance: candidate serialization target for the `#28` (`FEAT-003`) `scikit-learn` spike to reduce reliance on arbitrary `joblib`/pickle deserialization.

## Dated capability matrix (as of 2026-12-24)

| Capability | This repo (`5f9fc45` + polish) | `Emart29/Heart-Disease-Prediction` | `VikrantKadam028/CardioXAI` | AHA PREVENT |
| --- | --- | --- | --- | --- |
| Clinical validation / population cohort | **No** (1988 UCI, `n=303`) | No | No (297 rows) | Yes (6.6M adults; see erratum) |
| Authoritative code license | **No** (`#22` unresolved) | MIT | MIT | Guideline / published equations |
| Locked API-only dependencies + CI | **Yes** (`requirements-api*.txt`) | Unknown / not audited here | Unknown / not audited here | N/A |
| Reproducible trained model in CI | **No** (`#4`, `#6`, `#7`, `#28`) | Self-reported ~88.5% (unreproduced) | Reported on 297 rows (unreproduced) | Published coefficients |
| Live web prediction UI | **No** (health probe only; `#29` Later) | Streamlit | React | External calculators |
| Non-clinical framing & empty advice `[]` | **Yes** (M3) | Not audited here | Verbatim disclaimer | Clinical guidance |
| Explainability working end-to-end | **No** (`explain_prediction` disclosed as ignored without explainer) | SHAP included | XAI framing | Published equation terms |
| `cp` reversal caveat (`arXiv:2611.33248`) | **Yes** (notebook + docs; mapping not flipped) | Unknown | Unknown | N/A (different features) |

## Honest positioning assessment

Today this repository is **behind** `Emart29/Heart-Disease-Prediction` and
`VikrantKadam028/CardioXAI` on end-to-end runnable demo and licensing clarity
(`#22`). It is **ahead** only on narrow API-startup/contract engineering hygiene
(hash-locked API-only profile, degraded 503 readiness, `extra="forbid"`,
explicit `ca: 0–3`, synthetic Playwright error-matrix tests, and documented
empirical/CVE limits). That is not yet a complete differentiating product.

## Methodological literature grounding (accessed 2026-12-23)

- **Data leakage in ML:** Kapoor & Narayanan (2023), *Patterns*, [`doi:10.1016/j.patter.2023.100804`](https://doi.org/10.1016/j.patter.2023.100804) (online Aug 4, 2023 / issue Sept 8, 2023). Motivates keeping train/test split strictly before fitting imputers/scalers/encoders and avoiding duplicated CSVs.
- **Notebook reproducibility:** Pimentel et al. (2019), *MSR*, [`doi:10.1109/MSR.2019.00077`](https://doi.org/10.1109/MSR.2019.00077) — across 863,878 valid Python notebooks, only 24.11% executed cleanly and 4.03% reproduced saved outputs. Motivates keeping outputs cleared (`null`) until a locked runtime executes the notebook cleanly.

## Anti-features (explicitly avoided)

- **1,025-row Kaggle CSV duplicate trap:** widely redistributed derivative contains duplicated rows causing train/test leakage under naive splits (explicitly warned against in notebook cell `research-disclaimer`).
- **Silent `joblib` / Keras demo bundling without provenance or licensing** (`#22`, `#4`).
- **Hard-coded medical/lifestyle advice strings** keyed on arbitrary probability thresholds (removed in M3; returns `[]`).
- **Unreproduced headline accuracy badges** (e.g., copying ~88%+ claims without locked code, seeds, and split documentation).
- **Silent `cp` flipping without owner decision:** empirical UCI Cleveland rates (recorded in [engineering-evidence.md](../engineering-evidence.md#empirical-uci-cleveland-check-2026-12-24-in-memory-zero-files-saved)) align with non-peer-reviewed preprint [`arXiv:2611.33248`](https://arxiv.org/abs/2611.33248) (Nov 2026), but `ml_service.py:155-163` is unchanged pending explicit owner sign-off.
- **Prototype hype framing** (exemplified by repos like `AkshatRaj00/Heart-diseaseprediction` vs our strict non-clinical boundary).
