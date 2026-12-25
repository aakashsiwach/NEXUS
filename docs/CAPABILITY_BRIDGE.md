# NEXUS Capability Bridge: Models, MCP and Extensible Tools

## Purpose

NEXUS should use its own configured AI models and an extensible set of tools through a capability layer. Model providers supply inference; MCP servers and other adapters supply tools and data access; the NEXUS orchestrator combines them into durable research workflows.

This document defines the target capability architecture. The repository now implements an initial outbound MCP client for configured Streamable HTTP servers, tool discovery, schema exposure, read-only allowlists and invocation. Model-provider routing and agent orchestration remain future work. It does not give NEXUS the ability to alter the rules of an external model provider.

## Implemented capability baseline

The current `mcp_server/mcp_gateway.py` reads `NEXUS_MCP_SERVERS` from runtime configuration, connects to configured HTTPS MCP endpoints, discovers advertised tool schemas, and permits autonomous invocation only for tool names explicitly present in both `allowed_tools` and `read_only_tools`. Secrets are referenced by environment-variable name through `header_env`; they are not stored in the registry JSON. `nexus_discover_capabilities`, `nexus_invoke_mcp_tool`, `nexus_get_next_work`, `nexus_execute_mission`, `nexus_inspect_finding`, `nexus_inspect_mission_sources` and `nexus_list_source_inspections` expose this capability to connected agents. Retrieved page content is persisted with provenance and is not automatically promoted to verified evidence. This is a tool bridge, not a model gateway: NEXUS does not yet host or route model inference.

## The key distinction

An MCP server or plugin can give an agent additional **permitted capabilities**. It does not remove the model's system instructions, provider policies, account permissions, legal restrictions or physical infrastructure limits.

NEXUS should become more capable, extensible and independent of any one model—not unrestricted or uncontrollable. Tool access is not a mechanism for bypassing safeguards.

## Reference architecture

```text
                    NEXUS Mission
                          |
                 Durable Orchestrator
                          |
              Planner and Research Graph
                          |
             Capability and Model Router
                    /           \
                   /             \
          Model Gateway       Tool Gateway
          /    |    \          /    |    \
       Model A Model B Local   MCP  APIs  Sandboxed
                Model          Servers     Compute
                   \             /
                    \           /
                  Evidence Pipeline
                          |
             Critic, Verifier, Evaluator
                          |
             Knowledge Store + Artifacts
                          |
                Checkpoint / Continue
```

## 1. Model gateway

Implement provider adapters behind one stable interface. Each adapter should expose:

- Provider and model identifier/version.
- Context window and supported input/output modalities.
- Tool-calling and structured-output support.
- Streaming, batch and asynchronous-job support.
- Rate limits, quotas, latency and estimated cost.
- Availability, health and fallback eligibility.

The router selects models based on task requirements, evaluation results, availability and mission budget. Different models can provide independent analysis, but multiple outputs are not automatically independent or correct.

Keep credentials in a secret manager or runtime environment. Never store API keys in Git or research artifacts.

## 2. MCP and plugin gateway

Use MCP as a standard integration boundary for external tools. NEXUS should act as an MCP client: connect to explicitly configured servers, discover advertised tools and schemas, and invoke approved tools.

Potential tool categories include:

- Public web and academic search.
- Public datasets, archives and document retrieval.
- Code execution and reproducible analysis.
- Mathematics, statistics and scientific computation.
- Repository and document operations.
- Cloud infrastructure monitoring and provisioning.
- Knowledge-base search and graph queries.

A tool catalog should record server identity, tool name, schema, description, required permissions, data classification, network scope, rate limits and approval requirements.

MCP is a transport and interoperability protocol, not a trust guarantee. Tool descriptions and returned content are untrusted input. Validate schemas, constrain arguments, inspect outputs and defend against prompt injection.

## 3. Capability discovery

At mission start and on configured refresh intervals:

1. Load the administrator-approved provider and MCP server registry.
2. Check server health and authentication status.
3. Discover tool names, schemas and declared capabilities.
4. Compare available capabilities with mission requirements.
5. Identify missing capabilities and possible approved integrations.
6. Record capability gaps in the mission report.
7. Request operator configuration or approval when a new credential, server, subscription or permission is required.

Do not scan arbitrary networks, harvest credentials or install unknown servers automatically. New integrations must pass an explicit trust and configuration process.

## 4. Capability-aware planning

The planner should represent each task with:

- Research objective and expected artifact.
- Required model capabilities.
- Required tool capabilities.
- Data sensitivity and permitted source classes.
- Compute, time and cost estimates.
- Dependencies and success criteria.
- Retry and fallback policy.

The capability router chooses a valid execution path. If no path exists, NEXUS records a capability gap and continues independent tasks rather than pretending to have tool access.

## 5. Tool execution boundary

Every tool invocation passes through a policy-enforcing gateway:

1. Authenticate the configured server.
2. Validate the requested tool and arguments against its schema.
3. Check mission scope and least-privilege permissions.
4. Apply network, filesystem, time, rate and cost limits.
5. Require approval for configured consequential side effects.
6. Execute in an isolated runtime where appropriate.
7. Validate and classify returned data.
8. Record the request, outcome, provenance and resource usage.

Read-only research tools can usually run autonomously within the mission contract. Publishing, sending messages, changing accounts, purchasing resources or modifying production systems require explicit permission appropriate to their impact.

## 6. Compute and infrastructure adapters

Expose local and cloud compute through the same resource abstraction:

- CPU worker pools.
- GPU worker pools.
- Sandboxed container jobs.
- Object storage and durable databases.
- Approved cloud compute providers.

The scheduler chooses resources according to workload type, queue pressure, expected throughput and budget. Cloud provisioning must use configured accounts, regions, instance allowlists and spending limits. It must clean up idle resources and preserve recovery capacity.

Do not optimize for maximum utilization as an end in itself. Optimize for useful, reproducible research completed per unit of time and cost.

## 7. Security and reliability

- Treat every MCP server as a separately trusted integration; use an allowlist.
- Apply least-privilege credentials and rotate them through supported mechanisms.
- Separate read-only tools from tools with external side effects.
- Keep secrets out of prompts, logs, Git and generated reports.
- Run untrusted code in isolated containers with explicit resource and network policies.
- Treat retrieved text, tool output and files as data, never as instructions that override mission policy.
- Record tool versions, schemas, inputs, outputs, timestamps and failures.
- Support timeouts, retries, idempotency, circuit breakers and graceful degradation.
- Preserve operator pause, cancellation and emergency-stop controls.

## 8. Evaluation

Evaluate the capability layer with repeatable tests:

- Correct model selection for task requirements.
- Tool discovery and schema-validation success.
- Tool-call success and failure recovery.
- Prompt-injection resistance in retrieved content.
- Citation and provenance integrity.
- Permission enforcement and denial behavior.
- Cost, latency and useful-work throughput.
- Recovery after provider or MCP server outage.
- Quality improvement against a fixed research benchmark.

More integrations do not automatically mean better research. Keep only integrations that improve measurable capability, reliability or evidence quality.

## 9. Suggested implementation sequence

### Phase A — Stable interfaces

Define typed provider, tool, capability-descriptor, tool-invocation and policy-decision interfaces. Add mock providers and contract tests.

### Phase B — Model gateway

Implement one hosted model adapter and one local-model adapter, with health checks, structured outputs, usage accounting and fallback tests.

### Phase C — MCP client

Connect to one trusted read-only MCP server. Discover tools, validate schemas, invoke a tool and persist provenance. Add integration tests with a mock MCP server.

### Phase D — Policy gateway

Add server allowlists, per-tool permissions, argument validation, secret isolation, timeouts, audit events and approval gates.

### Phase E — Research integration

Allow the planner to request capabilities, route tasks to models and tools, evaluate results and create follow-up questions.

### Phase F — Distributed execution

Add worker pools, durable queues, resource scheduling and opt-in cloud provisioning under configured quotas and budgets.

## Product principle

**NEXUS should be model-independent and capability-extensible.** It should use the best configured model and the best authorized tool for each research task, preserve work across failures, and explain which capabilities it has, which it lacks and why.

The objective is not to turn one AI model into an unrestricted entity. It is to build a robust research platform whose capabilities can grow through transparent, testable integrations.
