"""GET /lots?city=... — returns lots and their free-space counts."""

from __future__ import annotations

import time

from shared import ddb, env, log, respond


def handler(event, context):
    started = time.time()
    city = (event.get("queryStringParameters") or {}).get("city", "").strip()

    scan_kwargs = {"TableName": env("LOTS_TABLE")}
    if city:
        scan_kwargs["FilterExpression"] = "#c = :city"
        scan_kwargs["ExpressionAttributeNames"] = {"#c": "city"}
        scan_kwargs["ExpressionAttributeValues"] = {":city": {"S": city}}

    res = ddb().scan(**scan_kwargs)
    lots: list[dict] = []
    for item in res.get("Items", []):
        lot_id = item["lotId"]["S"]
        spaces = ddb().query(
            TableName=env("SPACES_TABLE"),
            KeyConditionExpression="lotId = :l",
            ExpressionAttributeValues={":l": {"S": lot_id}},
        )
        free = sum(1 for s in spaces.get("Items", []) if s.get("status", {}).get("S") == "FREE")
        lots.append({
            "lotId": lot_id,
            "name": item.get("name", {}).get("S"),
            "city": item.get("city", {}).get("S"),
            "address": item.get("address", {}).get("S"),
            "totalSpaces": int(item.get("totalSpaces", {}).get("N", "0")),
            "freeSpaces": free,
        })

    log({"level": "INFO", "event": "LotsSearched", "city": city, "count": len(lots),
         "latencyMs": int((time.time() - started) * 1000)})
    return respond(200, {"lots": lots})
