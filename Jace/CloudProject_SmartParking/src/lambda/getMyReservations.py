"""GET /reservations/me — list the caller's reservations (most recent first)."""

from __future__ import annotations

from shared import ddb, env, log, respond, user_from_event


def handler(event, context):
    sub, _g, _e = user_from_event(event)
    if not sub:
        return respond(401, {"error": "missing identity"})

    res = ddb().query(
        TableName=env("RESERVATIONS_TABLE"),
        KeyConditionExpression="userSub = :u",
        ExpressionAttributeValues={":u": {"S": sub}},
        ScanIndexForward=False,
        Limit=50,
    )
    items = [{
        "reservationId": r["reservationId"]["S"],
        "lotId": r["lotId"]["S"],
        "spaceId": r["spaceId"]["S"],
        "start": r.get("start", {}).get("S"),
        "end": r.get("end", {}).get("S"),
        "status": r.get("status", {}).get("S"),
    } for r in res.get("Items", [])]

    log({"level": "INFO", "event": "MyReservationsListed", "userSub": sub, "count": len(items)})
    return respond(200, {"reservations": items})
