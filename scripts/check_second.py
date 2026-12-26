"""Independent, standard-library audit of public score tables. No model imports."""

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "reports/extension"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def near(a, b):
    check(math.isclose(a, b, abs_tol=1e-12, rel_tol=0), "Numerical mismatch")


def describe(rows, name):
    scores = [(r[name], r["er"]) for r in rows]
    check(
        all(0 <= p <= 1 and y in (0, 1) for p, y in scores), "Bad probability or label"
    )
    n = len(scores)
    pos = [p for p, y in scores if y]
    neg = [p for p, y in scores if not y]
    credit = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
    tp = sum(p >= 0.5 for p in pos)
    tn = sum(p < 0.5 for p in neg)
    fp = len(neg) - tn
    fn = len(pos) - tp
    # Evaluate precision at each positive record's own threshold, including ties.
    precision = sum(
        sum(q >= p for q in pos) / sum(q >= p for q, _ in scores) for p in pos
    )
    mean = sum(p for p, _ in scores) / n
    return {
        "auc": credit / (len(pos) * len(neg)),
        "average_precision": precision / len(pos),
        "brier": sum((p - y) ** 2 for p, y in scores) / n,
        "prevalence": len(pos) / n,
        "mean": mean,
        "gap": mean - len(pos) / n,
        "accuracy": (tp + tn) / n,
        "sensitivity": tp / len(pos),
        "specificity": tn / len(neg),
        "balanced_accuracy": (tp / len(pos) + tn / len(neg)) / 2,
        "fp_fraction": fp / n,
        "fn_fraction": fn / n,
    }, {"tp": tp, "fp": fp, "tn": tn, "fn": fn}


def run():
    hashes = json.loads((FOLDER / "SHA256SUMS.json").read_text())
    check(set(hashes) == {"explorer.json", "provenance.json"}, "Unexpected bundle")
    for path, want in hashes.items():
        raw = (FOLDER / path).read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(raw).hexdigest() == want, "Digest mismatch")
    studies = json.loads((FOLDER / "explorer.json").read_text())["studies"]
    with (ROOT / "reports/reference/predictions.csv").open(newline="") as f:
        archive = {
            (r["sample"], r["model"]): r
            for r in csv.DictReader(f)
            if r["cohort"] == "external"
        }
    seen = set()
    for study, (key, n, positives) in zip(
        studies, [("GSE2034", 286, 209), ("GSE3494", 247, 213)], strict=True
    ):
        rows = study["records"]
        check(
            study["accession"] == key
            and len(rows) == n
            and sum(r["er"] for r in rows) == positives,
            "Wrong study counts",
        )
        for r in rows:
            check(r["sample"] not in seen, "Overlapping keys")
            seen.add(r["sample"])
        values = {}
        for model in (
            "rank_logistic",
            "deposited_logistic",
            "esr1_logistic",
            "source_prevalence",
        ):
            if key == "GSE3494":
                for r in rows:
                    prior = archive[r["sample"], model]
                    near(r[model], float(prior["probability"]))
                    check(r["er"] == int(prior["er"]), "Historical label discrepancy")
            values[model], counts = describe(rows, model)
            saved = study["models"][model]
            check(saved["counts"] == counts, "Threshold counts disagree")
            for name, point in values[model].items():
                near(saved["metrics"][name]["value"], point)
            for i, b in enumerate(saved["bins"]):
                members = [r for r in rows if min(4, int(5 * r[model])) == i]
                check(len(members) == b["n"], "Calibration bin size disagreement")
                if members:
                    near(sum(r["er"] for r in members) / len(members), b["observed"])
                    near(sum(r[model] for r in members) / len(members), b["mean"])
        for model, contrasts in study["comparisons"].items():
            for metric, delta in contrasts.items():
                near(
                    delta["value"],
                    values["rank_logistic"][metric] - values[model][metric],
                )
        print(
            key, n, "records verified. Pair-count AUROC", values["rank_logistic"]["auc"]
        )


if __name__ == "__main__":
    run()
