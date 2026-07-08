# Operations Runbook — finops-analytics

This runbook covers day-to-day operation of the FinOps Analytics service:
running ingestion, investigating anomaly alerts, backfilling historical data,
and scaling.

## Service overview

- **API**: FastAPI app served by uvicorn on port `8000`.
- **Store**: PostgreSQL (`cost_records` table).
- **Ingestion**: `finops-ingest` CLI / Kubernetes CronJob (`kubernetes/cronjob.yaml`).
- **Dashboards**: Grafana (`dashboards/grafana-cost-overview.json`) and Streamlit.

## Health checks

```bash
curl -s localhost:8000/health   # liveness
curl -s localhost:8000/ready    # readiness
```

If `/ready` fails, check database connectivity (`DATABASE_URL`) and pod logs.

## Running ingestion

Manual run against a downloaded export:

```bash
finops-ingest /data/cur/2026-07-01.parquet --provider aws
```

Trigger via the API:

```bash
curl -X POST localhost:8000/v1/ingest \
  -H 'content-type: application/json' \
  -d '{"path": "/data/cur/2026-07-01.parquet", "provider": "aws"}'
```

Scheduled ingestion runs daily at 02:00 UTC via the CronJob. Inspect it with:

```bash
kubectl get cronjob finops-analytics-ingest
kubectl logs job/<job-name>
```

## Investigating anomaly alerts

1. Pull the anomalies for the affected window:

   ```bash
   curl -s "localhost:8000/v1/anomalies?start_date=2026-06-01&end_date=2026-06-30"
   ```

2. For each anomaly, compare `observed` vs `expected` and the signed `zscore`.
3. Drill into the driver with a grouped cost query:

   ```bash
   curl -s "localhost:8000/v1/costs?start_date=2026-06-01&end_date=2026-06-30&group_by=service"
   ```

4. Tune sensitivity via `ANOMALY_ZSCORE_THRESHOLD` (higher = fewer alerts).
   Common causes: new service adoption, a reserved-instance expiry, a runaway
   batch job, or a data-transfer spike.

## Backfilling historical data

To reload a range of days (e.g. after a schema or mapping fix):

```bash
for f in /data/cur/2026-05-*.parquet; do
  finops-ingest "$f" --provider aws
done
```

Records are appended; de-duplicate downstream by `(usage_date, provider,
account, service)` if you re-ingest an already-loaded day.

## Scaling

- **API**: horizontal scaling via the HPA (`helm/templates/hpa.yaml`), 2–6
  replicas at 75% CPU. Increase `maxReplicas` for higher query volume.
- **Ingestion**: raise the CronJob CPU/memory limits for very large CUR files;
  consider partitioning the file by day before loading.
- **Database**: scale the RDS instance class (`db_instance_class`) and enable
  `multi_az` for production. Watch storage headroom and connection counts.

## Common issues

| Symptom                    | Likely cause                        | Action                                 |
| -------------------------- | ----------------------------------- | -------------------------------------- |
| `/ready` returns 503       | DB unreachable                      | Check `DATABASE_URL`, security groups. |
| Ingestion OOMKilled        | CUR file too large                  | Raise CronJob memory, split by day.    |
| No anomalies ever detected | Threshold too high / too few points | Lower `ANOMALY_ZSCORE_THRESHOLD`.      |
| Dashboard empty            | No data ingested                    | Run ingestion, verify `cost_records`.  |
