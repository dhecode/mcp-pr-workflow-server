import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Request

app = FastAPI(title="GitHub Actions Webhook Listener")
EVENTS_FILE = Path(__file__).parent / "ci_events.json"


@app.post("/webhook/github")
async def github_webhook(request: Request):
    payload = await request.json()
    events = []
    if EVENTS_FILE.exists():
        events = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    events.append(
        {
            "received_at": datetime.now(timezone.utc).isoformat(),
            "event": request.headers.get("X-GitHub-Event", "unknown"),
            "action": payload.get("action"),
            "workflow": payload.get("workflow_run", {}).get("name"),
            "conclusion": payload.get("workflow_run", {}).get("conclusion"),
        }
    )
    EVENTS_FILE.write_text(json.dumps(events[-50:], indent=2), encoding="utf-8")
    return {"status": "recorded"}
