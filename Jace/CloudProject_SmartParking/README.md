# Smart Parking Management System (SPMS)

> **Year 2 Cloud Computing — Part A (Group Project, 80%)**
> A serverless, event-driven AWS solution that lets drivers check parking availability and reserve spaces in advance, with automatic expiry and notifications.

---

## The problem

Parking inefficiency is a daily pain in busy areas — campuses, shopping centres, hospitals. Drivers circle the lot, congestion builds, fuel is wasted, and visitors arrive frustrated. SPMS lets a user check live availability and reserve a space ahead of time, while the operator gets a real-time view of occupancy.

## The solution (one-paragraph elevator pitch)

A static single-page web app (S3 + CloudFront) is fronted by Amazon Cognito for authentication. Authenticated users hit an Amazon API Gateway REST API which invokes AWS Lambda functions for searching, booking, and cancelling. Reservations are stored in Amazon DynamoDB using conditional writes to prevent double-bookings, and Amazon EventBridge Scheduler creates a one-shot timer per reservation so an `expireReservation` Lambda runs at exactly the right moment. Confirmation and expiry notifications are fanned out by Amazon SNS. The whole stack is observed via Amazon CloudWatch Logs, custom metrics, alarms, and AWS X-Ray traces, with all components running under least-privilege IAM roles.

## Cloud services used (8)

1. Amazon S3 (static site)
2. Amazon CloudFront (CDN + HTTPS)
3. Amazon Cognito (auth)
4. Amazon API Gateway (REST API + Cognito authorizer + request validation)
5. AWS Lambda (business logic)
6. Amazon DynamoDB (data + TTL)
7. Amazon SNS (notifications)
8. Amazon EventBridge Scheduler (per-reservation expiry — *not covered in class*)

Cross-cutting: **AWS IAM**, **Amazon CloudWatch**, **AWS X-Ray**.

## Folder map

| File | Purpose |
| --- | --- |
| `00_Plan_and_Explanation.md` | The plan — read first |
| `01_Project_Brief_Compliance.md` | Tick-box mapping of the assignment brief |
| `02_Architecture_and_Business_Case.md` | Section A (10 marks) |
| `architecture-diagram.md` | Diagram (Mermaid) + descriptions |
| `03_Cost_Estimation.md` | Section B (10 marks) — annual cost |
| `04_Implementation_Guide.md` | Section C (45 marks) — design + service deep-dive |
| `05_Security_Configuration.md` | IAM, Cognito, network, secrets |
| `06_Monitoring_and_Logging.md` | CloudWatch, alarms, dashboard, X-Ray |
| `07_Demonstration_Script.md` | Section D (15 marks) — 10-minute video script |
| `08_Group_Contribution_Summary.md` | One-page contribution summary |
| `09_Evidence_Checklist.md` | What to screenshot + where it lives |
| `10_Execution_Steps.md` | Click-by-click AWS build guide |
| `screenshots/` | Drop your AWS console screenshots here |
| `src/` | Lambda source code, frontend, schemas |

## What to submit to Moodle

1. The video (≤ 10 minutes).
2. `08_Group_Contribution_Summary.md` (one-page).
3. This entire folder zipped — the report + screenshots + code.

## Quick start (for the marker)

If you just want to verify the system works:

1. Open the deployed site URL (provided in the demo video).
2. Sign up → confirm email → sign in.
3. Search lots in "Dublin City" → reserve any free space for 5 minutes from now.
4. You receive an email confirmation immediately.
5. Wait 5 minutes → you receive an expiry email and the space is free again.

Negative-path tests:
- Try to reserve the same space twice in another tab → the second one fails cleanly with HTTP 409.
- Send a malformed JSON body via `curl` → API Gateway rejects with HTTP 400 *before* invoking Lambda (request validator).
- Call any endpoint without a token → HTTP 401 from the Cognito authorizer.
