import json

import numpy as np
import pandas as pd
import pytest

from transferlab.data import sha256
from transferlab.metrics import point
from transferlab.verify import verify


def evidence(tmp_path):
    rows = []
    metrics = {}
    for cohort, ids in [
        ("source_oof", ["S1", "S2", "S3", "S4"]),
        ("external", ["T1", "T2", "T3", "T4"]),
    ]:
        y = np.array([0, 0, 1, 1])
        p = np.array([0.2, 0.2, 0.8, 0.8])
        metrics[cohort] = {
            "example": {k: {"estimate": v} for k, v in point(y, p).items()}
        }
        rows.extend(
            {
                "cohort": cohort,
                "sample": i,
                "model": "example",
                "er": v,
                "probability": q,
            }
            for i, v, q in zip(ids, y, p)
        )
    pd.DataFrame(rows).to_csv(tmp_path / "predictions.csv", index=False)
    (tmp_path / "source_models.joblib").write_bytes(
        b"fixture; verifier does not execute pickles"
    )
    (tmp_path / "fit_receipt.json").write_text(
        json.dumps(
            {
                "model_artifact_sha256": sha256(tmp_path / "source_models.joblib"),
                "source_sample_ids": ["S1", "S2", "S3", "S4"],
            }
        )
    )
    (tmp_path / "results.json").write_text(
        json.dumps(
            {"metrics": metrics, "audit": {"source": {"n": 4}, "target": {"n": 4}}}
        )
    )


def test_independent_metric_verification_handles_ties(tmp_path):
    evidence(tmp_path)
    assert verify(tmp_path)["passed"]


@pytest.mark.parametrize("attack", ["metric", "duplicate", "artifact"])
def test_modified_evidence_rejected(tmp_path, attack):
    evidence(tmp_path)
    if attack == "metric":
        p = tmp_path / "results.json"
        r = json.loads(p.read_text())
        r["metrics"]["external"]["example"]["auroc"]["estimate"] = 0.9
        p.write_text(json.dumps(r))
    elif attack == "duplicate":
        p = tmp_path / "predictions.csv"
        r = pd.read_csv(p)
        r.loc[1, "sample"] = "S1"
        r.to_csv(p, index=False)
    else:
        (tmp_path / "source_models.joblib").write_bytes(b"changed")
    with pytest.raises(ValueError):
        verify(tmp_path)
