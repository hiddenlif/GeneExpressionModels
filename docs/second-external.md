# Prospective analysis lock for a second external series

Version 1. Frozen locally before scoring GSE2034. This retrospective extension is conditional on prior knowledge of the original transfer results. No external registration. The named candidate was chosen for its public receptor annotation and shared platform. No selection by extension performance. Preserve failures, source receipts and every comparator. No downstream clinical use.

## Eligibility and identity

Use GSE7390 as the sole source and GSE2034 as the second external study. Use GSE3494-GPL96 only for a replay check, a reuse screen and a separate descriptive reference. The extension endpoint is ER Status in the GEO series clinical table. Join its literal GEO asscession number field to matrix GSM identifiers one to one. ER+ is 1 and ER- is 0. Require 286 unique patient keys, 286 distinct accessions and sample titles, 209 positives and 77 negatives. The unit is one accession per deposited key. These totals and probe identity were inspected before freezing. Exclude none. Stop on any unexpected code, missing record, repeated key or nonfinite value. Check that all 22,283 GPL96 probe identifiers agree exactly across series. Stop if accessions overlap or if within-study or cross-study Spearman correlation across probes reaches 0.999. Screen both prior series including unlabeled profiles. The screen cannot establish person-level independence.

## Frozen estimand and models

Reuse the specification in analysis-plan.json unchanged. Rebuild the four source models from pinned GSE7390 inputs without deserializing executable archives. Verify source fold predictions and historical labeled GSE3494 predictions against the frozen reference to absolute tolerance 1e-8. Stop before second-target scoring if equivalence fails. Apply the unchanged rank logistic model, deposited-scale logistic, single-probe logistic and source prevalence to sorted aligned probes. Never select using external outcomes. No recalibration, refitting, joint normalization, outcome-dependent threshold, study pooling or exclusion by score.

Primary estimate is GSE2034 rank logistic AUROC with half credit for ties. For each model report AUROC, average precision, Brier score, mean predicted probability minus observed prevalence (calibration gap), mean predicted probability, observed prevalence, accuracy, sensitivity, specificity, balanced accuracy and false-positive and false-negative fractions of all specimens. Report confusion counts using probability >= 0.5. Use five fixed equal-width bins on [0,1] with the right edge assigned to the next bin except at one. Include empty bins. Report observed fraction and mean score within nonempty bins. Show the first external cohort separately with the same summaries.

## Uncertainty and interpretation

Within each study independently draw 2,000 ordinary nonparametric bootstrap replicates of n accession rows with replacement. Use NumPy default_rng seed 1729 for GSE2034 and 1730 for GSE3494. Share each draw across all four models. Use linear 2.5% and 97.5% percentiles. Record undefined draws and omit only those draws from the affected interval. For every comparator report paired rank minus comparator deltas in AUROC, Brier score, calibration gap and balanced accuracy. Intervals are descriptive, conditional on the fitted models and sampled studies. Sampling the study population, fitting uncertainty, hidden linkage and multiplicity fall outside their scope. Threshold exploration beyond 0.5 is descriptive. No success condition or tuning by the second cohort.

## Audit

Preserve input hashes, protocol digest, public accession-level probabilities and binary status, model equivalence diagnostics, sample and feature checks and per-study summaries. Keep expression matrices and source clinical tables local. Recompute the saved-output summaries offline and independently check the primary AUROC by positive-negative pair enumeration. Test adversarial joins, data corruption, ties, empty cells, paired resampling and the training boundary.
