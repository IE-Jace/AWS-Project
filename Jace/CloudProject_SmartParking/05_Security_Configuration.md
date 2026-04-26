# 05 — Security Configuration  *(Assignment Section C4 – 5 marks)*

The brief explicitly asks for "evidence of secure configuration (IAM, networking, access control)". This document is that evidence.

## 1. Threat model (what we are defending against)

| Threat | Likelihood | Impact | Control |
| --- | --- | --- | --- |
| Unauthenticated API access | High | Data exfiltration, abuse | Cognito JWT authorizer on every endpoint |
| Cross-tenant data leak | Medium | Privacy / GDPR | All queries scoped by `userSub` from the JWT |
| Injection (NoSQL, log) | Medium | Data integrity | Parameterised DynamoDB calls, JSON Schema validation, structured logs |
| Privilege escalation via IAM | Medium | Total compromise | One role per Lambda, no `*` on resources |
| Token theft / replay | Medium | Account takeover | Short-lived access tokens (1 h), HTTPS-only, no tokens in logs |
| Public S3 bucket | High | Data leak | Block Public Access ON, CloudFront OAC only |
| Bill-shock attack | Low | Cost | Reserved concurrency on every Lambda, throttling on API GW, billing alarm |
| Credential leakage to GitHub | Medium | Account compromise | No long-term keys; `.gitignore` excludes `*.env`, secrets in SSM Parameter Store |

## 2. Identity & access (Cognito)

- **User Pool** `spms-users`
  - Email-as-username, email verification mandatory.
  - Password policy: 8+ chars, mixed case, number, symbol.
  - MFA: optional (TOTP) — recommended in the demo, not enforced for the pilot.
  - Account recovery: email only.
  - Advanced Security Features: enabled in audit-only mode (compromised credential detection).
- **App Client** `spms-spa`
  - **No client secret** (browser-public).
  - Allowed OAuth flows: Authorization code grant + PKCE.
  - Allowed scopes: `openid`, `email`, `profile`.
  - Allowed callback URLs: `https://<cf-domain>/callback`.
  - Token validity: ID 1 h, access 1 h, refresh 30 d.
- **Groups**: `Drivers` (default) and `Operators` (added manually). The group claim is added to the JWT and checked in `markSpace`.

## 3. API Gateway access control

- Cognito **JWT Authorizer** wired to every method except CORS preflight.
- **Request validators** in front of `POST` / `PUT`:
  - Body: validated against a JSON Schema (`src/schemas/*.json`).
  - Query and path: validated against the route definition.
- **CORS** locked to the CloudFront origin only (`https://<cf-domain>`), no `*`.
- **Throttling**: account default + per-method overrides on writes (10 RPS).
- **Stages**: `dev` and `prod`; logging and X-Ray on prod.
- **Method-level authorization**: operator-only methods (`POST /admin/*`) additionally check `cognito:groups` claim contains `Operators` inside the Lambda — defence in depth.

## 4. IAM — least privilege per Lambda

Every Lambda has its own role. The execution-role policies below are the *complete* set of permissions each function gets — no wildcards on resources, only the actions actually used.

> Replace `<region>`, `<account>`, and table names when you copy these into the AWS console (they are also pre-filled in `src/iam/`).

### 4.1 `spms-lambda-search-lots-role`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:Scan", "dynamodb:Query"],
      "Resource": "arn:aws:dynamodb:<region>:<account>:table/Lots"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:Query"],
      "Resource": "arn:aws:dynamodb:<region>:<account>:table/Spaces"
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:<region>:<account>:log-group:/aws/lambda/spms-search-lots:*"
    },
    {
      "Effect": "Allow",
      "Action": ["xray:PutTraceSegments", "xray:PutTelemetryRecords"],
      "Resource": "*"
    }
  ]
}
```

### 4.2 `spms-lambda-create-reservation-role`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:UpdateItem", "dynamodb:GetItem"],
      "Resource": "arn:aws:dynamodb:<region>:<account>:table/Spaces"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:<region>:<account>:table/Reservations"
    },
    {
      "Effect": "Allow",
      "Action": ["sns:Publish"],
      "Resource": "arn:aws:sns:<region>:<account>:ReservationEvents"
    },
    {
      "Effect": "Allow",
      "Action": ["scheduler:CreateSchedule"],
      "Resource": "arn:aws:scheduler:<region>:<account>:schedule/spms/*"
    },
    {
      "Effect": "Allow",
      "Action": ["iam:PassRole"],
      "Resource": "arn:aws:iam::<account>:role/spms-scheduler-invoke",
      "Condition": {
        "StringEquals": {"iam:PassedToService": "scheduler.amazonaws.com"}
      }
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:<region>:<account>:log-group:/aws/lambda/spms-create-reservation:*"
    },
    {
      "Effect": "Allow",
      "Action": ["xray:PutTraceSegments", "xray:PutTelemetryRecords"],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["cloudwatch:PutMetricData"],
      "Resource": "*",
      "Condition": {
        "StringEquals": {"cloudwatch:namespace": "SPMS"}
      }
    }
  ]
}
```

### 4.3 `spms-lambda-cancel-reservation-role`

Adds `dynamodb:UpdateItem` on `Reservations` and `Spaces`, `scheduler:DeleteSchedule` on `arn:...:schedule/spms/*`, and `sns:Publish`.

### 4.4 `spms-lambda-expire-reservation-role`

Same as cancel, but invoked by EventBridge Scheduler — its **resource policy** is what matters most:

### 4.5 `spms-scheduler-invoke` (the role passed to EventBridge Scheduler)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["lambda:InvokeFunction"],
      "Resource": "arn:aws:lambda:<region>:<account>:function:spms-expire-reservation"
    }
  ]
}
```

Trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "scheduler.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
```

### 4.6 `spms-lambda-mark-space-role`

`dynamodb:UpdateItem` on `Spaces` only — no SNS, no scheduler, no other table.

## 5. S3 + CloudFront

- Bucket `spms-site-<account>-eu-west-1` has:
  - Block Public Access **ON** (all 4 settings).
  - Default encryption with **SSE-S3** (or KMS if you choose).
  - Versioning **ON** (cheap protection against accidental overwrites).
  - Bucket policy granting read **only** to the CloudFront OAC principal:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "cloudfront.amazonaws.com"},
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::spms-site-<account>-eu-west-1/*",
    "Condition": {
      "StringEquals": {
        "AWS:SourceArn": "arn:aws:cloudfront::<account>:distribution/<dist-id>"
      }
    }
  }]
}
```

- CloudFront distribution:
  - Viewer protocol policy: **Redirect HTTP to HTTPS**.
  - Default root object: `index.html`.
  - Origin Access Control attached, S3 origin in REST mode (not website).
  - (Optional) AWS WAF v2 web ACL with the **AWS Managed Rule Set: Common** (covers SQLi, XSS, bad inputs).

## 6. Networking

- No public Lambda. Lambdas are accessed only via API Gateway.
- No VPC for Lambda, by design (see `04_Implementation_Guide.md §4`). All AWS service access is over public endpoints with TLS and IAM signature.
- DynamoDB: encrypted at rest (AWS-managed KMS), encrypted in transit (TLS 1.2 minimum from Lambda).
- SNS: TLS-only delivery for HTTPS endpoints; topic policy restricts publish to our Lambda roles.

## 7. Secrets & configuration

- **No long-term IAM access keys** anywhere.
- Cognito User Pool ID, App Client ID, API endpoint URL are stored in **AWS Systems Manager Parameter Store** (`/spms/<env>/...`) and the SPA is built with them at deploy time.
- Lambdas read non-secret config from environment variables; if any secret were needed (none currently), it would live in **AWS Secrets Manager** with rotation enabled.

## 8. Audit & detective controls

- **CloudTrail** (account default trail) captures all management-plane events for 90 days.
- **CloudWatch alarms** (in `06_Monitoring_and_Logging.md`) page on suspicious activity (4XX spike, 5XX spike, throttle spike).
- **AWS Config** (optional, *not* enabled in pilot to keep cost down) would continuously check the security baseline.

## 9. Verifiable evidence to capture (screenshots)

Save into `screenshots/security/`:

1. `cognito-user-pool.png` — pool settings page.
2. `cognito-app-client.png` — no client secret, OAuth flows.
3. `apigw-authorizer.png` — Cognito authorizer attached to a method.
4. `apigw-validator.png` — request validator showing the schema.
5. `iam-role-create-reservation.png` — the policy listed in §4.2.
6. `s3-block-public-access.png` — all 4 toggles ON.
7. `s3-bucket-policy.png` — OAC condition.
8. `cloudfront-viewer-protocol.png` — Redirect HTTP to HTTPS.
9. `dynamodb-encryption.png` — KMS encryption settings.
10. `cloudtrail-trail.png` — trail enabled.

## 10. Hardening backlog (what we'd do next, time permitting)

- Enable **MFA enforcement** on the User Pool.
- Add a **AWS WAF** web ACL with the AWS managed bot-control rule.
- Switch CloudWatch Logs to a **CMK (KMS) key** owned by the project.
- Add **Secrets Manager** rotation for any future credentials.
- Enable **GuardDuty** at the account level (cheap, very high-value detection).
