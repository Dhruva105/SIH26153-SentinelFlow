# SentinelFlow: Network Attack Progression Classification

**SIH 2026 · Problem Statement SIH26153 · INT396 · Lovely Professional University**

SentinelFlow is a research prototype for supervised multiclass classification of CIC-IDS2017 network-flow records. It pairs a reproducible Python training pipeline and FastAPI inference service with a Next.js security analytics interface.

> **Research boundary:** The eight supplied CIC-IDS2017 CSV files contain 2,830,743 rows, 78 numeric feature columns and a `Label` target. The files do not include a timestamp, flow identifier, source IP, destination IP or source port. The current experiment therefore evaluates flow-level classification only. The temporal service is enabled only for future inputs that actually contain a parseable timestamp. It groups observed classifications; it does not predict future attack stages.

## Current experimental run

The executed training run scanned all eight uploaded daily CSVs and retained a deterministic class-aware, chunk-capped sample of 48,060 records. The 80/20 stratified record-level split produced 38,448 training records and 9,612 test records. The final pipeline selected LightGBM after comparison with Decision Tree and Extra Trees.

| Model | Accuracy | Macro F1 | Weighted F1 | Training time |
|---|---:|---:|---:|---:|
| Decision Tree | 97.64% | 0.9271 | 0.9772 | 1.232 s |
| Extra Trees | 98.02% | 0.9165 | 0.9795 | 1.230 s |
| **LightGBM (selected)** | **98.41%** | **0.9424** | **0.9842** | 9.646 s |

Exact values, including precision, recall and per-class support, are preserved in `reports/metrics.json` and the CSV reports.

### Evaluation cautions

- The split is record-level. The supplied export lacks the flow/session keys needed to keep related flows in one partition. Duplicates or correlated records may cross train/test boundaries.
- Full-export supports for Heartbleed, SQL Injection and Infiltration are 11, 21 and 36. Their test supports are 2, 4 and 7; these class-level estimates are unstable.
- Dataset audits have documented traffic-generation, flow-construction and labelling issues in CIC-IDS2017. This project has not reconstructed the PCAP traffic or independently validated the original labels.
- UNSW-NB15 was not present in the uploaded files. The repository has a separate schema-inspection adapter, but no UNSW experiment or cross-dataset performance result is claimed.

## Repository layout

```text
backend/         FastAPI service, model inference, temporal aggregation, tests
frontend/        Next.js App Router interface, dashboard and research pages
data/            Dataset setup instructions; raw files are not redistributed
models/          Trained LightGBM pipeline artifact
notebooks/       Six reproducible research notebooks
reports/         Dataset profile, metrics, per-class report and model comparison
research/        IEEE paper sources and figures
scripts/         Dataset inspection and model training
docs/            Architecture, deployment, decisions, experiment log and QA notes
tests/           Project-level checks
```

## Dataset setup

The original user-uploaded CIC-IDS2017 files are not duplicated inside the ZIP. Copy the eight original CSV files into:

```text
data/raw/CIC-IDS2017/
```

The dataset files should remain unchanged. Required files:

- `Monday-WorkingHours.pcap_ISCX.csv`
- `Tuesday-WorkingHours.pcap_ISCX.csv`
- `Wednesday-workingHours.pcap_ISCX.csv`
- `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv`
- `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv`
- `Friday-WorkingHours-Morning.pcap_ISCX.csv`
- `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv`
- `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`

The uploaded DDoS filename has an additional `(1)` suffix. The scripts accept arbitrary `.csv` filenames in the directory.

Official CIC-IDS2017 page: https://www.unb.ca/cic/datasets/ids-2017.html  
Official UNSW-NB15 page: https://research.unsw.edu.au/projects/unsw-nb15-dataset

## Run the backend locally (Windows PowerShell)

Python 3.13 is recommended for the packaged backend, matching the environment used to create the persisted model artifact.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
$env:PYTHONPATH = (Resolve-Path .\backend).Path
uvicorn app.main:app --app-dir backend --reload --port 8000
```

The persisted model is included at `models/model.joblib`. Test the API at:

- Health: http://localhost:8000/health
- API docs: http://localhost:8000/docs
- Model info: http://localhost:8000/model-info

## Run the frontend locally

Open a second PowerShell window:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000. The frontend uses `NEXT_PUBLIC_API_BASE_URL` from `frontend/.env.local`.

## Reproduce the experiment

After copying the raw CIC-IDS2017 CSVs into the dataset directory:

```powershell
python scripts\inspect_dataset.py --input-dir data\raw\CIC-IDS2017
python scripts\train_model.py --input-dir data\raw\CIC-IDS2017
```

The training script uses a deterministic per-class sample, a fixed seed, a stratified holdout, and compares Decision Tree, Extra Trees and LightGBM. It writes a new model artifact and refreshes metrics, class reports and figures.

## Duplicate-grouped validation

To evaluate the current LightGBM configuration while preventing **exact duplicate numeric feature rows** from crossing train/test folds, run the separate grouped-validation experiment. It uses `StratifiedGroupKFold` with a fingerprint of each complete numeric feature row as the group. The target `Label` is excluded from the fingerprint. All rows with identical model inputs are therefore assigned to the same fold.

The experiment also reports the capture days on which each label occurs. This is important because CIC-IDS2017's attack labels are strongly tied to collection days. The source-day audit exposes that dataset limitation; it is not used as the primary split because most attack types occur on only one day.

Install the report dependencies:

```powershell
pip install -r requirements-research.txt
```

Run from the repository root after placing the eight original files in `data/raw/CIC-IDS2017/`:

```powershell
python scripts/evaluate_grouped_validation.py --input-dir data/raw/CIC-IDS2017
```

The default run uses five stratified grouped folds, the same deterministic class-aware sample caps as the existing training script, and the existing LightGBM settings. It reports out-of-fold metrics, fold-to-fold variability, actual/predicted distributions, top misclassification pairs, feature-importance stability, and exact-feature groups with conflicting labels. It does not retrain or replace `models/model.joblib`.

Outputs are written separately:
- `reports/CIC-IDS2017_grouped_validation_report.pdf` and `.md`
- `reports/grouped_validation.json`
- `reports/grouped_validation_folds.csv`
- `reports/grouped_validation_per_class.csv`
- `reports/grouped_validation_misclassification_pairs.csv`
- `reports/grouped_validation_oof_predictions.csv`
- `reports/grouped_validation_feature_importance.csv`
- `reports/grouped_validation_duplicate_label_conflicts.csv`
- `research/figures/grouped_*.png`

Exact-row grouping prevents identical numeric feature vectors from appearing in both train and test. It cannot detect near-duplicate flows or repeated sessions with slightly different statistics because the supplied CSV export has no stable flow/session identifier. Capture-day/class overlap is reported so the collection design is visible. Results are still dataset-specific and must not be presented as production-network performance or temporal attack-progression evidence.

## Tests

```powershell
$env:PYTHONPATH = (Resolve-Path .\backend).Path
pytest backend\tests -q
```

## Docker (local)

Run from the repository root:

```powershell
docker compose up --build
```

The API is available at http://localhost:8000. Start the frontend separately with `npm run dev`.

## Deployment

See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). The intended separation is Next.js on Vercel and FastAPI on Render. Set `NEXT_PUBLIC_API_BASE_URL` to the deployed API origin and set `CORS_ORIGINS` on the backend to the exact Vercel origin. Keep environment secrets outside GitHub.

## Research deliverables

- `research/paper/IEEE_Paper.tex`
- `research/paper/references.bib`
- `research/paper/IEEE_Paper.pdf`
- `research/paper/IEEE_Paper.docx`
- `reports/metrics.json`
- `research/figures/`

The IEEE paper includes 15 references and uses the measured experiment above. It explicitly reports the record-level split limitation and missing temporal metadata. References are cited in the body, and the bibliography is available in both LaTeX/BibTeX and editable Word formats. Read the paper's limitations before academic submission.

## Student and project

**Author:** Dhruv Pal  
**Department:** Computer Science and Engineering  
**Institution:** Lovely Professional University, Punjab, India  
**Course:** INT396  
**Project:** SIH 2026 · SIH26153 · Network Attack Progression Classification

This project is a research prototype and should not be used as a production intrusion detection system without additional validation, operational telemetry, security hardening and independent evaluation.
