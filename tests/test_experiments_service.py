import pandas as pd

from app.services import experiments


def test_run_experiment_logistic_regression():
    df = pd.DataFrame(
        {
            "feature_a": [0.1, 0.2, 0.8, 0.9, 0.4, 0.6],
            "feature_b": [1, 2, 3, 4, 5, 6],
            "target": [0, 0, 1, 1, 0, 1],
        }
    )
    result = experiments.run_experiment(df, target="target", algorithm="logistic_regression", hyperparameters={"max_iter": 1000})
    assert 0 <= result["metrics"]["accuracy"] <= 1
    assert "roc_curve" in result["artifacts"]

