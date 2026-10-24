"""Generate figures and an evidence-bound findings report from calculated results."""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_curve

LABELS = {
    "rank_logistic": "Within-sample rank + logistic",
    "deposited_logistic": "Deposited scale + logistic",
    "esr1_logistic": "ESR1-only logistic",
    "source_prevalence": "Source-prevalence baseline",
}


def cell(v):
    e = v["estimate"]
    lo, hi = v["ci95"]
    return "Not estimable" if e is None else f"{e:.3f} [{lo:.3f}, {hi:.3f}]"


def render(result, predictions, coordinates, out):
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 130,
        }
    )
    figures = out / "figures"
    figures.mkdir(exist_ok=True)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, cohort, title in zip(
        axs,
        ["source_oof", "external"],
        ["Source: out-of-fold predictions", "External: untouched study"],
    ):
        for name, label in LABELS.items():
            sub = predictions[
                (predictions.cohort == cohort) & (predictions.model == name)
            ]
            fpr, tpr, _ = roc_curve(sub.er, sub.probability)
            ax.plot(
                fpr,
                tpr,
                label=f"{label} ({result['metrics'][cohort][name]['auroc']['estimate']:.3f})",
            )
        ax.plot([0, 1], [0, 1], ":", color="gray")
        ax.set(xlabel="False positive rate", ylabel="True positive rate", title=title)
        ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(figures / "roc.png")
    plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
    for cohort, color in [("source_oof", "#2a6478"), ("external", "#ad6334")]:
        sub = predictions[
            (predictions.cohort == cohort) & (predictions.model == "rank_logistic")
        ]
        true, pred = calibration_curve(
            sub.er, sub.probability, n_bins=5, strategy="uniform"
        )
        axs[0].plot(pred, true, "o-", color=color, label=cohort)
        axs[1].hist(
            sub.probability,
            bins=np.linspace(0, 1, 11),
            alpha=0.45,
            color=color,
            label=cohort,
        )
    axs[0].plot([0, 1], [0, 1], ":", color="gray")
    axs[0].set(
        xlabel="Mean predicted probability",
        ylabel="Observed ER-positive fraction",
        title="Primary-model calibration (descriptive bins)",
    )
    axs[0].legend()
    axs[1].set(
        xlabel="Predicted ER-positive probability",
        ylabel="Specimens",
        title="Primary-model score distributions",
    )
    axs[1].legend()
    fig.tight_layout()
    fig.savefig(figures / "calibration.png")
    plt.close(fig)
    n = result["audit"]["source"]["n"]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.scatter(coordinates[:n, 0], coordinates[:n, 1], s=15, alpha=0.6, label="Source")
    ax.scatter(
        coordinates[n:, 0], coordinates[n:, 1], s=15, alpha=0.6, label="External"
    )
    ax.set(
        xlabel="PC1",
        ylabel="PC2",
        title="Source-fitted PCA basis: rank-normalized profiles",
    )
    ax.legend()
    fig.tight_layout()
    fig.savefig(figures / "study_shift.png")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(result["negative_control"]["permuted_oof_auroc"], bins=12, color="#799997")
    ax.axvline(
        result["negative_control"]["observed_source_oof_auroc"],
        color="#ad6334",
        label="Observed source OOF",
    )
    ax.set(
        xlabel="Source out-of-fold AUROC",
        ylabel="Permutations",
        title="Full-pipeline source-label negative control",
    )
    ax.legend()
    fig.tight_layout()
    fig.savefig(figures / "negative_control.png")
    plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
    names = ["rank_logistic", "deposited_logistic", "esr1_logistic"]
    x = np.arange(3)
    for shift, key, label in [
        (-0.25, "auroc", "AUROC"),
        (0, "balanced_accuracy", "Balanced accuracy"),
        (0.25, "brier", "Brier (lower is better)"),
    ]:
        axs[0].bar(
            x + shift,
            [result["metrics"]["external"][n][key]["estimate"] for n in names],
            0.25,
            label=label,
        )
    axs[0].set_xticks(x, ["Rank", "Deposited", "ESR1"])
    axs[0].set(title="External discrimination versus probability quality", ylim=(0, 1))
    axs[0].legend(fontsize=8)
    for name in names:
        sub = predictions[
            (predictions.cohort == "external") & (predictions.model == name)
        ]
        axs[1].hist(
            sub.probability,
            bins=np.linspace(0, 1, 16),
            histtype="step",
            linewidth=2,
            label=LABELS[name],
        )
    axs[1].axvline(0.5, color="gray", linestyle=":")
    axs[1].set(
        xlabel="ER-positive probability",
        ylabel="Specimens",
        title="Frozen 0.5 threshold, no target recalibration",
    )
    axs[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(figures / "transfer_failure.png")
    plt.close(fig)
    a = result["audit"]
    m = result["metrics"]
    cmp = result["external_rank_minus_esr1_auroc"]
    s = m["source_oof"]["rank_logistic"]
    t = m["external"]["rank_logistic"]
    rows = []
    for name, label in LABELS.items():
        for cohort in ["source_oof", "external"]:
            v = m[cohort][name]
            rows.append(
                "| "
                + " | ".join(
                    [
                        label,
                        cohort,
                        cell(v["auroc"]),
                        cell(v["balanced_accuracy"]),
                        cell(v["brier"]),
                    ]
                )
                + " |"
            )
    transfer = "lower" if t["auroc"]["estimate"] < s["auroc"]["estimate"] else "higher"
    baseline = "exceeds" if cmp["estimate"] > 0 else "does not exceed"
    deposited = m["external"]["deposited_logistic"]
    external_deposited = predictions[
        (predictions.cohort == "external") & (predictions.model == "deposited_logistic")
    ]
    positive_predictions = int((external_deposited.probability >= 0.5).sum())
    text = f"""# Findings: cross-study ER prediction

**The most consequential result is a threshold-transfer failure that AUROC alone misses.** The deposited-scale model has external AUROC {deposited["auroc"]["estimate"]:.3f}, yet balanced accuracy is {deposited["balanced_accuracy"]["estimate"]:.3f}, Brier score is {deposited["brier"]["estimate"]:.3f}, and it predicts {positive_predictions} of {a["target"]["n"]} specimens as ER positive at the frozen 0.5 threshold. The rank model has balanced accuracy {t["balanced_accuracy"]["estimate"]:.3f} and Brier {t["brier"]["estimate"]:.3f}. These are prespecified model comparisons, not target-tuned repairs.

![Discrimination versus actionable probability transfer](figures/transfer_failure.png)

The primary model has external AUROC **{cell(t["auroc"])}**, versus source out-of-fold AUROC **{cell(s["auroc"])}**. External discrimination is numerically {transfer}; the two estimates concern different populations and training-set sizes. This is not a paired statistical test of an AUROC drop.

The rank model {baseline} the ESR1-only comparator on external point-estimate AUROC. The paired external AUROC difference (rank minus ESR1) is **{cmp["estimate"]:.3f} [{cmp["ci95"][0]:.3f}, {cmp["ci95"][1]:.3f}]**. Do not claim superiority when this interval includes zero. All four prespecified models are reported.

## Data and endpoint

- Development: GSE7390 / GPL96, {a["source"]["n"]} specimens ({a["source"]["er_positive"]} ER-positive, {a["source"]["er_negative"]} ER-negative).
- External: GSE3494 / GPL96, {a["target"]["n"]} labelled specimens ({a["target"]["er_positive"]} ER-positive, {a["target"]["er_negative"]} ER-negative).
- Excluded: {len(a["target"]["excluded"])} target specimens with explicitly uncertain ER labels. Exact accession/reason list: `data_audit.json`.
- Exact feature alignment: {a["source"]["probes"]:,} Affymetrix probe IDs. These are probes, not distinct genes.
- Target ER-positive prevalence is {a["target"]["er_positive"] / a["target"]["n"]:.1%}, versus {a["source"]["er_positive"] / a["source"]["n"]:.1%} in development. Accuracy and precision alone can obscure performance on the smaller ER-negative group.

This predicts depositor-coded ER status. Uppsala describes a biochemical reference assay; a shared threshold/reference procedure across studies has not been established. It does not predict survival or treatment benefit and does not validate a clinical assay.

## Prespecified performance

All intervals below are 95% class-stratified specimen-bootstrap percentile intervals, conditional on the observed class proportions, fixed predictions and fitted models. Source OOF intervals also ignore variation from retraining overlapping CV folds. They are descriptive uncertainty summaries, not complete model-development uncertainty.

| Model | Evaluation | AUROC [95% CI] | Balanced accuracy [95% CI] | Brier score [95% CI] |
|---|---|---|---|---|
{chr(10).join(rows)}

![ROC curves](figures/roc.png)

Primary external sensitivity is {cell(t["sensitivity"])}; specificity is {cell(t["specificity"])}. Brier score and log loss evaluate probability quality separately from ranking. A strong AUROC does not guarantee useful calibration or a transferable 0.5 decision threshold. No target recalibration was performed.

![Calibration and probabilities](figures/calibration.png)

## Consequential checks

- Every source fold fits its own variance filter, supervised selector, scaler and classifier. Target labels never enter fitting, feature selection, threshold setting or calibration. The prior fit artifact is bound by SHA-256 in `fit_receipt.json`.
- Primary transformation ranks probes within each specimen and maps ranks to normal scores. It does not estimate target-cohort statistics. This provides invariance to strictly increasing specimen-wide transformations but may lose informative absolute expression differences.
- Maximum cross-study rank-profile correlation: {a["profile_similarity"]["maximum_cross_study"]:.6f}; flags at the prespecified 0.999 threshold: {a["profile_similarity"]["cross_study_flags"]}. Near-duplicate screening cannot certify patient non-overlap or rule out all specimen reuse.
- Full-pipeline source-label permutation control: {len(result["negative_control"]["permuted_oof_auroc"])} draws; Monte Carlo p = {result["negative_control"]["monte_carlo_p"]:.3f}, with minimum attainable p = 1/50. This checks source association and obvious leakage; it does not demonstrate transport or clinical utility.
- At the fixed confidence cutoff 0.8, primary external coverage is {cell(t["coverage_at_0.8"])}; accuracy among accepted predictions is {cell(t["selective_accuracy_at_0.8"])}. This is a research abstention illustration, not a clinical decision policy. It is not optimized on target outcomes.

![Negative control](figures/negative_control.png)

## Study shift and heterogeneity

The exploratory study-origin classifier has OOF AUROC {result["shift"]["study_origin_oof_auroc"]:.3f}. It uses both studies for a distinct descriptive diagnostic after the primary predictions are frozen. Biological case mix, ER prevalence and technical handling can all contribute; this is not proof of an isolated batch effect. PCA uses only source-fitted scaling and axes on the 500 most variable source rank features.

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
"""
    (out / "FINDINGS.md").write_text(text)
