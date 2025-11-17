from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def supported_algorithms() -> dict[str, type]:
    return {
        "logistic_regression": LogisticRegression,
        "random_forest": RandomForestClassifier,
        "gradient_boosting": GradientBoostingClassifier,
    }


def run_experiment(df: pd.DataFrame, target: str, algorithm: str, hyperparameters: dict[str, Any]) -> dict[str, Any]:
    if target not in df.columns:
        raise ValueError(f"Target column {target} missing from dataframe")

    X = df.drop(columns=[target])
    y = df[target]

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler(with_mean=False)),
            ("model", _build_model(algorithm, hyperparameters)),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, random_state=42)
    start = time.perf_counter()
    pipeline.fit(X_train, y_train)
    duration_ms = int((time.perf_counter() - start) * 1000)

    y_pred = pipeline.predict(X_test)
    y_scores = pipeline.predict_proba(X_test)[:, 1] if hasattr(pipeline.named_steps["model"], "predict_proba") else y_pred

    roc_auc = roc_auc_score(y_test, y_scores)
    precision, recall, _ = precision_recall_curve(y_test, y_scores)
    pr_auc = np.trapz(recall, precision)

    metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }

    fpr, tpr, thresholds = roc_curve(y_test, y_scores)

    feature_importance = getattr(pipeline.named_steps["model"], "feature_importances_", None)
    if feature_importance is not None:
        feature_map = {feature: float(weight) for feature, weight in zip(X.columns, feature_importance)}
    else:
        feature_map = {}

    return {
        "metrics": metrics,
        "artifacts": {
            "roc_curve": {"fpr": fpr.round(4).tolist(), "tpr": tpr.round(4).tolist(), "thresholds": thresholds.round(4).tolist()},
            "precision_recall": {"precision": precision.round(4).tolist(), "recall": recall.round(4).tolist()},
            "feature_importance": feature_map,
        },
        "duration_ms": duration_ms,
    }


def _build_model(algorithm: str, hyperparameters: dict[str, Any]):
    algorithms = supported_algorithms()
    if algorithm not in algorithms:
        raise ValueError(f"Unsupported algorithm {algorithm}")
    model_cls = algorithms[algorithm]
    return model_cls(**hyperparameters)

