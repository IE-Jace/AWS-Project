"""POST /reservations
Body: {"lotId": "...", "spaceId": "...", "end": "2026-04-26T12:30:00Z"}
- Atomically reserves the space (DynamoDB conditional update).
- Stores the reservation (conditional put — defensive).
- Creates a one-shot EventBridge schedule that fires at `end` to invoke expireReservation.
- Publishes a "ReservationCreated" event on SNS.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone

from botocore.exceptions import ClientError

from shared import (
    ddb, sns, scheduler, env, log, respond, emit_metric, user_from_event,
)


def _to_epoch(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


def handler(event, context):
    started = time.time()
    sub, _groups, email = user_from_event(event)
    if not sub:
        return respond(401, {"error": "missing identity"})

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return respond(400, {"error": "invalid JSON"})

    lot_id = body.get("lotId")
    space_id = body.get("spaceId")
    end_iso = body.get("end")
    if not all([lot_id, space_id, end_iso]):
        return respond(400, {"error": "lotId, spaceId, end are required"})

    end_epoch = _to_epoch(end_iso)
    now_epoch = int(time.time())
    if end_epoch <= now_epoch + 30:
        return respond(400, {"error": "end must be at least 30 seconds in the future"})

    reservation_id = str(uuid.uuid4())
    start_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    try:
        ddb().update_item(
            TableName=env("SPACES_TABLE"),
            Key={"lotId": {"S": lot_id}, "spaceId": {"S": space_id}},
            UpdateExpression="SET #s = :reserved, reservedBy = :user, reservationId = :rid",
            ConditionExpression="#s = :free",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":free": {"S": "FREE"},
                ":reserved": {"S": "RESERVED"},
                ":user": {"S": sub},
                ":rid": {"S": reservation_id},
            },
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            emit_metric("BookingsConflicted")
            log({"level": "INFO", "event": "BookingConflict", "lotId": lot_id, "spaceId": space_id, "userSub": sub})
            return respond(409, {"error": "space already reserved"})
        raise

    try:
        ddb().put_item(
            TableName=env("RESERVATIONS_TABLE"),
            Item={
                "userSub": {"S": sub},
                "reservationId": {"S": reservation_id},
                "lotId": {"S": lot_id},
                "spaceId": {"S": space_id},
                "lotSpace": {"S": f"{lot_id}#{space_id}"},
                "start": {"S": start_iso},
                "end": {"S": end_iso},
                "status": {"S": "ACTIVE"},
                "ttl": {"N": str(end_epoch + 86400)},
            },
            ConditionExpression="attribute_not_exists(reservationId)",
        )
    except ClientError:
        ddb().update_item(
            TableName=env("SPACES_TABLE"),
            Key={"lotId": {"S": lot_id}, "spaceId": {"S": space_id}},
            UpdateExpression="SET #s = :free REMOVE reservedBy, reservationId",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":free": {"S": "FREE"}},
        )
        return respond(500, {"error": "failed to persist reservation"})

    schedule_name = f"res-{reservation_id}"
    try:
        scheduler().create_schedule(
            Name=schedule_name,
            GroupName=os.environ.get("SCHEDULER_GROUP", "spms"),
            ScheduleExpression=f"at({end_iso.replace('Z', '').split('.')[0]})",
            ScheduleExpressionTimezone="UTC",
            FlexibleTimeWindow={"Mode": "OFF"},
            ActionAfterCompletion="DELETE",
            Target={
                "Arn": env("EXPIRE_LAMBDA_ARN"),
                "RoleArn": env("SCHEDULER_ROLE_ARN"),
                "Input": json.dumps({"reservationId": reservation_id, "userSub": sub,
                                     "lotId": lot_id, "spaceId": space_id}),
            },
        )
    except Exception as e:
        log({"level": "ERROR", "event": "SchedulerCreateFailed", "error": str(e),
             "reservationId": reservation_id})

    try:
        sns().publish(
            TopicArn=env("SNS_TOPIC_ARN"),
            Subject="Reservation confirmed",
            Message=(
                f"Hi,\n\nYour reservation {reservation_id} is confirmed.\n"
                f"Lot: {lot_id}\nSpace: {space_id}\nEnd: {end_iso}\n\n"
                f"You will receive another email when it expires.\n"
            ),
            MessageAttributes={"eventType": {"DataType": "String", "StringValue": "Created"}},
        )
    except Exception as e:
        log({"level": "WARN", "event": "SnsPublishFailed", "error": str(e)})

    emit_metric("BookingsCreated")
    log({"level": "INFO", "event": "ReservationCreated",
         "reservationId": reservation_id, "userSub": sub,
         "lotId": lot_id, "spaceId": space_id, "end": end_iso,
         "latencyMs": int((time.time() - started) * 1000)})

    return respond(201, {"reservationId": reservation_id, "status": "ACTIVE",
                         "lotId": lot_id, "spaceId": space_id,
                         "start": start_iso, "end": end_iso})
