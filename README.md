# NEXUS — Autonomous Intelligence Engine

> Give NEXUS a mission, not just a question.

NEXUS is an open research-engineering project exploring how to build a persistent, evidence-driven system that can investigate complex missions over extended periods. It coordinates specialized AI agents, research tools, simulations and human review to discover useful questions, examine competing explanations, test claims and maintain an auditable body of knowledge.

NEXUS is intended to be more than a conversational interface. A mission should become a durable research workflow: decomposed into questions, investigated through parallel work, challenged by independent critics, checked against evidence and experiments, and resumed from saved checkpoints. In silent-first mode, NEXUS prioritizes computation and durable research artifacts over chat replies; operators inspect progress through mission state, events and generated documents.

## The vision

Build a system that can:

- Accept a broad research mission and turn it into a structured investigation.
- Search and synthesize lawful, accessible sources: scientific papers, books, public datasets, patents, public records, declassified archives and other verifiable material.
- Generate follow-up questions and candidate hypotheses when evidence exposes gaps.
- Delegate bounded tasks to specialized agents and different model providers.
- Compare claims, identify contradictions, seek counter-evidence and record uncertainty.
- Run reproducible calculations, code, simulations and experiments where appropriate.
- Preserve sources, provenance, decisions, intermediate findings and unresolved questions.
- Continue across sessions using durable workflows, checkpoints, budgets and explicit stopping criteria.
- Explore historical timelines and future scenarios while clearly separating evidence from speculation.

## Time-depth research

NEXUS may organize an investigation across long time horizons:

1. Deep history and archaeology.
2. Ancient civilizations and recorded knowledge.
3. Medieval and early-modern developments.
4. Modern scientific and technological history.
5. Current evidence and the state of the art.
6. Near- and long-term scenarios, including 2090 and 3099.

The future-facing portions are scenario analysis, not statements of fact or guaranteed predictions. Every result should be labeled by evidence status and confidence.

## Research principles

1. **Evidence before confidence.** A fluent explanation is not proof.
2. **Traceability.** Important claims should link to their sources, dates and supporting passages or data.
3. **Adversarial review.** Seek disconfirming evidence, not only support.
4. **Uncertainty is a result.** Preserve unknowns, competing explanations and confidence limits.
5. **Reproducibility.** Record methods, inputs, versions and outputs for calculations and experiments.
6. **Human accountability.** High-impact conclusions and consequential actions require appropriate human review.
7. **Lawful access.** Use authorized systems and legally accessible information. NEXUS is not a tool for credential theft, unauthorized access, exfiltration or acquisition of private data.
8. **Bounded autonomy.** Long-running work must have explicit time, cost, compute, rate and scope limits.

## What NEXUS is not

NEXUS is not sentient, omniscient or an unlimited-compute system. It cannot guarantee the discovery of unknown truths, access classified or private systems, or turn speculation into fact. Agent-generated hypotheses require validation through reliable evidence, reproducible experiments and, where appropriate, expert or peer review.

## Initial architecture

- **Mission interface:** captures the objective, scope, constraints, desired outputs and approval requirements.
- **Orchestrator:** decomposes missions, schedules work, tracks dependencies, budgets and checkpoints.
- **Research agents:** perform source discovery, literature review, data analysis and domain-specific investigation.
- **Critic and verifier:** challenge assumptions, test citations, compare evidence and identify contradictions.
- **Experiment runner:** executes sandboxed calculations, tests and simulations under explicit permissions and resource limits.
- **Knowledge store:** persists documents, claims, sources, evidence links, hypotheses, decisions and unresolved questions.
- **Reporting layer:** produces a readable synthesis with citations, confidence, limitations and next questions.
- **Observability and governance:** records traces, costs, model versions, tool use, approvals and failures.

See [Vision](docs/VISION.md), [Architecture](docs/ARCHITECTURE.md), [Research Methodology](docs/RESEARCH_METHODOLOGY.md), [Silent-First Autonomy](docs/SILENT_FIRST_AUTONOMY.md), [Capability Bridge](docs/CAPABILITY_BRIDGE.md), [Roadmap](docs/ROADMAP.md) and the [MCP Server implementation and deployment guide](mcp_server/README.md).

## Proposed technology direction

The initial implementation can use Python and FastAPI, a durable graph/workflow orchestrator such as LangGraph, PostgreSQL for structured records, pgvector for embeddings when useful, Redis for transient coordination, and a queue or durable workflow service for background execution. Model providers and research tools should sit behind replaceable adapters. React or Next.js can provide the user interface. Docker is suitable for local development; Kubernetes or managed services can be considered when workload and operational needs justify them.

These are starting choices, not immutable requirements. The project should validate each dependency against reliability, cost, portability, security and maintenance needs.

## Development approach

Build a narrow, useful end-to-end research workflow first. Add persistence, autonomous continuation, multi-provider routing, evaluation and scaling only after the core evidence pipeline is reliable. See the roadmap for milestones and acceptance criteria.

## Project status

**Status:** early implementation baseline. The repository includes a Streamable HTTP MCP server, SQLite mission/task persistence, a deterministic dependency-aware planner, and an outbound MCP capability gateway for explicitly configured read-only tools. The research worker can execute bounded tasks through configured MCP search capabilities and retrieve source pages through explicitly allowlisted read-only MCP tools. Page retrieval is persisted separately from unverified search findings; factual claim verification, model-driven agent orchestration, durable background execution and report synthesis remain roadmap work.

## Contributing

Contributions should improve research quality, reproducibility, safety, reliability or usability. Proposed changes should include tests or evaluation evidence where practical. See the project documentation as implementation evolves.

## License

A license has not yet been selected. Until one is added, do not assume that the repository grants permission to reuse, distribute or modify its contents.
