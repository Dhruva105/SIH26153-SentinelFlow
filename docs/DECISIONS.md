# Project decision log

| Decision | Rationale | Consequence |
|---|---|---|
| CIC-IDS2017 is the primary dataset | Eight daily CSVs were supplied | The current model and paper results use CIC-IDS2017 only |
| UNSW-NB15 remains a separate adapter | No UNSW-NB15 files were supplied and schemas/taxonomies differ | No concatenation or cross-dataset claims |
| Preserve 15 observed CIC labels | The supplied files contain 15 distinct labels | Sparse labels remain a measurable limitation |
| Remove `Fwd Header Length.1` from predictors | It duplicates `Fwd Header Length` in inspected records | 77 predictors used by the model |
| Convert infinity to missing; median impute | Numeric flow-rate fields contain missing/infinite values | Imputer fitted inside training pipeline; no test leakage from imputation |
| Cap sampled rows by class | Training on all 2.83M rows was unnecessary for the first reproducible experiment | 48,060-row sample; full source counts remain in profile |
| Compare Decision Tree, Extra Trees and LightGBM | Provides a baseline, bagged tree model and boosted-tree model comparison | LightGBM selected by macro-F1 |
| Use 80/20 stratified record-level holdout | Current files lack timestamps, flow IDs, IPs, protocol and source-port keys required for grouping/time split | Report results with explicit duplicate/connection leakage caveat |
| Do not claim temporal progression | No time column or stable ordered flow key exists | Timestamp-aware aggregation is conditional for future inputs, not validated here |
| Use median model confidence severity thresholds | Transparent alert rules: critical >=0.85, high >=0.65, otherwise medium for non-benign classes | Heuristic severity, not calibrated risk probability |
