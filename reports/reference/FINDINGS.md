# Findings: cross-study ER prediction

**The most consequential result is a threshold-transfer failure that AUROC alone misses.** The deposited-scale model has external AUROC 0.902, yet balanced accuracy is 0.500, Brier score is 0.844, and it predicts 0 of 247 specimens as ER positive at the frozen 0.5 threshold. The rank model has balanced accuracy 0.819 and Brier 0.103. These are prespecified model comparisons, not target-tuned repairs.

![Discrimination versus actionable probability transfer](figures/transfer_failure.png)

The primary model has external AUROC **0.907 [0.852, 0.954]**, versus source out-of-fold AUROC **0.883 [0.830, 0.928]**. External discrimination is numerically higher; the two estimates concern different populations and training-set sizes. This is not a paired statistical test of an AUROC drop.

The rank model does not exceed the ESR1-only comparator on external point-estimate AUROC. The paired external AUROC difference (rank minus ESR1) is **-0.009 [-0.040, 0.023]**. Do not claim superiority when this interval includes zero. All four prespecified models are reported.

## Data and endpoint

- Development: GSE7390 / GPL96, 198 specimens (134 ER-positive, 64 ER-negative).
- External: GSE3494 / GPL96, 247 labelled specimens (213 ER-positive, 34 ER-negative).
- Excluded: 4 target specimens with explicitly uncertain ER labels. Exact accession/reason list: `data_audit.json`.
- Exact feature alignment: 22,283 Affymetrix probe IDs. These are probes, not distinct genes.
- Target ER-positive prevalence is 86.2%, versus 67.7% in development. Accuracy and precision alone can obscure performance on the smaller ER-negative group.

This predicts depositor-coded ER status. Uppsala describes a biochemical reference assay; a shared threshold/reference procedure across studies has not been established. It does not predict survival or treatment benefit and does not validate a clinical assay.

## Prespecified performance

All intervals below are 95% class-stratified specimen-bootstrap percentile intervals, conditional on the observed class proportions, fixed predictions and fitted models. Source OOF intervals also ignore variation from retraining overlapping CV folds. They are descriptive uncertainty summaries, not complete model-development uncertainty.

| Model | Evaluation | AUROC [95% CI] | Balanced accuracy [95% CI] | Brier score [95% CI] |
|---|---|---|---|---|
| Within-sample rank + logistic | source_oof | 0.883 [0.830, 0.928] | 0.827 [0.765, 0.885] | 0.128 [0.093, 0.164] |
| Within-sample rank + logistic | external | 0.907 [0.852, 0.954] | 0.819 [0.742, 0.890] | 0.103 [0.076, 0.130] |
| Deposited scale + logistic | source_oof | 0.892 [0.842, 0.935] | 0.831 [0.768, 0.888] | 0.122 [0.089, 0.159] |
| Deposited scale + logistic | external | 0.902 [0.845, 0.950] | 0.500 [0.500, 0.500] | 0.844 [0.840, 0.847] |
| ESR1-only logistic | source_oof | 0.900 [0.844, 0.948] | 0.861 [0.807, 0.912] | 0.111 [0.089, 0.134] |
| ESR1-only logistic | external | 0.916 [0.850, 0.968] | 0.762 [0.708, 0.812] | 0.243 [0.226, 0.261] |
| Source-prevalence baseline | source_oof | 0.491 [0.415, 0.565] | 0.500 [0.500, 0.500] | 0.219 [0.219, 0.219] |
| Source-prevalence baseline | external | 0.500 [0.500, 0.500] | 0.500 [0.500, 0.500] | 0.153 [0.153, 0.153] |

![ROC curves](figures/roc.png)

Primary external sensitivity is 0.873 [0.826, 0.915]; specificity is 0.765 [0.618, 0.912]. Brier score and log loss evaluate probability quality separately from ranking. A strong AUROC does not guarantee useful calibration or a transferable 0.5 decision threshold. No target recalibration was performed.

![Calibration and probabilities](figures/calibration.png)

## Consequential checks

- Every source fold fits its own variance filter, supervised selector, scaler and classifier. Target labels never enter fitting, feature selection, threshold setting or calibration. The prior fit artifact is bound by SHA-256 in `fit_receipt.json`.
- Primary transformation ranks probes within each specimen and maps ranks to normal scores. It does not estimate target-cohort statistics. This provides invariance to strictly increasing specimen-wide transformations but may lose informative absolute expression differences.
- Maximum cross-study rank-profile correlation: 0.942269; flags at the prespecified 0.999 threshold: 0. Near-duplicate screening cannot certify patient non-overlap or rule out all specimen reuse.
- Full-pipeline source-label permutation control: 49 draws; Monte Carlo p = 0.020, with minimum attainable p = 1/50. This checks source association and obvious leakage; it does not demonstrate transport or clinical utility.
- At the fixed confidence cutoff 0.8, primary external coverage is 0.753 [0.700, 0.802]; accuracy among accepted predictions is 0.925 [0.885, 0.961]. This is a research abstention illustration, not a clinical decision policy. It is not optimized on target outcomes.

![Negative control](figures/negative_control.png)

## Study shift and heterogeneity

The exploratory study-origin classifier has OOF AUROC 1.000. It uses both studies for a distinct descriptive diagnostic after the primary predictions are frozen. Biological case mix, ER prevalence and technical handling can all contribute; this is not proof of an isolated batch effect. PCA uses only source-fitted scaling and axes on the 500 most variable source rank features.

![Source-fitted PCA projection](figures/study_shift.png)

`subgroups.csv` gives primary source-OOF results by hospital and age band, and external results by age band, with class counts. These are exploratory small-sample summaries, not powered subgroup or fairness conclusions. One external study cannot estimate transport variability across future studies. Historical populations and biochemical labels limit relevance to current practice.

## Reproducibility and next scientific step

`results.json`, `predictions.csv`, `selected_probes.tsv`, `subgroups.csv`, `data_audit.json` and `fit_receipt.json` retain the numerical evidence. The plan is in `docs/analysis-plan.json`; source files and labels are checksum-bound. Raw CEL data were not reprocessed, and the full prior normalization pipelines were not independently recreated. The original deposited matrix may contain upstream cohort-normalization effects this project cannot undo.

A next study should use another independently sourced cohort with documented ER measurement, assess label harmonization, and validate a frozen decision rule prospectively. Any subsequent adjustment using this external study must treat it as development data and reserve a new external cohort. No clinical or regulatory deployment is supported by this analysis.

## Sources

- [GSE7390](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE7390), [Desmedt et al., PMID 17545524](https://pubmed.ncbi.nlm.nih.gov/17545524/).
- [GSE3494](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE3494), [Miller et al., PMID 16141321](https://pubmed.ncbi.nlm.nih.gov/16141321/).
- [ESR1 probe baseline context](https://pmc.ncbi.nlm.nih.gov/articles/PMC3192779/). The comparator is a newly source-fitted single-probe logistic model, not a reproduction of that paper's complete signature or published accuracy.
- [GEO availability and reuse disclaimer](https://www.ncbi.nlm.nih.gov/geo/info/disclaimer.html).
