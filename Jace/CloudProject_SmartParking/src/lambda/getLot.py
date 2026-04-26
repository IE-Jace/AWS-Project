"""GET /lots/{lotId} — returns the lot and the full grid of spaces."""

from __future__ import annotations

from shared import ddb, env, log, respond


def handler(event, context):
    lot_id = (event.get("pathParameters") or {}).get("lotId")
    if not lot_id:
        return respond(400, {"error": "lotId path parameter required"})

    lot = ddb().get_item(
        TableName=env("LOTS_TABLE"),
        Key={"lotId": {"S": lot_id}},
    ).get("Item")
    if not lot:
        return respond(404, {"error": "lot not found"})

    spaces_res = ddb().query(
        TableName=env("SPACES_TABLE"),
        KeyConditionExpression="lotId = :l",
        ExpressionAttributeValues={":l": {"S": lot_id}},
    )
    spaces = [{
        "spaceId": s["spaceId"]["S"],
        "status": s.get("status", {}).get("S", "UNKNOWN"),
    } for s in spaces_res.get("Items", [])]

    log({"level": "INFO", "event": "LotFetched", "lotId": lot_id, "spaceCount": len(spaces)})
    return respond(200, {
        "lotId": lot_id,
        "name": lot.get("name", {}).get("S"),
        "city": lot.get("city", {}).get("S"),
        "address": lot.get("address", {}).get("S"),
        "spaces": spaces,
    })
