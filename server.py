import json
import os
import subprocess
from pathlib import Path
import requests
from fastmcp import FastMCP

mcp = FastMCP(name="PR Workflow Agent")

TEMPLATES_DIR = Path(__file__).parent / "templates"
EVENTS_FILE = Path(__file__).parent / "ci_events.json"


@mcp.tool()
def analyze_file_changes(base_branch: str = "main", max_chars: int = 12000) -> str:
    """Analyze git diff and file status against a base branch.

    Args:
        base_branch (str): Branch to diff against (default: main).
        max_chars (int): Character cap to avoid exceeding LLM token limits.
    """
    status = subprocess.run(
        ["git", "status", "--short"], capture_output=True, text=True, check=False
    )
    diff = subprocess.run(
        ["git", "diff", "--stat", base_branch], capture_output=True, text=True, check=False
    )
    output = {
        "status": status.stdout.strip(),
        "diff_stat": diff.stdout.strip()[:max_chars],
    }
    return json.dumps(output, indent=2)


@mcp.tool()
def get_pr_templates() -> str:
    """List available Pull Request markdown templates."""
    if not TEMPLATES_DIR.exists():
        return json.dumps([])
    templates = {
        p.name: p.read_text(encoding="utf-8")
        for p in sorted(TEMPLATES_DIR.glob("*.md"))
    }
    return json.dumps(templates, indent=2)


@mcp.tool()
def suggest_template(change_summary: str) -> str:
    """Suggest the best PR template based on a summary of code changes."""
    lower = change_summary.lower()
    if "fix" in lower or "bug" in lower:
        choice = "bugfix.md"
    elif "feat" in lower or "add" in lower:
        choice = "feature.md"
    else:
        choice = "default.md"
    template_path = TEMPLATES_DIR / choice
    if not template_path.exists():
        template_path = TEMPLATES_DIR / "default.md"
    return json.dumps(
        {
            "recommended_template": template_path.name,
            "content": template_path.read_text(encoding="utf-8")
            if template_path.exists()
            else "",
        },
        indent=2,
    )


@mcp.tool()
def get_recent_ci_events(limit: int = 5) -> str:
    """Read recent GitHub Actions webhook events logged by webhook_server.py."""
    if not EVENTS_FILE.exists():
        return json.dumps([])
    events = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    return json.dumps(events[-limit:], indent=2)


@mcp.tool()
def send_slack_notification(message: str) -> str:
    """Send a formatted status update to Slack using SLACK_WEBHOOK_URL."""
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return json.dumps({"ok": False, "error": "SLACK_WEBHOOK_URL is not set."})
    resp = requests.post(webhook_url, json={"text": message}, timeout=10)
    return json.dumps({"ok": resp.ok, "status_code": resp.status_code})


@mcp.prompt()
def pr_summary_prompt(branch: str = "main") -> str:
    """Standardized MCP prompt for drafting a PR description and Slack update."""
    return (
        f"Analyze the git changes against '{branch}' using analyze_file_changes, "
        "pick a matching template via suggest_template, check get_recent_ci_events, "
        "and draft a concise PR summary."
    )


if __name__ == "__main__":
    mcp.run()
