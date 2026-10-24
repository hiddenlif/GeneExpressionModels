"""Recompute report metrics from saved specimen-level predictions."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from .data import sha256
from .metrics import point


def verify(path):
    path = Path(path)
    result = json.loads((path / "results.json").read_text())
    pred = pd.read_csv(path / "predictions.csv")
    checks = 0
    for cohort, models in result["metrics"].items():
        expected_n = result["audit"]["source" if cohort == "source_oof" else "target"][
            "n"
        ]
        for name, reported in models.items():
            rows = pred[(pred.cohort == cohort) & (pred.model == name)]
            if len(rows) != expected_n or rows["sample"].duplicated().any():
                raise ValueError("Missing or duplicate specimen predictions")
            y, p = rows.er.to_numpy(), rows.probability.to_numpy()
            independent = point(y, p)
            # Independent rank-sum AUROC and direct confusion/Brier calculations.
            n1, n0 = int(y.sum()), int((y == 0).sum())
            independent["auroc"] = float(
                (rankdata(p)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
            )
            sensitivity = float(np.sum((p >= 0.5) & (y == 1)) / n1)
            specificity = float(np.sum((p < 0.5) & (y == 0)) / n0)
            independent.update(
                sensitivity=sensitivity,
                specificity=specificity,
                balanced_accuracy=(sensitivity + specificity) / 2,
                brier=float(np.dot(p - y, p - y) / len(y)),
            )
            for key, value in independent.items():
                actual = reported[key]["estimate"]
                if value is None:
                    if actual is not None:
                        raise ValueError("Undefined result reported as a number")
                elif not np.isclose(value, actual, atol=1e-12):
                    raise ValueError(f"Metric mismatch: {cohort}/{name}/{key}")
                checks += 1
    receipt = json.loads((path / "fit_receipt.json").read_text())
    if sha256(path / "source_models.joblib") != receipt["model_artifact_sha256"]:
        raise ValueError("Model artifact hash mismatch")
    source_ids = set(pred.loc[pred.cohort == "source_oof", "sample"])
    target_ids = set(pred.loc[pred.cohort == "external", "sample"])
    if source_ids & target_ids:
        raise ValueError("Specimen overlap")
    if source_ids != set(receipt["source_sample_ids"]):
        raise ValueError("Fit receipt and prediction specimens disagree")
    return {
        "metric_checks": checks,
        "passed": True,
        "source_specimens": len(source_ids),
        "external_specimens": len(target_ids),
    }


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1]), indent=2))
