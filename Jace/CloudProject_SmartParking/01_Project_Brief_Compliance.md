# 01 — Project Brief Compliance Matrix

This document is a self-audit. Each requirement from the assignment brief is restated and mapped to the exact place in the submission that satisfies it. Use it as a final checklist before submitting.

## Group / scope requirements

| Brief requirement | Status | Where it is satisfied |
| --- | --- | --- |
| Group of 2–3 students | ✅ | `08_Group_Contribution_Summary.md` |
| ≥ 5 services (group of 3) / ≥ 4 (group of 2) | ✅ | 8 services listed in `README.md` |
| Project pre-approved by lecturer | ✅ | (Email evidence to attach to report) |
| Goes beyond lab work | ✅ | Justified in `00_Plan_and_Explanation.md §5` |

## A. Architecture & Business Case (10)

| Requirement | Document |
| --- | --- |
| Clear architecture diagram | `architecture-diagram.md` |
| Explanation of problem solved | `02_Architecture_and_Business_Case.md §1` |
| Justification of business/user benefit | `02_Architecture_and_Business_Case.md §3` |

## B. Cost Estimation (10)

| Requirement | Document |
| --- | --- |
| Estimated annual cost | `03_Cost_Estimation.md §3` |
| Clear assumptions | `03_Cost_Estimation.md §1` |
| Evidence of understanding cost drivers | `03_Cost_Estimation.md §4` |

## C. Practical Implementation (45)

| Requirement | Marks | Document |
| --- | --- | --- |
| Functionality (works + can be demonstrated) | 15 | `04_Implementation_Guide.md`, `07_Demonstration_Script.md`, `src/` |
| Architecture & Design Decisions | 10 | `02_…` and `04_…` |
| Use of Cloud Services (depth over quantity) | 10 | `04_Implementation_Guide.md §2 service deep-dive` |
| Security Implementation (IAM, networking, access) | 5 | `05_Security_Configuration.md` |
| Monitoring & Logging (CloudWatch etc.) | 5 | `06_Monitoring_and_Logging.md` |

## D. Demonstration & Technical Explanation (15)

| Requirement | Where it is shown |
| --- | --- |
| ≤ 10 minute video | Recorded per `07_Demonstration_Script.md` |
| Live walkthrough of the working system | Script section 2 |
| Explanation of services & how they interact | Script section 3 |
| ≥ 1 technical challenge & resolution | Script section 4 |
| Discussion of advanced features | Script section 5 |
| ≥ 1 additional scenario (invalid input / repeats) | Script section 6 |
| All members contribute to presentation | Script timing table |

## Required evidence

| Item | Location |
| --- | --- |
| Screenshots of AWS configurations | `screenshots/` (list in `09_Evidence_Checklist.md`) |
| CloudWatch logs / metrics | `screenshots/monitoring/` |
| Example inputs / outputs | `src/test/sample-requests.http` and `09_Evidence_Checklist.md §3` |
| Evidence of error handling | `screenshots/errors/` + script section 6 |
| Architecture diagram | `architecture-diagram.md` |
| Costs breakdown | `03_Cost_Estimation.md` |

## Distinction (70%+) criteria

| Brief requirement | Evidence in submission |
| --- | --- |
| "Clear understanding of how and why services are used" | `00_Plan_and_Explanation.md §3`, `04_Implementation_Guide.md §2` |
| "≥ 1 service or feature not covered in class" | EventBridge Scheduler one-shot per reservation; AWS X-Ray; DynamoDB TTL |
| "More advanced use of services we have covered" | DynamoDB conditional writes; API GW request validators + Cognito authorizer; CloudWatch custom metrics + alarms; least-privilege IAM per-Lambda |
| "Complete flow from input to output" | Demonstrated end-to-end in `07_Demonstration_Script.md §2` |
| "Meaningful interaction between multiple services" | Diagram in `architecture-diagram.md` |
