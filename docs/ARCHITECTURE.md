# Architecture

```text
Browser
  |
  v
Next.js App Router (frontend/)
  |  GET /analytics, /health, /alerts
  |  POST /analyze/file, /predict, /predict/batch
  v
FastAPI (backend/app/main.py)
  |
  +--> Input schema alignment and numeric coercion
  |
  +--> LightGBM Pipeline (models/model.joblib)
  |       +--> Median imputer fitted on training data
  |       +--> LightGBM multiclass classifier
  |
  +--> Session alert queue (in-memory)
  |
  +--> Optional temporal aggregation (timestamp required)
```

## Data flow

1. Source CSV files are inspected without modification.
2. A capped per-class sample is assembled deterministically for model development.
3. Training and test rows are split with stratification.
4. A numeric median imputer and classifier are fitted together as a single scikit-learn pipeline.
5. The best model bundle persists feature order, class list, model, and experiment metrics.
6. FastAPI aligns inference CSV columns to the saved schema and returns class, maximum class probability, and rule-based severity.
7. Timestamp-aware aggregation runs only when a parseable timestamp field exists.

## Trust boundaries

- CSV uploads are treated as untrusted data and are size/row limited.
- No uploaded file is persisted by the API.
- No authentication is configured. Restrict access before exposing it to untrusted users.
- CORS defaults to local development origins; production must set exact frontend origins.
- In-memory alert state is not durable and is not a SOC case-management system.
