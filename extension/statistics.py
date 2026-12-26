"""Paired ordinary bootstrap on immutable accession-level predictions."""

import numpy as np
from scipy.stats import rankdata

MODELS = ("rank_logistic", "deposited_logistic", "esr1_logistic", "source_prevalence")
CONTRASTS = ("auc", "brier", "gap", "balanced_accuracy")
SEEDS = {"GSE2034": 1729, "GSE3494": 1730}


def metrics(y, p):
    """Rows are the original study followed by shared bootstrap draws."""
    pos = y.sum(axis=1)
    n = y.shape[1]
    neg = n - pos
    calls = p >= 0.5
    tp = (calls * y).sum(axis=1)
    fp = calls.sum(axis=1) - tp
    ranks = rankdata(p, axis=1, method="average")
    # Descending groups include all ties at the same boundary for average precision.
    order = np.argsort(-p, axis=1)
    labels = np.take_along_axis(y, order, axis=1)
    scores = np.take_along_axis(p, order, axis=1)
    boundary = np.ones_like(labels, dtype=bool)
    boundary[:, :-1] = scores[:, 1:] != scores[:, :-1]
    cumulative = labels.cumsum(axis=1)
    last = np.maximum.accumulate(np.where(boundary, cumulative, 0), axis=1)
    gains = np.diff(last, axis=1, prepend=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        sensitivity = tp / pos
        specificity = (neg - fp) / neg
        return {
            "auc": ((ranks * y).sum(axis=1) - pos * (pos + 1) / 2) / (pos * neg),
            "average_precision": (gains * cumulative / np.arange(1, n + 1)).sum(axis=1)
            / pos,
            "brier": ((p - y) ** 2).mean(axis=1),
            "gap": p.mean(axis=1) - pos / n,
            "mean": p.mean(axis=1),
            "prevalence": pos / n,
            "accuracy": (tp + neg - fp) / n,
            "sensitivity": sensitivity,
            "specificity": specificity,
            "balanced_accuracy": (sensitivity + specificity) / 2,
            "fp_fraction": fp / n,
            "fn_fraction": (pos - tp) / n,
        }


def interval(series):
    draws = series[1:]
    draws = draws[np.isfinite(draws)]
    if not len(draws) or not np.isfinite(series[0]):
        raise ValueError("No estimable interval")
    low, high = np.quantile(draws, [0.025, 0.975], method="linear")
    return {
        "value": float(series[0]),
        "low": float(low),
        "high": float(high),
        "valid": len(draws),
    }


def cells(y, p):
    label = np.searchsorted([0.2, 0.4, 0.6, 0.8], p, side="right")
    bins = []
    for i in range(5):
        inside = label == i
        count = int(inside.sum())
        bins.append(
            {
                "lower": i / 5,
                "upper": (i + 1) / 5,
                "n": count,
                "observed": float(y[inside].mean()) if count else None,
                "mean": float(p[inside].mean()) if count else None,
            }
        )
    called = p >= 0.5
    counts = {
        key: int(((y == a) & (called == b)).sum())
        for key, a, b in (("tn", 0, 0), ("fp", 0, 1), ("fn", 1, 0), ("tp", 1, 1))
    }
    return counts, bins


def summarize(accession, records, replicates=2000):
    n = len(records)
    ids = [r["sample"] for r in records]
    if len(set(ids)) != n or any(r["er"] not in (0, 1) for r in records):
        raise ValueError("Duplicate accession or invalid status")
    y = np.array([r["er"] for r in records], dtype=np.int64)
    rng = np.random.default_rng(SEEDS[accession])
    idx = np.vstack([np.arange(n), rng.integers(0, n, (replicates, n))])
    study = {
        "accession": accession,
        "records": records,
        "models": {},
        "comparisons": {},
    }
    scores = {}
    for name in MODELS:
        p = np.array([r[name] for r in records], dtype=float)
        if not np.all((p >= 0) & (p <= 1)):
            raise ValueError("Probability outside [0,1]")
        scores[name] = metrics(y[idx], p[idx])
        counts, bins = cells(y, p)
        study["models"][name] = {
            "metrics": {k: interval(v) for k, v in scores[name].items()},
            "counts": counts,
            "bins": bins,
        }
    for name in MODELS[1:]:
        study["comparisons"][name] = {
            k: interval(scores[MODELS[0]][k] - scores[name][k]) for k in CONTRASTS
        }
    return study
