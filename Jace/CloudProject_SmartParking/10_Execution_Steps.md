# 10 — Step-by-Step Execution Guide (Build SPMS on AWS)

> This file is the **click-by-click recipe**. Follow it top to bottom and you will end up with a working Smart Parking Management System in your AWS account. Where reference code or policies are needed they are already in the `src/` folder — copy and paste rather than retyping.

**Time estimate:** 2.0 – 2.5 hours for one person doing it the first time. ≈ 60 minutes if you split the work across the group as described in `08_Group_Contribution_Summary.md`.

**Region used throughout:** `eu-west-1` (Ireland). Stay in this region; mixing regions is the #1 cause of "permission denied" errors in serverless projects.

---

## Phase 0 — Prerequisites (10 min)

1. An AWS account where you have administrator-level access (your personal account, an AWS Academy lab, or an Organizations sub-account).
2. **MFA** enabled on the root user. Create an IAM user `spms-builder` with `AdministratorAccess`, give that user a console password, and use *it* for the build (do not click around in the root user).
3. Install locally:
   - AWS CLI v2 (`aws --version` ≥ 2.x).
   - A modern browser.
   - VS Code (any editor) for editing JSON / Python files.
4. Run `aws configure` with the access key of `spms-builder`, default region `eu-west-1`, output `json`.
5. Take **one** screenshot now: `screenshots/security/iam-builder-user.png` showing your IAM user with MFA on.

---

## Phase 1 — DynamoDB tables (10 min) *(Member B)*

In the AWS Console → **DynamoDB → Tables → Create table**.

### 1.1 `Lots`
- Partition key: `lotId` (String).
- Capacity: **On-demand**.
- Default settings (encryption SSE-DDB, no PITR).

### 1.2 `Spaces`
- Partition key: `lotId` (String); sort key: `spaceId` (String).
- Capacity: **On-demand**.

### 1.3 `Reservations`
- Partition key: `userSub` (String); sort key: `reservationId` (String).
- Capacity: **On-demand**.
- Additional settings:
  - **Point-in-Time Recovery: ON.**
  - **Time-to-Live attribute: `ttl`.**
- After creation → "Indexes" tab → Create global secondary index:
  - Name: `byLotSpace`.
  - Partition key: `lotSpace` (String) — we'll write `<lotId>#<spaceId>` into it from Lambda.
  - Sort key: `start` (String).
  - Project: ALL.

Seed the tables with test data using the AWS CLI:

```powershell
# from CloudProject_SmartParking/
aws dynamodb batch-write-item --request-items file://src/test/seed-lots.json
aws dynamodb batch-write-item --request-items file://src/test/seed-spaces.json
```

(Both seed files are in `src/test/`.)

📸 Screenshot: `screenshots/data/ddb-{lots,spaces,reservations}.png` and `screenshots/data/ddb-pitr.png`.

---

## Phase 2 — Cognito User Pool (10 min) *(Member A)*

Console → **Cognito → User pools → Create user pool**.

1. Step 1 *Sign-in experience*: Cognito user pool, sign-in option = **Email**.
2. Step 2 *Security*: password policy = Cognito defaults; MFA = **No MFA** (optional for the demo); user account recovery = **email**.
3. Step 3 *Sign-up*: self-service sign-up = enabled, attribute verification = **Send email**, required attributes = **email**.
4. Step 4 *Message delivery*: "Send email with Cognito" (free tier).
5. Step 5 *Integrate your app*:
   - User pool name: `spms-users`.
   - Use the Cognito hosted UI: **YES**.
   - Domain: `spms-<your-suffix>` (this becomes `https://spms-<suffix>.auth.eu-west-1.amazoncognito.com`).
   - Initial app client: **Public client**, name `spms-spa`. **Do not generate a client secret.**
   - Allowed callback URLs: `http://localhost:5173/callback` (for local dev) — we'll add the CloudFront URL once we have it.
   - Allowed sign-out URLs: `http://localhost:5173/`.
   - OAuth grant type: **Authorization code**, scopes: `email`, `openid`, `profile`.
6. Review & create.

After creation, in the user pool: **Groups → Create group → `Operators`**.

Take note of:
- **User pool ID** (e.g. `eu-west-1_abc123`).
- **App client ID**.
- **Hosted UI domain**.

📸 Screenshots: `screenshots/security/cognito-user-pool.png`, `cognito-app-client.png`.

Create one test user via "Users → Create user" so you can sign in during testing.

---

## Phase 3 — IAM roles (15 min) *(Member B + C)*

For each Lambda we need a separate role. The shortest path:

1. Console → **IAM → Roles → Create role**.
2. Trusted entity: **AWS service → Lambda**. Next.
3. Skip permissions for now (we'll attach an inline policy). Next.
4. Name: e.g. `spms-lambda-create-reservation-role`. Create.
5. Open the role → **Add permissions → Create inline policy → JSON tab**.
6. Paste the appropriate JSON from `src/iam/<role>.json` (replace `<region>` and `<account>` placeholders first).
7. Save.

Repeat for all 6 Lambda roles plus `spms-scheduler-invoke`. The full set of pre-written policies is in `src/iam/`.

For `spms-scheduler-invoke` the trusted entity is **Custom trust policy** with the JSON shown in `05_Security_Configuration.md §4.5`.

📸 Screenshots: `screenshots/security/iam-role-create-reservation.png`, `iam-trust-scheduler.png`.

---

## Phase 4 — SNS topic (5 min) *(Member C)*

Console → **SNS → Topics → Create topic**.

- Type: **Standard**.
- Name: `ReservationEvents`.

After creation:
- **Create subscription** → Protocol: Email, Endpoint: your demo email. Confirm in your inbox.
- Note the **Topic ARN**.

📸 Screenshot: `screenshots/async/sns-topic.png`.

---

## Phase 5 — Lambda functions (25 min) *(Member B + C)*

For each function:

1. Console → **Lambda → Create function → Author from scratch**.
2. Runtime: **Python 3.12**.
3. Architecture: **arm64** (cheaper).
4. Permissions: **Use an existing role** → pick the matching `spms-lambda-...-role`.
5. Create function.
6. Open the function → **Configuration**:
   - General → Memory **256 MB**, Timeout **10 s**, Reserved concurrency **20**.
   - Monitoring & operations tools → **Active tracing: ON** (X-Ray).
   - Environment variables: per-function, see table below.
7. Code → paste from `src/lambda/<file>.py`. Click **Deploy**.

| Function name | File | Environment variables |
| --- | --- | --- |
| `spms-search-lots` | `searchLots.py` | `LOTS_TABLE=Lots`, `SPACES_TABLE=Spaces` |
| `spms-get-lot` | `getLot.py` | same |
| `spms-create-reservation` | `createReservation.py` | + `RESERVATIONS_TABLE=Reservations`, `SNS_TOPIC_ARN=<arn>`, `SCHEDULER_ROLE_ARN=<arn>`, `EXPIRE_LAMBDA_ARN=<arn-of-expire-fn>`, `SCHEDULER_GROUP=spms` |
| `spms-cancel-reservation` | `cancelReservation.py` | + same |
| `spms-expire-reservation` | `expireReservation.py` | + `RESERVATIONS_TABLE`, `SPACES_TABLE`, `SNS_TOPIC_ARN` |
| `spms-mark-space` | `markSpace.py` | `SPACES_TABLE` |

> **Order matters.** Create `spms-expire-reservation` *first* so its ARN exists when you set the env var on `spms-create-reservation`.

For each function, set **CloudWatch Log retention to 30 days** under Monitoring → View logs → Actions → Retention setting. Default is "Never expire".

📸 Screenshots: `screenshots/lambda/lambdas-list.png`, `createReservation-config.png`, `createReservation-code.png`.

---

## Phase 6 — EventBridge Scheduler group (2 min) *(Member C)*

Console → **EventBridge → Scheduler → Schedule groups → Create group → name `spms`**.

This is the namespace under which `createReservation` will create one-shot schedules at runtime. We don't pre-create individual schedules — they're created on demand.

📸 Screenshot: `screenshots/async/scheduler-group.png`.

---

## Phase 7 — API Gateway (25 min) *(Member B)*

Console → **API Gateway → APIs → Create API → REST API (not private) → Build**.

1. Name `spms-api`. Endpoint type: **Regional**. Create.

### 7.1 Cognito authorizer
- **Authorizers → Create authorizer**.
- Type: **Cognito**.
- Name: `cognito-jwt`.
- User pool: `spms-users`.
- Token source: `Authorization`.
- Save and **Test** with a real token from the hosted UI to verify.

### 7.2 Models (JSON Schemas)
- **Models → Create**.
- Name: `ReservationCreate`, content type `application/json`, schema = `src/schemas/reservation-create.json`.
- Name: `SpaceMark`, schema = `src/schemas/space-mark.json`.

### 7.3 Resources & methods

Create the resource tree:

```
/lots             GET     -> spms-search-lots        (Cognito)
/lots/{lotId}     GET     -> spms-get-lot            (Cognito)
/reservations     POST    -> spms-create-reservation (Cognito + body validator + ReservationCreate model)
/reservations/me  GET     -> (proxy to a small read function or reuse createReservation env-cased — see note)
/reservations/{id} DELETE -> spms-cancel-reservation (Cognito)
/admin/spaces/{lotId}/{spaceId} POST -> spms-mark-space (Cognito + body validator + SpaceMark)
```

For each method:

- **Integration**: Lambda Proxy Integration, region `eu-west-1`, function as listed.
- **Method Request**: Authorization = `cognito-jwt`. For POST methods set Request Validator = "Validate body".
- **Enable CORS** on each resource (Actions → Enable CORS) — origin `*` for now; tighten to the CloudFront domain after Phase 8.

> "GET /reservations/me" can either be a 7th Lambda or a small adjustment to `searchLots.py` that switches behaviour by path. The reference implementation supplied has a separate small `getMyReservations.py` you can include — wire it the same way as the others.

### 7.4 Deploy
- **Actions → Deploy API**, stage = `prod`, **Stage settings**:
  - Enable CloudWatch Logs (full request/response, INFO).
  - Enable X-Ray tracing.
  - Enable detailed CloudWatch metrics.
- Note the **Invoke URL** — you'll feed it into the SPA.

📸 Screenshots: `screenshots/api/apigw-resources.png`, `apigw-authorizer.png`, `apigw-validator.png`, `apigw-stages.png`.

---

## Phase 8 — Frontend on S3 + CloudFront (15 min) *(Member A)*

### 8.1 Build the SPA
- Open `src/frontend/app.js`. Fill in the constants:
  ```js
  const COGNITO_DOMAIN = "https://spms-<suffix>.auth.eu-west-1.amazoncognito.com";
  const COGNITO_CLIENT_ID = "<app client id>";
  const API_BASE = "https://<api-id>.execute-api.eu-west-1.amazonaws.com/prod";
  ```
- Save.

### 8.2 Bucket
- Console → **S3 → Create bucket**.
- Name `spms-site-<account>-eu-west-1` (must be globally unique).
- Block all public access: **leave ON**.
- Default encryption SSE-S3, versioning ON.
- Upload `src/frontend/index.html`, `app.js`, `styles.css`.

### 8.3 CloudFront
- Console → **CloudFront → Create distribution**.
- Origin: pick the S3 bucket. **Origin access** → "Origin access control settings (recommended)" → Create new OAC; copy the bucket policy snippet shown and paste it into the bucket's "Bucket policy".
- Default behaviour: viewer protocol = **Redirect HTTP to HTTPS**, allowed methods = GET/HEAD.
- Default root object: `index.html`.
- Custom error responses: 403 → /index.html, 200, 5 sec; 404 → /index.html, 200, 5 sec.
- Create distribution. Wait until status = "Deployed" (~5 min).

### 8.4 Wire the callback
- Copy the CloudFront domain (e.g. `dxxxxx.cloudfront.net`).
- Cognito → user pool → App client → **Hosted UI** → add `https://dxxxxx.cloudfront.net/callback` to allowed callback URLs and `https://dxxxxx.cloudfront.net/` to sign-out URLs. Save.
- API Gateway → CORS → tighten origin to `https://dxxxxx.cloudfront.net`. Re-deploy `prod`.

### 8.5 Smoke test
- Open `https://dxxxxx.cloudfront.net/` → sign in via hosted UI → search "Dublin" → reserve a space.
- Confirm email arrives.

📸 Screenshots: `screenshots/frontend/spa-landing.png`, `cognito-hosted-ui.png`, `jwt-in-browser.png`, `spa-lot-grid.png`. `screenshots/security/s3-block-public-access.png`, `s3-bucket-policy.png`, `cloudfront-viewer-protocol.png`.

---

## Phase 9 — CloudWatch dashboard, alarms, X-Ray (15 min) *(Member C)*

### 9.1 Dashboard
- Console → **CloudWatch → Dashboards → Create dashboard `SPMS-Operations`**.
- Click **Actions → View/edit source** and paste `src/cloudwatch/SPMS-Operations.json` (placeholders replaced). Save.

### 9.2 Alarms
For each alarm in `06_Monitoring_and_Logging.md §3`:
- **Alarms → Create alarm**.
- Pick the metric (e.g. API Gateway → ApiName=`spms-api` → Stage=`prod` → 5XXError).
- Conditions: as documented.
- Notification: SNS topic = create new `spms-alerts`, subscribe your email.
- Name as documented.

📸 Screenshots: `screenshots/monitoring/dashboard.png`, `alarm-ok.png`. Trip one alarm intentionally (e.g. throw an exception in `markSpace`) to capture `alarm-alarm.png`.

### 9.3 X-Ray
Already enabled per Lambda + on the API Gateway stage. Open **X-Ray → Service map** during a test and screenshot.

📸 Screenshot: `screenshots/monitoring/xray-servicemap.png`, `xray-trace-detail.png`.

### 9.4 Billing alarm (us-east-1 only!)
- Switch region to **N. Virginia (us-east-1)**.
- CloudWatch → Alarms → Create alarm → Browse → Billing → Total Estimated Charge.
- Threshold $20.
- Notify `spms-alerts` (you can subscribe in eu-west-1; SNS is regional but you can subscribe an email to a us-east-1 topic too — easiest is to create a second SNS topic in us-east-1).

📸 Screenshot: `screenshots/monitoring/billing-alarm.png`. Switch back to eu-west-1.

---

## Phase 10 — End-to-end testing (10 min) *(All)*

Run, in order, the requests in `src/test/sample-requests.http`. Capture pass/fail in `src/test/sample-responses.md`.

| # | Test | Expected |
| --- | --- | --- |
| 1 | `GET /lots` without token | **401** (Cognito authorizer) |
| 2 | `GET /lots` with token | **200** + JSON list |
| 3 | `POST /reservations` with malformed body | **400** (request validator) |
| 4 | `POST /reservations` valid | **201** + reservation ID; email arrives; schedule appears in Scheduler console |
| 5 | `POST /reservations` for the *same* space, second tab | **409** (conditional check failed) |
| 6 | `DELETE /reservations/{id}` valid | **204**; schedule deleted; cancellation email |
| 7 | `DELETE /reservations/{id}` again | **404** (idempotent) |
| 8 | Wait for an `end` time to pass (or set 1-min reservation) | Expiry email; Reservations.status=`EXPIRED`; Spaces row free |
| 9 | `POST /admin/...` as a non-Operator | **403** (group check) |

📸 Screenshots: `screenshots/errors/*.png` and `screenshots/async/sns-email.png`, `scheduler-fired.png`.

---

## Phase 11 — Capture evidence & write the report (30 min) *(All)*

Use `09_Evidence_Checklist.md` and tick every box.

---

## Phase 12 — Record the demo video (45–60 min) *(All)*

Follow `07_Demonstration_Script.md` with the speaker timing. Record, edit to ≤ 10 minutes, export 1080p MP4.

---

## Phase 13 — Submit (10 min)

1. Zip the entire `CloudProject_SmartParking/` folder *minus* the `screenshots/` originals if it pushes over Moodle's size limit (replace with a link to a shared OneDrive / Google Drive).
2. Submit on Moodle:
   - The MP4.
   - `08_Group_Contribution_Summary.md` as PDF (Print → Save as PDF).
   - The supporting bundle (zip).

---

## Phase 14 — Tear down (5 min, after the Q&A on Apr 29/30)

To avoid post-demo bill-shock:

```powershell
# In order, lowest dependency first:
aws cloudfront delete-distribution --id <id> --if-match <etag>
aws s3 rb s3://spms-site-<account>-eu-west-1 --force
aws apigateway delete-rest-api --rest-api-id <id>
# Lambdas:
foreach ($f in @("spms-search-lots","spms-get-lot","spms-create-reservation","spms-cancel-reservation","spms-expire-reservation","spms-mark-space","spms-get-my-reservations")) {
    aws lambda delete-function --function-name $f
}
aws scheduler delete-schedule-group --name spms
aws sns delete-topic --topic-arn <ReservationEvents-arn>
aws sns delete-topic --topic-arn <spms-alerts-arn>
aws dynamodb delete-table --table-name Reservations
aws dynamodb delete-table --table-name Spaces
aws dynamodb delete-table --table-name Lots
aws cognito-idp delete-user-pool --user-pool-id <id>
# IAM roles last
foreach ($r in @("spms-lambda-search-lots-role","spms-lambda-get-lot-role","spms-lambda-create-reservation-role","spms-lambda-cancel-reservation-role","spms-lambda-expire-reservation-role","spms-lambda-mark-space-role","spms-scheduler-invoke")) {
    # delete inline policies first, then the role
    aws iam delete-role --role-name $r
}
# Finally, delete CloudWatch log groups and the dashboard.
```

You can keep everything if you intend to leave it deployed for a higher-fidelity Q&A. Just keep an eye on the billing alarm.
