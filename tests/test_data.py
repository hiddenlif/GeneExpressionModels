import gzip
import json

import pandas as pd
import pytest

from transferlab.data import fetch, matrix, sha256, target_labels


def write_matrix(tmp_path, rows, samples=("GSM1", "GSM2"), platform="GPL96"):
    p = tmp_path / "test.gz"
    text = (
        "!Sample_geo_accession\t"
        + "\t".join(samples)
        + "\n!Sample_platform_id\t"
        + "\t".join([platform] * len(samples))
        + "\n!series_matrix_table_begin\nID_REF\t"
        + "\t".join(samples)
        + "\n"
        + rows
        + "\n!series_matrix_table_end\n"
    )
    with gzip.open(p, "wt") as f:
        f.write(text)
    return p


def test_matrix_aligns_labels_and_values(tmp_path):
    X, _ = matrix(write_matrix(tmp_path, "p1\t1\t2\np2\t3\t4"))
    assert X.loc["GSM2", "p1"] == 2
    assert X.index.tolist() == ["GSM1", "GSM2"]


@pytest.mark.parametrize(
    "rows,samples,platform",
    [
        ("p1\t1\t2\np1\t3\t4", ("GSM1", "GSM2"), "GPL96"),
        ("p1\t1\t2", ("GSM1", "GSM1"), "GPL96"),
        ("p1\tNaN\t2", ("GSM1", "GSM2"), "GPL96"),
        ("p1\t1\t2", ("GSM1", "GSM2"), "GPL97"),
    ],
)
def test_matrix_rejects_ambiguous_or_invalid_inputs(tmp_path, rows, samples, platform):
    with pytest.raises(ValueError):
        matrix(write_matrix(tmp_path, rows, samples, platform))


def clinical_fixture():
    clinical = pd.DataFrame(
        {
            "INDEX (ID)": ["P1", "P2", "P3"],
            "ER status": ["ER+", "ER-", "ER?"],
            "age at diagnosis": ["51", "40", "60"],
        }
    )
    mapping = pd.DataFrame(
        {
            "GEO Sample Accession #": ["GSM2", "GSM1", "GSM3"],
            "Patient ID": ["P2", "P1", "P3"],
            "Affy platform": ["HG-U133A"] * 3,
        }
    )
    return clinical, mapping


def test_clinical_join_uses_patient_ids_not_row_order():
    c, m = clinical_fixture()
    labels, excluded = target_labels(c, m, ["GSM1", "GSM2", "GSM3"])
    assert labels.er.tolist()[:2] == [1, 0]
    assert excluded[0]["sample"] == "GSM3"
    shuffled, _ = target_labels(
        c.sample(frac=1, random_state=4),
        m.sample(frac=1, random_state=2),
        ["GSM1", "GSM2"],
    )
    assert shuffled.er.tolist() == [1, 0]


@pytest.mark.parametrize(
    "mutation",
    ["duplicate_patient", "unknown_label", "missing_mapping", "repeated_specimen"],
)
def test_invalid_clinical_joins_fail(mutation):
    c, m = clinical_fixture()
    if mutation == "duplicate_patient":
        c = pd.concat([c, c.iloc[[0]]])
    if mutation == "unknown_label":
        c.loc[0, "ER status"] = "positive?"
    if mutation == "missing_mapping":
        m = m.iloc[1:]
    if mutation == "repeated_specimen":
        m.loc[1, "Patient ID"] = "P2"
    with pytest.raises(ValueError):
        target_labels(c, m, ["GSM1", "GSM2"])


def test_corrupt_cache_is_not_accepted(tmp_path):
    (tmp_path / "data/raw").mkdir(parents=True)
    p = tmp_path / "data/raw/test"
    p.write_text("trusted")
    (tmp_path / "data/sources.json").write_text(
        json.dumps(
            [
                {
                    "filename": "test",
                    "url": "https://invalid.example",
                    "sha256": sha256(p),
                }
            ]
        )
    )
    p.write_text("changed")
    with pytest.raises(ValueError, match="Checksum"):
        fetch(tmp_path)
