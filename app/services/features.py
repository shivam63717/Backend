from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_feature_pipeline(df: pd.DataFrame) -> tuple[Pipeline, pd.DataFrame]:
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = df.select_dtypes(exclude=["number"]).columns.tolist()

    transformers = []
    if numeric_cols:
        transformers.append(
            (
                "numeric",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler()),
                    ]
                ),
                numeric_cols,
            )
        )
    if categorical_cols:
        transformers.append(
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        (
                            "encode",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                categorical_cols,
            )
        )

    transformer = ColumnTransformer(transformers=transformers)
    pipeline = Pipeline(steps=[("transformer", transformer)])
    features = pipeline.fit_transform(df)
    feature_names = pipeline.named_steps["transformer"].get_feature_names_out()
    transformed_df = pd.DataFrame(features, columns=feature_names)

    return pipeline, transformed_df


def feature_metrics(transformed_df: pd.DataFrame) -> dict[str, Any]:
    return {
        "variance": transformed_df.var().round(4).to_dict(),
        "mean": transformed_df.mean().round(4).to_dict(),
        "shape": transformed_df.shape,
    }

