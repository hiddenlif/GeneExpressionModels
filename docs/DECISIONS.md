# Scientific decisions and boundaries

The initial protocol commit binds the selected studies, fixed models, thresholds and analysis rules before performance evaluation. This is internal provenance, not independent preregistration.

## Implementation clarifications

- A source-trained variance filter removes constant probes before selecting 200 features. This avoids undefined ANOVA statistics and does not use external data.
- The profile similarity screen computes Pearson correlation **after within-specimen ranks**, i.e. Spearman correlation across probes. This makes the near-duplicate screen insensitive to monotonic specimen-wide measurement scaling. It is an implementation clarification of the fixed similarity threshold, not proof of patient identity. The same 0.999 flag threshold applies within and between studies.
- ESR1 probe 205225_at was selected from published biological knowledge before evaluation, not by inspecting external performance. A multivariable model need not outperform this strong biological comparator.
- Missing Uppsala ER labels are excluded only from label-based analysis. The exclusion log identifies each sample and raw label. No expression-derived label imputation is used.
- Source folds are stratified by ER, not by hospital. The primary external test holds out an entire independent study. Source OOF estimates describe within-source interpolation and may share hospital effects; hospital summaries do not constitute leave-hospital-out validation.
- The 95% bootstrap intervals condition on observed class counts and fitted predictions. They do not propagate preprocessing uncertainty upstream of the deposited matrices, reference-label ambiguity, model retraining variability or selection of studies.
- Confidence-based abstention is a fixed research illustration. Better accuracy among selected samples may reflect easier case mix or miscalibration; it is not a validated safety mechanism.

## What would change the analysis claim

Using the external cohort to choose hyperparameters, fit a scaler, select a probability cutoff, recalibrate or choose the preferred representation would turn it into development data. This implementation does none of those things. A descriptive origin classifier deliberately uses both cohorts only after predictive outputs are frozen; it is kept separate from ER model fitting.

This work demonstrates a reproducible retrospective transport experiment. It does not establish that ER reference procedures are harmonized, that specimen identity is fully resolved across studies, that batch effects are the sole cause of differences, that a novel signature was discovered, or that any model is fit for patient care.
