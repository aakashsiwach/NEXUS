# NEXUS Roadmap

This roadmap is intentionally incremental. Each phase should deliver a working capability with tests and measurable quality gates before adding more autonomy.

## Phase 0 — Foundation and project governance

**Goal:** make the project understandable, safe to contribute to and technically testable.

- [x] Establish project vision and initial documentation.
- [x] Document proposed architecture and research methodology.
- [x] Define a phased roadmap.
- [ ] Select and add an open-source license.
- [ ] Add contribution guidelines and code of conduct.
- [ ] Add security policy and responsible disclosure process.
- [ ] Add CI for linting, type checks and tests.
- [ ] Define initial evaluation dataset and quality metrics.

**Exit criteria:** a contributor can understand the project goals, boundaries and first implementation milestone.

## Phase 1 — Research MVP

**Goal:** complete one bounded research mission end to end.

- [ ] FastAPI mission creation and status endpoints.
- [x] MCP mission and task persistence tools (initial SQLite implementation).
- [ ] Mission and task persistence in PostgreSQL (SQLite is the current development baseline).
- [x] Initial provider-independent planner that decomposes objectives into research and counter-evidence tasks.
- [x] Outbound MCP client gateway with server allowlists, tool discovery and read-only invocation.
- [x] Bounded dependency-aware research worker using configured MCP search tools; excerpts remain unverified.
- [x] Deterministic next-work recommendation for dependency-ready tasks and blockers.
- [ ] Structured claim and source records.
- [x] Retrieve and persist full source pages through configured read-only MCP tools (page retrieval is not claim verification).
- [ ] Citation/source verification pass.
- [ ] Skeptical review pass that searches for counter-evidence.
- [ ] Report generation with uncertainty and limitations.
- [ ] Basic UI for creating a mission and viewing its report.

**Exit criteria:** on a curated benchmark, the system produces useful reports whose important claims can be traced to inspected sources; failures and unsupported claims are visible.

## Phase 2 — Durable missions

**Goal:** safely resume work across sessions and process restarts.

- [ ] Durable workflow orchestration and checkpoints.
- [ ] Pause, resume, cancel and retry controls.
- [x] Task dependency management with same-mission validation and cycle prevention (SQLite baseline).
- [ ] Budget ledger for model calls, tools, runtime and compute.
- [ ] Mission event history and audit trail.
- [ ] Scheduled continuation with explicit user-configured policy.
- [ ] Notifications and human approval gates.

**Exit criteria:** a mission survives worker and service restarts without losing state or exceeding configured limits.

## Phase 3 — Multi-agent research network

**Goal:** coordinate specialist roles without mistaking agent agreement for proof.

- [ ] Role-specific workers for literature, history, data and technical research.
- [ ] LLM planner provider adapter and model routing policy.
- [ ] Independent critic and source verifier.
- [ ] Parallel execution with concurrency limits.
- [ ] Deduplication and source-independence checks.
- [ ] Evaluation of agent outputs and disagreement handling.

**Exit criteria:** multi-agent execution improves measured research quality or coverage over a single-agent baseline at an acceptable cost.

## Phase 4 — Knowledge graph and research discovery

**Goal:** connect missions, questions, claims, sources, evidence and experiments.

- [ ] Claim-to-evidence graph.
- [ ] Full-text search and optional vector retrieval.
- [ ] Contradiction and gap tracking.
- [ ] Candidate question generation and prioritization.
- [ ] Cross-mission knowledge reuse with provenance.
- [ ] Versioned confidence assessments.

**Exit criteria:** users can inspect why a conclusion exists, what supports or challenges it, and which new questions follow from it.

## Phase 5 — Experiments and simulations

**Goal:** enable reproducible computational investigation.

- [ ] Sandboxed execution service.
- [ ] Dataset and artifact versioning.
- [ ] Experiment templates and reproducibility metadata.
- [ ] Resource quotas and network restrictions.
- [ ] Results comparison and experiment review.
- [ ] Domain-specific simulation integrations where justified.

**Exit criteria:** approved experiments can be rerun and their assumptions, inputs and outputs audited.

## Phase 6 — Scale and collaboration

**Goal:** support multiple concurrent missions and human research teams.

- [ ] Distributed worker pools and autoscaling.
- [ ] Tenant isolation and role-based access control.
- [ ] Team collaboration, annotations and review workflows.
- [ ] Provider quotas, cost controls and operational dashboards.
- [ ] Backup, restore, retention and disaster recovery.
- [ ] Security testing and operational runbooks.

**Exit criteria:** load, security, recovery and cost targets are met in a representative deployment.

## Initial implementation priority

Do not begin with hundreds of agents, a large GPU cluster or an elaborate knowledge graph. First prove that one mission can produce a transparent, source-grounded report and that its workflow can be resumed reliably.

## Definition of done for every milestone

- Tests cover expected behavior and important failure paths.
- Logs and traces make failures diagnosable without exposing secrets.
- Resource use is bounded and observable.
- Claims and reports preserve provenance and uncertainty.
- Documentation explains setup, limitations and operational risks.
- No feature is described as implemented until it is delivered and verified.
