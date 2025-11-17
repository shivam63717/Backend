from pathlib import Path

import pandas as pd

from app.services import statistics


def test_statistics_summary(tmp_path: Path):
    df = pd.DataFrame(
        {
            "spend": [100, 200, 300, 400],
            "revenue": [150, 260, 330, 420],
        }
    )
    summary = statistics.summarize(df)
    assert summary["descriptive"]["spend"]["mean"] == 250.0
    assert "pearson" in summary["correlations"]

