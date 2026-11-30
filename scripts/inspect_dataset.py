from __future__ import annotations
import argparse
import json
from collections import Counter
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ml.pipeline import normalise_columns, normalise_label, select_feature_columns


def inspect(input_dir: Path) -> dict:
    files = sorted(input_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {input_dir}")
    result = {
        "name": "CIC-IDS2017",
        "total_rows": 0,
        "raw_columns": None,
        "raw_feature_columns": None,
        "class_distribution": Counter(),
        "file_rows": {},
        "file_class_distribution": {},
        "numeric_missing_cells": 0,
        "numeric_infinite_cells": 0,
        "schema_consistent": True,
        "source_files": [],
        "timestamp_available": False,
    }
    first_schema = None
    for path in files:
        print(f"Inspecting {path.name}", flush=True)
        labels = Counter()
        rows = 0
        schema = None
        for chunk in pd.read_csv(path, encoding="utf-8-sig", chunksize=100_000, low_memory=False):
            chunk.columns = normalise_columns(chunk.columns.tolist())
            schema = chunk.columns.tolist()
            if first_schema is None:
                first_schema = schema
            elif schema != first_schema:
                result["schema_consistent"] = False
            chunk_rows = len(chunk)
            rows += chunk_rows
            result["total_rows"] += chunk_rows
            if "Label" in chunk:
                current = chunk["Label"].map(normalise_label).value_counts().to_dict()
                labels.update(current)
                result["class_distribution"].update(current)
            numeric = chunk.select_dtypes(include=[np.number])
            result["numeric_missing_cells"] += int(numeric.isna().sum().sum())
            array = numeric.to_numpy(dtype="float64", copy=False)
            result["numeric_infinite_cells"] += int(np.isinf(array).sum())
        result["file_rows"][path.name] = rows
        result["file_class_distribution"][path.name] = dict(labels)
        result["source_files"].append(path.name)
    result["class_distribution"] = dict(result["class_distribution"])
    result["raw_columns"] = len(first_schema or [])
    result["raw_feature_columns"] = max(0, len(first_schema or []) - 1)
    result["timestamp_available"] = any(
        c.lower() in {"timestamp", "flow start", "stime"} for c in (first_schema or [])
    )
    result["model_feature_columns"] = len([
        c for c in first_schema or [] if c not in {
            "Label", "Timestamp", "Flow ID", "Source IP", "Destination IP",
            "Source Port", "Protocol", "Fwd Header Length.1"
        }
    ])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data/raw/CIC-IDS2017")
    args = parser.parse_args()
    profile = inspect(args.input_dir)
    out = ROOT / "reports/dataset_profile.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print(json.dumps(profile, indent=2))
