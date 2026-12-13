# Local real qPCR datasets

This directory is reserved for immutable source datasets downloaded with:

```bash
python scripts/download_public_datasets.py --source all
```

The downloader writes raw files and a SHA-256 retrieval manifest here. Do not edit raw files. Processed/normalized data must be written to a separate derived-data directory with a reproducible script and source-to-output lineage.

Raw research datasets are intentionally excluded from Git. Arizona SARS-CoV-2 row-level data is excluded from the downloader until its reuse terms and data-governance requirements are confirmed.

See [docs/DATASET_INVENTORY.md](../../docs/DATASET_INVENTORY.md).
