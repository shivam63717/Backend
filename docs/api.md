# API Contract (v1)

All endpoints respond with the envelope:

```json
{
  "data": {},
  "meta": {},
  "errors": []
}
```

## Datasets

### List
`GET /api/v1/datasets?page=1&page_size=25&source=internal`

Response excerpt:
```json
{
  "data": [
    {
      "id": "c8a9d6b2-0c64-4a58-a9f5-3c89b125cc55",
      "name": "Marketing Campaign Performance",
      "row_count": 15,
      "schema": {
        "columns": [
          {"name": "order_date", "dtype": "object"},
          {"name": "spend", "dtype": "int64"}
        ]
      },
      "source": "internal",
      "created_at": "2025-11-17T09:00:00Z",
      "updated_at": "2025-11-17T09:00:00Z",
      "files": [
        {"id": "91f...", "path": "data/seed/marketing_campaign.csv", "status": "registered"}
      ]
    }
  ],
  "meta": { "pagination": { "page": 1, "page_size": 25, "pages": 1, "total": 1 } }
}
```

### Create
`POST /api/v1/datasets`

```json
{
  "name": "Experiment Tracking",
  "description": "...",
  "schema": { "columns": [{"name": "feature_a", "dtype": "float"}]},
  "row_count": 2048,
  "source": "external",
  "files": [
    {
      "path": "s3://bucket/path.csv",
      "checksum": "c1c1...",
      "file_type": "csv"
    }
  ]
}
```

## Analysis

### Queue Job
`POST /api/v1/analysis/run`

```json
{
  "dataset_id": "...",
  "analysis_types": ["descriptive", "quality", "correlation"],
  "options": {
    "timeseries": { "timestamp": "order_date", "value": "revenue" },
    "include_histograms": true
  }
}
```

Response:
```json
{
  "data": [
    {
      "id": "a1a87c4d-432d-4fc0-9a3e-2d84742013c9",
      "dataset_id": "5dd4a1f5-8c0c-4a0b-8c6e-8c7ed250b7b1",
      "type": "descriptive",
      "status": "queued",
      "submitted_at": "2025-11-17T10:20:00Z"
    }
  ],
  "meta": { "poll_after_seconds": 5 }
}
```

### Results
`GET /api/v1/analysis/jobs/{job_id}/results`

```json
{
  "data": {
    "job": { "id": "...", "status": "succeeded", "progress_pct": 1.0 },
    "results": [
      {
        "metrics": {
          "descriptive": { "spend": { "mean": 1808.7, "std": 982.1 } },
          "quality": { "duplicates": 0, "uniqueness": 1.0 }
        },
        "visualizations": {
          "distribution": {
            "spend": {
              "histogram": {
                "bins": [800.0, 1240.0, 1680.0, 2120.0, 2560.0],
                "counts": [5, 4, 3, 2]
              }
            }
          }
        }
      }
    ]
  }
}
```

## Statistics Summary
`POST /api/v1/statistics/summary`

```json
{
  "dataset_id": "...",
  "columns": ["spend", "revenue"]
}
```

Response includes descriptive, distribution, and correlation payloads derived from pandas/scipy computations.

## Features

`POST /api/v1/features/queue`

```json
{
  "dataset_id": "...",
  "operations": ["impute", "encode", "scale"],
  "config": {
    "output_format": "parquet"
  }
}
```

Result preview:
```json
{
  "data": {
    "id": "f04c...",
    "status": "running"
  }
}
```

`GET /api/v1/features/{id}` returns the same operation plus `results[0].metrics.mean` and preview rows.

## Experiments

`POST /api/v1/experiments`

```json
{
  "dataset_id": "...",
  "name": "Churn Logistic Regression",
  "algorithm": "logistic_regression",
  "hyperparameters": {
    "max_iter": 500,
    "target_column": "churned"
  }
}
```

`GET /api/v1/experiments/{id}/runs` exposes stored metrics:
```json
{
  "data": [
    {
      "metrics": {
        "accuracy": 0.93,
        "precision": 0.9,
        "recall": 0.88,
        "roc_auc": 0.95
      },
      "artifacts": {
        "feature_importance": { "spend": 0.31, "impressions": 0.28 }
      }
    }
  ]
}
```

## Analytics Dashboard
`GET /api/v1/analytics/dashboard?dataset_id=...`

Returns aggregated KPIs (`datasets`, `experiments`, `experiment_runs`) and rolled-up analysis metrics sourced from persisted rows. Responses are cached in Redis per query tuple.

## Job Logs
`GET /api/v1/jobs/{job_id}/logs` or `ws://host/ws/jobs/{job_id}` streams structured entries:
```json
{
  "job_id": "...",
  "level": "info",
  "message": "Analysis job completed",
  "timestamp": "2025-11-17T10:22:33Z",
  "context": { "dataset": "..." }
}
```

