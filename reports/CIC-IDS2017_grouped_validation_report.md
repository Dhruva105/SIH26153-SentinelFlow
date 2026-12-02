# SentinelFlow: CIC-IDS2017 grouped validation

**Date:** 2 December 2026  
**Model:** Existing LightGBM configuration, unchanged  
**Dataset:** Eight original CIC-IDS2017 daily CSV files

## Executive summary

- Sample: **48,060** records, **77** numeric features, **15** classes.
- Protocol: **5-fold StratifiedGroupKFold**, groups are hashes of complete numeric feature rows; Label is excluded from the group key.
- Exact feature groups: **43,173**.
- Duplicate rows beyond unique groups: **4,887**.
- Exact feature groups with conflicting labels: **0**.
- Out-of-fold accuracy: **98.29%**.
- Macro precision: **93.41%**.
- Macro recall: **91.91%**.
- Macro F1: **0.9255**.
- Weighted F1: **0.9831**.
- Correct / incorrect predictions: **47,237 / 823**.
- Mean fold accuracy: **98.29% ± 0.033 percentage points SD**.
- Mean fold macro F1: **0.9250 ± 0.0078 SD**.

## Fold results

| Fold | Test records | Accuracy | Macro F1 | Weighted F1 |
|---:|---:|---:|---:|---:|
| 1 | 9,612 | 98.23% | 0.9116 | 0.9825 |
| 2 | 9,612 | 98.29% | 0.9254 | 0.9832 |
| 3 | 9,612 | 98.31% | 0.9276 | 0.9835 |
| 4 | 9,611 | 98.29% | 0.9314 | 0.9834 |
| 5 | 9,613 | 98.30% | 0.9288 | 0.9832 |

## Key class results

| Class | Precision | Recall | F1 | Support | Source day |
|---|---:|---:|---:|---:|---|
| Web Attack XSS | 45.26% | 51.23% | 0.4806 | 652 | Thursday |
| Web Attack Sql Injection | 81.25% | 61.90% | 0.7027 | 21 | Thursday |
| Web Attack Brute Force | 77.05% | 73.52% | 0.7525 | 1,507 | Thursday |
| Infiltration | 100.00% | 94.44% | 0.9714 | 36 | Thursday |
| BENIGN | 99.84% | 99.76% | 0.9980 | 12,000 | All five days |

## Main error pattern

The largest confusion is between the two web-attack labels:

- Web Attack Brute Force predicted as Web Attack XSS: **397**.
- Web Attack XSS predicted as Web Attack Brute Force: **314**.

Together, these account for **711 of 823** incorrect predictions. These classes are the main candidates for further investigation.

## Feature importance

The highest mean split-importance features across the five LightGBM fits are:

1. Flow IAT Min
2. Fwd IAT Min
3. Init_Win_bytes_forward
4. Init_Win_bytes_backward
5. Flow Duration
6. Destination Port
7. Bwd Packets/s
8. Fwd IAT Total
9. Flow Packets/s
10. Flow IAT Mean

Split importance describes how often a feature is used by the model. It is not causal evidence or a per-record explanation.

## Method and interpretation limits

1. The sampler mirrors the existing training script: 100,000-row chunks, up to 1,800 records per class per chunk, then a maximum of 12,000 per class overall, with seed 42.
2. Every fold independently fits median imputation and the existing LightGBM hyperparameters. The deployed model artifact was not replaced.
3. Exact duplicate numeric rows are grouped into the same fold. The supplied CSVs do not contain stable flow/session identifiers, so near-duplicate sessions with slightly different feature values may still cross folds.
4. All attack classes in this export occur on one capture day each; only BENIGN spans all five days. The grouped split therefore does **not** establish generalization to a new capture day, a new network or a different collection environment.
5. Rare supports are small: Heartbleed 11, Infiltration 36, and SQL Injection 21. Their per-class results are uncertain.
6. The dataset has no reliable timestamps in the supplied export. This evaluates flow classification only, not temporal progression or future-stage prediction.

The previous record-level holdout reported 98.41% accuracy and 0.9424 macro F1. The new exact-duplicate-grouped result is 98.29% accuracy and 0.9255 macro F1. The protocols differ, so they are not a like-for-like comparison.

See the PDF and CSV files in the downloadable validation package for charts, confusion matrix counts, all per-class results, fold details, feature importance and all out-of-fold predictions.


## Source-file provenance check

The eight CSVs read for this run contain **2,699,055 rows**. The repository's existing `reports/dataset_profile.json` records **2,830,743 rows**, a difference of **131,688**. The accessible Wednesday CSV contained **561,015 rows**, while the saved profile lists **692,703** for that file. The grouped metrics in this report describe the files actually processed. Reconcile the Wednesday file version before claiming that this run exactly reproduces the saved dataset profile.
