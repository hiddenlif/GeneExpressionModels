# A frozen expression model retained discrimination but understated estrogen receptor positivity in a second external study

## Abstract

**Question.** Does a model trained on one public breast tumor series retain its ability to rank specimens by deposited estrogen receptor (ER) status in a second external series? Does its mean score track the proportion labeled positive?

**Design.** We reconstructed a frozen model from 198 source profiles and verified 1,780 historical predictions before scoring 286 deposited profiles from GSE2034. The primary measure was area under the receiver operating characteristic curve (AUROC) for a logistic model using ranks within each specimen. We kept three comparators, a threshold of 0.5 and a separate historical external study. Intervals use 2,000 paired within-study bootstrap draws.

**Results.** In GSE2034 the rank model achieved AUROC 0.912 (95% percentile interval 0.866–0.949). Its mean score was 0.653 against an observed positive fraction of 0.731. The difference was −0.078 (−0.114 to −0.041). At 0.5, 30 of 209 positives fell below threshold and 14 of 77 negatives met or exceeded it. The model using deposited values assigned 274 of 286 probabilities exactly zero or one. Its AUROC was 0.460 (0.417–0.505). The single-probe model assigned one to every record. These results distinguish reproducible ordering from reliable absolute scores under a change of study.

## Question and scope

The first external evaluation left two plausible readings. The deposited-scale model retained ordering on GSE3494 despite assigning every specimen a score below 0.5. A second series could show the same ordering with a shifted score scale, or the ordering itself could fail. We asked which features of the original result persisted when every model choice stayed fixed.

We evaluated agreement with a public repository annotation. The endpoint is the depositor's ER code. No survival outcome enters this analysis. The scores have no established role in individual care. We used existing non-identifying public tables. The extension is a retrospective software and statistical evaluation.

## Methods

### Design lock and data sources

The [extension protocol](docs/second-external.md) was frozen locally after checking eligibility, label counts and profile overlap and before computing any GSE2034 model score. The original [analysis plan](docs/analysis-plan.json) and [fit receipt](reports/reference/fit_receipt.json) constrain the model. The local lock records analysis intent. There was no independent registration. Knowledge of the first external results motivated this follow-up.

| Role | Public series | Profiles screened | Labeled analysis records | ER+ | ER− |
| --- | --- | ---: | ---: | ---: | ---: |
| Fit | [GSE7390](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE7390) | 198 | 198 | 134 | 64 |
| Historical external | [GSE3494](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE3494) | 251 | 247 | 213 | 34 |
| Second external | [GSE2034](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE2034) | 286 | 286 | 209 | 77 |

The source series came from the TRANSBIG validation study. The first external study used the Uppsala series. The new evaluation uses a public series of 286 node-negative cases originally assembled to investigate recurrence. The deposited summary distinguishes 180 relapse-free records and 106 records with distant relapse. Those groups differ from the ER endpoint analyzed here. [Desmedt et al.](https://pubmed.ncbi.nlm.nih.gov/17545524/) · [Miller et al.](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE3494) · [Wang et al.](https://pubmed.ncbi.nlm.nih.gov/15721472/)

### Endpoint and specimen checks

The GSE2034 series matrix contains the profiles. The patient table in the [GEO series text](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE2034&targ=self&form=text&view=full) contains the endpoint. We used the accession field with the depositor's original spelling, *GEO asscession number*. The matrix header matched its sample-accession metadata. A one-to-one key join aligned all 286 unique GSM identifiers with 286 unique PID values. We mapped ER+ to one and ER− to zero. All records had recognized codes. No record was excluded from the second evaluation. Four records without binary status in the original external series remained in the reuse screen and outside the historical score comparison.

All matrices reported GPL96 and shared exactly 22,283 distinct probe identifiers. We aligned the full universe by sorted identifier. No accession appeared in more than one study. We compared the ranks of all probes between each pair of profiles. The largest cross-series Spearman correlation was 0.9292 between the source and GSE2034, 0.9397 between the earlier external series and GSE2034 and 0.9423 between the two historical series. The largest within-series correlation was 0.9590. All fell below the fixed 0.999 stop threshold. Distinct accessions and a negative profile screen support record separation. The public identifiers cannot prove that every person is unique across studies.

### Regeneration and scoring boundary

The frozen source fit used five stratified folds for out-of-fold predictions. Within each fit the rank model converts each specimen's probe values to average ranks, subtracts 0.5, divides by 22,283 and applies the inverse normal distribution function. It removes constant columns, selects 200 probes by source-only ANOVA, standardizes with source statistics and fits L2 logistic regression with C = 0.1. The deposited-scale comparator skips the rank transform. The single-probe comparator uses the prespecified ESR1 probe with source standardization. The constant comparator returns the source positive fraction, 134/198.

We reconstructed the models using the archived source code and plan. The pipeline checked the source matrix and labels against the original receipt, regenerated the fold assignments, then compared four sets of 198 out-of-fold probabilities and four sets of 247 historical external probabilities. The maximum absolute discrepancy was 4.993 × 10⁻¹⁴ against a tolerance of 10⁻⁸. The joblib archive was hashed without deserialization. No GSE2034 outcome entered fitting, preprocessing, threshold choice or calibration. Every specimen was scored on its deposited scale or through its own rank transform, depending on the fixed model.

### Estimation

The primary AUROC is the fraction of positive-negative pairs ordered correctly, with half credit for ties. Average precision uses whole tied groups. Brier score is mean squared error of probabilities. The signed calibration gap is the mean predicted probability minus the observed positive fraction. We also binned scores at 0.2 increments. An interior boundary belongs to the higher bin. Scores at or above 0.5 count as positive. Balanced accuracy averages sensitivity and specificity.

Within each study, each of 2,000 draws resampled the original number of rows with replacement using a common index vector across models. NumPy generator seeds were 1729 for GSE2034 and 1730 for GSE3494. All reported summaries had 2,000 valid draws. Intervals are the 2.5th and 97.5th percentiles with linear interpolation. Paired comparisons subtract each comparator from the rank model on the same draw. The intervals condition on the source model and each study. They omit model training uncertainty and between-study variation. No adjustment for multiple comparisons was applied. We report the two studies separately.

## Results

### Discrimination and probability error

Numbers in parentheses are 95% bootstrap intervals. The constant comparator uses the source prevalence throughout. Each study's observed prevalence is also the average precision of a constant score.

| Study | Model | AUROC | Average precision | Brier score |
| --- | --- | --- | --- | --- |
| GSE2034 | Rank | 0.912 (0.866 to 0.949) | 0.959 (0.930 to 0.981) | 0.105 (0.081 to 0.131) |
| GSE2034 | Deposited | 0.460 (0.417 to 0.505) | 0.715 (0.659 to 0.770) | 0.367 (0.311 to 0.423) |
| GSE2034 | Single probe | 0.500 (0.500 to 0.500) | 0.731 (0.678 to 0.780) | 0.269 (0.220 to 0.322) |
| GSE2034 | Constant | 0.500 (0.500 to 0.500) | 0.731 (0.678 to 0.780) | 0.200 (0.182 to 0.218) |
| GSE3494 | Rank | 0.907 (0.848 to 0.952) | 0.983 (0.969 to 0.993) | 0.103 (0.077 to 0.132) |
| GSE3494 | Deposited | 0.902 (0.842 to 0.949) | 0.982 (0.967 to 0.993) | 0.844 (0.799 to 0.883) |
| GSE3494 | Single probe | 0.916 (0.841 to 0.968) | 0.982 (0.963 to 0.995) | 0.243 (0.224 to 0.264) |
| GSE3494 | Constant | 0.500 (0.500 to 0.500) | 0.862 (0.818 to 0.903) | 0.153 (0.139 to 0.169) |

The rank model yielded 286 distinct GSE2034 probabilities. In contrast, the deposited model yielded 14 unique values, including 34 exact zeros and 240 exact ones. Every single-probe probability was exactly one in the stored floating-point output. Consequently that comparator gave every positive-negative pair a tie. The single-probe comparison measures transport of the frozen score on the deposited scale. It cannot resolve how informative the underlying probe might be under a different transformation.

### Absolute score agreement

| Study | Model | Mean score | Positive fraction | Gap (95% interval) |
| --- | --- | ---: | ---: | --- |
| GSE2034 | Rank | 0.653 | 0.731 | −0.078 (−0.114 to −0.041) |
| GSE2034 | Deposited | 0.846 | 0.731 | 0.115 (0.049 to 0.182) |
| GSE2034 | Single probe | 1.000 | 0.731 | 0.269 (0.220 to 0.322) |
| GSE2034 | Constant | 0.677 | 0.731 | −0.054 (−0.103 to −0.002) |
| GSE3494 | Rank | 0.734 | 0.862 | −0.128 (−0.164 to −0.092) |
| GSE3494 | Deposited | 0.010 | 0.862 | −0.853 (−0.893 to −0.808) |
| GSE3494 | Single probe | 0.455 | 0.862 | −0.407 (−0.440 to −0.371) |
| GSE3494 | Constant | 0.677 | 0.862 | −0.186 (−0.226 to −0.141) |

Each fixed GSE2034 rank-model bin had more positive annotations than its average score suggested. In the middle bin, 19 of 23 records were positive despite an average score of 0.498. The small denominator limits interpretation of that particular gap.

| Rank score | Records | Mean score | Observed positives |
| --- | ---: | ---: | ---: |
| 0.0 to <0.2 | 58 | 0.071 | 8 / 58 |
| 0.2 to <0.4 | 21 | 0.309 | 10 / 21 |
| 0.4 to <0.6 | 23 | 0.498 | 19 / 23 |
| 0.6 to <0.8 | 32 | 0.719 | 26 / 32 |
| 0.8 through 1.0 | 152 | 0.933 | 146 / 152 |

### Fixed threshold consequences

At 0.5 the rank model misclassified 44 of 286 deposited records in GSE2034. The earlier external cohort had 35 errors in 247. These counts do not reflect the costs of errors or support a preferred operating threshold.

| Study | Model | TP | FN | TN | FP | Sensitivity | Specificity | Balanced accuracy (95% interval) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GSE2034 | Rank | 179 | 30 | 63 | 14 | 0.856 | 0.818 | 0.837 (0.785 to 0.886) |
| GSE2034 | Deposited | 173 | 36 | 8 | 69 | 0.828 | 0.104 | 0.466 (0.424 to 0.512) |
| GSE2034 | Single probe | 209 | 0 | 0 | 77 | 1.000 | 0.000 | 0.500 (0.500 to 0.500) |
| GSE2034 | Constant | 209 | 0 | 0 | 77 | 1.000 | 0.000 | 0.500 (0.500 to 0.500) |
| GSE3494 | Rank | 186 | 27 | 26 | 8 | 0.873 | 0.765 | 0.819 (0.740 to 0.892) |
| GSE3494 | Deposited | 0 | 213 | 34 | 0 | 0.000 | 1.000 | 0.500 (0.500 to 0.500) |
| GSE3494 | Single probe | 124 | 89 | 32 | 2 | 0.582 | 0.941 | 0.762 (0.696 to 0.809) |
| GSE3494 | Constant | 213 | 0 | 0 | 34 | 1.000 | 0.000 | 0.500 (0.500 to 0.500) |

For the GSE2034 rank model, sensitivity ranged from 0.806 to 0.902 and specificity from 0.729 to 0.901 across the central 95% of replicates. All additional rates and uncertainty summaries can be inspected in the [accession-level results](reports/extension/explorer.json).

### Paired comparisons

Differences are rank minus comparator. Positive AUROC and balanced accuracy differences favor the rank model. Negative Brier differences indicate smaller squared error. Gap differences retain their sign and compare average shifts in predicted score.

| Study | Comparator | Δ AUROC | Δ Brier | Δ gap | Δ balanced accuracy |
| --- | --- | --- | --- | --- | --- |
| GSE2034 | Deposited | 0.453 (0.394 to 0.505) | −0.262 (−0.320 to −0.204) | −0.193 (−0.255 to −0.132) | 0.371 (0.305 to 0.433) |
| GSE2034 | Single probe | 0.412 (0.366 to 0.449) | −0.164 (−0.218 to −0.108) | −0.347 (−0.390 to −0.305) | 0.337 (0.285 to 0.386) |
| GSE2034 | Constant | 0.412 (0.366 to 0.449) | −0.095 (−0.123 to −0.065) | −0.024 (−0.067 to 0.018) | 0.337 (0.285 to 0.386) |
| GSE3494 | Deposited | 0.004 (−0.007 to 0.015) | −0.741 (−0.788 to −0.685) | 0.725 (0.685 to 0.762) | 0.319 (0.240 to 0.392) |
| GSE3494 | Single probe | −0.009 (−0.040 to 0.023) | −0.140 (−0.161 to −0.117) | 0.279 (0.253 to 0.304) | 0.057 (−0.013 to 0.125) |
| GSE3494 | Constant | 0.407 (0.348 to 0.452) | −0.050 (−0.078 to −0.018) | 0.058 (0.018 to 0.096) | 0.319 (0.240 to 0.392) |

## Interpretation

Both external series yielded rank AUROCs near 0.91. The deposited model showed two different failure patterns. In the historical cohort it ordered many pairs correctly while placing all probabilities below 0.5. In the second study most probabilities rounded to either zero or one, with little ability to order positive records ahead of negatives. The threshold counts and the number of distinct probabilities explain why an AUROC from the first series could obscure that difference.

Ordering each specimen's probes removes sensitivity to strictly increasing specimen-wide changes of scale. It cannot remove all effects of preprocessing, ties, study composition or differences in receptor annotations. The comparison also changes which probes are selected under each transformation. The observed contrast cannot isolate one cause. The negative calibration gap in both series further limits conclusions about absolute predicted probabilities.

The studies use public retrospective cohorts with differing compositions. The endpoint is the submitted code, without centralized reassessment. The eligible class fractions differ across studies. Only 77 negative records contribute to second-study specificity. The public data cannot exclude all sample reuse. Two external studies provide limited information about the distribution of performance in another setting. The study selection and bootstrap intervals leave these uncertainties unresolved.

## Reproduction and data attribution

The [run guide](docs/second-external-reproduction.md) separates a dependency-free arithmetic audit from offline bootstrap verification and a full rerun using the [pinned public inputs](data/second-external.json). The [provenance receipt](reports/extension/provenance.json) records study checks, model replay errors, software versions, code hashes and random seeds. This package provides derived scores with public accessions and binary endpoint codes. Original matrices and patient tables remain at the GEO source.

The studies draw on data from the groups of Desmedt, Miller and Wang. The second study corresponds to [Wang et al., Lancet 2005, PMID 15721472](https://pubmed.ncbi.nlm.nih.gov/15721472/). Public repository labels define the endpoint throughout.
