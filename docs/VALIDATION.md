# Validation evidence

## Executed locally

- Python test suite: **28 passed**.
- Non-root Docker image test suite with network disabled: **28 passed**.
- Complete public-data analysis executed locally and in Docker, including source OOF fitting, frozen final estimators, external scoring, 2,000 class-stratified bootstrap replicates per evaluation/model, 49 full-pipeline source-label permutations and descriptive shift diagnostics.
- A final Docker run used the finalized reporting/receipt code and reused checksum-verified cached inputs. Its complete outputs are committed in `reports/reference`.
- Independent saved-output verifier: **72 metric checks passed**, covering 198 source and 247 external specimens. AUROC is independently checked through a rank-sum calculation; sensitivity, specificity, balanced accuracy and Brier score are independently reconstructed from prediction rows. Other measures are reconciled using the metric implementation.
- Maximum absolute difference across all local/container reported metric estimates, interval endpoints and bootstrap counts: **3.268496584496461e-13**. Cross-platform bitwise model-artifact equality is not required.
- Every source-code SHA-256 and the dependency-lock SHA-256 in the final fit receipt match the included files. Reference output file hashes are in `reports/reference/SHA256SUMS.json`.
- Figures were visually inspected for labeling, units and visibility of the external threshold failure.

Validated local image ID: `sha256:c0e35e24de8639f55bef01afb90e14e7c8acb195c0c32ba9f896f4eddd646a44`, Linux arm64, runtime user `scientist` (UID 10001). The base manifest digest and all dependency hashes are pinned. The hosted CI separately builds for its own runner architecture and reruns the analysis; a local receipt is not a claim that CI has passed.

## Tests that challenge plausible failures

- Shuffling clinical-table and mapping rows preserves exact ID-based labels; duplicate keys, missing mappings, unexpected codes and repeated target patients are rejected.
- Duplicate probes/specimens, nonfinite expression and wrong platforms fail closed.
- Cached-file corruption is rejected rather than silently reused.
- Strictly increasing specimen-wide transforms preserve rank-model inputs. Processing a specimen alone gives the same representation as processing it alongside other specimens.
- Missing or reordered expression features are rejected. Prediction does not refit training scalers or selectors.
- A synthetic random-label leakage canary distinguishes invalid global feature selection from honest OOF selection. Synthetic data are used only for unit tests, never the reported cohort analysis.
- The real orchestration is rerun with every external label inverted. Fitted model bytes and selected probes stay identical while external evaluation changes.
- Known confusion/Brier cases, ties, undefined selective accuracy and reproducible bootstrap comparisons have direct checks.
- Altered numerical claims, duplicated prediction rows and modified fitted-artifact bytes are rejected by the output verifier.

Matplotlib emits dependency deprecation warnings under the pinned environment; tests still pass. The warnings are visible in test output and are not evidence of model correctness or a failed scientific check.

## Scope

These checks validate the stated software experiment and its reconstruction of released data. They do not validate original clinical reference procedures, eliminate every risk of specimen reuse, independently recreate raw CEL processing, establish clinical utility, or qualify a GMP workflow. Confidence intervals condition on the fitted predictions and observed class proportions, not the full process of choosing studies and retraining models.
