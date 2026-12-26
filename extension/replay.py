"""Pinned source regeneration and pre-score gates. No joblib deserialization."""

import hashlib
import io
import json
import shutil
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from transferlab.analysis import frame_hash
from transferlab.audit import profile_similarity
from transferlab.data import Cohort, matrix, sha256
from transferlab.model import fit_source, predict

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reports/reference"
PLAN = ROOT / "docs/second-external.md"
SPEC = ROOT / "docs/analysis-plan.json"
KEY = "GEO asscession number"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lf_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def inputs(cache, download):
    cache.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((ROOT / "data/second-external.json").read_text())
    for item in manifest:
        path = cache / item["filename"]
        if not path.exists() and download:
            part = path.with_suffix(".part")
            with (
                urllib.request.urlopen(item["url"], timeout=180) as response,
                part.open("wb") as out,
            ):
                shutil.copyfileobj(response, out)
            require(sha256(part) == item["sha256"], f"Changed GEO download {path.name}")
            part.replace(path)
        require(
            path.stat().st_size == item["bytes"] and sha256(path) == item["sha256"],
            f"Changed cached file {path.name}",
        )
    return manifest


def clinical_table(path):
    with path.open(encoding="utf8") as stream:
        for line in stream:
            if (
                line.strip()
                == "!series_table_begin = Patient clinical parameters header descriptions"
            ):
                break
        else:
            raise ValueError("Missing clinical table")
        rows = []
        for line in stream:
            if line.strip() == "!series_table_end":
                break
            rows.append(line)
        else:
            raise ValueError("Unterminated table")
    table = pd.read_csv(
        io.StringIO("".join(rows)), sep="\t", dtype=str, keep_default_na=False
    )
    return table[["PID", KEY, "ER Status"]]


def align(table, ids):
    for key in ("PID", KEY):
        require(
            table[key].notna().all()
            and table[key].str.strip().ne("").all()
            and table[key].is_unique,
            "Missing or duplicate key",
        )
    require(
        ids.is_unique and set(table[KEY]) == set(ids), "Unmatched matrix accessions"
    )
    result = table.set_index(KEY).loc[ids, "ER Status"].map({"ER+": 1, "ER-": 0})
    require(result.notna().all(), "Unknown ER status")
    return result.to_numpy(dtype=int)


def screen(frames):
    checks = {}
    for X in frames.values():
        require(
            len(X.columns) == 22283 and X.columns.is_unique and X.index.is_unique,
            "Probe or key violation",
        )
        require(X.columns.equals(frames["source"].columns), "Feature universe changed")
        require(np.isfinite(X.to_numpy()).all(), "Nonfinite profile")
    for left, right in (("source", "new"), ("previous", "new"), ("source", "previous")):
        a, b = frames[left], frames[right]
        require(not set(a.index).intersection(b.index), "GSM overlap")
        result = profile_similarity(a, b)
        require(
            max(
                result[k]
                for k in (
                    "maximum_cross_study",
                    "maximum_within_source",
                    "maximum_within_target",
                )
            )
            < 0.999,
            "Profile overlap flag",
        )
        checks[f"{left}_vs_{right}"] = result
    return checks


def preflight(cache):
    frames = {}
    metadata = {}
    for name, accession, size in (
        ("source", "GSE7390", 198),
        ("previous", "GSE3494-GPL96", 251),
        ("new", "GSE2034", 286),
    ):
        x, meta = matrix(cache / f"{accession}_series_matrix.txt.gz")
        require(
            len(x) == size and len(set(meta["!Sample_title"][0])) == size,
            "Unexpected specimen count or repeated title",
        )
        frames[name] = x[sorted(x.columns)]
        metadata[name] = meta
    target = align(clinical_table(cache / "GSE2034.soft"), frames["new"].index)
    require(target.sum() == 209, "Endpoint count changed")
    keys = [
        r
        for r in metadata["source"]["!Sample_characteristics_ch1"]
        if r[0].startswith("er: ")
    ]
    require(
        len(keys) == 1 and set(keys[0]) == {"er: 0", "er: 1"},
        "Source endpoint mismatch",
    )
    source = frames["source"]
    labels = pd.DataFrame({"er": [int(v[-1]) for v in keys[0]]}, index=source.index)
    audit = screen(frames)
    return (
        Cohort("GSE7390", source, labels, [], []),
        frames["previous"],
        frames["new"],
        target,
        audit,
    )


def reference():
    locks = json.loads((REFERENCE / "SHA256SUMS.json").read_text())
    for item in ("predictions.csv", "fit_receipt.json", "source_models.joblib"):
        path = REFERENCE / item
        actual = sha256(path) if path.suffix == ".joblib" else lf_hash(path)
        require(actual == locks[item], f"Historical digest mismatch {item}")
    receipt = json.loads((REFERENCE / "fit_receipt.json").read_text())
    require(lf_hash(SPEC) == receipt["analysis_plan_sha256"], "Frozen plan changed")
    for path, expected in receipt["code_sha256"].items():
        require(lf_hash(ROOT / path) == expected, f"Frozen code changed {path}")
    return pd.read_csv(REFERENCE / "predictions.csv", float_precision="round_trip")


def replay(source, previous, ref):
    plan = json.loads(SPEC.read_text())
    require(source.accession == plan["source"], "Unexpected training cohort")
    receipt = json.loads((REFERENCE / "fit_receipt.json").read_text())
    require(
        source.X.index.tolist() == receipt["source_sample_ids"],
        "Source membership or order mismatch",
    )
    require(frame_hash(source.X) == receipt["source_X_sha256"], "Source matrix differs")
    y_bytes = source.meta.er.to_numpy(dtype="<i8").tobytes()
    require(
        hashlib.sha256(y_bytes).hexdigest() == receipt["source_y_sha256"],
        "Source labels differ",
    )
    models, oof = fit_source(source, plan)
    external = predict(models, previous)
    errors = {}
    for name in plan["models"]:
        for role, frame in (("source_oof", source.X), ("external", previous)):
            saved = ref[(ref.model == name) & (ref.cohort == role)].set_index("sample")
            require(
                saved.index.is_unique and set(saved.index) <= set(frame.index),
                "Invalid historical IDs",
            )
            if role == "source_oof":
                require(saved.index.equals(frame.index), "Source order changed")
                require(
                    np.array_equal(saved.er, source.meta.er)
                    and np.array_equal(saved.source_fold, oof[name]["fold"]),
                    "Training label or fold mismatch",
                )
                values = oof[name]["probability"]
            else:
                require(len(saved) == 247, "Historical count changed")
                values = external[name][frame.index.get_indexer(saved.index)]
            maximum = float(np.max(np.abs(saved.probability.to_numpy() - values)))
            errors[f"{role}/{name}"] = maximum
            require(maximum <= 1e-8, f"Historical replay failed: {errors}")
    return models, errors


def score(cache, download=False):
    manifest = inputs(cache, download)
    ref = reference()
    source, previous, new, labels, checks = preflight(cache)
    models, errors = replay(source, previous, ref)
    scores = predict(models, new)
    frame = pd.DataFrame({"sample": new.index, "er": labels, **scores})
    historical = (
        ref[ref.cohort == "external"]
        .pivot(index=["sample", "er"], columns="model", values="probability")
        .reset_index()
    )
    return [
        ("GSE2034", frame.to_dict("records")),
        ("GSE3494", historical[frame.columns].to_dict("records")),
    ], {
        "inputs": manifest,
        "similarity": checks,
        "replay_max_absolute_error": errors,
        "protocol_sha256": lf_hash(PLAN),
        "analysis_plan_sha256": lf_hash(SPEC),
        "reference_sha256": lf_hash(REFERENCE / "predictions.csv"),
        "probe_count": len(new.columns),
        "source_n": len(source.X),
        "historical_screen_n": len(previous),
        "second_n": len(new),
        "positive": int(labels.sum()),
        "negative": int((labels == 0).sum()),
        "excluded": [],
    }
