"""Forwards AWS Budgets alerts (delivered through SNS) to the Slack channel #all-finalyearproject."""

import json
import os
import urllib.request


def build_message(subject, body, limit):
    return {
        "text": f":money_with_wings: *AWS budget alert* (limit ${limit}/month, usage before credits)",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":money_with_wings: *{subject or 'AWS budget alert'}*",
                },
            },
            {"type": "section", "text": {"type": "mrkdwn", "text": f"```{body[:2800]}```"}},
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Monthly limit ${limit}, usage before credits. "
                        "Run the infrastructure pipeline with ACTION=power-off when not testing.",
                    }
                ],
            },
        ],
    }


def handler(event, context):
    url = os.environ["SLACK_WEBHOOK_URL"]
    limit = os.environ.get("BUDGET_LIMIT_USD", "?")
    for record in event.get("Records", []):
        sns = record.get("Sns", {})
        payload = build_message(sns.get("Subject"), sns.get("Message", ""), limit)
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=8) as reply:  # noqa: S310 (fixed Slack URL)
            if reply.status != 200:
                raise RuntimeError(f"Slack answered HTTP {reply.status}")
    return {"forwarded": len(event.get("Records", []))}
