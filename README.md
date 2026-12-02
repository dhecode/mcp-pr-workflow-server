# Custom Workflow MCP Server (PR Agent, GitHub Actions & Slack)

Implementation of **Unit 3 (Advanced MCP Development: Custom Workflow Servers)** from the Hugging Face MCP Course.

## What It Includes
1. **MCP Server (`server.py`):** Built with `FastMCP`, exposing tools (`analyze_file_changes`, `get_pr_templates`, `suggest_template`, `get_recent_ci_events`, `send_slack_notification`) and an MCP prompt (`pr_summary_prompt`).
2. **Webhook Listener (`webhook_server.py`):** FastAPI endpoint (`/webhook/github`) that captures GitHub Actions workflow events into `ci_events.json`.
3. **PR Templates (`templates/`):** Reusable markdown templates for standardized pull requests.

## Quick Start
```bash
pip install -r requirements.txt

# Run the MCP server (stdio)
python server.py

# Optional: run the GitHub webhook listener on port 8080
uvicorn webhook_server:app --port 8080
```
