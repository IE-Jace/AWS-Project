# Architecture Diagram

> Keep this file open in any Markdown viewer that renders Mermaid (GitHub, VS Code with the Markdown Mermaid extension, Obsidian, Typora, etc.). Export it as PNG for the report by right-clicking the rendered diagram → "Save image as".

## 1. Component diagram (Mermaid)

```mermaid
flowchart LR
    subgraph Client["User's Browser"]
        SPA["Single-Page Web App<br/>(HTML / JS / CSS)"]
    end

    subgraph Edge["AWS Edge"]
        CF["Amazon CloudFront<br/>(CDN + HTTPS)"]
        S3["Amazon S3<br/>(static site bucket)"]
        COG["Amazon Cognito<br/>User Pool"]
    end

    subgraph API["API Tier"]
        APIGW["Amazon API Gateway<br/>(REST + Cognito Authorizer<br/>+ Request Validators)"]
    end

    subgraph Compute["AWS Lambda functions"]
        L1["searchLots"]
        L2["getLot"]
        L3["createReservation"]
        L4["cancelReservation"]
        L5["expireReservation"]
        L6["markSpace<br/>(operator)"]
    end

    subgraph Data["Data Tier (DynamoDB)"]
        DDB1[("Lots")]
        DDB2[("Spaces")]
        DDB3[("Reservations<br/>+ TTL")]
    end

    subgraph Async["Event-driven layer"]
        EBS["EventBridge<br/>Scheduler<br/>(one-shot per reservation)"]
        SNS["Amazon SNS<br/>Topic: ReservationEvents"]
    end

    subgraph Obs["Observability & Security"]
        CW["CloudWatch<br/>Logs + Metrics + Alarms"]
        XRAY["AWS X-Ray<br/>(distributed traces)"]
        IAM["AWS IAM<br/>(least-priv roles)"]
    end

    %% Edge
    SPA -->|HTTPS| CF
    CF --> S3
    SPA -->|sign-in| COG

    %% API
    SPA -->|"REST + JWT"| APIGW
    APIGW -->|"validate JWT"| COG

    %% API to compute
    APIGW --> L1
    APIGW --> L2
    APIGW --> L3
    APIGW --> L4
    APIGW --> L6

    %% Compute to data
    L1 --> DDB1
    L1 --> DDB2
    L2 --> DDB1
    L2 --> DDB2
    L3 -->|conditional PutItem| DDB3
    L3 --> DDB2
    L4 --> DDB3
    L6 --> DDB2
    L5 --> DDB3
    L5 --> DDB2

    %% Async
    L3 -->|create one-shot| EBS
    EBS -->|fires at end-time| L5
    L3 --> SNS
    L5 --> SNS
    L4 --> SNS
    SNS -->|email/SMS| Client

    %% Observability
    L1 -. logs .-> CW
    L2 -. logs .-> CW
    L3 -. logs .-> CW
    L4 -. logs .-> CW
    L5 -. logs .-> CW
    L6 -. logs .-> CW
    APIGW -. metrics .-> CW
    L3 -. trace .-> XRAY
    L5 -. trace .-> XRAY
    IAM -. assume .-> Compute
```

## 2. Sequence diagram — "Reserve a space" (happy path)

```mermaid
sequenceDiagram
    participant U as User (browser)
    participant CF as CloudFront/S3
    participant C as Cognito
    participant G as API Gateway
    participant L3 as Lambda createReservation
    participant D as DynamoDB
    participant E as EventBridge Scheduler
    participant S as SNS
    participant L5 as Lambda expireReservation

    U->>CF: GET / (load SPA)
    U->>C: POST /oauth2/token (sign in)
    C-->>U: JWT (id + access)
    U->>G: POST /reservations + Bearer JWT
    G->>G: validate JWT (Cognito authorizer)
    G->>G: validate JSON body (Request Validator)
    G->>L3: invoke
    L3->>D: PutItem Reservations (cond: space free)
    D-->>L3: 200 (or ConditionalCheckFailedException)
    L3->>E: CreateSchedule(at=endTime, target=L5)
    L3->>S: Publish "ReservationCreated"
    L3-->>G: 201 Created
    G-->>U: 201 + reservationId
    Note over U,S: User receives confirmation email/SMS
    Note over E: ...time passes...
    E->>L5: invoke at endTime
    L5->>D: UpdateItem reservation status=EXPIRED, free space
    L5->>S: Publish "ReservationExpired"
    Note over U,S: User receives expiry email
```

## 3. Sequence diagram — "Double-book attempt" (negative path)

```mermaid
sequenceDiagram
    participant A as User A
    participant B as User B
    participant G as API Gateway
    participant L3 as Lambda createReservation
    participant D as DynamoDB

    par Concurrent requests
        A->>G: POST /reservations (space S1)
        B->>G: POST /reservations (space S1)
    end
    G->>L3: invoke (A)
    G->>L3: invoke (B)
    L3->>D: PutItem cond=attribute_not_exists(reservedBy) for S1
    L3->>D: PutItem cond=attribute_not_exists(reservedBy) for S1
    D-->>L3: success (A wins)
    D-->>L3: ConditionalCheckFailedException (B loses)
    L3-->>G: 201 (A) / 409 Conflict (B)
    G-->>A: 201 with reservation
    G-->>B: 409 "Space already reserved"
```

## 4. Network / boundary view

The system is intentionally **VPC-less** because every component used is fully managed and accessed over the public AWS endpoints, secured by IAM and HTTPS. We considered adding a VPC for Lambda but decided against it because:

- No Lambda needs to talk to anything inside a private subnet (no RDS, no on-prem connection).
- Adding a VPC would introduce ENI cold-start latency for no security gain.
- Boundary security is provided by **Cognito JWTs at API Gateway**, **IAM at the AWS plane**, and **CloudFront + (optional) WAF at the edge**.

If a future requirement (e.g. an internal Aurora cluster) needed VPC-attached Lambdas, the addition would be straightforward — we would add a private subnet, a VPC endpoint for DynamoDB, and configure each Lambda's `VpcConfig`.

## 5. Data model (DynamoDB)

| Table | Partition key | Sort key | Notable attributes | Notes |
| --- | --- | --- | --- | --- |
| `Lots` | `lotId` (S) | — | `name`, `city`, `address`, `totalSpaces`, `lat`, `lng` | Small, mostly read. |
| `Spaces` | `lotId` (S) | `spaceId` (S) | `status` (FREE / RESERVED / OUT), `reservedBy` (userSub or null) | `status` updated atomically. |
| `Reservations` | `userSub` (S) | `reservationId` (S) | `lotId`, `spaceId`, `start`, `end`, `status`, `ttl` (epoch) | GSI: `byLotSpace` (`lotId#spaceId`, `start`) for operator views. TTL on `ttl` is the safety net for cleanup. |

**Why DynamoDB, not RDS?** The access patterns are key-value (lookup by lotId, lookup reservations by user, atomic update of one space row). There are no joins. DynamoDB gives us single-digit ms reads, on-demand scaling, and no servers to patch.
