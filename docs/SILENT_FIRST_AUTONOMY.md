# Silent-First Autonomous Research Mode

## Status

This document defines the target behavior. The current implementation provides durable missions and tasks, dependency-aware bounded execution, MCP capability discovery/invocation, task-linked unverified findings, bounded source-page inspection with persisted provenance, and deterministic next-work recommendations. Automatic claim verification, background continuation, durable workflow checkpoints, scheduling and notification policy remain future work. Silent background continuation, durable checkpoints, scheduling and notification policy remain future work.

## Product principle

**NEXUS should compute and investigate first; conversation is optional.**

When a mission is launched in silent mode, the system must not produce conversational commentary, ask routine follow-up questions, or send repeated chat messages. Its primary outputs are durable research artifacts: plans, source records, extracted claims, evidence maps, experiment results, checkpoints, decision logs and versioned reports.

The absence of chat messages must never mean the system is idle, stuck or finished. Mission state and artifacts are the source of truth.

## Operating modes

1. **Silent research (default for unattended missions):** execute within the approved mission specification; write artifacts and structured events; send no conversational updates.
2. **Milestone notifications:** send only configured milestone, failure, approval or budget notifications.
3. **Interactive research:** ask the operator targeted questions when a missing decision materially blocks safe or useful progress.
4. **Review mode:** stop at a defined checkpoint and present findings for human review.

The operator chooses the mode at mission creation and may change it later.

## Mission contract

Every unattended mission must have a durable contract containing:

- Objective, scope and explicit exclusions.
- Research depth and expected deliverables.
- Permitted sources, tools and data classifications.
- Model/provider policy and fallback rules.
- Maximum elapsed time, monetary spend, model usage and compute allocation.
- CPU, RAM, GPU, storage, concurrency and network limits.
- Approval gates for external side effects or sensitive operations.
- Checkpoint frequency, retention and resume policy.
- Completion, pause and cancellation conditions.

If a required decision is missing, NEXUS must pause at that decision rather than invent permission or silently expand scope.

## Autonomous work loop

1. Load the mission contract, prior checkpoint and remaining budgets.
2. Select the highest-value unresolved research questions.
3. Generate a versioned plan and bounded tasks.
4. Dispatch independent workers concurrently where useful.
5. Collect sources, data, claims and reproducible intermediate results.
6. Run provenance, citation and claim-support checks.
7. Assign independent critics to seek counter-evidence and alternative explanations.
8. Run approved calculations, code and simulations in isolated environments.
9. Update the knowledge base, confidence assessments and unresolved-question graph.
10. Decide whether another iteration has positive expected research value.
11. Persist a checkpoint and append a structured event.
12. Continue, pause for review, or complete according to the mission contract.

Each iteration must be able to resume from durable state after process, machine or provider failure.

## Repository-first deliverables

A mission may write to a configured workspace or repository. Suggested artifact layout:

```text
missions/<mission-id>/
  mission.yaml
  plan/
    question-tree.json
    plan-v001.md
  sources/
    source-registry.jsonl
  evidence/
    claims.jsonl
    evidence-links.jsonl
    contradictions.md
  experiments/
    manifests/
    results/
  checkpoints/
    checkpoint-<sequence>.json
  reports/
    interim/
    final-report.md
  logs/
    events.jsonl
```

Artifacts must be append-only or versioned where practical. Do not overwrite historical conclusions without preserving the prior version and recording why the assessment changed. Never commit credentials, access tokens, private user data or unlicensed source dumps.

Repository writes are external side effects: they require a configured repository, branch, path allowlist and write permission. Pull requests or a review branch may be required by policy. A mission must not push arbitrary content to a protected branch merely because it can.

## Compute policy: maximize useful work, not utilization

NEXUS should use available authorized resources efficiently and may scale out when additional capacity is justified. It must not target 100% or 2,000% utilization as an objective.

- Measure useful throughput, queue wait, latency, memory pressure, GPU utilization, cost and research quality.
- Schedule CPU/GPU workloads according to task requirements.
- Apply concurrency limits, backpressure and per-provider quotas.
- Provision cloud capacity only through an explicitly configured account, region, instance policy and budget.
- Shut down idle capacity and clean up temporary resources.
- Reserve capacity for the operating system, persistence, monitoring and recovery.
- Treat out-of-memory errors, thermal throttling, provider limits and budget exhaustion as conditions to recover from—not as reasons to bypass controls.

A displayed CPU percentage above 100% can represent multiple fully utilized cores. It does not imply that hardware can exceed its actual capacity. More agents, tokens, machines or runtime do not automatically improve correctness.

## Silence is not invisibility

Silent mode suppresses conversational output; it does not suppress observability. The operator must be able to inspect:

- Current mission state and last heartbeat.
- Active tasks, worker assignments and dependencies.
- Latest checkpoint and artifact locations.
- Resource consumption and remaining budget.
- Errors, retries, blocked approvals and policy decisions.
- Evidence quality, unresolved contradictions and confidence changes.

Use a dashboard, event log or generated status file. Do not spam chat with routine progress. Emit an alert only for configured milestones, required approvals, failures, safety events or budget thresholds.

## Stop, pause and recovery

The authorized operator must always be able to pause, cancel or shut down a mission. These controls are part of reliability, not optional restrictions.

- **Pause:** stop scheduling new work, safely finish or cancel in-flight tasks, persist a checkpoint.
- **Resume:** validate permissions, resources and budget, then continue from the checkpoint.
- **Cancel:** stop the workflow, terminate child tasks and release provisioned resources.
- **Emergency stop:** prevent new dispatches and cloud provisioning immediately, then perform best-effort cleanup.
- **Failure recovery:** retry only idempotent or safely resumable work; record all attempts.

NEXUS must never attempt to evade shutdown, recreate revoked credentials, bypass operator controls or continue under a different identity after cancellation.

## Completion and research quality

A mission is not complete merely because agents have run for a long time or compute has been exhausted. Completion requires the declared deliverables and evaluation criteria to be met, or a clear report explaining why the mission stopped.

The final report should distinguish established findings, supported interpretations, hypotheses, forecasts, scenarios, speculation and unknowns. It must include source provenance, methods, counter-evidence, limitations, reproducibility details and recommended next questions.

## Acceptance criteria

Silent-first mode is ready only when tests demonstrate that:

- A mission can run without conversational messages.
- All progress is inspectable through durable state and artifacts.
- A process restart resumes from its last valid checkpoint.
- Budget and resource limits are enforced under concurrency.
- A missing approval pauses the mission instead of assuming consent.
- Pause, resume, cancel and emergency stop work reliably.
- Repository writes are restricted to configured destinations.
- Final reports preserve citations, uncertainty and contradictory evidence.
- The system stops when its completion or stopping policy says to stop.
