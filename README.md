# FinOps Analytics

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abhisheksawant52/finops-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/abhisheksawant52/finops-analytics/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

Ingest multi-cloud billing data, analyze spend, and detect cost anomalies —
served through a FastAPI service with Grafana and Streamlit dashboards.

## Overview

FinOps Analytics turns raw cloud billing exports into actionable cost insight.
It ingests AWS Cost and Usage Reports (CUR), Azure Cost Management exports, and
GCP billing exports, normalizes each into a single `CostRecord` schema, and
stores them in an analytics warehouse.

On top of that store it provides aggregation (by service, account, region, or
tag), daily/monthly rollups, month-over-month trend analysis, and statistical
anomaly detection using a rolling-window z-score. Results are exposed through a
small HTTP API and visualized in ready-made dashboards.

It is aimed at platform, FinOps, and SRE teams who want a self-hostable,
vendor-neutral foundation for cost visibility and anomaly alerting rather than a
proprietary SaaS.

## Architecture

```mermaid
flowchart LR
    subgraph Sources[Billing Sources]
        A1[AWS CUR]
        A2[Azure Cost Mgmt]
        A3[GCP Billing]
    end
    B[Ingestion pipeline] --> C[(Analytics store<br/>PostgreSQL)]
    A1 --> B
    A2 --> B
    A3 --> B
    C --> D[Analytics<br/>aggregation / trends]
    C --> E[Anomaly detector<br/>z-score]
    D --> F[FastAPI API]
    E --> F
    C --> G[Grafana]
    F --> H[Streamlit]
```

Components:

- **Ingestion pipeline** (`ingestion.py`) — load + normalize provider exports.
- **Analytics store** — PostgreSQL/RDS with in-place CUR querying via Athena.
- **Analytics engine** (`analytics.py`) — aggregation, rollups, MoM change.
- **Anomaly detector** (`anomaly.py`) — rolling z-score with seasonal option.
- **API** (`main.py`) — FastAPI service and health/readiness probes.
- **Dashboards** — Grafana JSON and a Streamlit app.

## Features

- Multi-cloud ingestion: AWS CUR, Azure, and GCP exports (parquet/csv).
- Common normalized cost schema across providers.
- Aggregation by service, account, region, provider, or tag.
- Daily and monthly rollups and month-over-month change.
- Statistical anomaly detection (rolling-window z-score, seasonal baseline).
- REST API for costs, anomalies, and triggering ingestion.
- Grafana dashboard and Streamlit app out of the box.
- Container image, Helm chart, Kubernetes manifests, and Terraform for infra.

## Tech Stack

Python 3.11+ · FastAPI · Uvicorn · Pydantic · pandas · NumPy · SQLAlchemy ·
PyArrow · Streamlit · Grafana · Terraform (AWS) · Helm · Docker · GitHub Actions

## Getting Started

### Prerequisites

- Python 3.11 or newer
- `make` (optional, for convenience targets)
- Docker (optional, for the container image)

### Install

```bash
python -m venv .venv && source .venv/bin/activate
make install            # pip install -e ".[dev]"
cp .env.example .env    # then edit values
```

### Run the API

```bash
make run                # uvicorn finops_analytics.main:app --port 8000
# or directly:
uvicorn finops_analytics.main:app --host 0.0.0.0 --port 8000
```

Visit http://localhost:8000/docs for the OpenAPI UI.

### Ingest billing data

```bash
make ingest FILE=/data/cur/2026-07-01.parquet PROVIDER=aws
# or:
finops-ingest /data/cur/2026-07-01.parquet --provider aws
```

### Run the dashboards

```bash
pip install -e ".[dashboards]"
streamlit run dashboards/streamlit_app.py
```

Import `dashboards/grafana-cost-overview.json` into Grafana (PostgreSQL data
source) for the Grafana view.

## Project Structure

```
.
├── src/finops_analytics/     # application package
│   ├── main.py               # FastAPI app + routes
│   ├── config.py             # pydantic-settings configuration
│   ├── logging_config.py     # structured logging
│   ├── models.py             # CostRecord, CostQuery, Anomaly, ...
│   ├── ingestion.py          # AWS/Azure/GCP loaders + normalization
│   ├── analytics.py          # aggregation, rollups, trends
│   ├── anomaly.py            # z-score anomaly detection
│   ├── repository.py         # SQLAlchemy data access layer
│   └── service.py            # orchestration for the API
├── dashboards/               # Grafana JSON + Streamlit app
├── terraform/                # AWS CUR + warehouse infrastructure
│   ├── modules/{cur,warehouse}
│   └── environments/{dev,prod}
├── helm/                     # Helm chart for the API
├── kubernetes/               # deployment, service, ingestion CronJob
├── architecture/             # architecture doc + mermaid diagram
├── docs/                     # operations runbook
├── tests/                    # pytest suite
└── .github/workflows/ci.yml  # CI pipeline
```

## Configuration

Configuration is read from the environment (see `.env.example`).

| Variable                   | Default                    | Description                             |
| -------------------------- | -------------------------- | --------------------------------------- |
| `HOST`                     | `0.0.0.0`                  | API bind address.                       |
| `PORT`                     | `8000`                     | API bind port.                          |
| `LOG_LEVEL`                | `INFO`                     | Root log level.                         |
| `DATABASE_URL`             | `postgresql+psycopg://...` | Analytics store connection URL.         |
| `AWS_REGION`               | `us-east-1`                | Default AWS region.                     |
| `CUR_S3_BUCKET`            | _(empty)_                  | Bucket holding AWS CUR exports.         |
| `AZURE_STORAGE_ACCOUNT`    | _(empty)_                  | Azure Cost Management export account.   |
| `GCP_BILLING_BUCKET`       | _(empty)_                  | GCS bucket for GCP billing exports.     |
| `ANOMALY_ZSCORE_THRESHOLD` | `3.0`                      | Absolute z-score flagged as an anomaly. |
| `ANOMALY_WINDOW`           | `7`                        | Rolling window (periods) for baselines. |

## Deployment

- **Container**: `make docker-build` builds a multi-stage, non-root image
  exposing port `8000` with a `/health` healthcheck.
- **Kubernetes**: apply `kubernetes/` (deployment, service, ingestion CronJob).
- **Helm**: `helm install finops-analytics ./helm` deploys the API with an HPA,
  service account, config map, and optional ingress.
- **Terraform**: `terraform/` provisions the AWS CUR pipeline (S3 bucket, CUR
  report definition, Glue/Athena) and the RDS analytics warehouse. Select an
  environment with `-var-file=environments/dev/terraform.tfvars`.

## Dashboards

- **Grafana**: import `dashboards/grafana-cost-overview.json` (panels for total
  spend, spend by service, MoM trend, and anomaly count).
- **Streamlit**: `streamlit run dashboards/streamlit_app.py` for interactive
  cost overview and anomaly views.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Please report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
