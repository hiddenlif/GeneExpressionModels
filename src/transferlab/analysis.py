"""Prespecified analysis execution with saved pre-evaluation source-fit receipt."""

import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import audit, data, metrics, model


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def frame_hash(frame):
    h = hashlib.sha256()
    h.update("\n".join(frame.index.astype(str)).encode())
    h.update("\n".join(frame.columns.astype(str)).encode())
    h.update(np.ascontiguousarray(frame.to_numpy(dtype="<f8")).tobytes())
    return h.hexdigest()


def selected_table(fitted):
    probes = fitted["specimen"].features_
    probes = probes[fitted["variance"].get_support()]
    probes = probes[fitted["select"].get_support()]
    return pd.DataFrame(
        {
            "probe": probes,
            "standardized_logistic_coefficient": fitted["logistic"].coef_[0],
        }
    )


def diagnostics(source, target, plan):
    transform = model.SpecimenTransform(rank=True).fit(source.X)
    a, b = transform.transform(source.X), transform.transform(target.X)
    # Source-only unsupervised PCA basis; no target fit or feature selection.
    ix = np.argsort(np.var(a, axis=0), kind="stable")[-500:]
    scaler = StandardScaler().fit(a[:, ix])
    pca = PCA(n_components=2, svd_solver="full").fit(scaler.transform(a[:, ix]))
    coords = np.vstack(
        [
            pca.transform(scaler.transform(a[:, ix])),
            pca.transform(scaler.transform(b[:, ix])),
        ]
    )
    combined = pd.DataFrame(np.vstack([a, b]))
    origin = np.r_[np.zeros(len(a), int), np.ones(len(b), int)]
    diagnostic = make_pipeline(
        VarianceThreshold(),
        SelectKBest(f_classif, k=200),
        StandardScaler(),
        LogisticRegression(C=0.1, solver="liblinear", random_state=plan["seed"]),
    )
    cv = StratifiedKFold(5, shuffle=True, random_state=plan["seed"])
    p = cross_val_predict(
        diagnostic, combined, origin, cv=cv, method="predict_proba", n_jobs=1
    )[:, 1]
    return coords, {
        "study_origin_oof_auroc": float(roc_auc_score(origin, p)),
        "source_pca_explained_variance": pca.explained_variance_ratio_.tolist(),
        "interpretation": "Exploratory descriptive separation. Population and ER-prevalence differences confound attribution to technical batch effects.",
    }


def subgroup_rows(cohort, probabilities, role):
    rows = []
    groups = {"all": np.ones(len(cohort.meta), bool)}
    if "hospital" in cohort.meta:
        groups.update(
            {
                "hospital:" + str(h): cohort.meta.hospital.eq(h).to_numpy()
                for h in sorted(cohort.meta.hospital.unique())
            }
        )
    if "age" in cohort.meta:
        groups.update(
            {
                "age:<50": cohort.meta.age.lt(50).to_numpy(),
                "age:>=50": cohort.meta.age.ge(50).to_numpy(),
            }
        )
    y = cohort.meta.er.to_numpy()
    for group, mask in groups.items():
        row = {
            "cohort": role,
            "group": group,
            "n": int(mask.sum()),
            "er_positive": int(y[mask].sum()),
            "er_negative": int((y[mask] == 0).sum()),
        }
        if set(np.unique(y[mask])) == {0, 1}:
            row.update(metrics.point(y[mask], probabilities[mask]))
        rows.append(row)
    return rows


def run(root, out):
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads((root / "docs/analysis-plan.json").read_text())
    data.fetch(root)
    source, target = data.load(root)
    quality = {
        "source": audit.cohort_summary(source),
        "target": audit.cohort_summary(target),
        "profile_similarity": audit.profile_similarity(source.X, target.X),
    }
    write_json(out / "data_audit.json", quality)
    if quality["profile_similarity"]["cross_study_flags"]:
        raise ValueError(
            "Near-duplicate cross-study profiles; resolve before evaluating transport"
        )
    if (
        quality["profile_similarity"]["maximum_within_source"] >= 0.999
        or quality["profile_similarity"]["maximum_within_target"] >= 0.999
    ):
        raise ValueError(
            "Possible repeated specimen within cohort; resolve before CV/bootstrap"
        )
    fitted, oof = model.fit_source(source, plan)
    joblib.dump(fitted, out / "source_models.joblib", compress=3)
    receipt = {
        "source_accession": source.accession,
        "source_sample_ids": source.X.index.tolist(),
        "source_X_sha256": frame_hash(source.X),
        "source_y_sha256": hashlib.sha256(
            source.meta.er.to_numpy(dtype="<i8").tobytes()
        ).hexdigest(),
        "analysis_plan_sha256": data.sha256(root / "docs/analysis-plan.json"),
        "model_artifact_sha256": data.sha256(out / "source_models.joblib"),
        "fitting_inputs": "Source expression and source ER labels only. Target labels never passed to fit_source.",
        "software": {
            p: importlib.metadata.version(p)
            for p in ["numpy", "pandas", "scipy", "scikit-learn", "matplotlib"]
        },
        "python": platform.python_version(),
        "platform": platform.platform(),
        "code_sha256": {
            str(f.relative_to(root)): data.sha256(f)
            for f in sorted((root / "src").rglob("*.py"))
        },
        "requirements_lock_sha256": data.sha256(root / "requirements.lock"),
        "sources": json.loads((root / "data/sources.json").read_text()),
    }
    write_json(out / "fit_receipt.json", receipt)
    selected_table(fitted["rank_logistic"]).to_csv(
        out / "selected_probes.tsv", sep="\t", index=False
    )
    print(
        "Source artifact and receipt frozen. Evaluate prespecified external predictions.",
        flush=True,
    )
    external = model.predict(fitted, target.X)
    predictions = []
    summary = {}
    for label, cohort, preds in [
        ("source_oof", source, {k: v["probability"] for k, v in oof.items()}),
        ("external", target, external),
    ]:
        summary[label] = {}
        for name, p in preds.items():
            print("Conditional bootstrap:", label, name, flush=True)
            summary[label][name] = metrics.summarize(cohort.meta.er.to_numpy(), p, plan)
            predictions.extend(
                {
                    "cohort": label,
                    "sample": sample,
                    "model": name,
                    "er": int(y),
                    "probability": float(prob),
                    "source_fold": int(oof[name]["fold"][i])
                    if label == "source_oof"
                    else None,
                }
                for i, (sample, y, prob) in enumerate(
                    zip(cohort.X.index, cohort.meta.er, p)
                )
            )
    pd.DataFrame(predictions).to_csv(out / "predictions.csv", index=False)
    y = target.meta.er.to_numpy()
    comparison = metrics.paired_auc_difference(
        y, external["rank_logistic"], external["esr1_logistic"], plan
    )
    print("Negative control: full-pipeline source label permutations", flush=True)
    rng = np.random.default_rng(plan["seed"])
    null = []
    sy = source.meta.er.to_numpy()
    for iteration in range(plan["permutation_replicates"]):
        perm = rng.permutation(sy)
        prob, _ = model.source_oof(source.X, perm, "rank_logistic", plan)
        null.append(float(roc_auc_score(perm, prob)))
        if (iteration + 1) % 10 == 0:
            print(
                f"Permutation {iteration + 1}/{plan['permutation_replicates']}",
                flush=True,
            )
    observed = summary["source_oof"]["rank_logistic"]["auroc"]["estimate"]
    negative = {
        "observed_source_oof_auroc": observed,
        "permuted_oof_auroc": null,
        "monte_carlo_p": float(
            (1 + np.sum(np.asarray(null) >= observed)) / (len(null) + 1)
        ),
        "scope": "Source-pipeline signal check only; not a test of external transfer or clinical utility.",
    }
    coordinates, shift = diagnostics(source, target, plan)
    pd.DataFrame(coordinates, columns=["PC1", "PC2"]).assign(
        cohort=["source"] * len(source.X) + ["external"] * len(target.X)
    ).to_csv(out / "pca_coordinates.csv", index=False)
    subgroups = subgroup_rows(
        source, oof["rank_logistic"]["probability"], "source_oof"
    ) + subgroup_rows(target, external["rank_logistic"], "external")
    pd.DataFrame(subgroups).to_csv(out / "subgroups.csv", index=False)
    result = {
        "plan": plan,
        "audit": quality,
        "metrics": summary,
        "external_rank_minus_esr1_auroc": comparison,
        "negative_control": negative,
        "shift": shift,
    }
    write_json(out / "results.json", result)
    from .report import render

    render(result, pd.DataFrame(predictions), coordinates, out)
    print("Completed analysis and findings:", out, flush=True)
    return result
