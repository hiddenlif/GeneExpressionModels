# Analytical data dictionary

## Cohort inputs

| Field | Origin | Use |
|---|---|---|
| GEO sample accession | Matrix header and `Sample_geo_accession` | Exact specimen key; never an expression feature |
| GPL96 probe ID | Matrix `ID_REF` | Expression feature identifier; identical universe required across cohorts |
| Expression value | Released series matrix `VALUE` measurements | Numeric model input; used as deposited or transformed within specimen |
| Source ER | GSE7390 characteristic `er: 0/1` | Binary development label; 1 means ER positive |
| Target ER | GSE3494 clinical table `ER status`, joined through its sample/patient mapping | `ER+` maps to 1; `ER-` maps to 0; `ER?` excluded and logged |
| Hospital | GSE7390 characteristic `hospital` | Exploratory source subgroup only; never an ER model feature |
| Age | GSE7390 `age`; GSE3494 `age at diagnosis` | Exploratory subgroup only; never an ER model feature |
| Patient ID | Original GSE3494 mapping and clinical table | Exact label alignment and uniqueness checks; not copied into predictions |

The source study consists of node-negative systemically untreated patients. The target is a historical population-based Uppsala cohort. Both use GPL96, but their clinical composition and reference-label processes differ. Reuse the accession definitions rather than treating these as interchangeable experimental batches.

## Generated artifacts

- `predictions.csv`: evaluation cohort, public sample accession, model name, observed binary ER, predicted ER-positive probability and source CV fold (not applicable externally).
- `selected_probes.tsv`: 200 source-selected primary-model probes and standardized logistic coefficients. These are correlated predictive features, not causal effects or independent genes.
- `subgroups.csv`: group counts, class counts and descriptive performance. Undefined two-class metrics remain blank for groups lacking one class.
- `data_audit.json`: specimen/probe counts and hashes, class counts, expression quantiles, exclusions, processing statements and profile similarity checks.
- `fit_receipt.json`: fitting-cohort IDs, source expression/label hashes, plan/dependency/code hashes, fitted artifact hash and runtime versions.
- `results.json`: all prespecified metrics, conditional intervals, permutation control, baseline comparison and post-fit descriptive shift diagnostics.
- `source_models.joblib`: project-generated fitted estimators. The verifier checks its hash without loading it.

Public source files are not bundled into Git. Their exact acquisition URLs and SHA-256 digests are in `data/sources.json`.
