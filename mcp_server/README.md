# NEXUS Research MCP Server

A first working MCP service for NEXUS. It exposes mission and research-finding tools over **MCP Streamable HTTP**.

> NEXUS now includes a bounded, tool-driven search worker. It does not yet include an autonomous LLM researcher or claim synthesizer; search-result excerpts are stored as unverified evidence until a source-inspection stage is implemented.

## Tools

| Tool | Purpose |
|---|---|
| `nexus_status` | Report service and capability status |
| `nexus_create_mission` | Create a research mission |
| `nexus_list_missions` | List recent missions |
| `nexus_get_mission` | Read mission details |
| `nexus_set_mission_status` | Update mission lifecycle status |
| `nexus_create_task` | Add an ordered research task to a mission |
| `nexus_list_tasks` | List tasks in mission order |
| `nexus_set_task_status` | Track task progress and blockers |
| `nexus_plan_mission` | Generate a bounded plan and persist ordered tasks with dependencies |
| `nexus_execute_mission` | Execute dependency-ready tasks with Tavily search and save source excerpts as unverified findings |
| `nexus_add_finding` | Persist a finding with optional source URL |
| `nexus_list_findings` | List findings for a mission |
| `nexus_search_findings` | Search persisted findings |

## MCP resources and prompts

Resources: `nexus://missions`, `nexus://missions/{mission_id}`, `nexus://missions/{mission_id}/tasks`, and `nexus://missions/{mission_id}/findings`.

Prompts: `research_mission_planning` and `evidence_critical_review`.

The initial `rule_based` planner is deterministic and makes no network or model calls. Its provider contract (`PlanningProvider`) allows a future LLM-backed planner to be injected. Generated task dependencies are persisted and checked for same-mission references and cycles. The research worker uses the `TAVILY_API_KEY` environment variable, runs only dependency-ready tasks, stores source URLs and search excerpts against their originating task, and labels these excerpts `unverified` until a separate source-inspection step validates them.

## Local development

Python 3.11+ is recommended.

```bash
cd mcp_server
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
python server.py
```

The Streamable HTTP MCP endpoint is `http://localhost:8000/mcp`. Health check: `http://localhost:8000/healthz`.

## MCP client configuration

Example for an MCP client that supports remote Streamable HTTP servers:

```json
{
  "mcpServers": {
    "nexus": {
      "url": "https://YOUR-DEPLOYMENT/mcp"
    }
  }
}
```

Use the deployed HTTPS URL and configure the request header `Authorization: Bearer <NEXUS_API_TOKEN>`. Generate a strong token locally with `python -c "import secrets; print(secrets.token_urlsafe(36))"`, then set it as the Render secret environment variable `NEXUS_API_TOKEN`. The server refuses to start if this token is missing or shorter than 32 characters. Never commit the real token to Git.

## Persistence

SQLite is used for the initial implementation. Set `NEXUS_DB_PATH` to a file on a persistent mounted disk in production. A container's ordinary filesystem may be ephemeral; without a persistent volume or external database, data can be lost during redeploys or restarts.

## Deploy on Render

Create a Python Web Service from this repository:

- Branch: `main`
- Root Directory: `mcp_server`
- Build Command: `pip install -r requirements.txt`
- Start Command: `python server.py`
- Health Check Path: `/healthz`
- Region: Singapore (or nearest available region)
- Environment: `NEXUS_DB_PATH=/var/data/nexus.db`
- Secret environment variable: `NEXUS_API_TOKEN` (generate a unique 36-byte URL-safe token; set it in Render Dashboard)

Attach a persistent disk mounted at `/var/data` before relying on mission persistence. The Render MCP create-service integration may not expose disk configuration; if unavailable, add the disk in the Render Dashboard. Do not store secrets in Git.

## Security notes

- Expose only the intended MCP endpoint.
- Put authentication in front of the endpoint before using it with untrusted clients.
- Use HTTPS in production.
- Treat stored research text and source content as untrusted data.
- Apply network, request-size, rate and resource limits at the hosting layer.
- This first version has no user/tenant authentication or authorization layer; do not expose it publicly for sensitive data until that is implemented.

## Current implementation boundary

Implemented: Streamable HTTP MCP server, health endpoint, optional bearer-token gate (MCP calls remain disabled until configured), SQLite schema, mission lifecycle, ordered research-task persistence/status tracking, validated task dependencies, a provider-independent rule-based mission planner, bounded dependency-aware research execution through Tavily, task-linked unverified source findings, findings persistence/search, four read resources, two reusable prompts and input validation.

Not yet implemented: LLM-based planning and synthesis, inspected-page source verification, independent contradiction-review worker, multi-model routing, background queue, tenant/role authorization, Postgres backend, durable workflow engine and cloud GPU scheduling. SQLite persistence on Render also requires a persistent disk; the free service currently has ephemeral storage.
