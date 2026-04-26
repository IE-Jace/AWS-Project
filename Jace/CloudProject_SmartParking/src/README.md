# `src/` — reference implementation

This folder contains everything you copy/paste into the AWS Console while you build the system in `../10_Execution_Steps.md`.

```
src/
├── frontend/        Static SPA (HTML / JS / CSS) for S3 + CloudFront
├── lambda/          Python 3.12 source for the 7 Lambda functions
├── schemas/         JSON Schemas for API Gateway request validators
├── iam/             Inline IAM policies, one per Lambda role
├── cloudwatch/      Importable dashboard JSON
└── test/            Seed data, sample HTTP requests, sample responses
```

## Lambda runtime convention

- All functions use **Python 3.12** on **arm64** (cheaper).
- They all import from `shared.py` — when uploading to AWS Lambda, place `shared.py` alongside the handler in the same deployment package (or use a Lambda Layer if you prefer).
- Every function uses the structured logger and X-Ray patcher from `shared.py`.

## Environment variables a Lambda may need

| Function | Env vars |
| --- | --- |
| `spms-search-lots` | `LOTS_TABLE`, `SPACES_TABLE` |
| `spms-get-lot` | `LOTS_TABLE`, `SPACES_TABLE` |
| `spms-create-reservation` | `LOTS_TABLE`, `SPACES_TABLE`, `RESERVATIONS_TABLE`, `SNS_TOPIC_ARN`, `SCHEDULER_GROUP=spms`, `SCHEDULER_ROLE_ARN`, `EXPIRE_LAMBDA_ARN` |
| `spms-cancel-reservation` | `RESERVATIONS_TABLE`, `SPACES_TABLE`, `SNS_TOPIC_ARN`, `SCHEDULER_GROUP=spms` |
| `spms-expire-reservation` | `RESERVATIONS_TABLE`, `SPACES_TABLE`, `SNS_TOPIC_ARN` |
| `spms-mark-space` | `SPACES_TABLE` |
| `spms-get-my-reservations` | `RESERVATIONS_TABLE` |

All functions also read `ENV` (default `prod`) which is used as the dimension on custom CloudWatch metrics.

## IAM placeholders

Every JSON in `iam/` contains the strings `<region>` and `<account>`. Find/replace before pasting:
- `<region>` → `eu-west-1`
- `<account>` → your 12-digit AWS account ID (top-right of the console).
