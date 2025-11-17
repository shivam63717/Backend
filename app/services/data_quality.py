from __future__ import annotations

from hashlib import md5
from typing import Any, Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def evaluate_quality(df: pd.DataFrame) -> dict[str, Any]:
    missing = df.isnull().mean().round(4).to_dict()
    duplicate_hashes = df.apply(lambda row: md5(str(tuple(row)).encode()).hexdigest(), axis=1)
    duplicates = int(duplicate_hashes.duplicated().sum())
    uniqueness = 1 - (duplicates / max(len(df), 1))

    numeric_df = df.select_dtypes(include=["number"]).fillna(0)
    if not numeric_df.empty:
        iso = IsolationForest(random_state=42, n_estimators=100, contamination="auto")
        anomaly_flags = iso.fit_predict(numeric_df)
        anomalies = (anomaly_flags == -1).sum()
    else:
        anomalies = 0

    completeness = 1 - df.isnull().sum().sum() / (len(df) * max(len(df.columns), 1))

    return {
        "missing_rate": missing,
        "duplicates": duplicates,
        "uniqueness": round(float(uniqueness), 4),
        "completeness": round(float(completeness), 4),
        "anomalies": int(anomalies),
    }

