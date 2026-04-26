# Sample responses captured during testing

> Fill in the `<...>` placeholders during your real test run. Keep this file as evidence in the report appendix.

## 1. `GET /lots` (no token) — 401

```http
HTTP/1.1 401 Unauthorized
www-authenticate: Bearer realm="cognito-jwt"
```
```json
{ "message": "Unauthorized" }
```

## 2. `GET /lots?city=Dublin City` — 200

```json
{
  "lots": [
    {"lotId": "L1", "name": "Trinity Square", "city": "Dublin City",
     "address": "Pearse St, Dublin 2", "totalSpaces": 10, "freeSpaces": 9},
    {"lotId": "L2", "name": "Stephen's Green Underground", "city": "Dublin City",
     "address": "St Stephen's Green W, Dublin 2", "totalSpaces": 10, "freeSpaces": 9}
  ]
}
```

## 3. `GET /lots/L1` — 200

```json
{
  "lotId": "L1",
  "name": "Trinity Square",
  "city": "Dublin City",
  "address": "Pearse St, Dublin 2",
  "spaces": [
    {"spaceId": "A1",  "status": "FREE"},
    {"spaceId": "A2",  "status": "FREE"},
    {"spaceId": "A3",  "status": "FREE"},
    {"spaceId": "A4",  "status": "OUT"},
    {"spaceId": "A5",  "status": "FREE"},
    {"spaceId": "A6",  "status": "FREE"},
    {"spaceId": "A7",  "status": "FREE"},
    {"spaceId": "A8",  "status": "FREE"},
    {"spaceId": "A9",  "status": "FREE"},
    {"spaceId": "A10", "status": "FREE"}
  ]
}
```

## 4. `POST /reservations` invalid body — 400 (API GW request validator)

```json
{
  "message": "Invalid request body",
  "errors": ["spaceId is a required property", "end is a required property"]
}
```

> **Important evidence**: the Lambda CloudWatch metric `Invocations` for `spms-create-reservation` does NOT increment for this request. Screenshot the metric before and after to prove validation is happening *at the edge*.

## 5. `POST /reservations` happy path — 201

```json
{
  "reservationId": "<uuid>",
  "status": "ACTIVE",
  "lotId": "L1",
  "spaceId": "A1",
  "start": "2026-04-26T11:30:00Z",
  "end":   "2026-04-26T23:59:00Z"
}
```

## 6. Same space again — 409

```json
{ "error": "space already reserved" }
```

## 7. `GET /reservations/me` — 200

```json
{
  "reservations": [
    {"reservationId": "<uuid>", "lotId": "L1", "spaceId": "A1",
     "start": "2026-04-26T11:30:00Z", "end": "2026-04-26T23:59:00Z",
     "status": "ACTIVE"}
  ]
}
```

## 8. `DELETE /reservations/<id>` — 204 (no body)

## 9. Same delete again — 404

```json
{ "error": "reservation not found or not active" }
```

## 10. Operator endpoint as regular user — 403

```json
{ "error": "operator role required" }
```

## 11. Operator endpoint with Operator token — 200

```json
{ "lotId": "L1", "spaceId": "A1", "status": "OUT" }
```
