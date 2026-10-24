"""Prespecified endpoints and conditional, class-stratified percentile intervals."""

import numpy as np
from sklearn.metrics import average_precision_score, log_loss, roc_auc_score


def point(y, p, confidence=0.8):
    y, p = np.asarray(y), np.asarray(p)
    if len(y) != len(p) or not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Invalid evaluation probabilities")
    if set(np.unique(y)) != {0, 1}:
        raise ValueError("Both classes required for evaluation")
    pred, accepted = p >= 0.5, np.maximum(p, 1 - p) >= confidence
    sensitivity, specificity = float(pred[y == 1].mean()), float((~pred[y == 0]).mean())
    return {
        "auroc": float(roc_auc_score(y, p)),
        "average_precision": float(average_precision_score(y, p)),
        "balanced_accuracy": (sensitivity + specificity) / 2,
        "sensitivity": sensitivity,
        "specificity": specificity,
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "coverage_at_0.8": float(accepted.mean()),
        "selective_accuracy_at_0.8": float((pred[accepted] == y[accepted]).mean())
        if accepted.any()
        else None,
    }


def stratified_indices(y, rng):
    return np.concatenate(
        [
            rng.choice(np.flatnonzero(y == v), np.sum(y == v), replace=True)
            for v in [0, 1]
        ]
    )


def summarize(y, p, plan):
    y = np.asarray(y)
    estimates = point(y, p, plan["abstention_confidence"])
    rng = np.random.default_rng(plan["seed"])
    draws = {k: [] for k in estimates}
    for _ in range(plan["bootstrap_replicates"]):
        ix = stratified_indices(y, rng)
        for k, v in point(y[ix], p[ix], plan["abstention_confidence"]).items():
            if v is not None:
                draws[k].append(v)
    result = {}
    for k, v in estimates.items():
        ci = (
            [float(z) for z in np.quantile(draws[k], [0.025, 0.975])]
            if draws[k]
            else [None, None]
        )
        result[k] = {"estimate": v, "ci95": ci, "valid_bootstraps": len(draws[k])}
    return result


def paired_auc_difference(y, p, q, plan):
    rng = np.random.default_rng(plan["seed"])
    draws = []
    for _ in range(plan["bootstrap_replicates"]):
        ix = stratified_indices(y, rng)
        draws.append(roc_auc_score(y[ix], p[ix]) - roc_auc_score(y[ix], q[ix]))
    return {
        "estimate": float(roc_auc_score(y, p) - roc_auc_score(y, q)),
        "ci95": np.quantile(draws, [0.025, 0.975]).tolist(),
    }
