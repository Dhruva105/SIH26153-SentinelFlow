# Experiment log

**Run date:** 30 November 2026  
**Primary dataset:** Eight uploaded CIC-IDS2017 daily CSVs  
**Seed:** 42  
**Sampling:** 1,800 rows per class per 100,000-row chunk, then cap at 12,000 rows per class  
**Sample retained:** 48,060  
**Split:** 80/20 stratified record-level holdout  
**Train/test:** 38,448 / 9,612  
**Feature count:** 77  
**Classes:** 15

## Model comparison

Exact machine-readable values are in `reports/model_comparison.csv` and `reports/metrics.json`.

- Decision Tree: macro-F1 0.9271, weighted-F1 0.9772.
- Extra Trees: macro-F1 0.9165, weighted-F1 0.9795.
- LightGBM: macro-F1 0.9424, weighted-F1 0.9842; selected.

## Selected model metrics

- Accuracy: 0.9841
- Macro precision: 0.9360
- Macro recall: 0.9503
- Macro F1: 0.9424
- Weighted F1: 0.9842
- Balanced accuracy: 0.9503
- Training time: 9.646 seconds (measured in this run)
- Test prediction time: 0.553 seconds (for 9,612 rows, measured in this run)

## Interpretation restrictions

The strong aggregate scores should not be read as production detection performance. The sample is capped by class and the holdout is record-level. The export does not include fields needed for duplicate/session-aware or chronological splitting. Very rare labels have tiny supports in the holdout.

No UNSW-NB15 experiment was run. No temporal progression experiment was run. No live traffic test was run.
