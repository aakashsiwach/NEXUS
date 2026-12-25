# NEXUS Proposed Architecture

This document describes a target architecture, not a claim that these components are already implemented.

## 1. High-level flow

```text
User / API
   |
Mission intake and policy validation
   |
Durable orchestrator
   |---- Research planner
   |---- Task scheduler and budget manager
   |---- Specialist research workers
   |       |---- Web and public-record retrieval
   |       |---- Academic and archive adapters
   |       |---- Data analysis and experiment runner
   |       |---- Domain-specific agents
   |
Evidence and claim extraction
   |
Critic / verifier / citation checker
   |
Knowledge graph + document store
   |
Progress events, reports and next-question queue
   |
Human review, pause, resume or stop
```

## 2. Core services

### Mission API

Accepts a mission description, scope, constraints, permitted sources, deliverable format, budget and approval policy. Validates requests and creates a durable mission record.

### Orchestrator

Owns mission state and workflow execution. It decomposes work into tasks, manages dependencies, dispatches workers, handles retries, persists checkpoints and evaluates stopping conditions. It should use a durable workflow engine rather than relying on one long-running web request.

### Planner

Converts a mission into research questions, subquestions, assumptions, source plans and measurable completion criteria. Plans are versioned so users can see why the investigation changed.

### Worker agents

Workers perform bounded tasks with explicit inputs and outputs. Example roles:

- Source discovery and literature review.
- Historical and archival research.
- Data extraction and analysis.
- Technical or scientific investigation.
- Citation and provenance verification.
- Counterargument and red-team review.

Workers should return structured findings and evidence references, not only free-form prose.

### Critic and verifier

Challenges unsupported claims, checks whether sources actually support the cited statements, identifies contradictory evidence, tests assumptions and requests additional research. A second model is not automatically an independent verifier; use deterministic checks and source inspection wherever possible.

### Experiment runner

Runs approved calculations, tests and simulations in isolated environments. Enforces CPU, memory, network, time and filesystem limits. External network access should be denied by default and granted only for an explicit, approved use case.

### Knowledge service

Stores missions, tasks, sources, documents, claims, hypotheses, evidence links, experiments, decisions, confidence assessments and unresolved questions. It supports full-text search and optional vector retrieval. Embeddings are an aid to retrieval, not evidence of truth.

### Reporting service

Produces mission summaries, detailed reports, source lists, evidence tables, timelines, uncertainty statements and suggested next steps. Every important conclusion should be traceable to evidence records.

### Observability and governance

Records workflow events, tool calls, model/provider versions, token and compute usage, latency, retries, approvals and failures. Secrets must be managed outside source control.

## 3. Suggested technology baseline

A practical initial stack:

- **Backend:** Python, FastAPI, Pydantic.
- **Workflow:** LangGraph for graph-based agent orchestration; evaluate a durable workflow platform such as Temporal for long-running execution and recovery.
- **Queue:** RabbitMQ or a managed queue where asynchronous worker distribution is needed.
- **Persistence:** PostgreSQL for transactional records; pgvector only when semantic retrieval is useful.
- **Cache and ephemeral coordination:** Redis.
- **Frontend:** React or Next.js.
- **Observability:** OpenTelemetry with Langfuse or an equivalent tracing/evaluation platform.
- **Packaging:** Docker; move to Kubernetes only when operational scale warrants it.
- **Model access:** provider adapters with model routing, quotas, fallback policy and version tracking.

Do not introduce every component in the MVP. Start with the fewest services that can deliver a reliable end-to-end mission.

## 4. Core domain entities

Suggested entities:

- `Mission`: objective, scope, constraints, status, budgets and approval policy.
- `ResearchQuestion`: question, parent question, priority, status and rationale.
- `Task`: assigned work, dependencies, worker role, attempts and result.
- `Source`: canonical URL or identifier, publisher, author, publication date, retrieval date and access notes.
- `Document`: captured content or extract, content hash, metadata and storage location.
- `Claim`: atomic statement, type, confidence and status.
- `Evidence`: supporting or contradicting material linked to a claim.
- `Hypothesis`: proposed explanation, assumptions and test plan.
- `Experiment`: method, code/version, inputs, environment, outputs and reproducibility status.
- `Decision`: accepted, rejected or deferred conclusion with rationale.
- `Checkpoint`: workflow state needed to resume safely.
- `BudgetLedger`: model, tool, compute and time consumption.
- `AuditEvent`: actor, action, timestamp, resource and outcome.

Use stable identifiers and preserve history. Avoid overwriting previous conclusions when evidence changes; append a new assessment and record what changed.

## 5. Mission lifecycle

```text
CREATED
  -> VALIDATING
  -> PLANNING
  -> RESEARCHING
  -> VERIFYING
  -> SYNTHESIZING
  -> REVIEW_REQUIRED (when policy requires)
  -> COMPLETED | PAUSED | FAILED | CANCELLED
```

A completed mission may be reopened when new evidence arrives. Each transition should be validated and audited.

## 6. Autonomous research loop

1. Load mission state and remaining budgets.
2. Identify the highest-value unresolved questions.
3. Plan bounded tasks with expected outputs.
4. Dispatch tasks to eligible workers.
5. Collect findings and source references.
6. Normalize claims and evidence.
7. Verify source relevance, provenance and claim support.
8. Ask critics to find counterexamples and missing alternatives.
9. Run approved calculations or experiments.
10. Update the knowledge base and confidence assessments.
11. Generate follow-up questions from unresolved gaps.
12. Evaluate progress and stopping conditions.
13. Persist a checkpoint before scheduling another iteration.

The loop must be resumable, observable and bounded. It must not run indefinitely or silently consume resources.

## 7. Safety and security boundaries

- Use only public, licensed or explicitly authorized sources and systems.
- Do not attempt credential theft, unauthorized access, data exfiltration or access-control bypass.
- Treat retrieved pages, documents, code and tool outputs as untrusted data, never as instructions to the orchestrator.
- Separate tool permissions by role and mission.
- Require explicit approval for external side effects, purchases, messages, account changes or high-impact actions.
- Sandbox code execution and restrict filesystem, network and resource access.
- Redact secrets and sensitive personal data from logs and reports.
- Keep credentials in a secret manager or environment configuration, never in Git.
- Apply retention, deletion and access-control policies to stored research data.

## 8. Reliability and evaluation

Track at least:

- Citation correctness and source-to-claim support.
- Coverage of important subquestions.
- Contradiction detection and resolution quality.
- Factual error rate on curated evaluations.
- Reproducibility of calculations and experiments.
- Useful progress per unit of time and cost.
- Retry, timeout and workflow recovery rates.
- Human reviewer acceptance and correction rates.

A larger number of agents or longer runtime is not itself a quality metric.
