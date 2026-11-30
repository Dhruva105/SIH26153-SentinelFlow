# SIH26153 SentinelFlow handover

## What is included

- A trained LightGBM multiclass classifier and shared preprocessing/inference pipeline.
- Chunked CIC-IDS2017 inspection and training scripts, six Jupyter notebooks, and recorded experiment outputs.
- FastAPI inference service with single-flow, batch, CSV upload, analytics, model-info, health and session-alert endpoints.
- Next.js/React/TypeScript application with landing page, operations dashboard, traffic upload, methodology, research figures and project information pages.
- IEEE conference-style LaTeX paper with 15 cited references, BibTeX bibliography, PDF and editable Word draft.
- Docker/Compose and Render configuration, GitHub Actions backend test workflow, setup and deployment guides.

The archive does not contain the eight raw CIC-IDS2017 CSV files. Copy the originals into `data/raw/CIC-IDS2017/` before re-running dataset inspection or training. The trained model, reports and figures from the completed run are included.

## Measured experiment

The eight supplied exports contained 2,830,743 flow records, 78 numeric traffic attributes and a `Label` target, with 15 observed labels. The deterministic class-aware, chunk-capped sample retained 48,060 records. A fixed-seed 80/20 stratified record-level holdout produced 38,448 training records and 9,612 test records.

| Model | Accuracy | Macro F1 | Weighted F1 |
|---|---:|---:|---:|
| Decision Tree | 0.9764 | 0.9271 | 0.9772 |
| Extra Trees | 0.9802 | 0.9165 | 0.9795 |
| LightGBM (selected) | 0.9841 | 0.9424 | 0.9842 |

The selected model's balanced accuracy was 0.9503. Full precision values and per-class measures are in `reports/metrics.json` and the CSV files in `reports/`.

## Important evidence limits

- The uploaded 79-column export has no timestamp, flow identifier, source/destination IP, source port or protocol field. It cannot support chronological progression evaluation or future-stage prediction.
- The holdout is record-level, not connection-, session-, duplicate-grouped or chronological. Related records may occur on both sides of the split.
- Heartbleed (11), Web Attack SQL Injection (21) and Infiltration (36) are extremely rare in the full export; their test supports are 2, 4 and 7. Their per-class scores are unstable.
- The model uses class weighting. Random over/undersampling and SMOTE were not compared in this run; exhaustive hyperparameter search and SHAP explanations were not performed.
- UNSW-NB15 was not supplied. Its adapter is only a schema-inspection starting point; no secondary-dataset or cross-dataset result is included.
- The temporal service only aggregates classifications when a parseable timestamp is supplied. The uploaded CIC-IDS2017 exports do not contain one.
- The alert queue is in-memory and session-scoped. Authentication, persistence, live packet ingestion and production SOC integration are not implemented.

## Verification completed

- Backend test suite: 9 passed in the current Python 3.13 environment.
- API smoke test with the persisted model: `/health`, `/model-info`, `/analytics`, `/metrics`, `/alerts`, `/predict`, `/predict/batch` and `/analyze/file` returned expected responses.
- Python sources compile and all six notebook files parse as valid JSON.
- All 13 TypeScript/TSX source files passed TypeScript syntax transpilation with no syntax diagnostics.
- The IEEE PDF was recompiled with 15 bibliography entries, citation references resolved, and visually checked (5 pages). The Word paper was updated to 15 references, rendered and visually checked (4 pages); the references are balanced across two columns.

## Not verified / not completed

- `npm install` timed out in the current environment. The Next.js production build and browser-based responsiveness/accessibility checks are therefore not verified.
- Render/Vercel cloud deployment was not performed.
- Docker image build was not performed.
- No independent clean-machine reproduction was performed. Backend tests were repeated from the extracted ZIP using the current environment, not a newly provisioned Python installation.

## Local start (Windows PowerShell)

Backend, from the repository root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
$env:PYTHONPATH = (Resolve-Path .\backend).Path
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Frontend, in a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Before frontend deployment, set `NEXT_PUBLIC_API_BASE_URL` to the deployed API URL. On the backend, set `CORS_ORIGINS` to the exact frontend origin. Follow `docs/DEPLOYMENT.md` for the GitHub, Render and Vercel steps.
