"""Entry point in AWS Lambda, behind API Gateway."""

import base64
import json
import os

import boto3

from . import config
from .api import dispatch
from .service import Service
from .store import DynamoStore


def _evaluate(team):
    if _event.data["evaluator"]["runs_on"] == "computer":
        return  # the team is already in the queue that `./kirothon evaluate` reads
    boto3.client("codebuild").start_build(
        projectName=os.environ["EVALUATOR_PROJECT"],
        environmentVariablesOverride=[{"name": "TEAM", "value": team, "type": "PLAINTEXT"}],
    )


def _send(to, subject, text, page):
    emails = service.event.data["emails"]
    name = "".join(c for c in service.event.data["event"]["name"] if c not in '"\\\r\n')
    boto3.client("sesv2").send_email(
        FromEmailAddress=f'"{name}" <{emails["from"]}>' if name.isascii() else emails["from"],
        ReplyToAddresses=[emails["reply_to"]],
        Destination={"ToAddresses": [to]},
        Content={"Simple": {
            "Subject": {"Data": subject, "Charset": "UTF-8"},
            "Body": {"Text": {"Data": text, "Charset": "UTF-8"}, "Html": {"Data": page, "Charset": "UTF-8"}},
        }},
    )


_event = config.load()
service = Service(
    _event,
    DynamoStore(os.environ["TABLE"]),
    evaluate=_evaluate if _event.data["evaluator"]["enabled"] else None,
    send=_send if _event.data["emails"]["enabled"] else None,
)


def user_from(event):
    """Trusts only the claims that API Gateway already verified."""
    claims = event["requestContext"].get("authorizer", {}).get("jwt", {}).get("claims")
    if not claims:
        return None
    # HTTP APIs send lists as text: "[admin jury]"
    groups = claims.get("cognito:groups", "").strip("[]").replace(",", " ").split()
    return {"id": claims["email"], "roles": set(groups)}


def handler(event, _context):
    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8", "replace")
    status, result = dispatch(
        service, event["requestContext"]["http"]["method"], event["rawPath"], body,
        event.get("queryStringParameters"), user_from(event),
    )
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(result, ensure_ascii=False),
    }
