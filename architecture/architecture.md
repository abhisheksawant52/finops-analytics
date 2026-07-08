# Architecture — finops-analytics

FinOps Analytics ingests cloud billing exports from multiple providers,
normalizes them into a common cost schema, stores them in an analytics
warehouse, and serves aggregated analytics plus anomaly detection through a
FastAPI service and dashboards.

```mermaid
flowchart LR
    subgraph Sources[Billing Sources]
        A1[AWS CUR<br/>parquet/csv in S3]
        A2[Azure Cost Management<br/>exports]
        A3[GCP Billing<br/>exports]
    end

    subgraph Pipeline[Ingestion Pipeline]
        B[ingestion.py<br/>load + normalize]
    end

    subgraph Store[Analytics Store]
        C[(PostgreSQL / RDS<br/>cost_records)]
        C2[(Athena / Glue<br/>CUR in place)]
    end

    subgraph Analytics[Analytics + Detection]
        D[analytics.py<br/>aggregation / rollups / MoM]
        E[anomaly.py<br/>z-score detector]
    end

    subgraph Serve[Serving]
        F[FastAPI API<br/>/v1/costs /v1/anomalies /v1/ingest]
        G[Grafana dashboard]
        H[Streamlit app]
    end

    A1 --> B
    A2 --> B
    A3 --> B
    B --> C
    A1 --> C2
    C --> D
    C --> E
    D --> F
    E --> F
    C --> G
    F --> H
```

## Components

- **Ingestion pipeline** (`ingestion.py`) — reads AWS CUR, Azure, and GCP
  exports (parquet/csv), maps provider-specific columns into the common
  `CostRecord` schema, and writes to the store. Scheduled as a Kubernetes
  CronJob or invoked via the `finops-ingest` CLI.
- **Analytics store** — PostgreSQL (RDS) holds normalized daily cost records;
  Glue + Athena provide in-place querying of raw CUR parquet.
- **Analytics engine** (`analytics.py`) — aggregation by service/account/tag,
  daily/monthly rollups, and month-over-month change.
- **Anomaly detector** (`anomaly.py`) — rolling-window z-score detection with an
  optional seasonal baseline.
- **API** (`main.py`) — FastAPI service exposing health/readiness probes and the
  `/v1/costs`, `/v1/anomalies`, and `/v1/ingest` endpoints.
- **Dashboards** — a Grafana dashboard querying PostgreSQL and a Streamlit app
  for interactive exploration.

## Data flow

1. Cloud providers deliver billing exports to object storage.
2. The ingestion pipeline normalizes and loads records into the warehouse.
3. Analytics and anomaly detection run over the stored records.
4. The API and dashboards surface spend, trends, and anomalies to users.
