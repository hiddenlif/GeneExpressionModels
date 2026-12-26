import json
from copy import deepcopy

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from extension import replay
from extension.__main__ import SAVED, pair_auc, verify
from extension.statistics import MODELS, cells, metrics, summarize


def test_saved_output_and_historical_anchor():
    verify(SAVED)
    archive = replay.reference()
    external = archive[archive.cohort == "external"].set_index(["sample", "model"])
    for row in json.loads((SAVED / "explorer.json").read_text())["studies"][1][
        "records"
    ]:
        for model in MODELS:
            anchor = external.loc[row["sample"], model]
            assert row[model] == anchor.probability
            assert row["er"] == anchor.er


def test_reference_scores_detect_damage(tmp_path):
    for name in ("explorer.json", "provenance.json", "SHA256SUMS.json"):
        (tmp_path / name).write_bytes((SAVED / name).read_bytes())
    payload = json.loads((tmp_path / "explorer.json").read_text())
    payload["studies"][0]["records"][0]["rank_logistic"] = 0.5
    (tmp_path / "explorer.json").write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="digest"):
        verify(tmp_path)


def labels():
    return pd.DataFrame(
        {"PID": ["B", "A"], replay.KEY: ["GSM2", "GSM1"], "ER Status": ["ER-", "ER+"]}
    )


def test_order_is_by_key():
    assert replay.align(labels(), pd.Index(["GSM1", "GSM2"])).tolist() == [1, 0]


@pytest.mark.parametrize(
    "field,bad",
    [
        ("PID", "A"),
        ("PID", ""),
        (replay.KEY, "GSM1"),
        (replay.KEY, "GSM9"),
        ("ER Status", "positive"),
    ],
)
def test_adversarial_joins(field, bad):
    invalid = labels()
    invalid.loc[0, field] = bad
    with pytest.raises(ValueError):
        replay.align(invalid, pd.Index(["GSM1", "GSM2"]))


def test_refuse_invalid_study_and_duplicate_profiles():
    x = pd.DataFrame(np.tile(np.arange(22283), (2, 1)), index=["GSM1", "GSM2"])
    with pytest.raises(ValueError, match="overlap"):
        replay.screen({"source": x, "new": x, "previous": x})
    y = x.rename(index={"GSM1": "GSM3", "GSM2": "GSM4"})
    with pytest.raises(ValueError, match="Profile"):
        replay.screen({"source": x, "new": y, "previous": x})
    with pytest.raises(ValueError, match="Feature"):
        replay.screen({"source": x, "new": y.iloc[:, ::-1], "previous": x})


def test_tied_average_precision_and_auc_against_sklearn():
    rng = np.random.default_rng(2211)
    y = np.array([rng.permutation([0] * 11 + [1] * 20) for _ in range(51)])
    p = np.round(rng.random(y.shape), 1)
    result = metrics(y, p)
    for i in range(len(y)):
        assert result["auc"][i] == pytest.approx(roc_auc_score(y[i], p[i]))
        assert result["average_precision"][i] == pytest.approx(
            average_precision_score(y[i], p[i])
        )


def test_bin_boundaries_empty_and_threshold():
    y = np.array([0, 1, 1, 0, 1])
    p = np.array([0, 0.4, 0.5, 0.6, 1])
    counts, bins = cells(y, p)
    assert [b["n"] for b in bins] == [1, 0, 2, 1, 1]
    assert bins[1]["observed"] is None
    assert counts == {"tn": 1, "fp": 1, "fn": 1, "tp": 2}


def test_paired_replicates_cancel_and_account_for_single_class_draws():
    rows = [
        {"sample": f"GSM{i}", "er": i % 2, **{m: i / 3 for m in MODELS}}
        for i in range(4)
    ]
    result = summarize("GSE2034", rows, replicates=100)
    for group in result["comparisons"].values():
        assert 0 < group["auc"]["valid"] < 100
        for delta in group.values():
            assert delta["value"] == delta["low"] == delta["high"] == 0
    assert pair_auc(rows, MODELS[0]) == 0.75
    with pytest.raises(ValueError):
        summarize("GSE2034", rows + rows, replicates=100)
    bad = deepcopy(rows)
    bad[0][MODELS[0]] = np.nan
    with pytest.raises(ValueError):
        summarize("GSE2034", bad, replicates=100)


def test_second_labels_are_observation_only(monkeypatch):
    studies = json.loads((SAVED / "explorer.json").read_text())["studies"]
    records = studies[1]["records"]
    frozen = pd.DataFrame(records).melt(
        id_vars=["sample", "er"], var_name="model", value_name="probability"
    )
    frozen["cohort"] = "external"
    monkeypatch.setattr(replay, "inputs", lambda *_: [])
    monkeypatch.setattr(replay, "reference", lambda: frozen)
    source = object()
    previous = object()
    x = pd.DataFrame([[1], [2]], index=["GSM1", "GSM2"])
    y = np.array([0, 1])
    monkeypatch.setattr(replay, "preflight", lambda cache: (source, previous, x, y, {}))
    calls = []

    def fitted(train, prior, ref):
        calls.append((train, prior))
        return {}, {}

    monkeypatch.setattr(replay, "replay", fitted)
    monkeypatch.setattr(
        replay,
        "predict",
        lambda _, frame: {m: np.full(len(frame), 0.2) for m in MODELS},
    )

    class Stub:
        X = x

    source = Stub()
    previous = x.copy()
    first = replay.score(None)[0][0][1]
    y[:] = 1 - y
    second = replay.score(None)[0][0][1]
    assert all(a is source and b is previous for a, b in calls)
    for before, after in zip(first, second, strict=True):
        assert before.pop("er") != after.pop("er")
        assert before == after
