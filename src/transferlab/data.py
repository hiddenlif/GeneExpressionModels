"""Strict GEO parsing and ID-based clinical joins. No positional phenotype joins."""

import csv
import gzip
import hashlib
import io
import json
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class Cohort:
    accession: str
    X: pd.DataFrame  # specimens x probe IDs
    meta: pd.DataFrame  # same specimen index; er (0/1), optional hospital/age
    exclusions: list
    processing: list


def sha256(path):
    return hashlib.file_digest(open(path, "rb"), "sha256").hexdigest()


def fetch(root):
    root = Path(root)
    for record in json.loads((root / "data/sources.json").read_text()):
        path = root / "data/raw" / record["filename"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            if sha256(path) != record["sha256"]:
                raise ValueError(
                    f"Checksum mismatch in cached {path.name}; refusing altered input"
                )
            continue
        part = path.with_suffix(path.suffix + ".part")
        for attempt in range(3):
            try:
                with (
                    urllib.request.urlopen(record["url"], timeout=120) as response,
                    open(part, "wb") as out,
                ):
                    import shutil

                    shutil.copyfileobj(response, out)
                if sha256(part) != record["sha256"]:
                    raise ValueError(
                        f"Checksum mismatch downloading {path.name}; source may have changed"
                    )
                part.replace(path)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
    return True


def matrix(path):
    meta, rows = {}, []
    with gzip.open(path, "rt") as stream:
        for line in stream:
            if line.startswith("!series_matrix_table_begin"):
                for row in stream:
                    if row.startswith("!series_matrix_table_end"):
                        break
                    rows.append(row)
                break
            if line.startswith("!Sample_"):
                fields = next(csv.reader([line], delimiter="\t"))
                meta.setdefault(fields[0], []).append(fields[1:])
    header = next(csv.reader([rows[0]], delimiter="\t"))
    if len(set(header)) != len(header):
        raise ValueError("Duplicate matrix sample columns")
    frame = pd.read_csv(io.StringIO("".join(rows)), sep="\t", index_col=0)
    if frame.index.has_duplicates or frame.columns.has_duplicates:
        raise ValueError("Duplicate probe or sample IDs")
    ids = meta["!Sample_geo_accession"][0]
    if ids != frame.columns.tolist():
        raise ValueError("Sample header and accession metadata disagree")
    if set(meta["!Sample_platform_id"][0]) != {"GPL96"}:
        raise ValueError("Expected GPL96 platform only")
    X = frame.T.astype(float)
    if not np.isfinite(X.to_numpy()).all():
        raise ValueError("Nonfinite expression values")
    return X, meta


def series_tables(path):
    tables, current = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("!series_table_begin"):
            current = []
        elif line.startswith("!series_table_end"):
            if current:
                tables.append(
                    pd.read_csv(
                        io.StringIO("\n".join(current)),
                        sep="\t",
                        dtype=str,
                        keep_default_na=False,
                    )
                )
            current = None
        elif current is not None and line.strip():
            current.append(line)
    if len(tables) != 2:
        raise ValueError("Expected clinical table and sample-patient mapping")
    return tables


def target_labels(clinical, mapping, ids):
    if (
        clinical["INDEX (ID)"].duplicated().any()
        or mapping["GEO Sample Accession #"].duplicated().any()
    ):
        raise ValueError("Ambiguous clinical or sample mapping IDs")
    link = mapping[mapping["Affy platform"] == "HG-U133A"].copy()
    if link["Patient ID"].duplicated().any():
        raise ValueError("Repeated target patient on GPL96")
    link = link.set_index("GEO Sample Accession #")
    if not set(ids).issubset(link.index):
        raise ValueError("Target specimen missing from exact patient-ID mapping")
    joined = link.loc[ids].join(
        clinical.set_index("INDEX (ID)"), on="Patient ID", validate="many_to_one"
    )
    if joined["ER status"].isna().any():
        raise ValueError("Target patient absent from clinical table")
    er = joined["ER status"].map({"ER+": 1, "ER-": 0})
    unexpected = set(joined.loc[er.isna(), "ER status"]) - {"NA", "", "ER?", "?"}
    if unexpected:
        raise ValueError(f"Unknown ER coding: {unexpected}")
    meta = pd.DataFrame(
        {"er": er, "age": pd.to_numeric(joined["age at diagnosis"], errors="coerce")},
        index=ids,
    )
    excluded = [
        {
            "sample": i,
            "reason": "Missing depositor ER label",
            "raw_label": joined.loc[i, "ER status"],
        }
        for i in meta.index[meta.er.isna()]
    ]
    return meta, excluded


def load(root):
    raw = Path(root) / "data/raw"
    Xs, sm = matrix(raw / "GSE7390_series_matrix.txt.gz")
    source = pd.DataFrame(index=Xs.index)
    for values in sm["!Sample_characteristics_ch1"]:
        pairs = [v.split(":", 1) for v in values]
        if len({p[0].strip().lower() for p in pairs}) != 1:
            raise ValueError("Inconsistent source characteristic keys")
        key = pairs[0][0].strip().lower()
        if key in {"er", "hospital", "age"}:
            source[key] = [v[1].strip() for v in pairs]
    if not set(source.er).issubset({"0", "1"}):
        raise ValueError("Unknown or missing source ER coding")
    source.er = source.er.astype(int)
    source.age = pd.to_numeric(source.age, errors="raise")
    Xt, tm = matrix(raw / "GSE3494-GPL96_series_matrix.txt.gz")
    clinical, mapping = series_tables(raw / "GSE3494_record.soft")
    target, excluded = target_labels(clinical, mapping, Xt.index)
    keep = target.er.notna()
    target, Xt = target.loc[keep].copy(), Xt.loc[keep].copy()
    target.er = target.er.astype(int)
    if set(Xs.index) & set(Xt.index):
        raise ValueError("Source and target specimen accessions overlap")
    if set(Xs.columns) != set(Xt.columns):
        raise ValueError(
            "Different probe universes; do not silently intersect features"
        )
    probes = sorted(Xs.columns)
    return (
        Cohort(
            "GSE7390", Xs[probes], source, [], sm.get("!Sample_data_processing", [])
        ),
        Cohort(
            "GSE3494",
            Xt[probes],
            target,
            excluded,
            tm.get("!Sample_data_processing", []),
        ),
    )
