# NEXUS Research MCP Server

The NEXUS MCP service exposes durable research workspace tools and an outbound MCP capability gateway over **MCP Streamable HTTP**.

> NEXUS can discover and invoke explicitly allowlisted read-only tools on configured remote MCP servers. Search is provider-independent and uses configured MCP capabilities. Search excerpts remain unverified. NEXUS can retrieve full source pages through configured read-only MCP tools, but retrieval alone does not verify factual claims.

## Tools

| Tool | Purpose |
|---|---|
| `nexus_status` | Report service and capability status |
| `nexus_discover_capabilities` | Discover tools on configured remote MCP servers |
| `nexus_invoke_mcp_tool` | Invoke an explicitly allowlisted read-only remote MCP tool |
| `nexus_create_mission` | Create a research mission |
| `nexus_list_missions` | List recent missions |
| `nexus_get_mission` | Read mission details |
| `nexus_set_mission_status` | Update mission lifecycle status |
| `nexus_create_task` | Add an ordered research task to a mission |
| `nexus_list_tasks` | List tasks in mission order |
| `nexus_get_next_work` | Recommend the next dependency-ready tasks or identify blockers |
| `nexus_set_task_status` | Track task progress and blockers |
| `nexus_plan_mission` | Generate a bounded plan and persist ordered tasks with dependencies |
| `nexus_execute_mission` | Execute dependency-ready tasks through a configured read-only MCP search tool and save unverified findings |
| `nexus_inspect_finding` | Retrieve and persist the page behind one finding |
| `nexus_inspect_mission_sources` | Inspect a bounded batch of saved source URLs |
| `nexus_list_source_inspections` | Read persisted page content and inspection provenance |
| `nexus_add_finding` | Persist a finding with optional source URL |
| `nexus_list_findings` | List findings for a mission |
| `nexus_search_findings` | Search persisted findings |

## MCP resources and prompts

Resources: `nexus://missions`, `nexus://missions/{mission_id}`, `nexus://missions/{mission_id}/tasks`, and `nexus://missions/{mission_id}/findings`.

Prompts: `autonomous_research_loop`, `research_mission_planning` and `evidence_critical_review`. The autonomous loop prompt instructs a connected AI client to use NEXUS for next-work selection, bounded execution, source-page inspection, findings persistence and continuation without routine human check-ins.

The initial `rule_based` planner is deterministic and makes no model calls. Its provider contract (`PlanningProvider`) allows a future model-backed planner to be injected. Generated task dependencies are persisted and checked for same-mission references and cycles. The outbound MCP gateway discovers tools from servers configured in `NEXUS_MCP_SERVERS`; only tools listed in each server's `read_only_tools` allowlist can run autonomously. The research worker selects a discovered search-capable tool, executes dependency-ready tasks, and stores source URLs and excerpts against their originating task as `unverified`. The source-inspection tools can retrieve full page content through an explicitly allowlisted MCP page-fetch capability and persist it separately; page retrieval is not factual claim verification.

## Configure remote MCP capabilities

Set `NEXUS_MCP_SERVERS` to a JSON array in the runtime environment. Each entry has a unique `name`, an HTTPS Streamable HTTP `url`, `allowed_tools`, and `read_only_tools` (which must be a subset of `allowed_tools`). Optional `header_env` maps HTTP header names to environment-variable names; secret values are loaded at runtime and never placed in the JSON or Git. Example:

```json
[
  {
    "name": "research-tools",
    "url": "https://YOUR-MCP-HOST/mcp",
    "header_env": { "Authorization": "RESEARCH_MCP_AUTH" },
    "allowed_tools": ["search_web", "fetch_page"],
    "read_only_tools": ["search_web", "fetch_page"]
  }
]
```

Set `RESEARCH_MCP_AUTH` as a deployment secret (for example, `Bearer <token>`). Replace `search_web` and `fetch_page` with actual tool names advertised by that MCP server. The search tool should accept a query-like input; the page-fetch tool should accept a URL-like input. Call `nexus_discover_capabilities` to inspect available tool names and schemas. The worker never invokes tools that are not explicitly listed in `read_only_tools`. Source inspection rejects non-HTTP(S), credential-bearing, localhost, internal-domain and non-public IP-literal URLs. The remote MCP page-fetch provider must also enforce its own outbound network restrictions; NEXUS cannot validate a remote provider's DNS resolution policy.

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

Implemented: Streamable HTTP MCP server, health endpoint, optional bearer-token gate (MCP calls remain disabled until configured), SQLite schema, mission lifecycle, ordered research-task persistence/status tracking, validated task dependencies, a provider-independent rule-based mission planner, outbound MCP capability discovery and read-only invocation, deterministic next-work selection, bounded dependency-aware research execution through configured read-only MCP tools, task-linked unverified source findings, persisted page inspections through configured read-only MCP tools, findings persistence/search, four read resources, three reusable prompts (including the autonomous research loop) and input validation.

Not yet implemented: model-driven planning and synthesis, factual claim verification against inspected pages, independent contradiction-review worker, multi-model routing, background queue, tenant/role authorization, Postgres backend, durable workflow engine and cloud compute scheduling. SQLite persistence on Render also requires a persistent disk; the free service currently has ephemeral storage.
