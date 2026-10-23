# Analysis contract

The machine-readable [analysis plan](analysis-plan.json) is committed after reviewing data availability and metadata, before any model fitting or performance evaluation. It is an internal analysis lock, not independent preregistration. No target-performance result was available when selecting this protocol.

The biological question is whether a fixed expression-based predictor of depositor-coded ER status transports from TRANSBIG to the Uppsala cohort. These are public historical human tumor cohorts, not simulated laboratory records. This is cross-study model transport on one array platform, not validation of a flow-cytometry method or cross-platform analytical equivalence.

Initial availability screening considered GSE2034. Its matrix does not directly contain the desired ER labels; it is not included in this experiment. No model was fit to that candidate. GSE7390 provides `er: 0/1` in sample characteristics; GSE3494 provides `ER status` and exact sample-to-patient mapping in its series-level clinical tables. Missing or ambiguous labels are never inferred from expression.

The Uppsala record says ER was determined by biochemical assay. The source uses depositor-coded binary ER metadata; this project does not establish matched clinical thresholds or measurement procedures. A performance difference can reflect population, handling, expression preprocessing or reference-label differences. It cannot be attributed to a single technical cause.

Preprocessing comparisons are specified in advance. Primary rank normalization is computed independently within each specimen, preserving relative transcript ranks and avoiding target-cohort fitting. It can discard useful quantitative information and is not guaranteed to win. The deposited-scale comparator uses the released processed measurements directly. This project does not reprocess raw CEL files, apply ComBat, fit target scaling or pool-normalize cohorts.

All supervised feature selection and standardization stay inside source CV folds. Models are deliberately fixed, so nested hyperparameter search is unnecessary. A final model sees all labelled source subjects and no target labels. Model artifacts and a fit receipt are written before external labels are evaluated. The target's labels are used only for prespecified evaluation and descriptive subgroups.
