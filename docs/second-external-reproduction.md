# Reproduce the second external evaluation

Work at the repository root. The saved [score table](../reports/extension/explorer.json) is sufficient for points and intervals. A fresh reconstruction requires the four pinned GEO inputs. The extension uses the existing source package without changing its historical evidence.

## 1. Independent check with Python alone

```sh
python -I scripts/check_second.py
```

Python 3.12 with the standard library reads both saved studies without network access. It validates file hashes, matches the 247 historical records to the original CSV, recomputes AUROC by comparing every positive with every negative and recalculates average precision by counting scores at each positive's threshold. It checks every point metric, paired point contrast, bin count and threshold cell. The primary pair-count estimate should print as 0.9123221276331324. This calculation audits arithmetic on the saved public scores. Authenticating inputs and labels requires section 3.

## 2. Verify intervals offline

Install the project dependencies once in an isolated environment. Linux users can use the archived lock and a standard checkout. Use a new directory for every rerun.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r requirements.lock
export PYTHONPATH=src
python -m extension verify
python -m pytest -q
```

On Windows the historical lock lacks the optional pytest color dependency. Install that dependency separately. The locked package list contains the remaining runtime dependencies. Use the same Python environment for every command.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install --no-deps --require-hashes -r requirements.lock
.venv\Scripts\python -m pip install colorama==0.4.6
.venv\Scripts\python -m pip check
$env:PYTHONPATH = "src"
.venv\Scripts\python -m extension verify
.venv\Scripts\python -m pytest -q
```

The full verifier replays 2,000 ordinary bootstrap draws per study from the saved records in their stored order. It checks every interval, paired comparison and calibration cell. It also checks the input manifest, replay bounds, protocol digest, frozen code and original model digest. A modified digest alongside modified data offers no independent authentication. Keep a trusted copy of the release manifest for comparison. The original fit archive is read only for hashing.

## 3. Regenerate from public deposits

After environment setup use the following commands. On Windows substitute the virtual environment's Python executable.

```sh
python -m extension run --download --output artifacts/extension-fresh
python -m extension verify artifacts/extension-fresh
```

The first call retrieves the four files in [the input manifest](../data/second-external.json) to the ignored data/raw directory. The HTTPS sources are the GEO series matrices and one full GEO text record. Checksums cover exact deposited bytes. If the FTP service changes its files or the series endpoint serves an HTML challenge, the download fails closed. Supply the exact pinned public copies in a local cache to run without download access. Existing inputs are checked before reuse.

```sh
python -m extension run --cache /path/to/pinned-files --output artifacts/extension-cache
python -m extension verify artifacts/extension-cache
```

GSE2034 labels come from the second series table marked Patient clinical parameters header descriptions. It contains the accession, PID and ER Status. An accession lookup aligns every record to the matrix. Status decoding requires ER+ or ER-. Source fitting uses the GSE7390 matrix and its deposited ER metadata. GSE3494 uses the historical label and probability CSV for the descriptive comparison. All 251 earlier profiles enter the identity screen. Original patient tables and expression matrices stay in the local cache. The extension saves derived scores and accession-level binary labels for public audit.

The fit receipt supplies the source feature, label, code and plan digests. The original matrix is regenerated with exact source ordering. Each original fold assignment must match. The replay gate requires every historical score to agree within 1e-8. No archived Python object is loaded. The scoring stage accepts a new matrix only after these checks. The four source fits and the 200-feature rule belong to the historical specification.

## 4. Inspect the outputs

- [explorer.json](../reports/extension/explorer.json) has a studies array. Each study stores records, models and comparisons. The order of records fixes the seeded resampling sequence. Each row carries a public GSM accession, a binary endpoint and four full-precision probabilities. Use score >= 0.5 for the locked counts.
- Each model has counts, metrics and bins. Bootstrap cells hold the point estimate, interval limits and valid replicate count. Empty bins have null means. Each comparison subtracts the named model from rank logistic.
- [provenance.json](../reports/extension/provenance.json) gives study counts, maximum similarities, attribution, software versions and OOF and historical external replay errors. [SHA256SUMS.json](../reports/extension/SHA256SUMS.json) covers both files. Repository text hashes use LF normalization. Input deposit hashes always use raw bytes.
- [The extension protocol](second-external.md) has SHA-256 b769902b52ff892648ca5a64b35dd76fa2c75b5d55e70ec1768655aa9f1d5ec6. It was frozen after metadata eligibility checks and before scoring. Its digest is pinned by the runner.

## Execution record

The Windows run used Python 3.12.10 and the versions in provenance.json. Locked installation initially stopped on the pytest Windows dependency. The separate colorama step resolved it. The ordinary GEO landing page returned an HTML challenge during source discovery. The public series text endpoint supplied the clinical table. The source replay passed on the first scoring run. Two further runs after packaging and expanding verification produced identical score and interval JSON bytes. The last command verified the regenerated output and the historical predictions. The full test suite passed 41 tests with 14 dependency deprecation warnings. The additional standard-library audit passed on a separate system interpreter.

Intervals are sensitive to row order and numerical differences can vary with library builds. A byte match reports the behavior on this machine. Other systems should check source replay tolerances and scrutinize near-ties before comparing generated traces. Verification from the saved bundle needs no raw GEO download.
