# NEXUS Vision

## Mission

NEXUS aims to become a persistent, evidence-driven autonomous research engine. A user supplies a mission; the system turns it into a structured investigation that can run across multiple sessions, discover new questions, challenge its own conclusions and preserve an auditable research record.

The central product shift is from **answering prompts** to **pursuing missions**.

## The intended experience

A user should be able to define:

- The research objective and why it matters.
- The scope, domains, geography and time horizon.
- What sources and tools are permitted.
- What evidence would count as support or disconfirmation.
- The desired deliverables.
- Time, cost, compute and interaction limits.
- Which decisions require human approval.

NEXUS then creates a research plan, assigns bounded tasks to specialist agents, gathers and evaluates evidence, identifies gaps, proposes new questions, and continues until a stopping condition is reached. The user can inspect progress, pause, redirect or stop the mission.

## Three complementary modes

### 1. Mission-driven autonomous research

The user supplies a mission. NEXUS decomposes it, runs parallel research tasks, tracks dependencies and resumes work from durable checkpoints. It can operate for hours or days, and potentially longer under explicit budgets and monitoring.

### 2. Research-question discovery

NEXUS identifies gaps, anomalies, contradictions and neglected connections in an existing body of evidence. It proposes candidate research questions and ranks them by importance, tractability, novelty and evidence availability. A proposed question is not automatically a valid discovery; it must be reviewed and investigated.

### 3. Specialized research network

A coordinator delegates to specialist agents: literature researcher, historian, data analyst, scientific-method reviewer, source verifier, security reviewer, domain expert and skeptical critic. Agents may use different models, but their outputs must be independently evaluated rather than trusted because of model diversity.

These modes should ultimately work together. The first useful release should implement only a small, testable subset.

## Time-depth intelligence

NEXUS should support research across multiple historical and future horizons:

- Prehistory and archaeology.
- Ancient history and early knowledge systems.
- Medieval and early-modern periods.
- Industrial and modern scientific history.
- Contemporary evidence.
- Future scenario exploration, including 2090 and 3099.

Historical claims require dated sources and attention to provenance, translation, chronology and scholarly disagreement. Future-facing work must be explicitly labeled as scenario analysis, forecast or speculation. It must never be presented as observed fact.

## What makes the project different

The intended differentiators are:

- Persistent missions rather than disposable chat sessions.
- Research plans and task dependencies that can be inspected.
- Claim-level evidence provenance.
- Active search for counter-evidence and contradictions.
- Reproducible experiments and calculations.
- Explicit confidence, uncertainty and unresolved questions.
- Durable checkpoints and controlled continuation.
- Evaluation of research quality, not just answer fluency.

## Non-goals and honest limits

NEXUS is not intended to be sentient, omniscient or unconstrained. It cannot guarantee that it will discover a new scientific truth or a commercially valuable idea. It cannot infer facts from missing data, bypass access controls, or turn anonymous claims into verified evidence.

Its capabilities are bounded by available sources, model reliability, tool permissions, compute, cost, latency, rate limits and human expertise. A system that runs longer is not automatically a system that reasons better.

## Principles

1. Evidence and provenance must accompany important claims.
2. Search for disconfirming evidence as deliberately as supporting evidence.
3. Separate facts, interpretations, hypotheses, forecasts and speculation.
4. Preserve disagreement instead of forcing false consensus.
5. Record methods and inputs so results can be reproduced.
6. Use least-privilege tool access and sandbox untrusted code.
7. Require human approval for consequential external actions.
8. Set budgets and stopping rules before autonomous execution.
9. Make failures, uncertainty and missing evidence visible.
10. Optimize for useful, verifiable progress rather than agent count.

## Long-term ambition

Over time, NEXUS may support multiple concurrent missions, specialized agent teams, knowledge graphs, domain-specific evaluation suites, simulation environments and collaborative human review. The long-term ambition is a dependable research infrastructure—not a claim that AI can know everything.
