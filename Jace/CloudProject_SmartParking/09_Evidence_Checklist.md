# 09 — Evidence Checklist (screenshots, logs, sample I/O)

The brief is explicit: *"Failure to provide sufficient evidence may result in reduced marks."* Use this list as a tick-box to make sure every required artefact ends up in the submission.

All screenshots live under `screenshots/<area>/<name>.png`. Use the exact filenames below where given — the report cross-references them.

## 1. Architecture & business case (Section A)

| File | What it should show |
| --- | --- |
| `screenshots/architecture/diagram.png` | Mermaid diagram exported as PNG (or hand-drawn equivalent) |
| `screenshots/architecture/sequence-happy.png` | Reservation happy-path sequence (Mermaid) |
| `screenshots/architecture/sequence-conflict.png` | Double-book negative-path sequence (Mermaid) |

## 2. Frontend / edge tier

| File | What it should show |
| --- | --- |
| `screenshots/frontend/spa-landing.png` | Live SPA landing page on the CloudFront URL |
| `screenshots/frontend/cognito-hosted-ui.png` | Cognito Hosted UI sign-in screen |
| `screenshots/frontend/jwt-in-browser.png` | DevTools → Application → access token present |
| `screenshots/frontend/spa-lot-grid.png` | Lot view with FREE / RESERVED spaces |

## 3. API tier

| File | What it should show |
| --- | --- |
| `screenshots/api/apigw-resources.png` | API Gateway "Resources" tree showing all routes |
| `screenshots/api/apigw-authorizer.png` | Cognito authorizer attached |
| `screenshots/api/apigw-validator.png` | Request validator + JSON schema |
| `screenshots/api/apigw-stages.png` | `dev` and `prod` stages with logging+xray ON |
| `screenshots/api/apigw-throttling.png` | Throttling settings on a stage and a method |

## 4. Compute tier

| File | What it should show |
| --- | --- |
| `screenshots/lambda/lambdas-list.png` | Lambda console showing all 6 functions |
| `screenshots/lambda/createReservation-config.png` | Function config (memory, timeout, role, X-Ray ON) |
| `screenshots/lambda/createReservation-code.png` | Code editor showing the conditional-write logic |
| `screenshots/lambda/createReservation-test.png` | Successful console test invocation |

## 5. Data tier

| File | What it should show |
| --- | --- |
| `screenshots/data/ddb-lots.png` | `Lots` table items |
| `screenshots/data/ddb-spaces.png` | `Spaces` table items |
| `screenshots/data/ddb-reservations.png` | `Reservations` table with TTL and GSI visible |
| `screenshots/data/ddb-encryption.png` | Encryption-at-rest enabled |
| `screenshots/data/ddb-pitr.png` | Point-in-Time Recovery on `Reservations` |

## 6. Async tier

| File | What it should show |
| --- | --- |
| `screenshots/async/sns-topic.png` | `ReservationEvents` topic with subscription(s) |
| `screenshots/async/sns-email.png` | Real confirmation email received |
| `screenshots/async/scheduler-list.png` | EventBridge Scheduler list with at least one one-shot |
| `screenshots/async/scheduler-detail.png` | The schedule's expression, target, and role |
| `screenshots/async/scheduler-fired.png` | After firing — schedule deleted (`ActionAfterCompletion=DELETE`) |

## 7. Security (links into `05_Security_Configuration.md §9`)

| File | What it should show |
| --- | --- |
| `screenshots/security/cognito-user-pool.png` | User pool overview |
| `screenshots/security/cognito-app-client.png` | App client (no secret) |
| `screenshots/security/iam-role-create-reservation.png` | Full policy of one Lambda role |
| `screenshots/security/iam-trust-scheduler.png` | Scheduler trust + invoke policy |
| `screenshots/security/s3-block-public-access.png` | All 4 toggles ON |
| `screenshots/security/s3-bucket-policy.png` | OAC condition |
| `screenshots/security/cloudfront-viewer-protocol.png` | HTTPS redirect |
| `screenshots/security/cloudtrail-trail.png` | Account trail enabled |

## 8. Monitoring & logging (Section C5)

| File | What it should show |
| --- | --- |
| `screenshots/monitoring/dashboard.png` | `SPMS-Operations` dashboard populated |
| `screenshots/monitoring/logs-insights.png` | Logs Insights query + result rows |
| `screenshots/monitoring/alarm-ok.png` | `spms-api-5xx-high` in `OK` state |
| `screenshots/monitoring/alarm-alarm.png` | Same alarm intentionally tripped |
| `screenshots/monitoring/xray-servicemap.png` | X-Ray service map with traces |
| `screenshots/monitoring/xray-trace-detail.png` | A single trace timeline |
| `screenshots/monitoring/billing-alarm.png` | Billing alarm in `us-east-1` |

## 9. Cost (Section B)

| File | What it should show |
| --- | --- |
| `screenshots/cost/pricing-calculator.png` | AWS Pricing Calculator export (matches table in `03_Cost_Estimation.md`) |
| `screenshots/cost/cost-explorer.png` | Cost Explorer for the demo period |

## 10. Sample inputs & outputs

Saved as actual files (not screenshots) so the marker can re-run them.

| File | Purpose |
| --- | --- |
| `src/test/sample-requests.http` | curl/HTTP-client requests for every endpoint, happy + negative |
| `src/test/sample-responses.md` | Captured responses (status + body) for the screenshots |
| `src/test/load-test.k6.js` | Optional k6 script if you want a small load test |

## 11. Error-handling evidence

| File | What it should show |
| --- | --- |
| `screenshots/errors/400-invalid-body.png` | API GW returning 400 *before* Lambda is invoked |
| `screenshots/errors/401-no-token.png` | Cognito authorizer rejection |
| `screenshots/errors/409-conflict.png` | Double-book second user gets 409 |
| `screenshots/errors/lambda-error-log.png` | A deliberately-thrown error landing in CloudWatch |

## 12. Final report assembly

When you assemble the PDF report (or however the lecturer wants the report submitted), the suggested order is:

1. Cover page (group, names, student IDs, date).
2. `00_Plan_and_Explanation.md` — context.
3. `02_Architecture_and_Business_Case.md` — Section A.
4. `architecture-diagram.md` — visual.
5. `04_Implementation_Guide.md` — Section C.
6. `05_Security_Configuration.md` — Section C4.
7. `06_Monitoring_and_Logging.md` — Section C5.
8. `03_Cost_Estimation.md` — Section B.
9. `07_Demonstration_Script.md` — Section D narrative.
10. `08_Group_Contribution_Summary.md` — one-pager.
11. Appendices: screenshots organised by section (mirroring this checklist).
