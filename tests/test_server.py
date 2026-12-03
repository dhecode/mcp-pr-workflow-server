import json
from pathlib import Path
from fastapi.testclient import TestClient

import server
import webhook_server


def test_get_pr_templates_returns_markdown_templates():
    raw = server.get_pr_templates.fn() if hasattr(server.get_pr_templates, "fn") else server.get_pr_templates()
    templates = json.loads(raw)
    assert isinstance(templates, dict)
    assert len(templates) > 0
    assert any(name.endswith(".md") for name in templates)


def test_suggest_template_routing():
    fn = server.suggest_template.fn if hasattr(server.suggest_template, "fn") else server.suggest_template
    bug = json.loads(fn("Fix null pointer crash in auth"))
    feat = json.loads(fn("Add Redis caching layer"))
    other = json.loads(fn("Refactor folder layout"))

    assert bug["recommended_template"] in {"bugfix.md", "default.md"}
    assert feat["recommended_template"] in {"feature.md", "default.md"}
    assert other["recommended_template"] == "default.md"


def test_send_slack_notification_missing_env(monkeypatch):
    monkeypatch.delenv("SLACK_WEBHOOK_URL", raising=False)
    fn = server.send_slack_notification.fn if hasattr(server.send_slack_notification, "fn") else server.send_slack_notification
    res = json.loads(fn("hello"))
    assert res["ok"] is False
    assert "SLACK_WEBHOOK_URL" in res["error"]


def test_webhook_and_recent_ci_events(tmp_path, monkeypatch):
    events_file = tmp_path / "ci_events.json"
    monkeypatch.setattr(webhook_server, "EVENTS_FILE", events_file)
    monkeypatch.setattr(server, "EVENTS_FILE", events_file)

    client = TestClient(webhook_server.app)
    resp = client.post(
        "/webhook/github",
        headers={"X-GitHub-Event": "workflow_run"},
        json={
            "action": "completed",
            "workflow_run": {"name": "CI", "conclusion": "success"},
        },
    )
    assert resp.status_code == 200
    assert resp.json() == {"status": "recorded"}

    fn = server.get_recent_ci_events.fn if hasattr(server.get_recent_ci_events, "fn") else server.get_recent_ci_events
    events = json.loads(fn(limit=5))
    assert len(events) == 1
    assert events[0]["event"] == "workflow_run"
    assert events[0]["workflow"] == "CI"
    assert events[0]["conclusion"] == "success"
