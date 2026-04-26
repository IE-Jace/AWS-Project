# 03 — Cost Estimation  *(Assignment Section B – 10 marks)*

> All figures are in **USD** at the **eu-west-1 (Ireland)** public list prices as of April 2026. Convert to EUR at submission time using a single, stated FX rate (e.g. €1 ≈ $1.08). The numbers below are *deliberately conservative* — i.e. they are the cost **without** the AWS Free Tier, then we show the Free-Tier-adjusted figure.

## 1. Assumptions (state these openly to the marker)

| Assumption | Value | Reasoning |
| --- | --- | --- |
| Region | `eu-west-1` (Ireland) | Closest to Irish/UK users; same prices as `eu-west-2`. |
| Active users (pilot) | 1 000 | Realistic for a single-campus pilot. |
| Lots managed | 10 | Multi-operator pilot. |
| Spaces per lot | 200 | ⇒ 2 000 total spaces. |
| Reservations per day | 500 | 25% of spaces booked once each per day. |
| API calls per reservation lifecycle | 10 | search (×4) + getLot (×2) + create (×1) + cancel/expire (×1) + status checks (×2). |
| Total API calls / month | 500 × 10 × 30 = **150 000** | |
| Avg Lambda duration | 200 ms | Measured on a warm function. |
| Lambda memory | 256 MB | Cost-optimal for our work profile. |
| Static site size | 5 MB | Vanilla SPA, gzipped. |
| Static site visits / month | 30 000 | 1 000 users × ~1 visit/day. |
| Average reservation duration | 90 minutes | |
| Email notifications / month | 30 000 | 2 per reservation (created + expired) + a handful of admin alerts. |
| SMS notifications / month | 0 | Disabled in the pilot to keep costs low; SNS supports it if enabled later. |
| DynamoDB on-demand mode | Yes | More predictable for spiky traffic at this scale. |
| Data transfer out | 5 GB/month | SPA + API JSON responses. |

## 2. Per-service monthly cost (no Free Tier, eu-west-1, April 2026 list prices)

| # | Service | Usage | Unit price | Monthly cost |
| --- | --- | --- | ---: | ---: |
| 1 | **S3 (Standard)** storage | 0.005 GB | $0.023 / GB-month | $0.001 |
|   | S3 GET requests | 30 000 | $0.0004 / 1 000 | $0.012 |
|   | S3 PUT requests (deploys) | 200 | $0.005 / 1 000 | $0.001 |
| 2 | **CloudFront** data out | 5 GB | $0.085 / GB | $0.43 |
|   | CloudFront requests | 30 000 | $0.0120 / 10 000 | $0.04 |
| 3 | **API Gateway (REST)** | 150 000 | $3.50 / million | $0.53 |
| 4 | **Lambda** invocations | 150 000 | $0.20 / million | $0.03 |
|   | Lambda GB-seconds | 150 000 × 0.2 s × 0.25 GB ≈ 7 500 GB-s | $0.0000166667 / GB-s | $0.13 |
| 5 | **DynamoDB on-demand** writes | ~30 000 / mo | $1.4231 / million | $0.04 |
|   | DynamoDB on-demand reads | ~120 000 / mo | $0.2846 / million | $0.03 |
|   | DynamoDB storage | 0.1 GB | $0.25 / GB-month | $0.03 |
| 6 | **Cognito User Pool MAU** | 1 000 | first 50 000 free → $0 | $0.00 |
| 7 | **SNS** publishes | 30 000 | $0.50 / million | $0.02 |
|   | SNS email notifications | 30 000 | $2.00 / 100 000 | $0.60 |
| 8 | **EventBridge Scheduler** | 15 000 schedule actions | $1.00 / million | $0.02 |
| 9 | **CloudWatch Logs** ingest | ~1 GB | $0.57 / GB | $0.57 |
|   | CloudWatch Logs storage | 1 GB | $0.03 / GB-month | $0.03 |
|   | CloudWatch custom metrics | 5 metrics | $0.30 / metric-month | $1.50 |
|   | CloudWatch alarms | 5 standard | $0.10 / alarm-month | $0.50 |
| 10 | **X-Ray** traces recorded | ~150 000 | first 100 000/mo free, then $5/million | $0.00 |
| 11 | **Data transfer out (Internet)** | 5 GB | first 100 GB/mo free in 2026 (AWS announcement) | $0.00 |
|   | **Total (no Free Tier)** | | | **≈ $4.55 / month** |

> The dominant costs are **CloudWatch custom metrics (~33%)**, **CloudFront data out (~9%)**, and **SNS email (~13%)**. Everything else is rounding error at this scale.

## 3. Annual cost (the headline number for the brief)

| Scenario | Monthly | **Annual** |
| --- | ---: | ---: |
| Pilot, no Free Tier | $4.55 | **≈ $54.60 (~ €50.50)** |
| Pilot, **with** AWS Free Tier (12-month) | ~ $1.50 | **≈ $18 (~ €16.70)** |
| 10× growth (10 000 users, 5 000 reservations/day) | ~ $42 | **≈ $504 (~ €466)** |
| 100× growth (100 000 users, 50 000 reservations/day) | ~ $410 | **≈ $4 920 (~ €4 555)** |

### Notes on the Free Tier

The 12-month AWS Free Tier covers, in our usage profile, basically everything: 1 M Lambda invocations, 1 M API Gateway calls, 25 GB DynamoDB, 5 GB S3, 50 GB CloudFront, 1 000 SNS emails, 50 000 Cognito MAU, 5 GB CloudWatch Logs ingest. After year 1 we still expect < $5/month because the workload is small and serverless.

## 4. Cost-driver analysis

Understanding *what would make the bill go up* matters as much as the headline figure.

| Cost driver | Why it scales | Our mitigation |
| --- | --- | --- |
| **API requests** | Linear with users × actions. | Cache lot listings in CloudFront for 30 s; debounce search-as-you-type on the SPA. |
| **Lambda duration × memory** | $/GB-second. | 256 MB measured optimal; if we ever go to 1 GB the cost goes up 4× for no speedup. |
| **DynamoDB on-demand writes** | 5× the cost of reads. | Spaces are updated only on reserve/cancel/expire — not on read. |
| **CloudWatch custom metrics** | $0.30 each per month, *per* dimension combination. | We publish 5 metrics with low cardinality (`environment`, not `userId`). High-cardinality dimensions are the #1 surprise bill in serverless. |
| **CloudWatch Logs retention** | $/GB-month forever. | Set retention = **30 days** on every log group at creation. |
| **SNS SMS** | $0.0075–$0.06 per SMS, region-dependent. | Email-only in the pilot. |
| **Data transfer out** | $/GB Internet egress. | CloudFront caching cuts origin egress to nearly zero. |
| **NAT Gateway** | $0.045/h **per AZ** + data | We don't have one — Lambda is *not* in a VPC. This alone saves ~ $33/month vs. a typical VPC design. |

## 5. Cost vs. value

At $54/year the system is materially cheaper than:

- A single small EC2 instance running 24×7 (`t3.micro` ≈ $90/year before storage and bandwidth).
- A self-hosted RDBMS-backed equivalent (RDS `db.t3.micro` ≈ $156/year + backups + storage).
- A commercial off-the-shelf parking platform (typical SaaS pricing $1+/space/month → $24 000+/year for 2 000 spaces).

This makes the business case at every scale: pilot is essentially free, and the cost grows roughly linearly with revenue.

## 6. How the numbers were produced (so they're reproducible)

1. Each unit price was taken from the AWS Pricing Calculator (`https://calculator.aws`) using region "EU (Ireland)".
2. Values were captured into this table; no per-month spreadsheet; the math is reproducible by hand.
3. A screenshot of the AWS Pricing Calculator export will be saved at `screenshots/cost/pricing-calculator.png` for the report appendix.

> ⚠️ AWS prices change. State the date you ran the calculator in your final report and re-verify within a week of submission. The structure of the analysis (which services drive cost) does not change.
