"""Evaluates the current submission of one team. In AWS it runs inside CodeBuild."""

import datetime
import os
import sys

from kirothon import config
from kirothon.scoring import total

from . import repository
from .judge import judge


def bedrock(model):
    import boto3
    from botocore.config import Config

    client = boto3.client("bedrock-runtime", config=Config(
        read_timeout=300, retries={"max_attempts": 6, "mode": "adaptive"}
    ))

    def ask(system, user):
        response = client.converse(
            modelId=model, system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": 16000},
        )
        usage = response["usage"]
        print(f"tokens: {usage['inputTokens']} in, {usage['outputTokens']} out")
        # Some models also return reasoning blocks. Only the text matters here.
        return "".join(part.get("text", "") for part in response["output"]["message"]["content"])

    return ask


def evaluate(event, store, team, ask, inspect=repository.inspect):
    """Saves a full REPORT and a short SUMMARY. Returns True if it worked."""
    submission = store.get("SUBMISSION", team)
    if not submission:
        return False
    commit = submission["commit"]
    try:
        seen = inspect(submission["repo"], commit, event.date("hacking_starts"), event.rubric)
        answer = judge(event, seen, ask)
        scores = {key: item["score"] for key, item in answer["scores"].items()}
        weights = {key: event.weights[key] for key in scores}
        alerts = seen["alerts"] + seen["findings"]
        alerts += [{"code": "model", "text": text} for text in answer.pop("alerts") if text]
        if seen["findings"] and min(scores.values()) >= 4:
            alerts.insert(0, {"code": "high_scores_with_injection"})
        report = dict(
            answer, commit=commit, model=event.data["evaluator"]["model"], facts=seen["facts"],
            alerts=alerts, withheld=seen["context"]["withheld"],
            at=datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        )
        summary = {
            "status": "done", "commit": commit, "scores": scores, "total": total(scores, weights),
            "headline": answer["headline"], "alerts": len(alerts), "injection": bool(seen["findings"]),
        }
    except Exception as error:
        print(f"evaluation failed: {type(error).__name__}: {error}")
        report, summary = None, {"status": "failed", "commit": commit}
    if (store.get("SUBMISSION", team) or {}).get("commit") != commit:
        print("the team sent a newer commit; this result is discarded")
        return True
    if report:
        store.put("REPORT", team, report)
    store.put("SUMMARY", team, summary)
    return bool(report)


def main():
    from kirothon.store import DynamoStore

    event = config.load()
    ask = bedrock(event.data["evaluator"]["model"])
    sys.exit(not evaluate(event, DynamoStore(os.environ["TABLE"]), os.environ["TEAM"], ask))


if __name__ == "__main__":
    main()
