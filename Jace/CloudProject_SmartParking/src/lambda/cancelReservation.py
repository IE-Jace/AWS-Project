"""DELETE /reservations/{id} — cancels an active reservation owned by the caller.

Idempotent: cancelling a non-existent / already-cancelled reservation returns 404 cleanly.
"""

from __future__ import annotations

import os
import time

from botocore.exceptions import ClientError

from shared import (
    ddb, sns, scheduler, env, log, respond, emit_metric, user_from_event,
)


def handler(event, context):
    started = time.time()
    sub, _groups, _email = user_from_event(event)
    if not sub:
        return respond(401, {"error": "missing identity"})

    rid = (event.get("pathParameters") or {}).get("id")
    if not rid:
        return respond(400, {"error": "id path parameter required"})

    res = ddb().get_item(
        TableName=env("RESERVATIONS_TABLE"),
        Key={"userSub": {"S": sub}, "reservationId": {"S": rid}},
    ).get("Item")
    if not res or res.get("status", {}).get("S") != "ACTIVE":
        return respond(404, {"error": "reservation not found or not active"})

    lot_id = res["lotId"]["S"]
    space_id = res["spaceId"]["S"]

    try:
        ddb().update_item(
            TableName=env("RESERVATIONS_TABLE"),
            Key={"userSub": {"S": sub}, "reservationId": {"S": rid}},
            UpdateExpression="SET #s = :cancelled",
            ConditionExpression="#s = :active",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":cancelled": {"S": "CANCELLED"},
                ":active": {"S": "ACTIVE"},
            },
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return respond(409, {"error": "reservation already finalized"})
        raise

    ddb().update_item(
        TableName=env("SPACES_TABLE"),
        Key={"lotId": {"S": lot_id}, "spaceId": {"S": space_id}},
        UpdateExpression="SET #s = :free REMOVE reservedBy, reservationId",
        ConditionExpression="reservationId = :rid",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":free": {"S": "FREE"}, ":rid": {"S": rid}},
    )

    try:
        scheduler().delete_schedule(
            Name=f"res-{rid}",
            GroupName=os.environ.get("SCHEDULER_GROUP", "spms"),
        )
    except Exception as e:
        log({"level": "WARN", "event": "SchedulerDeleteFailed", "error": str(e), "reservationId": rid})

    try:
        sns().publish(
            TopicArn=env("SNS_TOPIC_ARN"),
            Subject="Reservation cancelled",
            Message=f"Reservation {rid} for {lot_id}/{space_id} has been cancelled.",
            MessageAttributes={"eventType": {"DataType": "String", "StringValue": "Cancelled"}},
        )
    except Exception as e:
        log({"level": "WARN", "event": "SnsPublishFailed", "error": str(e)})

    emit_metric("BookingsCancelled")
    log({"level": "INFO", "event": "ReservationCancelled", "reservationId": rid,
         "userSub": sub, "latencyMs": int((time.time() - started) * 1000)})
    return respond(204)
