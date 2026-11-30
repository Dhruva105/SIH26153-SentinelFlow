"""Separate schema adapter for UNSW-NB15.

This adapter is intentionally not connected to the CIC-IDS2017 model. UNSW-NB15
has a different schema and attack taxonomy. It is a preprocessing boundary only;
no UNSW-NB15 files were supplied for this project run.
"""
from __future__ import annotations
import pandas as pd

UNSW_TARGET_CANDIDATES = ("attack_cat", "label")
UNSW_NON_FEATURES = {
    "id", "attack_cat", "label", "srcip", "sport", "dstip", "dsport",
    "stime", "ltime",
}


def inspect_unsw_schema(frame: pd.DataFrame) -> dict:
    columns = {str(col).strip() for col in frame.columns}
    target = next((col for col in UNSW_TARGET_CANDIDATES if col in columns), None)
    if target is None:
        raise ValueError(
            "UNSW-NB15 input must contain 'attack_cat' or 'label'. "
            "This adapter does not map UNSW-NB15 labels into CIC-IDS2017 classes."
        )
    features = [
        col for col in frame.columns
        if str(col).strip() not in UNSW_NON_FEATURES
        and pd.api.types.is_numeric_dtype(frame[col])
    ]
    return {
        "target_column": target,
        "numeric_feature_columns": features,
        "label_values": sorted(frame[target].dropna().astype(str).unique().tolist()),
        "rows": int(len(frame)),
    }
