"""Source-only fit; specimen-local transforms; exact feature-order guards."""

import numpy as np
from scipy.special import ndtri
from scipy.stats import rankdata
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


class SpecimenTransform(TransformerMixin, BaseEstimator):
    def __init__(self, rank=False, probe=None):
        self.rank = rank
        self.probe = probe

    def fit(self, X, y=None):
        if X.columns.has_duplicates:
            raise ValueError("Duplicate model features")
        self.features_ = X.columns.to_numpy().copy()
        if self.probe and self.probe not in X.columns:
            raise ValueError("Required ESR1 probe missing")
        return self

    def transform(self, X):
        if not np.array_equal(X.columns.to_numpy(), self.features_):
            raise ValueError("Expression feature names or order changed")
        array = X[[self.probe]].to_numpy() if self.probe else X.to_numpy()
        if not np.isfinite(array).all():
            raise ValueError("Nonfinite expression")
        if self.rank:
            # Each row is processed independently. No test-cohort statistics.
            array = ndtri(
                (rankdata(array, axis=1, method="average") - 0.5) / array.shape[1]
            )
        return array


def build_model(name, plan):
    if name not in {"rank_logistic", "deposited_logistic", "esr1_logistic"}:
        raise ValueError("Unknown model")
    steps = [
        (
            "specimen",
            SpecimenTransform(
                rank=name == "rank_logistic",
                probe=plan["esr1_probe"] if name == "esr1_logistic" else None,
            ),
        )
    ]
    if name != "esr1_logistic":
        steps.append(("variance", VarianceThreshold()))
        steps.append(("select", SelectKBest(f_classif, k=plan["feature_count"])))
    steps.extend(
        [
            ("scale", StandardScaler()),
            (
                "logistic",
                LogisticRegression(
                    C=plan["logistic_C"],
                    solver="liblinear",
                    max_iter=2000,
                    random_state=plan["seed"],
                ),
            ),
        ]
    )
    return Pipeline(steps)


def source_oof(X, y, name, plan):
    scores, fold_id = np.full(len(y), np.nan), np.full(len(y), -1)
    folds = StratifiedKFold(
        n_splits=plan["folds"], shuffle=True, random_state=plan["seed"]
    )
    for fold, (train, test) in enumerate(folds.split(X, y)):
        if name == "source_prevalence":
            scores[test] = np.mean(y[train])
        else:
            model = build_model(name, plan).fit(X.iloc[train], y[train])
            if np.max(model["logistic"].n_iter_) >= 2000:
                raise RuntimeError("Logistic fit did not converge")
            scores[test] = model.predict_proba(X.iloc[test])[:, 1]
        fold_id[test] = fold
    assert np.isfinite(scores).all() and (fold_id >= 0).all()
    return scores, fold_id


def fit_source(cohort, plan):
    y = cohort.meta.er.to_numpy()
    models, predictions = {}, {}
    for name in plan["models"]:
        print(f"Fit source OOF and final model: {name}", flush=True)
        oof, folds = source_oof(cohort.X, y, name, plan)
        model = (
            float(y.mean())
            if name == "source_prevalence"
            else build_model(name, plan).fit(cohort.X, y)
        )
        models[name], predictions[name] = model, {"probability": oof, "fold": folds}
    return models, predictions


def predict(models, X):
    return {
        name: np.full(len(X), model)
        if isinstance(model, float)
        else model.predict_proba(X)[:, 1]
        for name, model in models.items()
    }
