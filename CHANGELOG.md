# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-08

### Added

- FastAPI service with `/health`, `/ready`, `/v1/costs`, `/v1/anomalies`, and
  `/v1/ingest` endpoints.
- Billing ingestion pipeline normalizing AWS CUR, Azure, and GCP exports into a
  common `CostRecord` schema.
- Cost analytics (aggregation, daily/monthly rollups, month-over-month change).
- Rolling-window z-score anomaly detection with an optional seasonal baseline.
- SQLAlchemy-backed cost repository and service orchestration layer.
- Grafana cost-overview dashboard and Streamlit exploration app.
- Terraform for AWS CUR (S3 + report definition + Glue/Athena) and an RDS
  analytics warehouse, with `dev`/`prod` environments and reusable modules.
- Helm chart and Kubernetes manifests (deployment, service, ingestion CronJob).
- Multi-stage Dockerfile, CI pipeline, pre-commit hooks, and open-source
  project files.
