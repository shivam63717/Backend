from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd
from prophet import Prophet
from statsmodels.tsa.seasonal import STL


def analyze_timeseries(df: pd.DataFrame, *, timestamp_col: str, value_col: str) -> dict[str, Any]:
    series = df[[timestamp_col, value_col]].dropna().sort_values(timestamp_col)
    if series.empty:
        return {}

    series[timestamp_col] = pd.to_datetime(series[timestamp_col])
    series.set_index(timestamp_col, inplace=True)
    series = series.asfreq("D").interpolate()

    stl = STL(series, period=7, robust=True)
    result = stl.fit()

    prophet_df = series.reset_index().rename(columns={timestamp_col: "ds", value_col: "y"})
    model = Prophet(interval_width=0.9)
    model.fit(prophet_df)
    horizon = 14
    future = model.make_future_dataframe(periods=horizon)
    forecast = model.predict(future).tail(horizon)

    return {
        "trend": result.trend.round(4).dropna().tolist(),
        "seasonal": result.seasonal.round(4).dropna().tolist(),
        "resid": result.resid.round(4).dropna().tolist(),
        "forecast": {
            "ds": forecast["ds"].dt.strftime("%Y-%m-%d").tolist(),
            "yhat": forecast["yhat"].round(4).tolist(),
            "yhat_lower": forecast["yhat_lower"].round(4).tolist(),
            "yhat_upper": forecast["yhat_upper"].round(4).tolist(),
        },
    }

