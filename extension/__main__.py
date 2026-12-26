"""Run from the repository root with: python -m extension verify"""

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
from threadpoolctl import threadpool_limits

from .replay import PLAN, ROOT, lf_hash, reference, require, score
from .statistics import MODELS, SEEDS, summarize

SAVED = ROOT / "reports/extension"
FILES = ("explorer.json", "provenance.json")
PROTOCOL = "b769902b52ff892648ca5a64b35dd76fa2c75b5d55e70ec1768655aa9f1d5ec6"


def pair_auc(rows, model):
    positive = [r[model] for r in rows if r["er"] == 1]
    negative = [r[model] for r in rows if r["er"] == 0]
    credits = sum((a > b) + 0.5 * (a == b) for a in positive for b in negative)
    return credits / (len(positive) * len(negative))


def check(studies):
    require(
        [s["accession"] for s in studies] == list(SEEDS), "Unexpected studies or order"
    )
    ids = set()
    for study, total, positive in zip(studies, (286, 247), (209, 213), strict=True):
        rows = study["records"]
        require(
            len(rows) == total and sum(r["er"] for r in rows) == positive,
            "Wrong class counts",
        )
        for r in rows:
            require(set(r) == {"sample", "er", *MODELS}, "Unexpected record fields")
            key = r["sample"]
            require(
                key.startswith("GSM") and key[3:].isdigit() and key not in ids,
                "Invalid or reused accession",
            )
            ids.add(key)
        expected = summarize(study["accession"], rows)
        require(expected == study, "Bootstrap or metric mismatch")
        for model in MODELS:
            result = study["models"][model]
            require(
                abs(result["metrics"]["auc"]["value"] - pair_auc(rows, model)) < 1e-12,
                "Pair audit mismatch",
            )
            require(
                sum(result["counts"].values())
                == sum(b["n"] for b in result["bins"])
                == total,
                "Counts do not reconcile",
            )


def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def replay(output, cache, download):
    require(not output.exists(), "Choose a new output directory")
    require(lf_hash(PLAN) == PROTOCOL, "Protocol changed")
    with threadpool_limits(limits=1):
        cohorts, audit = score(cache, download)
    studies = [summarize(*pair) for pair in cohorts]
    check(studies)
    audit["versions"] = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
    }
    audit["seeds"] = SEEDS
    audit["replicates"] = 2000
    audit["code"] = {
        p.name: lf_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))
    }
    output.mkdir(parents=True)
    write_json(output / "explorer.json", {"schema_version": 1, "studies": studies})
    write_json(output / "provenance.json", audit)
    write_json(
        output / "SHA256SUMS.json", {name: lf_hash(output / name) for name in FILES}
    )


def verify(directory):
    historical = reference()
    expected = json.loads((directory / "SHA256SUMS.json").read_text())
    require(
        expected == {name: lf_hash(directory / name) for name in FILES},
        "Bundle digest mismatch",
    )
    data = json.loads((directory / "explorer.json").read_text())
    audit = json.loads((directory / "provenance.json").read_text())
    require(
        data["schema_version"] == 1
        and audit["protocol_sha256"] == lf_hash(PLAN) == PROTOCOL,
        "Unrecognized protocol",
    )
    require(
        audit["inputs"] == json.loads((ROOT / "data/second-external.json").read_text()),
        "Source manifest changed",
    )
    require(
        audit["reference_sha256"]
        == lf_hash(ROOT / "reports/reference/predictions.csv"),
        "Reference changed",
    )
    require(
        audit["seeds"] == SEEDS and audit["replicates"] == 2000, "Resampling mismatch"
    )
    require(
        audit["code"]
        == {p.name: lf_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
        "Extension changed",
    )
    require(
        len(audit["replay_max_absolute_error"]) == 8
        and all(0 <= e <= 1e-8 for e in audit["replay_max_absolute_error"].values()),
        "Replay check failed",
    )
    require(
        audit["analysis_plan_sha256"] == lf_hash(ROOT / "docs/analysis-plan.json"),
        "Historical plan mismatch",
    )
    require(
        (
            audit["source_n"],
            audit["historical_screen_n"],
            audit["second_n"],
            audit["probe_count"],
            audit["positive"],
            audit["negative"],
            audit["excluded"],
        )
        == (198, 251, 286, 22283, 209, 77, []),
        "Eligibility evidence mismatch",
    )
    require(len(audit["similarity"]) == 3, "Missing pair screens")
    for screen in audit["similarity"].values():
        require(
            screen["cross_study_flags"] == 0
            and screen["threshold"] == 0.999
            and all(
                -1 <= screen[key] < 0.999
                for key in (
                    "maximum_cross_study",
                    "maximum_within_source",
                    "maximum_within_target",
                )
            ),
            "Similarity gate failed",
        )
    check(data["studies"])
    original = historical[historical.cohort == "external"].set_index(
        ["sample", "model"]
    )
    for row in data["studies"][1]["records"]:
        for name in MODELS:
            prior = original.loc[(row["sample"], name), :]
            require(
                row["er"] == prior.er and row[name] == prior.probability,
                "Historical record mismatch",
            )
    print(
        "Verified both studies, 8 model summaries, 6 paired comparisons and all bootstrap intervals."
    )


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("run")
    run.add_argument("--cache", type=Path, default=ROOT / "data/raw")
    run.add_argument("--download", action="store_true")
    run.add_argument("--output", type=Path, required=True)
    saved = commands.add_parser("verify")
    saved.add_argument("directory", type=Path, nargs="?", default=SAVED)
    args = parser.parse_args()
    if args.action == "run":
        replay(args.output, args.cache, args.download)
        verify(args.output)
    else:
        verify(args.directory)


if __name__ == "__main__":
    main()
