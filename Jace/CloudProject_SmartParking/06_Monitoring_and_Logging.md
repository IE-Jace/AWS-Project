# 06 — Monitoring & Logging  *(Assignment Section C5 – 5 marks)*

The brief asks for "use of CloudWatch or similar to demonstrate system activity". This is the plan — and the evidence to capture during the demo.

## 1. Logging

Every Lambda emits **structured JSON logs** via the shared helper in `src/lambda/shared.py`:

```python
log({
    "level": "INFO",
    "event": "ReservationCreated",
    "reservationId": rid,
    "userSub": sub,
    "lotId": lot,
    "spaceId": space,
    "latencyMs": elapsed,
})
```

Why structured logs? Because CloudWatch Logs **Insights** can query JSON natively — no regex parsing.

### Log groups

| Log group | Retention |
| --- | --- |
| `/aws/lambda/spms-search-lots` | 30 days |
| `/aws/lambda/spms-get-lot` | 30 days |
| `/aws/lambda/spms-create-reservation` | 30 days |
| `/aws/lambda/spms-cancel-reservation` | 30 days |
| `/aws/lambda/spms-expire-reservation` | 30 days |
| `/aws/lambda/spms-mark-space` | 30 days |
| `/aws/apigateway/spms-api/<stage>/access` | 30 days |
| `/aws/apigateway/welcome` (default execution logs) | 30 days |

> Set the retention at log-group creation time. The default is "Never expire" which silently grows your bill.

### Useful Logs Insights queries

Save these as **saved queries** so they show up at demo time.

```
fields @timestamp, event, reservationId, userSub, latencyMs
| filter event = "ReservationCreated"
| stats avg(latencyMs), pct(latencyMs, 95) by bin(5m)
```

```
fields @timestamp, level, event, errorType, errorMessage
| filter level = "ERROR"
| sort @timestamp desc
| limit 100
```

```
fields @timestamp, event, reservationId
| filter event = "BookingConflict"
| stats count() by bin(1h)
```

## 2. Metrics

### 2.1 Built-in metrics (free, automatic)

| Source | Metrics we care about |
| --- | --- |
| API Gateway | `Count`, `4XXError`, `5XXError`, `Latency`, `IntegrationLatency` |
| Lambda | `Invocations`, `Errors`, `Duration`, `Throttles`, `ConcurrentExecutions` |
| DynamoDB | `ConsumedReadCapacityUnits`, `ConsumedWriteCapacityUnits`, `ThrottledRequests`, `SystemErrors` |
| SNS | `NumberOfMessagesPublished`, `NumberOfNotificationsFailed` |
| Cognito | `SignUpSuccesses`, `SignInSuccesses`, `TokenRefreshSuccesses` |

### 2.2 Custom application metrics (namespace `SPMS`)

Published from Lambda via `cloudwatch.put_metric_data`. The IAM policy restricts this to namespace `SPMS` only (see `05_Security_Configuration.md §4.2`).

| Metric | When emitted | Dimension |
| --- | --- | --- |
| `BookingsCreated` | createReservation success | `Environment` (dev/prod) |
| `BookingsConflicted` | createReservation 409 | `Environment` |
| `BookingsCancelled` | cancelReservation success | `Environment` |
| `BookingsExpired` | expireReservation success | `Environment` |
| `OperatorChanges` | markSpace success | `Environment` |

> Note: dimensions are kept to a **single, low-cardinality** key (`Environment`). Adding `userId` or `lotId` as a dimension would multiply the per-metric cost — see `03_Cost_Estimation.md §4`.

## 3. Alarms

Each alarm sends to a separate SNS topic `spms-alerts` subscribed by the dev team's email.

| Alarm name | Condition | Why |
| --- | --- | --- |
| `spms-api-5xx-high` | API GW `5XXError` ≥ 1% over 5 min, 2 datapoints | User-visible failure |
| `spms-api-4xx-spike` | API GW `4XXError` > 100 in 5 min | Possible attack or misuse |
| `spms-lambda-errors` | Sum of `Errors` across all Lambdas > 0 over 5 min | Any uncaught exception |
| `spms-lambda-throttles` | Any `Throttles` > 0 over 5 min | Concurrency too low / runaway |
| `spms-ddb-throttles` | DynamoDB `ThrottledRequests` > 0 | Capacity issue |
| `spms-billing` | Estimated charges > $20 (us-east-1) | Bill-shock guardrail |

> The billing alarm **must** be created in `us-east-1` because that's where AWS publishes the `EstimatedCharges` metric, regardless of where your workload runs.

## 4. Dashboard

A single CloudWatch dashboard, `SPMS-Operations`, with 6 widgets:

1. **API requests / minute** — line, last 1 hour.
2. **API 4XX vs 5XX** — stacked area, last 24 hours.
3. **Lambda duration p50/p95** — line, last 1 hour.
4. **DynamoDB read/write capacity** — stacked, last 6 hours.
5. **Custom: `BookingsCreated` vs `BookingsExpired`** — bar, last 24 hours.
6. **Recent errors (Logs Insights)** — table, the second saved query above.

Dashboard JSON is in `src/cloudwatch/SPMS-Operations.json` so it can be re-imported.

## 5. Distributed tracing — AWS X-Ray

- API Gateway: tracing **ON** for the `prod` stage.
- Every Lambda: **Active tracing** ON.
- The boto3 client is patched in `shared.py`:

```python
from aws_xray_sdk.core import patch_all
patch_all()
```

This produces an end-to-end trace from API Gateway → Lambda → DynamoDB / SNS / Scheduler. The X-Ray service map is one of the most visually compelling things to show in the demo video.

## 6. What the demo must show (so the marker can tick the boxes)

For the 5 monitoring marks the demo video must include:

1. The CloudWatch **dashboard** populated with real metrics during a live booking.
2. A **Logs Insights** query running and returning rows.
3. An **alarm** in `OK` state, then briefly tripped (e.g. by triggering a 5XX intentionally).
4. The **X-Ray service map** with at least one trace from a real request.
5. A screenshot of the **billing alarm** in `us-east-1`.

The demo script in `07_Demonstration_Script.md` includes timing for all five.

## 7. Operational runbook (for the report)

Symptom-based table for what to do when an alarm fires.

| Alarm | First check | Fix |
| --- | --- | --- |
| `spms-api-5xx-high` | Logs Insights for `level="ERROR"` last 15 min | Roll back the most recent Lambda deploy / hotfix. |
| `spms-lambda-throttles` | `ConcurrentExecutions` per function | Raise reserved concurrency cap; investigate caller pattern. |
| `spms-ddb-throttles` | DynamoDB CloudWatch graph | On-demand should auto-scale; if persistent, raise table to provisioned with auto-scaling. |
| `spms-billing` | Cost Explorer broken down by service | Find the unexpected service; cap or disable. |
