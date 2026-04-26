"""Invoked by EventBridge Scheduler at the reservation's end time.

Idempotent: if the reservation is already CANCELLED or EXPIRED, the function returns cleanly.
"""

from __future__ import annotations

import time

from botocore.exceptions import ClientError

from shared import ddb, sns, env, log, respond, emit_metric


def handler(event, context):
    started = time.time()
    rid = event.get("reservationId")
    sub = event.get("userSub")
    lot_id = event.get("lotId")
    space_id = event.get("spaceId")
    if not all([rid, sub, lot_id, space_id]):
        log({"level": "ERROR", "event": "ExpireBadInput", "input": event})
        return respond(400, {"error": "bad scheduler input"})

    try:
        ddb().update_item(
            TableName=env("RESERVATIONS_TABLE"),
            Key={"userSub": {"S": sub}, "reservationId": {"S": rid}},
            UpdateExpression="SET #s = :expired",
            ConditionExpression="#s = :active",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":active": {"S": "ACTIVE"},
                ":expired": {"S": "EXPIRED"},
            },
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            log({"level": "INFO", "event": "ExpireNoOp", "reservationId": rid})
            return respond(200, {"status": "no-op"})
        raise

    try:
        ddb().update_item(
            TableName=env("SPACES_TABLE"),
            Key={"lotId": {"S": lot_id}, "spaceId": {"S": space_id}},
            UpdateExpression="SET #s = :free REMOVE reservedBy, reservationId",
            ConditionExpression="reservationId = :rid",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":free": {"S": "FREE"}, ":rid": {"S": rid}},
        )
    except ClientError as e:
        log({"level": "WARN", "event": "SpaceFreeFailed",
             "reservationId": rid, "error": str(e)})

    try:
        sns().publish(
            TopicArn=env("SNS_TOPIC_ARN"),
            Subject="Reservation expired",
            Message=f"Reservation {rid} for {lot_id}/{space_id} has now expired.",
            MessageAttributes={"eventType": {"DataType": "String", "StringValue": "Expired"}},
        )
    except Exception as e:
        log({"level": "WARN", "event": "SnsPublishFailed", "error": str(e)})

    emit_metric("BookingsExpired")
    log({"level": "INFO", "event": "ReservationExpired", "reservationId": rid,
         "userSub": sub, "latencyMs": int((time.time() - started) * 1000)})
    return respond(200, {"status": "expired"})
