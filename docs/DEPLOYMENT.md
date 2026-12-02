# Deployment guide

## Architecture

- Frontend: Next.js App Router, TypeScript, React and Recharts. Deploy as a Vercel project rooted at `frontend/`.
- Backend: FastAPI with the trained LightGBM artifact. Deploy as a Render Docker web service using `render.yaml` or `backend/Dockerfile`.
- Model artifact: `models/model.joblib` is approximately 3 MB and is copied into the backend image.
- Raw CIC-IDS2017 source CSVs are not uploaded to either host.

Current provider documentation consulted on 30 November 2026:
- Render FastAPI deployment: https://render.com/docs/deploy-fastapi
- Next.js deployment options: https://nextjs.org/docs/app/getting-started/deploying
- Vercel FastAPI deployment: https://vercel.com/kb/guide/ship-a-fastapi-app-on-vercel

Provider plans and limits can change. Confirm the current account-specific memory, request size, execution time and pricing limits before deployment.

## 1. Push the project to GitHub

From the extracted repository folder:

```powershell
git init
git add .
git status
git commit -m "Initial SentinelFlow SIH26153 implementation"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPOSITORY>.git
git push -u origin main
```

Review `git status` before committing. The `.gitignore` excludes raw data, `.env` files, caches, `node_modules` and virtual environments.

## 2. Deploy the API on Render

1. Create a new Web Service and connect the GitHub repository.
2. Choose Docker runtime.
3. Set the Docker context to the repository root and Dockerfile path to `backend/Dockerfile`, or use the supplied Blueprint file.
4. Add environment variables:
   - `MODEL_PATH=/workspace/models/model.joblib`
   - `CORS_ORIGINS=https://<YOUR_FRONTEND_DOMAIN>`
   - `MAX_UPLOAD_BYTES=52428800`
   - `MAX_UPLOAD_ROWS=100000`
5. Deploy and open `https://<YOUR_API_HOST>/health`.
6. Confirm `model_ready` is `true`, then open `/docs`.

The API is intentionally stateless except for an in-memory session alert queue. Alerts disappear when the service restarts or scales to another instance. Add a persistent database and authentication before treating alerts as operational records.

## 3. Deploy the frontend on Vercel

1. Import the GitHub repository into Vercel.
2. Set the project root directory to `frontend`.
3. Use the Next.js preset. Install command: `npm install`; build command: `npm run build`.
4. Add `NEXT_PUBLIC_API_BASE_URL=https://<YOUR_API_HOST>` to the Production and Preview environments as appropriate.
5. Deploy.
6. Add the exact deployed frontend origin to the backend `CORS_ORIGINS` variable and redeploy the API.

`NEXT_PUBLIC_` variables are embedded into the frontend bundle. Do not place secrets in them.

## 4. Verify the deployed system

- `GET /health`: service responds and reports model readiness.
- `GET /model-info`: selected model, feature count and class list are present.
- `GET /analytics`: source profile and measured experiment results load.
- `POST /predict`: one numeric flow returns predicted label, confidence, malicious flag and severity.
- `POST /analyze/file`: compatible CSV upload returns a prediction preview and explicit timestamp availability. If the CSV includes non-empty `Label` values, it also returns batch accuracy, macro precision/recall/F1, weighted F1, per-class metrics and a confusion matrix. `Label` is used only after prediction for evaluation and is never a model input.
- Frontend `/dashboard`: historical metrics appear; live API status shows connected.
- Upload a small CSV with the required numeric CIC-IDS2017-compatible fields and confirm that batch results render.\n- Upload a labelled CSV with a `Label` column and verify the ground-truth evaluation report. Upload an unlabelled CSV and verify that predictions still work while evaluation is marked unavailable.

## Evaluation interpretation

Batch evaluation compares predictions with the uploaded `Label` column. It is descriptive for that uploaded file. Do not describe it as an independent test score unless the uploaded records were held out from model training, preprocessing fitting, hyperparameter selection and model selection. CIC-IDS2017 data can contain duplicate or closely related flows; record-level splits may leak related flows across partitions. The dashboard's saved experiment metrics and per-upload metrics are separate results and must not be combined.

## 5. Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| `/health` says `model_ready: false` | Model artifact missing from image | Confirm `models/model.joblib` exists in repository and Docker context |
| API returns 503 | Model failed to load | Inspect Render logs; verify `MODEL_PATH` and Python package compatibility |
| Browser CORS error | Frontend origin not allowed | Set exact origin in `CORS_ORIGINS`, no trailing slash |
| Frontend shows saved results only | API is unreachable | Check `NEXT_PUBLIC_API_BASE_URL`, backend health and HTTPS |
| CSV upload returns 413 | Upload or row limit exceeded | Reduce CSV size/rows or adjust host limits cautiously |
| Model feature mismatch | Input columns differ | Include numeric CIC-IDS2017-compatible fields; missing columns are imputed but incompatible schemas may reduce validity |\n| Evaluation unavailable | CSV has no usable `Label` column | Predictions remain available; accuracy and class metrics require ground-truth labels |
| Slow cold start | Free-tier service spin-down | Check current plan behavior and logs; don't assume always-on capacity |

## Duplicate-grouped validation

A separate local research experiment evaluates the existing LightGBM settings with five-fold `StratifiedGroupKFold`. The grouping key is a hash of the complete numeric feature row; the `Label` target is excluded. This keeps exact duplicate model-input rows together in one fold and avoids the same exact numeric feature vector appearing in both train and test.

The script also reports capture-day presence for each class because CIC-IDS2017 attack labels are strongly associated with collection days. Day/class overlap is a dataset limitation, not the primary fold grouping.

Install report dependencies from the repository root:

```powershell
pip install -r requirements-research.txt
```

Place the eight original CIC-IDS2017 CSVs in `data/raw/CIC-IDS2017/`, then run:

```powershell
python scripts/evaluate_grouped_validation.py --input-dir data/raw/CIC-IDS2017
```

The script writes a PDF and Markdown report plus JSON/CSV out-of-fold predictions, fold summaries, per-class metrics, misclassification pairs, feature importance, and exact-feature groups with conflicting labels. Results are saved separately under `reports/` and figures under `research/figures/`. The script does not replace the deployed model artifact.

Interpretation limits:
- Exact-row grouping does not detect near-duplicate flows or repeated sessions with slightly different feature values. The CSV export lacks a stable flow/session ID.
- Labels are associated with capture days. The per-class source-day audit must be considered when interpreting generalisation.
- Identical numeric inputs with different labels indicate ambiguous source records and are listed in a separate diagnostic.
- This experiment evaluates CIC-IDS2017 flow classification, not live traffic or temporal attack progression.

## Local alternative

```powershell
docker compose up --build
```

The Compose file exposes the backend on port 8000. Run the Next.js development server from `frontend/` separately.
