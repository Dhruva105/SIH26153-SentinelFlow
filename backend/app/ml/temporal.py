from __future__ import annotations

import pandas as pd


def analyse_temporal(
    source: pd.DataFrame,
    predictions: pd.DataFrame,
    timestamp_candidates: tuple[str, ...] = ("Timestamp", "timestamp", "Flow Start"),
    window: str = "5min",
) -> dict:
    """Summarise observed traffic windows only; does not forecast future attack stages."""
    timestamp_col = next((c for c in timestamp_candidates if c in source.columns), None)
    if timestamp_col is None:
        return {
            "available": False,
            "reason": "No timestamp column was present in the uploaded flow table.",
            "claim_boundary": (
                "Flow-level classifications are available, but chronological attack "
                "progression cannot be established without timestamps or ordered flow records."
            ),
            "windows": [],
        }

    times = pd.to_datetime(source[timestamp_col], errors="coerce", utc=True)
    valid = times.notna()
    if not valid.any():
        return {
            "available": False,
            "reason": f"Column '{timestamp_col}' did not contain parseable timestamps.",
            "claim_boundary": "No temporal claim is made because timestamps could not be parsed.",
            "windows": [],
        }

    work = pd.DataFrame({
        "timestamp": times[valid],
        "predicted_label": predictions.loc[valid, "predicted_label"].astype(str),
        "is_malicious": predictions.loc[valid, "is_malicious"].astype(bool),
    }).set_index("timestamp").sort_index()

    grouped = work.resample(window)
    result = grouped.agg(
        flow_count=("predicted_label", "size"),
        malicious_count=("is_malicious", "sum"),
    ).fillna(0)
    result["malicious_rate"] = (
        result["malicious_count"] / result["flow_count"].clip(lower=1)
    )
    result = result[result["flow_count"] > 0].reset_index()
    result["timestamp"] = result["timestamp"].astype(str)

    return {
        "available": True,
        "timestamp_column": timestamp_col,
        "window": window,
        "claim_boundary": (
            "These are observed predictions grouped by timestamp. They describe temporal "
            "co-occurrence and changes in recorded traffic; they do not predict future stages."
        ),
        "windows": result.to_dict(orient="records"),
    }
