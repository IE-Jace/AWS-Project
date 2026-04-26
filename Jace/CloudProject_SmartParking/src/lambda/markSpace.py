"""POST /admin/spaces/{lotId}/{spaceId}
Body: {"status": "FREE" | "OUT"}

Operator-only: enforces that the caller's Cognito groups contain "Operators".
"""

from __future__ import annotations

import json

from shared import ddb, env, log, respond, emit_metric, user_from_event


ALLOWED = {"FREE", "OUT"}


def handler(event, context):
    sub, groups, _email = user_from_event(event)
    if not sub:
        return respond(401, {"error": "missing identity"})
    if "Operators" not in groups:
        return respond(403, {"error": "operator role required"})

    pp = event.get("pathParameters") or {}
    lot_id = pp.get("lotId")
    space_id = pp.get("spaceId")
    if not all([lot_id, space_id]):
        return respond(400, {"error": "lotId and spaceId path parameters required"})

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return respond(400, {"error": "invalid JSON"})

    new_status = body.get("status")
    if new_status not in ALLOWED:
        return respond(400, {"error": f"status must be one of {sorted(ALLOWED)}"})

    ddb().update_item(
        TableName=env("SPACES_TABLE"),
        Key={"lotId": {"S": lot_id}, "spaceId": {"S": space_id}},
        UpdateExpression="SET #s = :ns REMOVE reservedBy, reservationId",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":ns": {"S": new_status}},
    )

    emit_metric("OperatorChanges")
    log({"level": "INFO", "event": "SpaceMarked", "userSub": sub,
         "lotId": lot_id, "spaceId": space_id, "status": new_status})
    return respond(200, {"lotId": lot_id, "spaceId": space_id, "status": new_status})
