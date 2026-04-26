# 02 — Architecture & Business Case  *(Assignment Section A – 10 marks)*

## 1. The problem we are solving

Parking inefficiency is a daily operational headache in any high-density location: university campuses, hospitals, shopping centres, large office parks, and city-centre car parks. Three observable symptoms:

1. **Wasted driver time** — surveys (e.g. INRIX 2017) put the average UK/Irish urban driver at 41 hours a year hunting for a space.
2. **Congestion and emissions** — circling traffic accounts for up to 30% of inner-city traffic in some studies.
3. **Lost revenue and bad UX for the operator** — operators have no real-time view of occupancy, no advance bookings, and no way to communicate with customers when a space frees up.

Existing solutions (paper barriers, ticket machines, single-vendor proprietary apps) either don't track availability at all or are tied to one operator's lot. There is room for a lightweight, **cloud-native, multi-tenant** system that any operator can plug into and any driver can use.

## 2. The proposed system

The Smart Parking Management System (SPMS) is a serverless web application that lets:

- **Drivers** sign up, search lots by city/location, see real-time available spaces, and reserve a specific space for a chosen time window.
- **Operators** see live occupancy of their lot and update the status of a space (e.g. mark out-of-service).
- **The platform itself** automatically expires reservations the moment the booked window ends, frees the space, and notifies the user.

### Key behaviours

| Behaviour | How the system achieves it |
| --- | --- |
| **Real-time availability** | DynamoDB single-digit-ms reads through a thin Lambda; CloudFront caches the static SPA, not the data. |
| **No double-bookings** | DynamoDB conditional write (`attribute_not_exists(reservedBy)`) — atomic at the database level. |
| **Auto-expiry** | EventBridge Scheduler creates a one-shot timer per reservation; DynamoDB TTL is a belt-and-braces safety net. |
| **Confirmation / expiry notifications** | SNS topic with email (and optional SMS) subscriptions per user. |
| **Secure by default** | Cognito JWT authorizer on every API route; IAM least-privilege per Lambda; HTTPS-only via CloudFront. |
| **Observable** | CloudWatch Logs + custom metrics + alarms; X-Ray traces across the call chain. |

## 3. Business case — who benefits and how

### 3.1 Drivers (end users)

- **Less time circling** — a guaranteed space at the destination.
- **Predictable cost** — they see the price up front, not at a barrier.
- **Confidence** — confirmation email / SMS the moment the booking is made.
- **No wasted reservations** — the system frees their space the second the time window ends, so they aren't billed for unused capacity.

### 3.2 Operators (paying customers of the platform)

- **Higher utilisation** — knowing real-time occupancy lets them oversell or dynamically price.
- **Reduced staff cost** — no attendant needed to manage allocation.
- **Data** — CloudWatch + DynamoDB give them a free analytics pipeline (busiest hours, repeat customers, cancellation rates).
- **Scales with no extra ops effort** — the serverless backend scales from 1 to 10 000 lots with no provisioning.

### 3.3 The wider city / institution

- **Less congestion and emissions** — fewer cars circling.
- **Better visitor experience** for hospitals, campuses, retail centres.

### 3.4 Why cloud (not on-premises)

| Driver | Cloud answer |
| --- | --- |
| Demand is spiky (lunch rush, match days) | Lambda + API Gateway scale automatically; no idle servers. |
| Capital expenditure is undesirable | Pay-per-use; **estimated < €40/year** for a small pilot (see `03_Cost_Estimation.md`). |
| Operators may be small businesses with no IT staff | Fully managed services — no patching, no backups, no DBA. |
| Multi-region growth | Same code can be redeployed in another region in minutes. |
| Security must be enterprise-grade | Cognito, IAM, KMS, WAF, CloudTrail are all available out of the box. |

## 4. Architecture (overview)

The full diagram and component descriptions live in **`architecture-diagram.md`**. The summary:

- **Edge tier** — CloudFront → S3 (static SPA), Cognito (JWT issuance).
- **API tier** — API Gateway REST → Lambda functions (`searchLots`, `getLot`, `createReservation`, `cancelReservation`, `expireReservation`, `markSpace`).
- **Data tier** — DynamoDB tables (`Lots`, `Spaces`, `Reservations`).
- **Async tier** — SNS topic `ReservationEvents`; EventBridge Scheduler one-shot schedules.
- **Cross-cutting** — IAM roles per Lambda; CloudWatch Logs/Metrics/Alarms; X-Ray traces; CloudTrail (account-level audit).

### Architectural style

- **Serverless** — no servers to manage, scales to zero.
- **Event-driven** — booking → SNS event; time → EventBridge Scheduler event.
- **Multi-tier** with strict separation: edge (CloudFront/S3), API (API GW), compute (Lambda), data (DynamoDB).
- **Stateless compute** — every Lambda is idempotent w.r.t. retries.

## 5. Non-functional requirements & how the design meets them

| NFR | Target | How we meet it |
| --- | --- | --- |
| Availability | ≥ 99.9% | All services used are AZ-redundant by default in their region. |
| Latency (read) | < 200 ms p95 | DynamoDB single-digit ms + CloudFront for static assets. |
| Scalability | 0 → 10 000 concurrent users | API Gateway + Lambda scale per-region; DynamoDB on-demand. |
| Security | OWASP top-10 minimum | HTTPS only, Cognito JWT, request validation, least-priv IAM, optional WAF. |
| Cost | Free-tier-friendly | Serverless pay-per-use; Free Tier covers projected pilot traffic. |
| Observability | Full traceability | CloudWatch Logs + metrics + alarms; X-Ray. |
| Maintainability | Small, focused functions | One Lambda per route; shared layer for DAL utilities. |

## 6. Risks & mitigations

| Risk | Mitigation |
| --- | --- |
| Race condition on a popular space | DynamoDB conditional `PutItem` with `attribute_not_exists` — atomic. |
| Reservation expiry never fires | Belt-and-braces: EventBridge Scheduler **plus** DynamoDB TTL **plus** a 5-minute "sweep" Lambda alarm if any reservation is past its end-time and still `ACTIVE`. |
| Cognito token leak | Tokens are short-lived (1 h access, 24 h refresh); HTTPS-only; no tokens in logs. |
| Cost runaway from infinite Lambda recursion | Reserved concurrency cap on every function; CloudWatch alarm on invocation count. |
| Vendor lock-in | Code is small enough to port to a different provider; data model is non-proprietary. |

## 7. Why this is *more* than a lab project

The brief is explicit that thin "lab+1" projects will be capped on marks. The following design choices are deliberately above the baseline labs:

1. **Two trigger sources** for Lambda — synchronous (API Gateway) and scheduled (EventBridge Scheduler).
2. **Concurrency-correct booking** with conditional writes — most lab solutions read-then-write, which is racy.
3. **Cognito JWT authorizer on API Gateway** — real auth, not "API key in a header".
4. **One-shot per-reservation scheduling** — the EventBridge **Scheduler** service (released Nov 2022) is *not* the older "EventBridge Rules" most labs use.
5. **AWS X-Ray distributed tracing** + **custom CloudWatch metrics** + **alarms with SNS** — full observability story, not just `console.log`.
6. **Negative-path tests as a first-class deliverable** — invalid input, double-book, expired token are all demoed.
