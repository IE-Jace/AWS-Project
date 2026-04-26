"""Shared helpers used by every Lambda.

- Patches boto3 with X-Ray so all AWS calls produce subsegments.
- Provides a tiny structured-JSON logger so CloudWatch Logs Insights can query fields directly.
- Pulls the authenticated user's `sub` and groups out of the API Gateway event.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import boto3

try:
    from aws_xray_sdk.core import patch_all
    patch_all()
except Exception:
    pass


def log(payload: dict[str, Any]) -> None:
    """Emit a single-line JSON log entry."""
    payload.setdefault("ts", int(time.time() * 1000))
    print(json.dumps(payload, default=str))


def env(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(f"missing env var: {name}")
    return val


def user_from_event(event: dict[str, Any]) -> tuple[str, list[str], str | None]:
    """Return (sub, groups, email) from the Cognito JWT claims forwarded by API GW."""
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("claims", {})
        or {}
    )
    sub = claims.get("sub") or ""
    groups_raw = claims.get("cognito:groups") or ""
    groups = [g for g in groups_raw.split(",") if g] if isinstance(groups_raw, str) else list(groups_raw)
    email = claims.get("email")
    return sub, groups, email


def respond(status: int, body: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body or {}),
    }


_dynamodb = None
_sns = None
_scheduler = None
_cw = None


def ddb():
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.client("dynamodb")
    return _dynamodb


def sns():
    global _sns
    if _sns is None:
        _sns = boto3.client("sns")
    return _sns


def scheduler():
    global _scheduler
    if _scheduler is None:
        _scheduler = boto3.client("scheduler")
    return _scheduler


def cw():
    global _cw
    if _cw is None:
        _cw = boto3.client("cloudwatch")
    return _cw


def emit_metric(name: str, value: float = 1, unit: str = "Count") -> None:
    """Publish a single custom metric to namespace SPMS."""
    try:
        cw().put_metric_data(
            Namespace="SPMS",
            MetricData=[{
                "MetricName": name,
                "Value": value,
                "Unit": unit,
                "Dimensions": [{"Name": "Environment", "Value": os.environ.get("ENV", "prod")}],
            }],
        )
    except Exception as e:
        log({"level": "WARN", "event": "MetricEmitFailed", "metric": name, "error": str(e)})
