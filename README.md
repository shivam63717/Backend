## Real Analytics Backend

Production-grade FastAPI service exposing deterministic analytics, ML experiments, and feature engineering APIs. The backend persists metadata in PostgreSQL, runs heavy workloads via Celery/Redis, and avoids all mocked responses.

### Highlights
- Dataset catalog with schema metadata, ingestion tracking, and cached summaries
- Background analytics jobs (descriptive, correlation, quality, time-series) powered by pandas, scipy, statsmodels, Prophet
- Feature engineering pipeline with imputation, encoding, scaling, plus persisted previews
- Scikit-learn experiments (Logistic Regression, Random Forest, Gradient Boosting) with real metrics
- Redis caching, WebSocket job log streaming, Prometheus metrics, structlog JSON logging

### Quickstart
```bash
cp .env.example .env
docker compose up -d postgres redis
uv run alembic upgrade head
uv run python scripts/seed.py
make dev
```

Run the worker in a second terminal:
```bash
make worker
```

### Command Reference
| Command | Description |
| --- | --- |
| `make dev` | Launch FastAPI with reload |
| `make worker` | Start Celery worker |
| `make test` | Run pytest suite with async + Celery eager tests |
| `make lint` | Ruff + mypy |
| `make fmt` | Ruff format + Black |
| `make upgrade` | Apply latest Alembic migrations |
| `make seed` | Load deterministic marketing dataset |

### API Surface (excerpt)
- `GET /api/v1/datasets` – filter/paginate datasets
- `POST /api/v1/datasets` – create dataset + files
- `POST /api/v1/analysis/run` – queue analysis jobs (returns descriptors)
- `GET /api/v1/analysis/jobs/{id}` – poll job status
- `GET /api/v1/analysis/jobs/{id}/results` – normalized metrics/visualizations
- `POST /api/v1/statistics/summary` – synchronous descriptive stats
- `POST /api/v1/features/queue` & `GET /api/v1/features/{id}` – feature pipelines
- `POST /api/v1/experiments` – train ML models with stored runs
- `GET /api/v1/analytics/dashboard` – aggregated KPIs sourced from persisted results
- `GET /api/v1/jobs/{id}/logs` / `ws://.../ws/jobs/{id}` – structured job logs stream

Full request/response samples live in `docs/api.md`. OpenAPI docs served at `/docs`.

### Architecture
```
app/
 ├─ api/ (routers, dependencies, websocket)
 ├─ core/ (config, logging, errors, cache helpers)
 ├─ db/ (async SQLAlchemy, Base)
 ├─ models/ + schemas/
 ├─ repositories/ (per aggregate)
 ├─ services/ (statistics, quality, features, experiments, analytics)
 ├─ tasks/ + workers/ (Celery + Redis job logs)
 └─ utils/ (job log helper, etc.)
```

Refer to `PYTHON_BACKEND_PROMPT.md` for the canonical product specification and acceptance criteria.
