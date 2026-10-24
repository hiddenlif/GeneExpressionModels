import numpy as np
import pandas as pd
import pytest

from transferlab.audit import profile_similarity
from transferlab.model import (
    SpecimenTransform,
    build_model,
    source_oof,
)


@pytest.fixture
def fixture():
    rng = np.random.default_rng(91)
    y = np.tile([0, 1], 20)
    X = pd.DataFrame(
        rng.normal(size=(40, 12)),
        columns=["205225_at"] + [f"p{i}" for i in range(11)],
        index=[f"S{i}" for i in range(40)],
    )
    X.iloc[:, 0] += 3 * y
    plan = {
        "folds": 4,
        "seed": 1729,
        "feature_count": 3,
        "logistic_C": 0.1,
        "esr1_probe": "205225_at",
        "models": [
            "rank_logistic",
            "deposited_logistic",
            "esr1_logistic",
            "source_prevalence",
        ],
    }
    return X, y, plan


def test_rank_invariance_and_batch_independence(fixture):
    X, _, _ = fixture
    t = SpecimenTransform(rank=True).fit(X)
    np.testing.assert_allclose(t.transform(X), t.transform(np.exp(X)))
    np.testing.assert_allclose(t.transform(X.iloc[:1]), t.transform(X)[:1])


def test_feature_order_missing_and_nonfinite_fail(fixture):
    X, _, _ = fixture
    t = SpecimenTransform(rank=True).fit(X)
    with pytest.raises(ValueError):
        t.transform(X.iloc[:, ::-1])
    with pytest.raises(ValueError):
        t.transform(X.iloc[:, :-1])
    bad = X.copy()
    bad.iloc[0, 0] = np.nan
    with pytest.raises(ValueError):
        t.transform(bad)


def test_transform_does_not_refit_scaler_on_test(fixture):
    X, y, p = fixture
    m = build_model("deposited_logistic", p).fit(X.iloc[:30], y[:30])
    mean = m["scale"].mean_.copy()
    selection = m["select"].get_support().copy()
    m.predict_proba(X.iloc[30:] * 1e6)
    np.testing.assert_array_equal(mean, m["scale"].mean_)
    np.testing.assert_array_equal(selection, m["select"].get_support())
    trained = m["select"].transform(m["variance"].transform(X.iloc[:30].to_numpy()))
    np.testing.assert_allclose(m["scale"].mean_, trained.mean(axis=0))


def test_oof_every_subject_has_one_heldout_prediction(fixture):
    X, y, p = fixture
    a, folds = source_oof(X, y, "rank_logistic", p)
    assert np.isfinite(a).all()
    assert set(folds) == set(range(4))
    b, _ = source_oof(X, y, "rank_logistic", p)
    np.testing.assert_array_equal(a, b)


def test_near_duplicate_screen_detects_monotone_reuse(fixture):
    X, _, _ = fixture
    result = profile_similarity(
        X.iloc[:10], np.exp(X.iloc[:4]).rename(index=lambda x: "T" + x)
    )
    assert result["cross_study_flags"] >= 4


def test_leakage_canary_distinguishes_global_selection_from_honest_oof():
    from sklearn.feature_selection import SelectKBest, f_classif
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    rng = np.random.default_rng(1729)
    X = pd.DataFrame(rng.normal(size=(100, 3000)))
    X.columns = X.columns.astype(str)
    y = rng.permutation(np.tile([0, 1], 50))
    p = {
        "folds": 5,
        "seed": 1729,
        "feature_count": 20,
        "logistic_C": 0.1,
        "esr1_probe": "unused",
    }
    honest, _ = source_oof(X, y, "deposited_logistic", p)
    leaked = SelectKBest(f_classif, k=20).fit_transform(X, y)
    bad = cross_val_predict(
        make_pipeline(StandardScaler(), LogisticRegression(C=0.1, solver="liblinear")),
        leaked,
        y,
        cv=StratifiedKFold(5, shuffle=True, random_state=1729),
        method="predict_proba",
    )[:, 1]
    assert roc_auc_score(y, honest) < 0.65
    assert roc_auc_score(y, bad) > 0.8
