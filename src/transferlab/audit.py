"""Data quality and profile-similarity checks, separate from endpoint prediction."""

import hashlib

import numpy as np
from scipy.stats import rankdata


def profile_similarity(source, target):
    def unit(X):
        z = rankdata(X.to_numpy(), axis=1)
        z -= z.mean(axis=1, keepdims=True)
        norms = np.linalg.norm(z, axis=1, keepdims=True)
        if (norms == 0).any():
            raise ValueError("Constant specimen profile")
        return z / norms

    a, b = unit(source), unit(target)
    cross = a @ b.T
    i, j = np.unravel_index(np.argmax(cross), cross.shape)

    def within(z):
        v = z @ z.T
        np.fill_diagonal(v, -np.inf)
        return float(v.max())

    return {
        "metric": "Pearson correlation of within-specimen probe ranks (Spearman across probes)",
        "maximum_cross_study": float(cross[i, j]),
        "nearest_source": source.index[i],
        "nearest_target": target.index[j],
        "maximum_within_source": within(a),
        "maximum_within_target": within(b),
        "cross_study_flags": int(np.sum(cross >= 0.999)),
        "threshold": 0.999,
        "limitation": "A negative similarity screen does not establish patient identity or exclude all reused specimens.",
    }


def cohort_summary(cohort):
    return {
        "accession": cohort.accession,
        "n": len(cohort.X),
        "probes": cohort.X.shape[1],
        "er_positive": int(cohort.meta.er.sum()),
        "er_negative": int((cohort.meta.er == 0).sum()),
        "excluded": cohort.exclusions,
        "value_quantiles": np.quantile(
            cohort.X.to_numpy(), [0, 0.01, 0.5, 0.99, 1]
        ).tolist(),
        "specimen_sha256": hashlib.sha256(
            "\n".join(cohort.X.index).encode()
        ).hexdigest(),
        "feature_sha256": hashlib.sha256(
            "\n".join(cohort.X.columns).encode()
        ).hexdigest(),
        "unique_processing_statements": sorted(
            {v for row in cohort.processing for v in row}
        ),
    }
