# Dataset setup

The original eight CIC-IDS2017 CSV files were supplied for the research run but are not copied into this repository or ZIP because they total hundreds of megabytes and remain user-owned source data.

Copy the eight original files into `data/raw/CIC-IDS2017/` before reproducing training. Use the original files unchanged. Run:

```powershell
python scripts/inspect_dataset.py --input-dir data/raw/CIC-IDS2017
python scripts/train_model.py --input-dir data/raw/CIC-IDS2017
```

The `reports/dataset_profile.json` file records the schema and row/label counts from the uploaded source files used in this build. `data/raw/UNSW-NB15/` is reserved for the secondary dataset; no UNSW-NB15 data files were present in the supplied uploads, so no UNSW experiment is claimed.

Official sources:
- CIC-IDS2017: https://www.unb.ca/cic/datasets/ids-2017.html
- UNSW-NB15: https://research.unsw.edu.au/projects/unsw-nb15-dataset
