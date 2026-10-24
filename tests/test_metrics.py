import numpy as np
import pytest

from transferlab.metrics import paired_auc_difference, point, summarize


def test_known_confusion_and_brier():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.6, 0.4, 0.9])
    r = point(y, p)
    assert r["auroc"] == 0.75
    assert r["balanced_accuracy"] == 0.5
    assert r["brier"] == pytest.approx(0.185)
    assert r["coverage_at_0.8"] == 0.5
    assert r["selective_accuracy_at_0.8"] == 1


def test_no_confident_cases_is_not_fabricated_as_perfect():
    assert (
        point(np.array([0, 1]), np.array([0.5, 0.5]))["selective_accuracy_at_0.8"]
        is None
    )


def test_bootstrap_is_reproducible_and_pairwise_comparison_exact():
    y = np.tile([0, 1], 10)
    p = np.linspace(0.1, 0.9, 20)
    plan = {"seed": 8, "bootstrap_replicates": 50, "abstention_confidence": 0.8}
    assert summarize(y, p, plan) == summarize(y, p, plan)
    diff = paired_auc_difference(y, p, p, plan)
    assert diff == {"estimate": 0, "ci95": [0, 0]}


@pytest.mark.parametrize(
    "y,p", [([1, 1], [0.2, 0.3]), ([0, 1], [np.nan, 0.4]), ([0, 1], [-0.1, 1.1])]
)
def test_invalid_evaluation_fails(y, p):
    with pytest.raises(ValueError):
        point(np.array(y), np.array(p))
