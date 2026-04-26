# 07 — Demonstration Script  *(Assignment Section D – 15 marks)*

> **Hard limit: 10 minutes.** The brief explicitly capped the video. Aim for **9:30** so a slight overrun still fits.

The brief requires the video to include, at minimum:

1. A live demonstration / walkthrough.
2. Explanation of services and how they interact.
3. ≥ 1 technical challenge encountered and how it was resolved.
4. Discussion of advanced features.
5. ≥ 1 additional scenario (invalid input or repeated requests).
6. **All group members contribute to the presentation.**

This script covers all six and is timed.

---

## Section 0 — Pre-flight (do not record yet)

- [ ] Browser windows open: AWS Console (logged into the demo account), the deployed SPA, an HTTP client (Postman / VS Code REST Client), a terminal.
- [ ] AWS Console tabs pinned: API Gateway, Lambda, DynamoDB, Cognito, CloudWatch dashboard `SPMS-Operations`, X-Ray service map, EventBridge Scheduler.
- [ ] Two browser **profiles** signed into the SPA as different users (for the double-booking test).
- [ ] Test data in DynamoDB: 2 lots, ~10 spaces each, a couple already reserved.
- [ ] Disable notifications, sound, system updates. Use a clean desktop background.
- [ ] Microphone tested. Use one audio source per speaker if possible.

---

## Section 1 — Title & problem (00:00 — 00:45)  *Speaker: Member A*

> "Hi, we're <Names>. Today we're demonstrating the **Smart Parking Management System** — a serverless AWS solution that lets drivers reserve parking in advance and lets operators see real-time occupancy. We built this because parking inefficiency in busy areas — campuses, hospitals, shopping centres — wastes driver time and creates unnecessary congestion."

Show: title slide → architecture diagram (`architecture-diagram.md` rendered).

---

## Section 2 — Live walkthrough (00:45 — 03:30)  *Speaker: Member A*

Demonstrate the **happy path** end-to-end.

| Time | Action | What viewer sees |
| --- | --- | --- |
| 00:45 | Open SPA URL | Landing page |
| 01:00 | Sign in via Cognito Hosted UI | Cognito login page → redirect back |
| 01:25 | Search "Dublin City" | List of 2 lots with free counts |
| 01:50 | Open Lot A | Grid of spaces, FREE/RESERVED color-coded |
| 02:10 | Click a free space, choose "5 minutes from now" → **Reserve** | Toast: "Reservation #abc confirmed" |
| 02:25 | Switch to email client | Confirmation email received |
| 02:45 | Show DynamoDB Reservations table | New row, status `ACTIVE`, ttl set |
| 03:00 | Show EventBridge Scheduler console | One-shot schedule created, target = expireReservation |
| 03:15 | Briefly mention "the system will auto-expire this in 5 min — we'll come back" | — |

---

## Section 3 — Services & interactions (03:30 — 05:30)  *Speaker: Member B*

Walk through the **architecture diagram** and explicitly name what each service is doing in the flow we just saw. Aim for ~15 seconds per service.

> "What just happened spans **eight AWS services**. Let me walk through them."

1. **CloudFront + S3** — served the SPA.
2. **Cognito** — authenticated the user; the JWT lives in the browser.
3. **API Gateway** — received the `POST /reservations`, validated the JWT and the JSON body before invoking Lambda.
4. **Lambda `createReservation`** — ran the booking logic.
5. **DynamoDB** — stored the reservation with a **conditional write** so two users can't take the same space.
6. **EventBridge Scheduler** — was given a one-shot schedule for the end time.
7. **SNS** — fan-out the "ReservationCreated" event; that's where the email came from.
8. **CloudWatch + X-Ray** — captured logs, metrics, and the trace we'll show in a moment.

Show the **X-Ray service map** with the trace of the booking request. Point at the API GW → Lambda → DynamoDB → Scheduler segments and call out the ~150 ms total.

---

## Section 4 — Technical challenge & resolution (05:30 — 06:30)  *Speaker: Member C*

> "The single hardest correctness problem we faced was **preventing double-bookings**. A naive implementation reads the space, sees it's free, and writes it as reserved — but two requests can interleave between the read and the write."

Show two browser windows side by side. Pick the **same** space in both. Click reserve in both as close to simultaneously as possible.

Outcome:
- Window 1: 201 Created.
- Window 2: 409 Conflict, "Space already reserved".

Explain the fix:

> "We used a DynamoDB **conditional update** — `UpdateItem` with `ConditionExpression: status = FREE`. The condition is evaluated atomically inside DynamoDB, so exactly one writer wins. The other gets `ConditionalCheckFailedException`, which the Lambda translates to HTTP 409. There is no read-then-write race window anywhere in the code."

Show the relevant snippet in `src/lambda/createReservation.py` for ~5 seconds.

---

## Section 5 — Advanced features (06:30 — 07:30)  *Speaker: Member C*

> "A few features we used go beyond the standard labs."

1. **EventBridge Scheduler one-shot per reservation** — not the older Rules service. Show the Scheduler console with the schedule.
2. **DynamoDB TTL** as a safety net — show the TTL field on the row.
3. **API Gateway request validators** — try posting a malformed body via curl; HTTP 400 returned **before** Lambda is invoked. Show the CloudWatch invocation count *not* incrementing.
4. **AWS X-Ray distributed tracing** — service map again, with timing.
5. **CloudWatch custom metrics + alarms** — open the `SPMS-Operations` dashboard, point at `BookingsCreated` ticking up.

---

## Section 6 — Additional scenarios (07:30 — 08:45)  *Speaker: Member B*

The brief asks for at least one. Do **three** to be safe.

### 6.1 Invalid input (the API GW request validator)

```bash
curl -X POST https://<api>/prod/reservations -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" -d '{"lotId":"L1"}'
```

> "Notice — HTTP 400 from API Gateway. Lambda was *never invoked*. The validator stopped it at the edge."

### 6.2 Unauthenticated request (Cognito authorizer)

```bash
curl -X GET https://<api>/prod/lots
```

> "HTTP 401, `Unauthorized`. The Cognito authorizer rejected it before any of our code ran."

### 6.3 Duplicate / repeated request (idempotency + scheduler cleanup)

Cancel the same reservation twice. Show the second one returning a clean 404 with a friendly message — *not* a 500. Show the scheduler being deleted only once.

### 6.4 Auto-expiry (the one we set up at 02:10)

Switch back to the booking we made earlier. Show:
- The expiry email arriving.
- The DynamoDB row updated to `EXPIRED`.
- The space colour back to FREE in the UI (refresh).
- The X-Ray trace for the `expireReservation` invocation.

---

## Section 7 — Wrap-up (08:45 — 09:30)  *All three together*

Each member says one sentence on what they personally built (this satisfies the "all members contribute" requirement and previews the contribution summary).

> Member A: "I built the frontend, hosted on S3 + CloudFront, and wired it to Cognito for auth."
>
> Member B: "I built the API Gateway, the Lambdas, and the DynamoDB schema with conditional writes."
>
> Member C: "I built the EventBridge Scheduler integration, SNS notifications, and the CloudWatch dashboard with X-Ray."

Close on:

> "Total estimated cost is **about €50 a year** for this pilot. The full report and a click-by-click build guide are in our submission. Thank you."

---

## Speaker time check (rule of thumb)

| Member | Total speaking time |
| --- | ---: |
| Member A | ~ 3:15 |
| Member B | ~ 3:00 |
| Member C | ~ 2:30 |
| Joint wrap | ~ 0:45 |
| **Total** | **~ 9:30** |

## Recording tips

- Record in 1080p; zoom the AWS Console to 110–125%.
- Cut dead air aggressively in post.
- If a speaker fluffs a line, pause 2 seconds and redo from the previous sentence — easier to edit.
- Save the .mp4 as `SPMS_Demo_<group>.mp4` and upload to Moodle along with this folder zipped.
