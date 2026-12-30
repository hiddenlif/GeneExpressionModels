<h1>

**Live interactive report:** https://hiddenlif.github.io/GeneExpressionModels/

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/cover-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/cover-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/cover-dark.svg">
  <img src="docs/repository/cover.svg" width="100%" alt="Gene Expression Models: Cross-Study ER Prediction. Schematic. Two offset plot frames, one with filled marks and one with open marks. The same diagonal boundary crosses both, joined by thin guides.">
</picture>
</h1>

## Can a model rank samples well and still underestimate the positive fraction?

In a second external study, the frozen rank model reached **0.912 AUROC** on 286 specimens. Its mean score was 65.3%. The deposited positive fraction was 73.1%. At 0.50 it missed 30 of 209 positives. These are retrospective research results.

**[Read the paper](PAPER.pdf)** · [Text version](PAPER.md) · [Reader files](transfer/index.html) · [Changes](CHANGELOG.md)

**Try it offline.** Extract the full ZIP and open `transfer/index.html` in a browser. Change the threshold to see which counts move. Reset to 0.50 for the planned comparison. The two external cohorts stay separate.

**Verify the result.** From the extracted folder, run `python -I scripts/check_second.py`.

[Study plan](docs/second-external.md) · [Reproduction](docs/second-external-reproduction.md) · [Source record](data/second-external.json)

## Original training and first external study

<p align="center"><a href="reports/reference/FINDINGS.md"><b>Findings</b></a> · <a href="docs/DESIGN.md"><b>Design</b></a> · <a href="#reproduce-with-docker"><b>Run</b></a> · <a href="data/README.md"><b>Data</b></a></p>

**Does a prediction threshold transfer between studies?** The first analysis used GSE7390 for training and GSE3494 for external evaluation.

<picture>
  <source media="(max-width: 560px) and (prefers-color-scheme: dark)" srcset="docs/repository/guide-phone-dark.svg">
  <source media="(max-width: 560px)" srcset="docs/repository/guide-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/repository/guide-dark.svg">
  <img src="docs/repository/guide.svg" width="100%" alt="External validation of the deposited-scale model. AUROC 0.902. At a threshold of 0.5, zero of 247 specimens were called ER-positive.">
</picture>

[Scientific decisions](docs/DECISIONS.md) · [Validation evidence](docs/VALIDATION.md)

## High AUROC, zero positive predictions

The deposited-scale model ranked specimens well but put every predicted probability below the frozen threshold. Its Brier score was 0.844. The rank model scored 0.103 on the same measure (lower is better).

![Two panels. Left: external AUROC, balanced accuracy and Brier score for the rank, deposited-scale and ESR1-only models. Right: predicted ER-positive probabilities against the frozen 0.5 threshold, with every deposited-scale prediction below it.](reports/reference/figures/transfer_failure.png)

The paired external AUROC difference between the rank and ESR1-only models was −0.009 (rank minus ESR1). The 95% interval [−0.040, 0.023] includes zero, so the data do not establish a ranking.

[Findings](reports/reference/FINDINGS.md) and [specimen-level predictions](reports/reference/predictions.csv). The 247 rows behind the 0 of 247 count have `cohort` = `external` and `model` = `deposited_logistic`.

## Experiment

Develop on **GSE7390 / TRANSBIG**, hold out **GSE3494 / Uppsala** as an entire external study. Use 198 development and 247 labelled external specimens on the same 22,283-probe GPL96 platform. Four target records with uncertain ER labels are explicitly excluded. Labels come from the original GEO metadata and series-level clinical tables, joined by exact specimen/patient IDs.

Four fixed models compare source-prevalence, literature-motivated ESR1-only prediction, deposited-scale multivariable prediction and specimen-local rank-normalized prediction. Training-only feature selection and scaling are repeated inside each source CV fold. The external cohort is never used to tune, select, normalize or calibrate the ER predictors. All specified comparisons are reported, including failure.

This is retrospective prediction of depositor-coded ER status, not a clinical assay, survival analysis, novel biomarker discovery or a demonstration of analytical equivalence. Reference-label procedures and cohort selection differ. Those limits are part of the findings.

## Reproduce with Docker

```sh
docker compose build
docker compose run --rm lab python -m pytest -q
docker compose run --rm lab
docker compose run --rm lab python -m transferlab.verify artifacts/run
```

The first analysis run downloads about 66 MiB of public files and validates pinned SHA-256 values. Named volumes retain raw data and analysis results; subsequent runs verify and reuse the cache. No credentials are needed for GEO. The image runs as UID 10001 with one BLAS thread. Dependencies are hash-locked; the Python base is pinned by manifest digest.

Export the generated results to the host without changing directory permissions:

```sh
docker compose run --rm -T lab tar -C /lab/artifacts -czf - run > transferability-results.tar.gz
```

The archive includes the findings, PNG figures, specimen-level predictions, model artifact, selected probe coefficients, subgroup counts, data audit and source-fit receipt. To remove the project containers and networks, use `docker compose down`; add `--volumes` only if you intend to remove the cached source and generated results.

## Local Python

Python 3.12+ is supported; the validated container uses Python 3.13.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
PYTHONPATH=src .venv/bin/python -m pytest -q
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src .venv/bin/python -m transferlab run --output artifacts/run
PYTHONPATH=src .venv/bin/python -m transferlab.verify artifacts/run
```

The fixed plan is in `docs/analysis-plan.json`, with an initial Git protocol commit preceding model fitting. It is internal provenance, not independent preregistration. No minimum model accuracy is required for the project to report results.

## What to inspect

| Engineering or scientific concern | Implementation and evidence |
|---|---|
| Reproducible source acquisition | `data/sources.json`, strict hash verification and ID-based joins in `data.py` |
| Leakage prevention | Specimen-local rank transform; pipeline-contained variance filtering, supervised feature selection and scaling |
| External evaluation | Whole-study holdout, fixed threshold, AUROC, balanced accuracy, sensitivity/specificity, probability scores and conditional confidence intervals |
| Scientific controls | ESR1-only baseline, prevalence baseline, full-pipeline source-label permutations and near-duplicate profile screening |
| Verification | Independent rank-sum AUROC and direct confusion/Brier checks from saved predictions; tampered-evidence tests |
| Traceability | Source/label hashes, feature and specimen hashes, fold IDs, fitted-artifact hash, code/dependency hashes and exclusions |
| Container behavior | Digest-pinned multi-stage Docker build, non-root runtime, cached named volumes and network-free unit tests |

```mermaid
flowchart LR
  GEO[Checksum-bound GEO files] --> Parse[Strict expression and clinical-ID joins]
  Parse --> Source[Development study]
  Parse --> External[External study]
  Source --> CV[Source-only fold pipelines]
  Source --> Frozen[Final frozen source models]
  Frozen --> Receipt[Fit receipt and artifact hash]
  Frozen --> Predict[External predictions]
  External --> Predict
  Predict --> Evaluate[Prespecified metrics and uncertainty]
  CV --> Evaluate
  Evaluate --> Verify[Independent saved-output checks]
  Verify --> Report[Findings, plots and limitations]
```

## Project layout

- `src/transferlab/data.py`: acquisition, parsing, phenotype alignment and exclusions.
- `model.py`: feature contracts, single-specimen transforms and source fitting.
- `audit.py`: data summaries and sample-profile similarity.
- `metrics.py`: outcome measures and bootstrap comparisons.
- `analysis.py`: ordered execution, frozen-source receipt and negative controls.
- `report.py`: figures and findings generated from calculated results.
- `verify.py`: numerical reconciliation of saved outputs without loading model pickles.
- `tests/`: strict-input, leakage-canary, invariance, metric and evidence-tampering checks.
- `reports/reference/`: committed outputs from the validated Docker execution. Raw downloads are not committed.

## Interpretation and reuse

One external cohort cannot establish robustness across all laboratories, populations, platforms or reference assays. Neither high AUROC nor confidence-based abstention establishes clinical utility. The findings distinguish numerical results from mechanistic explanations that remain untested.

Code is MIT-licensed. Public source data retain their original provenance and terms; the code license does not relicense GEO records. No employer, client or restricted-access data are included.
