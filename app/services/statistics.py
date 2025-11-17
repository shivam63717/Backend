from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA


def _select_numeric(df: pd.DataFrame, columns: Iterable[str] | None = None) -> pd.DataFrame:
    subset = df.select_dtypes(include=["number"])
    if columns:
        return subset[[c for c in columns if c in subset.columns]]
    return subset


def compute_descriptive(df: pd.DataFrame) -> dict[str, Any]:
    stats_df = df.describe(include="all").fillna(0)
    summary = stats_df.to_dict()
    modes = {col: df[col].mode(dropna=True).tolist() for col in df.columns}
    summary["modes"] = modes
    return summary


def compute_distribution(df: pd.DataFrame) -> dict[str, Any]:
    numeric_df = _select_numeric(df)
    distribution: dict[str, Any] = {}
    for column in numeric_df.columns:
        series = numeric_df[column].dropna()
        if series.empty:
            continue
        hist, bin_edges = np.histogram(series, bins=min(20, len(series.unique())))
        distribution[column] = {
            "histogram": {
                "bins": bin_edges.round(4).tolist(),
                "counts": hist.tolist(),
            },
            "skewness": stats.skew(series),
            "kurtosis": stats.kurtosis(series),
            "shapiro": _safe_stat_test(stats.shapiro, series),
            "anderson": _safe_anderson(series),
            "iqr": stats.iqr(series),
            "z_score_outliers": series[(np.abs(stats.zscore(series)) > 3)].tolist(),
        }
    return distribution


def compute_correlations(df: pd.DataFrame) -> dict[str, Any]:
    numeric_df = _select_numeric(df)
    if numeric_df.empty:
        return {}

    pearson = numeric_df.corr(method="pearson").fillna(0).round(4).to_dict()
    spearman = numeric_df.corr(method="spearman").fillna(0).round(4).to_dict()
    kendall = numeric_df.corr(method="kendall").fillna(0).round(4).to_dict()

    pca = PCA(n_components=min(3, len(numeric_df.columns)))
    components = pca.fit_transform(numeric_df.fillna(0))
    explained_variance = pca.explained_variance_ratio_.round(4).tolist()

    return {
        "pearson": pearson,
        "spearman": spearman,
        "kendall": kendall,
        "pca": {"explained_variance_ratio": explained_variance},
        "top_pairs": _top_correlations(pearson),
    }


def summarize(df: pd.DataFrame, columns: list[str] | None = None) -> dict[str, Any]:
    working_df = df.copy()
    if columns:
        working_df = df[columns]
    return {
        "descriptive": compute_descriptive(working_df),
        "distribution": compute_distribution(working_df),
        "correlations": compute_correlations(working_df),
    }


def _top_correlations(matrix: dict[str, dict[str, float]], limit: int = 5) -> list[dict[str, Any]]:
    pairs: list[tuple[str, str, float]] = []
    for col, values in matrix.items():
        for row, value in values.items():
            if col == row:
                continue
            pairs.append((col, row, value))
    pairs = sorted(pairs, key=lambda item: abs(item[2]), reverse=True)
    return [{"feature_a": a, "feature_b": b, "correlation": round(v, 4)} for a, b, v in pairs[:limit]]


def _safe_stat_test(test, series: pd.Series) -> dict[str, Any]:
    try:
        stat, pvalue = test(series)
        return {"statistic": float(stat), "pvalue": float(pvalue)}
    except Exception as exc:
        return {"error": str(exc)}


def _safe_anderson(series: pd.Series) -> dict[str, Any]:
    try:
        result = stats.anderson(series)
        return {
            "statistic": float(result.statistic),
            "critical_values": [float(val) for val in result.critical_values],
            "significance_level": [float(val) for val in result.significance_level],
        }
    except Exception as exc:
        return {"error": str(exc)}

