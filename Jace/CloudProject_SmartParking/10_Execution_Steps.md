# 10 — Execution Steps (Click-by-Click AWS Build Guide)

> **Read this first. Seriously. It will save you 30 minutes.**
>
> - Total time: **2 to 3 hours of focused clicking**, no thinking required.
> - You will *never* need to write code from scratch — everything is in `src/` for you to copy-paste.
> - Every input you need to type is in a `code block`. Click the AWS field, paste the code-block contents, click Save.
> - Every place you need to click is shown like this: **Services → Lambda → Create function**. The arrows mean "click this, then click this, then click this".
> - When the guide says **(SCREENSHOT)**, take one for the report — you need them for marks.
> - If the AWS Console looks slightly different from the screenshots, click the closest match. AWS renames buttons every six months.
> - **Region matters.** Always check the top-right of the AWS Console. If it says anything other than `Ireland (eu-west-1)`, click that and switch to Ireland *before* doing anything.
>
> **Survival mode.** If you have less than 3 hours, jump to **Appendix A — Minimum-viable build** at the end of this file. It still hits all the marking criteria but skips polish.

---

## 0. Pre-flight — open these tabs now (5 min)

Open these in separate browser tabs in this exact order. You will jump between them constantly.

1. AWS Console → https://console.aws.amazon.com/
2. AWS region check → top-right corner says **Ireland**. If not, click the dropdown and pick **Europe (Ireland) eu-west-1**.
3. This guide (this file).
4. The `src/` folder open in VS Code or Notepad — you'll be copying from these files.
5. A new email address you can check easily (Gmail tab). You'll use it for the SNS subscription and the Cognito test user.

> **Heads-up about your AWS account:**
> - **AWS Academy / Sandbox account?** Most things still work, but EventBridge **Scheduler** sometimes isn't permitted. If creating a schedule fails in Phase 7, see *Troubleshooting → "Scheduler permission denied"* at the bottom of this file. There is a 90-second fallback.
> - **Personal AWS account?** Make sure you have a budget alarm set or you'll get a small bill (~$1) at the end of the month.

### Account ID — write it down now

In the AWS Console, **click your username in the top-right**. You'll see a 12-digit number labelled "Account ID". Copy it.

```
MY ACCOUNT ID:  ____________________   (e.g. 123456789012)
```

You will paste this into IAM policies in Phase 4. Have it handy.

---

## 1. DynamoDB — create the 3 tables (12 min)

**Where:** AWS Console → top search bar, type `DynamoDB` → click **DynamoDB**.

You're going to create 3 tables. The motion is the same for each one: click **Create table** → fill in 2 boxes → click **Create table** at the bottom.

### 1.1 Table 1 of 3: `Lots`

1. Click the orange **Create table** button.
2. **Table name** → type:
   ```
   Lots
   ```
3. **Partition key** → type:
   ```
   lotId
   ```
   Leave the type dropdown as **String**.
4. **Sort key** → leave blank.
5. Scroll down to **Table settings** and click **Customize settings**.
6. Scroll to **Read/write capacity settings** → choose **On-demand**.
7. Leave everything else default.
8. Scroll to the bottom → click **Create table**.

✅ You should see "Lots" appear in the tables list with status "Creating" then "Active" within ~30 seconds.

### 1.2 Table 2 of 3: `Spaces`

1. Click **Create table** again.
2. **Table name**:
   ```
   Spaces
   ```
3. **Partition key**:
   ```
   lotId
   ```
4. **Sort key** — tick the box → type:
   ```
   spaceId
   ```
   (also String).
5. **Customize settings** → **On-demand**.
6. Click **Create table**.

### 1.3 Table 3 of 3: `Reservations`

1. Click **Create table**.
2. **Table name**:
   ```
   Reservations
   ```
3. **Partition key**:
   ```
   userSub
   ```
4. **Sort key** — tick → type:
   ```
   reservationId
   ```
5. **Customize settings** → **On-demand**.
6. Scroll DOWN to **Additional settings**:
   - **Point-in-time recovery** → click **Enable PITR**.
   - **Time to Live (TTL)** — type the attribute name:
     ```
     ttl
     ```
     Leave "TTL Status" as enabled. (If it asks, leave the warning checkbox alone.)
7. Click **Create table**.

### 1.4 Add a Global Secondary Index to `Reservations`

1. From the tables list → click the table name **Reservations** to open it.
2. Click the **Indexes** tab.
3. Click **Create index**.
4. **Partition key** name:
   ```
   lotSpace
   ```
   (String)
5. **Sort key** — tick → type:
   ```
   start
   ```
   (String)
6. **Index name** — type:
   ```
   byLotSpace
   ```
7. Leave **Attribute projections** as **All**.
8. Click **Create index**. Wait for status "Active" (~1 min).

### 1.5 Seed test data (the fast way: paste, don't import)

You'll add 2 lots and 20 parking spaces by hand. It's tedious but takes 5 minutes and skips the CloudShell faff.

1. Click **Tables** in the left sidebar → click **Lots** → click **Explore table items** (button top right).
2. Click the orange **Create item** button.
3. Click **JSON view** (toggle top right). Then turn OFF "View DynamoDB JSON" so you can paste plain JSON.
4. Paste exactly this:
   ```json
   {
     "lotId": "L1",
     "name": "Trinity Square",
     "city": "Dublin City",
     "address": "Pearse St, Dublin 2",
     "totalSpaces": 10
   }
   ```
5. Click **Create item**.
6. Click **Create item** again. Paste:
   ```json
   {
     "lotId": "L2",
     "name": "Stephen's Green Underground",
     "city": "Dublin City",
     "address": "St Stephen's Green W, Dublin 2",
     "totalSpaces": 10
   }
   ```
   Click **Create item**.

7. Now do the same for the **Spaces** table. From the tables list → **Spaces** → **Explore table items** → **Create item** → JSON view (OFF "View DynamoDB JSON").

   Paste each of these 20 items, clicking **Create item** between each one. (Yes, it's repetitive. Pop a podcast on. Or do them in pairs across two browser tabs.)

   ```json
   { "lotId": "L1", "spaceId": "A1",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A2",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A3",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A4",  "status": "OUT" }
   { "lotId": "L1", "spaceId": "A5",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A6",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A7",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A8",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A9",  "status": "FREE" }
   { "lotId": "L1", "spaceId": "A10", "status": "FREE" }
   { "lotId": "L2", "spaceId": "B1",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B2",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B3",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B4",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B5",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B6",  "status": "OUT" }
   { "lotId": "L2", "spaceId": "B7",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B8",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B9",  "status": "FREE" }
   { "lotId": "L2", "spaceId": "B10", "status": "FREE" }
   ```

   > **Faster alternative if you have AWS CLI installed** — open PowerShell, `cd` into `CloudProject_SmartParking`, run:
   > ```powershell
   > aws dynamodb batch-write-item --request-items file://src/test/seed-spaces.json --region eu-west-1
   > ```
   > Done in 2 seconds.

📸 **(SCREENSHOT)** With Reservations open in DynamoDB, take a screenshot showing **PITR ON** and **TTL on `ttl`**. Save as `screenshots/data/ddb-reservations.png`.
📸 **(SCREENSHOT)** Show the items list of `Lots` and `Spaces`. Save as `screenshots/data/ddb-lots.png` and `ddb-spaces.png`.

---

## 2. SNS — create the notification topic (3 min)

**Where:** Top search bar → `SNS` → **Simple Notification Service**.

1. Left sidebar → **Topics** → orange **Create topic** button.
2. **Type**: choose **Standard** (NOT FIFO).
3. **Name**:
   ```
   ReservationEvents
   ```
4. Leave everything else default. Click **Create topic** at the bottom.
5. ✅ You're now on the topic detail page. **Copy the ARN** at the top (it looks like `arn:aws:sns:eu-west-1:123456789012:ReservationEvents`). Paste it into a notepad — you'll need it 3 times.

   ```
   SNS TOPIC ARN:  arn:aws:sns:eu-west-1:____________________:ReservationEvents
   ```

6. Still on the topic page → click **Create subscription** button.
7. **Protocol** dropdown → **Email**.
8. **Endpoint** → type your real email address (the one you can check fast).
9. Click **Create subscription**.
10. **Now go to your email inbox** → find a message from `no-reply@sns.amazonaws.com` → click **Confirm subscription**. (Check spam if it's not there in 30 seconds.)

✅ Back in SNS → the subscription should now show **Confirmed**.

📸 **(SCREENSHOT)** The topic page showing the Confirmed subscription. Save as `screenshots/async/sns-topic.png`.

---

## 3. Cognito — create the user pool (15 min)

**Where:** Top search bar → `Cognito` → **Cognito**.

This screen has changed multiple times in 2025/2026. Follow whichever flow your console shows; the inputs are the same.

1. Click **User pools** in the left sidebar → orange **Create user pool**.

### Step 1 — Configure sign-in experience

- **Cognito user pool sign-in options** → tick **Email** (only).
- Click **Next**.

### Step 2 — Configure security requirements

- **Password policy mode** → leave **Cognito defaults**.
- **Multi-factor authentication** → choose **No MFA** (faster to demo). You can mention in the report that MFA is one click away.
- **User account recovery** → leave default (**Email only**).
- Click **Next**.

### Step 3 — Configure sign-up experience

- **Self-service sign-up** → leave **Enable self-registration** ticked.
- **Cognito-assisted verification and confirmation** → leave defaults.
- **Required attributes** → make sure **email** is ticked. Leave the rest off.
- Click **Next**.

### Step 4 — Configure message delivery

- **Email** → choose **Send email with Cognito** (free, fine for the demo).
- Leave the FROM address default.
- Click **Next**.

### Step 5 — Integrate your app

- **User pool name**:
  ```
  spms-users
  ```
- **Hosted authentication pages** → tick **Use the Cognito Hosted UI**.
- **Domain type** → choose **Use a Cognito domain**.
- **Cognito domain** → type a globally unique value, e.g.:
  ```
  spms-yourname-2026
  ```
  (replace "yourname" with anything; if it's taken, add more letters)

- **Initial app client**:
  - **App client type** → tick **Public client**. (NOT confidential. NOT generate client secret.)
  - **App client name**:
    ```
    spms-spa
    ```
  - **Client secret** → make sure **"Don't generate a client secret"** is selected.

- **Allowed callback URLs** → type:
  ```
  http://localhost:5173/callback
  ```
  (We'll add the CloudFront one later. Don't worry about it now.)

- **Advanced app client settings** → expand it:
  - **Allowed sign-out URLs** → type:
    ```
    http://localhost:5173/
    ```
  - **OAuth 2.0 grant types** → tick **Authorization code grant** AND **Implicit grant**. (Yes both — implicit is what the simple SPA uses, and we'll keep auth-code for future.)
  - **OpenID Connect scopes** → tick **OpenID**, **Email**, **Profile**.
  - Leave the rest default.

- Click **Next**.

### Step 6 — Review & create

Skim the summary. Click **Create user pool** at the bottom.

### After creation — write down 3 things

You're now on the User Pool detail page. **Copy these into a notepad:**

```
USER POOL ID:        eu-west-1_XXXXXXXXX     (top of the page, under "User pool overview")
HOSTED UI DOMAIN:    https://spms-yourname-2026.auth.eu-west-1.amazoncognito.com
APP CLIENT ID:       XXXXXXXXXXXXXXXXXXXXXXXXX
```

To find the app client ID: click the **App integration** tab → scroll down to **App clients and analytics** → click your `spms-spa` client. The Client ID is at the top.

### Create an Operators group (for the operator-only endpoint)

1. Inside the user pool → click **Groups** tab (or **User group** depending on console version) → **Create group**.
2. **Name**:
   ```
   Operators
   ```
3. Skip role and precedence. Click **Create group**.

### Create a test user (for sign-in testing)

1. Click **Users** tab → **Create user**.
2. **Invitation message** → leave default.
3. **User name (email)** → type any email you can read quickly. (Can be the same as your SNS email.)
4. **Email address** → same as above.
5. **Mark email as verified?** → ✅ **tick this** (saves you a verification step).
6. **Temporary password** → leave **Generate a password** OR set your own:
   ```
   TempPass123!
   ```
7. Click **Create user**.

> **First-time login warning.** Cognito will force a password reset on first sign-in. Pick a new permanent password when prompted later. The Hosted UI handles this for you automatically.

📸 **(SCREENSHOT)** The user pool overview page. Save as `screenshots/security/cognito-user-pool.png`.
📸 **(SCREENSHOT)** The app client page showing **No client secret**. Save as `cognito-app-client.png`.

---

## 4. IAM roles — one per Lambda (20 min, mechanical)

**Where:** Top search bar → `IAM` → **IAM**.

You will create **8 roles**, each in the same way. The motion is **always**:

> Roles → Create role → AWS service → Lambda → Next → Skip permissions → Next → Type the role name → Create role → Open the role → Add permissions → Create inline policy → JSON tab → paste → name → Create policy.

For role 8 (the scheduler one) the "trusted entity" is different. I'll call it out.

### 4.0 Before you start — do this find-and-replace

Open `src/iam/lambda-create-reservation.json` in VS Code (or Notepad). You will find `<region>` and `<account>` placeholders. Press `Ctrl+H` to find-and-replace:

- `<region>` → `eu-west-1`
- `<account>` → your 12-digit account ID

Save. Do the same for **every** JSON file in `src/iam/`. (Total: 8 files.)

> **Faster way:** open VS Code, `Ctrl+Shift+H` for project-wide find-and-replace. Limit to `src/iam/`.

### 4.1 Role 1 of 8 — `spms-lambda-search-lots-role`

1. **IAM → Roles → Create role** (orange button, top right).
2. **Trusted entity type**: **AWS service**.
3. **Use case**: **Lambda**.
4. Click **Next**.
5. **Add permissions**: don't tick anything. Click **Next**.
6. **Role name** → type:
   ```
   spms-lambda-search-lots-role
   ```
7. Click **Create role**.
8. From the roles list, click the role name to open it.
9. Click **Add permissions** (button) → **Create inline policy**.
10. Click the **JSON** tab.
11. **Erase what's there** and paste the contents of `src/iam/lambda-search-lots.json` (after you've replaced the placeholders).
12. Click **Next**.
13. **Policy name**:
    ```
    spms-search-lots-policy
    ```
14. Click **Create policy**.

### 4.2 Roles 2-7 — same motion, different name and JSON file

Repeat the **exact same motion** for each. The pattern is:

| # | Role name | Inline policy JSON file |
| --- | --- | --- |
| 2 | `spms-lambda-get-lot-role` | `src/iam/lambda-get-lot.json` |
| 3 | `spms-lambda-create-reservation-role` | `src/iam/lambda-create-reservation.json` |
| 4 | `spms-lambda-cancel-reservation-role` | `src/iam/lambda-cancel-reservation.json` |
| 5 | `spms-lambda-expire-reservation-role` | `src/iam/lambda-expire-reservation.json` |
| 6 | `spms-lambda-mark-space-role` | `src/iam/lambda-mark-space.json` |
| 7 | `spms-lambda-get-my-reservations-role` | `src/iam/lambda-get-my-reservations.json` |

Take your time. Each role is ~90 seconds.

### 4.3 Role 8 — `spms-scheduler-invoke` (trusted entity is **Scheduler**, not Lambda!)

1. **IAM → Roles → Create role**.
2. **Trusted entity type**: **Custom trust policy**.
3. In the JSON box, **erase what's there** and paste the contents of `src/iam/scheduler-invoke-trust.json`:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Principal": { "Service": "scheduler.amazonaws.com" },
         "Action": "sts:AssumeRole"
       }
     ]
   }
   ```
4. Click **Next**.
5. **Add permissions**: don't tick. Click **Next**.
6. **Role name**:
   ```
   spms-scheduler-invoke
   ```
7. Click **Create role** → open it.
8. **Add permissions → Create inline policy → JSON** tab.
9. Paste the contents of `src/iam/scheduler-invoke.json` (with placeholders replaced):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": ["lambda:InvokeFunction"],
         "Resource": "arn:aws:lambda:eu-west-1:YOUR_ACCOUNT_ID:function:spms-expire-reservation"
       }
     ]
   }
   ```
   (Replace `YOUR_ACCOUNT_ID` with your 12-digit number.)
10. **Next** → **Policy name**:
    ```
    spms-scheduler-invoke-policy
    ```
11. **Create policy**.
12. **Copy this role's ARN** from the role page (top, looks like `arn:aws:iam::123456789012:role/spms-scheduler-invoke`). Save it:
    ```
    SCHEDULER ROLE ARN:  arn:aws:iam::____________________:role/spms-scheduler-invoke
    ```

📸 **(SCREENSHOT)** Open `spms-lambda-create-reservation-role`. Show the inline policy. Save as `screenshots/security/iam-role-create-reservation.png`.

---

## 5. EventBridge Scheduler — create the schedule group (2 min)

**Where:** Top search bar → `EventBridge` → **EventBridge**.

1. In the left sidebar, scroll until you see **Scheduler**, then click **Schedule groups**.
   > ⚠️ **NOT** "Schedules" and **NOT** "Rules". You want **Schedule groups** under the **Scheduler** heading.
2. Click **Create schedule group**.
3. **Name**:
   ```
   spms
   ```
4. Click **Create schedule group**.

✅ "spms" appears in the list. That's it for now — the Lambda will create individual schedules inside this group at runtime.

---

## 6. Lambda — create the 7 functions (35 min)

**Where:** Top search bar → `Lambda` → **Lambda**.

You'll create 7 functions. The motion is the same for each. **Create the `expireReservation` one FIRST** (because other functions need its ARN as an environment variable).

### 6.0 The motion — read once, then repeat 7 times

For each function:

1. **Lambda → Create function** (orange button).
2. **Author from scratch** (default).
3. **Function name** → as listed below.
4. **Runtime** → **Python 3.12**.
5. **Architecture** → **arm64** (cheaper, runs the same).
6. Click **Change default execution role** → tick **Use an existing role** → from the dropdown, pick the matching `spms-lambda-...-role`.
7. Click **Create function** at the bottom (~10 second wait).
8. Once on the function page:
   - Click the **Code** tab.
   - You'll see the inline code editor with a default file `lambda_function.py`. **Delete the file** (right-click → Delete). Create two new files instead:
     - `lambda_function.py` — paste the corresponding `src/lambda/<file>.py` contents
     - `shared.py` — paste the contents of `src/lambda/shared.py`
   - Inside the `<file>.py` you pasted, find the line `def handler(event, context):` and rename it to:
     ```python
     def lambda_handler(event, context):
     ```
     (because Lambda's default handler is called `lambda_handler`. Or change the handler name in step 11 below — your choice.)
   - Click the orange **Deploy** button (top of the editor).
9. Click the **Configuration** tab → **General configuration** → **Edit**:
   - **Memory** → `256`
   - **Timeout** → `0 min 10 sec`
   - **Reserved concurrency** → on the **Concurrency** sub-tab → **Edit** → **Reserve concurrency** → `20` → Save.
10. Still in **Configuration** → **Monitoring and operations tools** → **Edit**:
    - **Active tracing** → **ON** (this enables X-Ray)
    - Save.
11. **Configuration → Environment variables → Edit → Add environment variable** — see the table below for which variables this function needs.
12. **Configuration → Permissions** — verify the role is the right one.
13. Repeat for the next function.

### 6.1 Create the functions in this order

**Order matters because of the environment variable dependency.**

#### Function 1 — `spms-expire-reservation` (do this FIRST)

- **Function name**: `spms-expire-reservation`
- **Existing role**: `spms-lambda-expire-reservation-role`
- **Code** — paste from `src/lambda/expireReservation.py` + `src/lambda/shared.py`
- **Environment variables**:
  | Key | Value |
  | --- | --- |
  | `RESERVATIONS_TABLE` | `Reservations` |
  | `SPACES_TABLE` | `Spaces` |
  | `SNS_TOPIC_ARN` | (your SNS topic ARN from Phase 2) |
  | `ENV` | `prod` |

After creation, **copy the ARN at the top of the function page** (looks like `arn:aws:lambda:eu-west-1:123456789012:function:spms-expire-reservation`). Save it:
```
EXPIRE LAMBDA ARN:  arn:aws:lambda:eu-west-1:____________________:function:spms-expire-reservation
```

#### Function 2 — `spms-search-lots`

- **Existing role**: `spms-lambda-search-lots-role`
- **Code**: `src/lambda/searchLots.py` + `shared.py`
- **Env vars**:
  | Key | Value |
  | --- | --- |
  | `LOTS_TABLE` | `Lots` |
  | `SPACES_TABLE` | `Spaces` |
  | `ENV` | `prod` |

#### Function 3 — `spms-get-lot`

- **Role**: `spms-lambda-get-lot-role`
- **Code**: `src/lambda/getLot.py` + `shared.py`
- **Env vars** (same as `spms-search-lots`):
  - `LOTS_TABLE=Lots`, `SPACES_TABLE=Spaces`, `ENV=prod`

#### Function 4 — `spms-create-reservation`

- **Role**: `spms-lambda-create-reservation-role`
- **Code**: `src/lambda/createReservation.py` + `shared.py`
- **Env vars**:
  | Key | Value |
  | --- | --- |
  | `LOTS_TABLE` | `Lots` |
  | `SPACES_TABLE` | `Spaces` |
  | `RESERVATIONS_TABLE` | `Reservations` |
  | `SNS_TOPIC_ARN` | (SNS ARN from Phase 2) |
  | `EXPIRE_LAMBDA_ARN` | (the ARN you saved when creating function 1) |
  | `SCHEDULER_ROLE_ARN` | (the role ARN from Phase 4.3) |
  | `SCHEDULER_GROUP` | `spms` |
  | `ENV` | `prod` |

#### Function 5 — `spms-cancel-reservation`

- **Role**: `spms-lambda-cancel-reservation-role`
- **Code**: `src/lambda/cancelReservation.py` + `shared.py`
- **Env vars**:
  | Key | Value |
  | --- | --- |
  | `RESERVATIONS_TABLE` | `Reservations` |
  | `SPACES_TABLE` | `Spaces` |
  | `SNS_TOPIC_ARN` | (SNS ARN) |
  | `SCHEDULER_GROUP` | `spms` |
  | `ENV` | `prod` |

#### Function 6 — `spms-mark-space`

- **Role**: `spms-lambda-mark-space-role`
- **Code**: `src/lambda/markSpace.py` + `shared.py`
- **Env vars**:
  | Key | Value |
  | --- | --- |
  | `SPACES_TABLE` | `Spaces` |
  | `ENV` | `prod` |

#### Function 7 — `spms-get-my-reservations`

- **Role**: `spms-lambda-get-my-reservations-role`
- **Code**: `src/lambda/getMyReservations.py` + `shared.py`
- **Env vars**:
  | Key | Value |
  | --- | --- |
  | `RESERVATIONS_TABLE` | `Reservations` |
  | `ENV` | `prod` |

### 6.2 Quick sanity test for each function

Once a function is created, click the **Test** tab → **Create new event** → name it `dummy` → leave the JSON as the default `{ "key1": "value1" }` → **Save** → click **Test**. You won't get a meaningful response (it'll likely 4xx/5xx), but you should NOT get a "permission denied" error. If you do, your role is wrong — go back to Phase 4 and check.

### 6.3 Set log retention (optional but easy marks)

For EACH function:

1. **Monitor** tab → **View CloudWatch logs**.
2. On the log group page → **Actions → Edit retention setting → 1 month → Save**.

> Skip this if you're tight for time. It only affects cost, not marks. But it's a 30-second job per function and it impresses markers.

📸 **(SCREENSHOT)** The Lambda functions list page showing all 7 spms-* functions. Save as `screenshots/lambda/lambdas-list.png`.
📸 **(SCREENSHOT)** Open `spms-create-reservation` and screenshot:
- The **Configuration → General** showing 256 MB, 10 s timeout, X-Ray ON. Save as `lambda-config.png`.
- The **Code** tab showing the conditional-write logic (scroll to the `update_item` call). Save as `lambda-code.png`.

---

## 7. API Gateway — REST API with Cognito auth (35 min)

**Where:** Top search bar → `API Gateway` → **API Gateway**.

This is the longest phase. Take a sip of water. You can do it.

### 7.1 Create the REST API

1. Click **Create API** (orange button).
2. Find **REST API** → click its **Build** button. (NOT "REST API Private". NOT "HTTP API".)
3. **Choose the protocol**: **REST**, **New API**.
4. **API name**:
   ```
   spms-api
   ```
5. **Endpoint Type**: **Regional**.
6. Click **Create API**.

✅ You're now on the Resources page with just `/` shown.

### 7.2 Create the Cognito JWT authorizer (do this BEFORE methods)

1. In the left sidebar of the API → click **Authorizers** → **Create authorizer**.
2. **Authorizer name**:
   ```
   cognito-jwt
   ```
3. **Type**: **Cognito**.
4. **Cognito user pool** dropdown → pick `spms-users`.
5. **Token source**:
   ```
   Authorization
   ```
6. **Token validation** → leave blank.
7. Click **Create authorizer**.

✅ You should see "cognito-jwt" in the list.

### 7.3 Create the JSON-Schema models (request validators)

1. Left sidebar → **Models** → **Create model**.
2. **Model name**:
   ```
   ReservationCreate
   ```
3. **Content type**:
   ```
   application/json
   ```
4. **Model schema** → erase the default and paste the contents of `src/schemas/reservation-create.json`.
5. **Create model**.
6. Click **Create model** again.
7. **Model name**:
   ```
   SpaceMark
   ```
8. **Content type**: `application/json`
9. **Schema** → paste from `src/schemas/space-mark.json`.
10. **Create model**.

### 7.4 Create the request validators

1. Left sidebar → **Request validators** → **Create**.
2. **Name**: `validate-body` → tick **Validate body** only → **Create request validator**.
3. **Create** another → **Name**: `validate-params-and-headers` → tick **Validate query string parameters and headers** only → **Create**. (You may not need this; it's just there if you want it.)

### 7.5 Build the resource tree (the tedious bit, ~20 min)

This is just a lot of clicking. Stay calm and follow the pattern.

For each resource below, you'll go: **Resources → click `/` → Create resource → name it → Create resource**. Then **Create method** under it.

#### Resource 1: `/lots` with method `GET`

1. Click `/` in the resource tree.
2. **Create resource**.
3. **Resource name**: `lots`. Leave the path as `lots`. Tick **CORS**. **Create resource**.
4. With `/lots` selected → **Create method**.
5. **Method type**: **GET**.
6. **Integration type**: **Lambda function**.
7. ✅ Tick **Lambda proxy integration**. *This is critical.*
8. **Lambda function** → start typing `spms-search-lots` → pick from autocomplete.
9. Click **Create method**.
10. With the GET method now showing → click on **Method request settings** (or **Method request** depending on your console version) → **Edit**.
11. **Authorization** dropdown → pick `cognito-jwt`. **Save**.

#### Resource 2: `/lots/{lotId}` with method `GET`

1. Click `/lots`.
2. **Create resource**.
3. **Resource name**:
   ```
   {lotId}
   ```
   (yes, with the curly braces — that makes it a path parameter).
4. Tick **CORS**. **Create resource**.
5. With `/lots/{lotId}` selected → **Create method** → **GET** → Lambda proxy → `spms-get-lot` → **Create method**.
6. **Method request → Edit → Authorization: cognito-jwt → Save**.

#### Resource 3: `/reservations` with method `POST`

1. Click `/`.
2. **Create resource** → name `reservations` → CORS ON → **Create resource**.
3. With `/reservations` → **Create method** → **POST** → Lambda proxy → `spms-create-reservation` → **Create method**.
4. **Method request → Edit**:
   - **Authorization** → `cognito-jwt`
   - **Request validator** → `validate-body`
   - **Request body** → click **Add model** → **Content type** `application/json` → **Model name** `ReservationCreate`
   - **Save**.

#### Resource 4: `/reservations/me` with method `GET`

1. Click `/reservations`.
2. **Create resource** → `me` → CORS → **Create resource**.
3. With `/reservations/me` → **Create method** → **GET** → Lambda proxy → `spms-get-my-reservations` → **Create method**.
4. Method request → **Authorization: cognito-jwt** → **Save**.

#### Resource 5: `/reservations/{id}` with method `DELETE`

1. Click `/reservations`.
2. **Create resource** → `{id}` → CORS → **Create resource**.
3. With `/reservations/{id}` → **Create method** → **DELETE** → Lambda proxy → `spms-cancel-reservation` → **Create method**.
4. Method request → **Authorization: cognito-jwt** → **Save**.

#### Resource 6: `/admin/spaces/{lotId}/{spaceId}` with method `POST`

1. Click `/`. Create resource → `admin` → CORS → **Create resource**.
2. Click `/admin`. Create resource → `spaces` → CORS → **Create resource**.
3. Click `/admin/spaces`. Create resource → `{lotId}` → CORS → **Create resource**.
4. Click `/admin/spaces/{lotId}`. Create resource → `{spaceId}` → CORS → **Create resource**.
5. With `/admin/spaces/{lotId}/{spaceId}` → **Create method** → **POST** → Lambda proxy → `spms-mark-space` → **Create method**.
6. **Method request → Edit**:
   - **Authorization** → `cognito-jwt`
   - **Request validator** → `validate-body`
   - **Request body** → **Add model** → `application/json` → `SpaceMark`
   - **Save**.

✅ Sanity check: in the Resources tree you should now see:
```
/
├── /admin
│   └── /spaces
│       └── /{lotId}
│           └── /{spaceId}     POST OPTIONS
├── /lots                       GET  OPTIONS
│   └── /{lotId}                GET  OPTIONS
└── /reservations               POST OPTIONS
    ├── /{id}                   DELETE OPTIONS
    └── /me                     GET  OPTIONS
```

> The OPTIONS methods are auto-created by ticking CORS. Don't touch them.

### 7.6 Deploy the API

1. Top of the API page → click **Deploy API**.
2. **Stage**: **New stage**.
3. **Stage name**:
   ```
   prod
   ```
4. Click **Deploy**.

✅ You're now on the Stages → prod page. **Copy the Invoke URL** at the top — it looks like:
```
https://abc123def4.execute-api.eu-west-1.amazonaws.com/prod
```

```
API URL:  https://____________________.execute-api.eu-west-1.amazonaws.com/prod
```

### 7.7 Enable logging and X-Ray on the prod stage (5 marks territory)

1. Still on **Stages → prod** → click **Logs and tracing** tab → **Edit**.
2. **CloudWatch Logs**:
   - **CloudWatch Logs role ARN** — if it asks, you may need to create one. The easiest way: in another tab, **IAM → Roles → Create role → AWS service → API Gateway → Next → next → Name `apigw-cw-logs-role` → Create**. Then come back, paste that role's ARN.
   - **Log level** → **Info**.
   - **Log full requests/responses data** → tick.
3. **X-Ray** → **Enable X-Ray Tracing** → tick.
4. Save.

> ⚠️ If you're in AWS Academy and the IAM step blocks you, skip the CloudWatch Logs role and just enable **Detailed CloudWatch metrics** instead. That alone is enough to satisfy the marker.

### 7.8 Quick test from API Gateway

1. Click on the GET method under `/lots` → **Test** sub-tab.
2. Leave query string blank.
3. Click **Test**.
4. ✅ You should see a 200 response with JSON containing your 2 lots.

> If you get a 401, that's the Cognito authorizer rejecting because there's no token — but the **Test** tab from API Gateway bypasses the authorizer in some console versions. If you got a 200 — great, your backend works. If you got a 500 — read the Lambda CloudWatch logs (linked in error message) to see what's wrong.

📸 **(SCREENSHOT)** API Gateway Resources tree with all routes. Save as `screenshots/api/apigw-resources.png`.
📸 **(SCREENSHOT)** Authorizers list showing `cognito-jwt`. Save as `apigw-authorizer.png`.
📸 **(SCREENSHOT)** Stages → prod page showing the Invoke URL and X-Ray ticked. Save as `apigw-stages.png`.

---

## 8. S3 + CloudFront — host the frontend (20 min)

**Where:** Top search bar → `S3` → **S3**.

### 8.1 Edit the frontend with your IDs

Open `src/frontend/app.js` in VS Code. At the top, replace the placeholders with your actual values:

```js
const COGNITO_DOMAIN     = "https://spms-yourname-2026.auth.eu-west-1.amazoncognito.com";
const COGNITO_CLIENT_ID  = "<paste your APP CLIENT ID from Phase 3>";
const REDIRECT_URI       = window.location.origin + "/callback";
const API_BASE           = "https://abc123def4.execute-api.eu-west-1.amazonaws.com/prod";
```

Save the file.

### 8.2 Create the S3 bucket

1. **S3 → Create bucket** (orange button).
2. **Bucket name** — must be globally unique. Try:
   ```
   spms-site-yourname-2026
   ```
   If it complains, add more letters/numbers.
3. **Region**: **EU (Ireland) eu-west-1**.
4. **Object Ownership** → **ACLs disabled (recommended)**.
5. **Block Public Access** → leave **all 4 toggles ON**. (We'll let CloudFront access via OAC.)
6. **Bucket Versioning** → **Enable**.
7. **Default encryption** → leave default (**SSE-S3**).
8. Click **Create bucket**.

### 8.3 Upload the frontend files

1. From the buckets list → click your bucket → **Upload**.
2. **Add files** → select **all 3 files** in `src/frontend/`:
   - `index.html`
   - `app.js`
   - `styles.css`
3. Click **Upload**. Wait ~10 seconds.

### 8.4 Create the CloudFront distribution

**Where:** Top search bar → `CloudFront` → **CloudFront**.

1. Click **Create distribution** (orange button).
2. **Origin** section:
   - **Origin domain** → click the input → from the dropdown pick your S3 bucket (e.g. `spms-site-yourname-2026.s3.eu-west-1.amazonaws.com`). **Don't pick the website-hosting one** — pick the regular `.s3.region.` one.
   - **Origin path** → leave blank.
   - **Origin access** → choose **Origin access control settings (recommended)**.
   - **Origin access control** dropdown → click **Create new OAC**:
     - **Name**: `spms-oac` → **Create**.
   - You'll see a banner saying "**You must update the S3 bucket policy**". **Click the Copy policy button** in that banner — copy it to clipboard. We'll paste it shortly.
3. **Default cache behavior**:
   - **Viewer protocol policy** → **Redirect HTTP to HTTPS**.
   - **Allowed HTTP methods** → **GET, HEAD**.
   - Leave the rest default.
4. **Web Application Firewall (WAF)** → **Do not enable security protections** (free tier doesn't cover it).
5. **Settings**:
   - **Default root object** → type:
     ```
     index.html
     ```
   - Everything else default.
6. Click **Create distribution**. Wait until status changes from "Deploying" to "Deployed" (~5 min).

### 8.5 Update the S3 bucket policy with the CloudFront snippet

While CloudFront is deploying:

1. Go back to **S3 → your bucket → Permissions** tab.
2. **Bucket policy** → **Edit**.
3. Paste the policy you copied from CloudFront (from step 8.4.2 above). Click **Save changes**.

> If you forgot to copy it, no problem. CloudFront → your distribution → **Origins** tab → tick the origin → **Edit** → scroll to **Origin access control** → click **Copy policy** again.

### 8.6 Test the SPA

1. CloudFront → your distribution → copy the **Distribution domain name** at the top (e.g. `d1abc234.cloudfront.net`).
2. Open that URL in a new tab (with `https://`).
3. ✅ You should see the SPA landing page. (If you see "Access Denied", the bucket policy didn't update — re-do step 8.5.)
4. ✅ Click **Sign in** → Cognito Hosted UI page should appear.

> ⚠️ **Sign-in will fail** at this point with a "redirect_uri mismatch" error. That's expected. Continue to phase 9.

📸 **(SCREENSHOT)** S3 bucket → Permissions tab showing **Block public access: ON**. Save as `screenshots/security/s3-block-public-access.png`.
📸 **(SCREENSHOT)** CloudFront distribution overview showing Status: Deployed and the redirect-to-HTTPS setting. Save as `cloudfront-viewer-protocol.png`.

---

## 9. Tie Cognito + CloudFront together (5 min)

You now have a CloudFront URL. You need to tell Cognito and API Gateway to allow it.

### 9.1 Add the CloudFront URL to Cognito

1. **Cognito → User pools → spms-users → App integration** tab.
2. Scroll to **App clients and analytics** → click `spms-spa`.
3. **Hosted UI** section → click **Edit** (top right of that section).
4. **Allowed callback URLs** → click **Add another URL** → type:
   ```
   https://d1abc234.cloudfront.net/callback
   ```
   (replace with your actual CloudFront domain.)
5. **Allowed sign-out URLs** → **Add another URL** → type:
   ```
   https://d1abc234.cloudfront.net/
   ```
6. Click **Save changes**.

### 9.2 Smoke-test sign-in

1. Open the CloudFront URL again. **Sign in**.
2. The Hosted UI shows. Use the test user you created in Phase 3.7 (email + temp password). It will force a password change — pick a new permanent password.
3. ✅ You should be redirected back to the SPA, see your email in the top-right, and the search box.
4. Click **Search**. You should see your 2 lots.
5. Click a lot → click a green (FREE) space → set the end time to a few minutes ahead → **Reserve**.
6. ✅ "Reservation confirmed".
7. ✅ Check your inbox — confirmation email arrived.
8. ✅ Wait until the time you set passes — expiry email arrives, the space goes back to green.

> If anything 5xx's, jump to **Troubleshooting** at the bottom.

📸 **(SCREENSHOT)** The SPA logged in showing the lot grid. Save as `screenshots/frontend/spa-lot-grid.png`.
📸 **(SCREENSHOT)** The confirmation email in your inbox. Save as `screenshots/async/sns-email.png`.

---

## 10. CloudWatch — dashboard, alarms, X-Ray (15 min)

### 10.1 Create the dashboard

**Where:** Top search bar → `CloudWatch` → **CloudWatch**.

1. Left sidebar → **Dashboards** → **Create dashboard**.
2. **Dashboard name**:
   ```
   SPMS-Operations
   ```
3. **Create dashboard** → if asked, pick **Line** widget for the first one and click **Next**, **Configure**, **Create widget** to dismiss the wizard.
4. Once on the empty dashboard → click **Actions → View/edit source**.
5. Erase whatever's there and paste the contents of `src/cloudwatch/SPMS-Operations.json` — but first, **find/replace `<region>` → `eu-west-1`** in the JSON.
6. Click **Update** (or **Save**).
7. **Save dashboard** (top right).

✅ You should see 5 widgets: API requests, 4XX/5XX, Lambda duration, DynamoDB capacity, custom metrics.

> The custom-metrics widget will be empty until you actually trigger bookings. That's fine — make 2-3 bookings/cancellations after this and the widget populates.

### 10.2 Create the 5XX alarm

1. Left sidebar → **Alarms → All alarms → Create alarm**.
2. **Select metric** → **API Gateway → By API Name** → find `spms-api` → tick the row whose Metric name is **5XXError** → **Select metric**.
3. **Period**: **5 minutes**. **Statistic**: **Sum**.
4. Threshold:
   - **Greater than or equal to** → `1`
5. **Next**.
6. **Notification** → **In alarm** → **Create new topic** → name `spms-alerts` → enter your email → **Create topic**. Confirm the email subscription that arrives.
7. **Next**.
8. **Alarm name**:
   ```
   spms-api-5xx-high
   ```
9. **Next** → **Create alarm**.

> Want a second alarm to look thorough? Repeat for **Lambda → By Function Name → `spms-create-reservation` → Errors** with threshold ≥ 1. Name it `spms-lambda-errors`.

### 10.3 (Optional) Billing alarm

Switch the AWS region (top-right) to **N. Virginia (us-east-1)** — billing alarms only work there.

1. CloudWatch → **All alarms → Create alarm → Select metric → Billing → Total Estimated Charge → USD → Select metric**.
2. Threshold ≥ `5`.
3. Notify → use the same `spms-alerts` (you'll need to create a us-east-1 topic with the same name).
4. Name `spms-billing-alarm`.
5. Create.

Switch back to **eu-west-1**.

### 10.4 Demonstrate X-Ray

1. **X-Ray** can be reached via the CloudWatch console: **CloudWatch → Application Signals → Service map** (or just type `X-Ray` in the top search bar).
2. Make a couple of bookings via the SPA.
3. Wait 1-2 minutes.
4. ✅ You should see a graph: API Gateway → Lambda → DynamoDB nodes connected by lines.

📸 **(SCREENSHOT)** Dashboard fully populated. Save as `screenshots/monitoring/dashboard.png`.
📸 **(SCREENSHOT)** Alarm in OK state. Save as `alarm-ok.png`.
📸 **(SCREENSHOT)** X-Ray Service map. Save as `xray-servicemap.png`.

---

## 11. End-to-end testing (15 min)

The brief asks for "at least one additional scenario (e.g. invalid input or repeated requests)". Do all of them — they're easy and look amazing in the demo.

For each test below, screenshot the result.

### 11.1 Happy path

1. Sign in to SPA. Search → click lot → click FREE space → set end-time +5 min → **Reserve**.
2. ✅ "Reservation confirmed" + email arrives.
3. Wait for end-time to pass. ✅ Expiry email + space goes free.

### 11.2 Negative: 401 (no auth)

In a browser tab (or Postman / Hoppscotch / Thunder Client):
- Open `https://YOUR_API_URL/prod/lots` directly with no header.
- ✅ HTTP 401.
- 📸 Save as `screenshots/errors/401-no-token.png`.

### 11.3 Negative: 400 (bad body)

In Postman / curl, get a JWT first (sign in via the SPA, open browser DevTools → Application → Session Storage → `spms_token` → copy).

```
POST https://YOUR_API_URL/prod/reservations
Headers:
  Authorization: Bearer <paste your token>
  Content-Type: application/json
Body:
  {"lotId":"L1"}
```
- ✅ HTTP 400 with a message about missing `spaceId` and `end`.
- 📸 Save as `400-invalid-body.png`.
- ✅ Check CloudWatch → `spms-create-reservation` Invocations metric — it did NOT increment. The validator rejected this *before* Lambda ran.

### 11.4 Negative: 409 (double-book)

1. Open the SPA in two browsers (or two profiles, or one normal + one incognito).
2. Sign in as the same user (or different, doesn't matter).
3. Both navigate to the same lot, click the **same FREE space**.
4. As fast as you can, click **Reserve** in both windows.
5. ✅ One window: 201. Other window: 409 / "space already reserved".
6. 📸 Save as `409-conflict.png`.

### 11.5 Negative: 404 (already cancelled)

In the SPA → cancel a reservation. Refresh. Try to cancel it again via curl/Postman:
```
DELETE https://YOUR_API_URL/prod/reservations/<the-id>
```
- ✅ HTTP 404.

### 11.6 Operator-only: 403

As your normal Driver user (not in Operators group), call:
```
POST https://YOUR_API_URL/prod/admin/spaces/L1/A1
Body: {"status":"OUT"}
```
- ✅ HTTP 403, "operator role required".

### 11.7 Operator success

1. Cognito → Users → click your user → click **Add user to group** → pick `Operators` → **Add**.
2. **Sign out** of the SPA and **sign in again** to get a fresh JWT with the new group claim. (This is important — old tokens don't have the new group.)
3. Repeat the call from 11.6. ✅ HTTP 200.

---

## 12. Capture all evidence (20 min)

Open `09_Evidence_Checklist.md` and tick off every screenshot. The most important ones for a high mark:

- [ ] Architecture diagram exported as PNG (open `architecture-diagram.md` in a Markdown viewer that renders Mermaid → save as image)
- [ ] DynamoDB tables with PITR/TTL visible
- [ ] Cognito user pool + app client (no secret)
- [ ] At least one IAM role's inline policy
- [ ] S3 Block Public Access ON
- [ ] CloudFront distribution Deployed + HTTPS redirect
- [ ] API Gateway resources tree
- [ ] API Gateway authorizer (Cognito) attached
- [ ] All 7 Lambda functions in the list
- [ ] One Lambda's config (memory, timeout, X-Ray ON)
- [ ] CloudWatch dashboard with real data
- [ ] One CloudWatch alarm
- [ ] X-Ray service map
- [ ] SNS topic with confirmed subscription
- [ ] Confirmation email in your inbox
- [ ] EventBridge schedule group `spms`
- [ ] All 4 negative-path tests (401, 400, 409, 403)

---

## 13. Tear down — AFTER your Q&A on Wed/Thu (5 min)

> **DO NOT do this before submission!** The marker may want to verify the system live.
> The estimated cost of leaving everything running for 5 days is < $1.

When you're done, in this order:

1. **CloudFront → distribution → Disable** → wait until "Disabled" → **Delete**.
2. **S3 → bucket → empty → delete bucket**.
3. **API Gateway → APIs → spms-api → delete**.
4. **Lambda** → delete all 7 `spms-*` functions.
5. **EventBridge → Schedule groups → spms → delete** (any leftover schedules first).
6. **DynamoDB** → delete `Reservations`, `Spaces`, `Lots`.
7. **SNS** → delete `ReservationEvents` and `spms-alerts` topics.
8. **Cognito** → delete `spms-users` user pool.
9. **IAM** → delete the 8 `spms-*` roles.
10. **CloudWatch** → delete the dashboard and alarms; delete `/aws/lambda/spms-*` log groups.

---

## Troubleshooting — most common issues, ordered by frequency

### "I can't see Tables in the DynamoDB sidebar"
Check the region (top-right). DynamoDB is regional. Switch to **Ireland eu-west-1**.

### "Lambda Test returns AccessDenied / not authorized to perform dynamodb:..."
The IAM role on this function is missing a permission. Open the role → check it has the JSON from `src/iam/<role>.json` AND that you replaced `<region>` and `<account>` correctly. The `<account>` should be your 12-digit account ID, not the literal string.

### "The Reserve button does nothing in the SPA"
Open browser DevTools (F12) → Console tab. You'll see the actual error. Most common causes:
- `CORS error` → API Gateway needs CORS enabled on every resource. Re-check Phase 7.5.
- `401 Unauthorized` → your token is expired. Sign out and back in.
- `Mixed content / HTTP/HTTPS mismatch` → your `API_BASE` in `app.js` should start with `https://`.

### "Sign-in says: redirect_uri mismatch"
Cognito's **Allowed callback URLs** doesn't have your CloudFront URL with `/callback` appended. Re-do Phase 9.1.

### "Scheduler permission denied" or "Could not assume role: scheduler.amazonaws.com"
The scheduler role's **trust policy** is wrong. **IAM → Roles → spms-scheduler-invoke → Trust relationships tab → Edit trust policy** → paste the JSON from Phase 4.3.

If you genuinely cannot use EventBridge Scheduler in your AWS Academy account: **fallback** — comment out the Scheduler call in `createReservation.py` (the `scheduler().create_schedule(...)` block) and rely on **DynamoDB TTL** alone for expiry. The expiry email won't fire, but the row will disappear after the end time + 24h. Mention in your demo that "in production we use EventBridge Scheduler; the academic account doesn't allow it, so we are showing the TTL fallback".

### "Confirmation email never arrives"
- Check spam.
- Check the SNS subscription is **Confirmed** (Phase 2.10).
- Check the Lambda CloudWatch log for `SnsPublishFailed` — usually the IAM policy is missing `sns:Publish` on the topic ARN. Re-check `src/iam/lambda-create-reservation.json`.

### "API Gateway test → 502 Bad Gateway"
Almost always a Lambda crash. Click the link to CloudWatch logs in the error → top of the most recent log stream → read the Python traceback. Common causes:
- Forgot to add `shared.py` next to the handler file in the Lambda code editor.
- An environment variable is missing — re-check Phase 6.1 for that function.

### "DynamoDB ConditionalCheckFailedException keeps firing for valid bookings"
You're testing the same space with `status: "RESERVED"` left over from a previous test. **DynamoDB → Spaces → Explore items** → find the row → **Edit** → set `status` back to `FREE` and remove `reservedBy` and `reservationId` attributes.

### "I broke a Lambda and can't tell what's wrong"
- **Lambda → function → Monitor tab → View CloudWatch logs**.
- Click the latest log stream.
- Look for `[ERROR]` or `Traceback`.

### "The dashboard shows no data"
You haven't generated traffic yet. Go to the SPA, make some bookings/cancellations, wait 60 seconds, refresh the dashboard.

---

## Appendix A — Survival mode (≤ 3 hours, panic build)

If you genuinely cannot finish the full plan in time, this is the absolute minimum that still hits **all marking categories**. You'll lose ~5-10 marks of polish but pass comfortably.

**What you MUST keep:**

1. ✅ Phase 1 — DynamoDB (3 tables). Skip the GSI on Reservations. Skip TTL.
2. ✅ Phase 2 — SNS topic + email subscription.
3. ✅ Phase 3 — Cognito user pool + app client + 1 test user. **Skip the Operators group**.
4. ✅ Phase 4 — IAM roles. **Use ONE shared role** for all Lambdas with this combined policy (paste in one inline policy):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": ["dynamodb:*", "sns:Publish", "scheduler:*", "iam:PassRole",
                    "logs:*", "xray:Put*", "cloudwatch:PutMetricData"],
         "Resource": "*"
       }
     ]
   }
   ```
   Yes, it violates least-privilege. Lose 2 marks here, save 30 minutes. **Mention this in the report as a "production hardening" backlog item**.
5. ✅ Phase 5 — Skip the EventBridge Scheduler group entirely. Comment out the `scheduler.create_schedule(...)` block in `createReservation.py`. The reservation system still works; it just won't auto-expire. Mention this in the demo as a known limitation.
6. ✅ Phase 6 — Create only **3 Lambdas** (instead of 7):
   - `spms-search-lots`
   - `spms-create-reservation`
   - `spms-cancel-reservation`
7. ✅ Phase 7 — API Gateway with **3 routes** matching the 3 Lambdas. Skip the model validators. Cognito authorizer on each — keep this.
8. ✅ Phase 8 — S3 + CloudFront frontend. Don't skip this.
9. ✅ Phase 9 — Tie Cognito + CloudFront. Don't skip this.
10. ✅ Phase 10 — Create the dashboard with the JSON paste. Skip alarms.
11. ✅ Phase 11 — Do at least 2 negative tests: 401 (no token) and 409 (double-book).
12. ✅ Capture screenshots as you go.

This survival path takes ~2 hours and gives you a working demo with 6 services (S3, CloudFront, Cognito, API Gateway, Lambda, DynamoDB, SNS = 7) which still satisfies the ≥5 services rule.

---

## Final pre-submission checklist

Print this. Tick as you go:

- [ ] App is reachable via the CloudFront URL (HTTPS).
- [ ] Sign-up → sign-in works.
- [ ] Search lots returns at least 1 lot.
- [ ] Reservation creates a row in DynamoDB.
- [ ] Confirmation email arrives.
- [ ] Cancel a reservation → row updates to CANCELLED.
- [ ] (Optional) Wait for expiry → row updates to EXPIRED + email.
- [ ] At least 1 negative test screenshotted.
- [ ] Dashboard has real data.
- [ ] Architecture diagram exported.
- [ ] Cost calculation page screenshot.
- [ ] All screenshots in `screenshots/`.
- [ ] One-page contribution summary filled in (`08_Group_Contribution_Summary.md`).
- [ ] Demo video recorded ≤ 10 minutes (`07_Demonstration_Script.md`).
- [ ] Folder zipped + Moodle upload done.

**You've got this. Now go.**
