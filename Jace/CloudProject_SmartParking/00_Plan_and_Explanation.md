# 00 — Plan & Explanation (Read this first)

> **Purpose of this file.** This document explains the *why* before we get to the *what*. It maps every assignment requirement to a concrete deliverable in this folder and explains the design decisions that drive the system. Everything else in this folder is the execution of this plan.

---

## 1. Project at a glance

| Item | Value |
| --- | --- |
| Project name | Smart Parking Management System (SPMS) |
| Module | Year 2 Cloud Computing — Part A (Group, 80%) |
| Group size assumed | 3 students → **must implement at least 5 cloud services** |
| Cloud provider | AWS |
| Architecture style | Serverless, event-driven, multi-tier |
| Primary users | Drivers (book a space) + Parking Operators (manage lots) |

If your group is only 2 people, you must implement **at least 4** services. The design below uses **8 services** so it comfortably meets either threshold and leaves room for a "distinction" service that was not covered in class (EventBridge Scheduler + DynamoDB TTL + Cognito-authorized API Gateway).

---

## 2. Mapping the assignment to the documents in this folder

| Assignment section | Marks | Document(s) that satisfy it |
| --- | ---: | --- |
| A. Architecture & Business Case | 10 | `02_Architecture_and_Business_Case.md`, `architecture-diagram.md` |
| B. Cost Estimation | 10 | `03_Cost_Estimation.md` |
| C1. Functionality | 15 | `04_Implementation_Guide.md`, `src/`, `10_Execution_Steps.md` |
| C2. Architecture & Design Decisions | 10 | `02_Architecture_and_Business_Case.md`, `04_Implementation_Guide.md` |
| C3. Use of Cloud Services | 10 | `04_Implementation_Guide.md` (services & integration) |
| C4. Security Implementation | 5 | `05_Security_Configuration.md` |
| C5. Monitoring & Logging | 5 | `06_Monitoring_and_Logging.md` |
| D. Demonstration & Technical Explanation | 15 | `07_Demonstration_Script.md` |
| Required evidence (screenshots / logs / I-O) | — | `09_Evidence_Checklist.md`, `screenshots/` |
| Individual contribution summary | — | `08_Group_Contribution_Summary.md` |
| Build the project step-by-step | — | `10_Execution_Steps.md` |

> **Tip.** When you submit to Moodle, zip the entire `CloudProject_SmartParking/` folder along with your video. The numbering on the filenames matches the order a marker would naturally read them.

---

## 3. Why these AWS services (design rationale)

The brief explicitly says: *"your project must demonstrate clear understanding of how and why services are used (not just that they work)"*. Below is the *why* for each service. The full list is repeated in `02_Architecture_and_Business_Case.md` with a diagram.

| # | Service | Role in SPMS | Why this service (vs. alternatives) |
| --- | --- | --- | --- |
| 1 | **Amazon S3** + **CloudFront** | Hosts the static SPA (HTML/JS/CSS) | Cheaper and more scalable than running a web server on EC2; CloudFront adds HTTPS + caching + global edge. |
| 2 | **Amazon API Gateway (REST)** | Public HTTPS API for the frontend | Managed scaling, throttling, request validation, and Cognito JWT authorization — no need to run a load balancer or web server. |
| 3 | **AWS Lambda** | Business logic (search / book / cancel / expire) | Pay-per-invocation, auto-scales to zero, fits naturally with API Gateway and EventBridge. Avoids the cost of always-on EC2. |
| 4 | **Amazon DynamoDB** | Stores parking lots, spaces, and reservations | Single-digit ms latency, no schema migrations, perfect for high-read availability checks; **TTL** auto-deletes expired reservations (advanced feature). |
| 5 | **Amazon Cognito (User Pool)** | Sign-up / sign-in, JWT issuance | Off-the-shelf identity; integrates directly with API Gateway as an authorizer — no custom auth code, much safer. |
| 6 | **Amazon SNS** | Email/SMS notifications (booking confirmed / expiring soon) | Pub-sub fan-out, multi-protocol, far simpler than running an SMTP server. |
| 7 | **Amazon EventBridge Scheduler** | Triggers an "expire reservations" Lambda every minute | **Not covered in class** → distinction-level. Replaces the older CloudWatch Events rule and supports one-time future schedules per reservation. |
| 8 | **Amazon CloudWatch (Logs + Metrics + Alarms) + AWS X-Ray** | Observability across the stack | Required by the brief ("Monitoring & Logging — 5 marks"). X-Ray adds distributed tracing across API GW → Lambda → DynamoDB. |
| (cross-cutting) | **AWS IAM** | Least-privilege roles for every Lambda | Required for the security marks — each Lambda gets only the DynamoDB / SNS actions it actually needs. |

**Advanced / "beyond the labs" features** (these earn the distinction premium):

- DynamoDB **conditional writes** to prevent double-booking the same space (race-condition safe).
- DynamoDB **TTL** so expired reservations vanish without a cron sweep.
- API Gateway **request validators** (JSON Schema) so bad input is rejected at the edge, never reaching Lambda.
- **EventBridge Scheduler** one-shot schedules per reservation (instead of polling).
- **AWS X-Ray** end-to-end tracing.
- **AWS WAF** (optional) on CloudFront to block common web exploits.

---

## 4. End-to-end flow (input → output)

This is the "complete flow" the brief asks for. Every box below is implemented.

```
Driver opens website
      │
      ▼
[CloudFront]──cached────►[S3 static site (SPA)]
      │
      │ user signs in
      ▼
[Cognito User Pool]──issues JWT──►(stored in browser)
      │
      │ "GET /lots?city=Dublin" + JWT
      ▼
[API Gateway]──Cognito authorizer──►[Lambda: searchLots]──►[DynamoDB]
                                                              │
      ◄─────────────── JSON list of lots & free spaces ───────┘
      │
      │ "POST /reservations" {lotId, spaceId, end} + JWT
      ▼
[API Gateway]──validator──►[Lambda: createReservation]
                                  │
                                  ├──conditional PutItem──►[DynamoDB]
                                  ├──publish──►[SNS topic "ReservationEvents"]
                                  └──create one-time schedule──►[EventBridge Scheduler]
                                                                     │
                                                              (when end-time hits)
                                                                     ▼
                                                            [Lambda: expireReservation]
                                                                     │
                                                       update DynamoDB + publish to SNS
                                                                     │
                                                                     ▼
                                                          User receives email/SMS
```

Everything is logged to **CloudWatch Logs** and traced with **X-Ray**.

---

## 5. Why this is *not* "lab work with minimal extension"

The brief warns: *"projects that closely replicate lab work with minimal extension will receive limited marks"*. The following design choices push the project well beyond the standard labs:

1. **Multiple integrated triggers** — API Gateway *and* EventBridge Scheduler both invoke Lambdas; reservations have a lifecycle, not just CRUD.
2. **Concurrency-safe booking** using DynamoDB conditional expressions (`attribute_not_exists`) so two users can never reserve the same space.
3. **Cognito JWT authorization on API Gateway** — the API genuinely refuses unauthenticated calls.
4. **One-shot scheduling per reservation** with EventBridge Scheduler instead of a polling cron, demonstrating an event-driven mindset.
5. **Distributed tracing with X-Ray**, plus a CloudWatch dashboard with custom business metrics (`BookingsCreated`, `BookingsExpired`).
6. **Negative-path scenarios** (invalid input, double-booking, expired token) are demonstrated end-to-end in the video — directly satisfying the brief's *"at least one additional scenario"* requirement.

---

## 6. What I am **not** doing, and why

Keeping scope honest is a cloud skill in itself. The following were considered and rejected:

| Idea | Why we are not doing it |
| --- | --- |
| Running on EC2 + RDS | Always-on cost, more security surface, no need for it given traffic shape. |
| Step Functions | Reservation flow has only 2 steps — Step Functions would be over-engineering. |
| Kubernetes (EKS) | Complexity is wildly disproportionate to the workload. |
| Building our own SMTP / SMS gateway | SNS already does this for cents. |
| Real IoT sensors | Out of scope; we *simulate* sensor input by letting an admin mark a space "occupied" — clearly stated in the demo. |

---

## 7. Plan of work for the group (3 people)

| Member | Primary area | Secondary area |
| --- | --- | --- |
| Member A | Frontend SPA + S3 + CloudFront | Cognito integration |
| Member B | Backend Lambdas + API Gateway + DynamoDB | IAM roles & input validation |
| Member C | EventBridge Scheduler + SNS + CloudWatch dashboard + X-Ray | Cost estimate & architecture diagram |

All members contribute to the report and the video (the brief explicitly requires this). See `08_Group_Contribution_Summary.md` for the one-page version.

---

## 8. How to use the rest of this folder

1. Read `02_Architecture_and_Business_Case.md` to understand the system on paper.
2. Read `architecture-diagram.md` for the diagram.
3. Read `03_Cost_Estimation.md` for the annual cost.
4. Follow `10_Execution_Steps.md` to actually build it on AWS — this is the click-by-click guide.
5. While building, capture screenshots into `screenshots/` against the list in `09_Evidence_Checklist.md`.
6. When done, follow `07_Demonstration_Script.md` to record the video.
7. Fill in names + dates in `08_Group_Contribution_Summary.md` and submit.

> If you only do steps 4 → 7 you will have everything Moodle asks for.
