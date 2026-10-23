# Public data

The downloader retrieves original public GEO files over HTTPS and checks the exact SHA-256 values in `sources.json`. Raw files are ignored by Git. No client, employer, restricted-access or synthetic data is used.

- GSE7390, GPL96 series matrix, TRANSBIG: <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE7390>. Desmedt et al., PMID [17545524](https://pubmed.ncbi.nlm.nih.gov/17545524/).
- GSE3494, GPL96 series matrix and series-level SOFT clinical tables, Uppsala: <https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE3494>. Miller et al., PMID [16141321](https://pubmed.ncbi.nlm.nih.gov/16141321/).

GEO describes its public availability and reuse policy in its [disclaimer](https://www.ncbi.nlm.nih.gov/geo/info/disclaimer.html). NCBI places no restrictions itself but does not guarantee third-party rights are absent. This project preserves source attribution, does not claim ownership of the source data and does not apply its code license to GEO records. Check original records and applicable requirements before other reuse.

Only public sample accessions, the required clinical label and limited age/hospital metadata are parsed into analytical tables. Contact metadata present in full GEO downloads is not copied into reports. Missing labels and mapping discrepancies are logged explicitly. Matrix and clinical-table checksums bind the dataset and label versions used in a run.
