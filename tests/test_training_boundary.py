"""Exercise the real orchestration twice; changing external labels must not change fitted bytes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from transferlab import analysis, data, report
from transferlab.data import Cohort


def test_external_label_poisoning_cannot_change_source_fit(tmp_path, monkeypatch):
    rng = np.random.default_rng(38)
    cols = ["205225_at"] + [f"p{i}" for i in range(11)]
    sx = pd.DataFrame(
        rng.normal(size=(40, 12)), columns=cols, index=[f"S{i}" for i in range(40)]
    )
    tx = pd.DataFrame(
        rng.normal(size=(30, 12)), columns=cols, index=[f"T{i}" for i in range(30)]
    )
    sy = np.tile([0, 1], 20)
    ty = np.tile([0, 1], 15)
    sx.iloc[:, 0] += sy * 2
    tx.iloc[:, 0] += ty * 2
    source = Cohort("source", sx, pd.DataFrame({"er": sy}, index=sx.index), [], [])
    target = Cohort("target", tx, pd.DataFrame({"er": ty}, index=tx.index), [], [])
    plan = json.loads(
        (Path(__file__).parents[1] / "docs/analysis-plan.json").read_text()
    )
    plan.update(
        feature_count=3, folds=2, bootstrap_replicates=2, permutation_replicates=1
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "docs/analysis-plan.json").write_text(json.dumps(plan))
    (tmp_path / "data/sources.json").write_text("[]")
    (tmp_path / "requirements.lock").write_text("fixture")
    monkeypatch.setattr(data, "fetch", lambda root: True)
    monkeypatch.setattr(data, "load", lambda root: (source, target))
    monkeypatch.setattr(report, "render", lambda *a: None)
    monkeypatch.setattr(analysis, "diagnostics", lambda *a: (np.zeros((70, 2)), {}))
    analysis.run(tmp_path, tmp_path / "first")
    target.meta["er"] = 1 - target.meta.er
    analysis.run(tmp_path, tmp_path / "second")
    a = json.loads((tmp_path / "first/fit_receipt.json").read_text())
    b = json.loads((tmp_path / "second/fit_receipt.json").read_text())
    assert a["model_artifact_sha256"] == b["model_artifact_sha256"]
    assert (tmp_path / "first/selected_probes.tsv").read_bytes() == (
        tmp_path / "second/selected_probes.tsv"
    ).read_bytes()
    assert (
        json.loads((tmp_path / "first/results.json").read_text())["metrics"]["external"]
        != json.loads((tmp_path / "second/results.json").read_text())["metrics"][
            "external"
        ]
    )
