"""Deterministic mission work selection for MCP-driven autonomous agents."""
from __future__ import annotations


def summarize_next_work(tasks: list[dict], limit: int = 5) -> dict:
    """Return dependency-ready work and blockers without inventing new tasks."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    by_id = {task["id"]: task for task in tasks}
    ready, blocked, waiting, in_progress = [], [], [], []
    for task in tasks:
        status = task.get("status", "PENDING")
        if status == "BLOCKED":
            blocked.append(task)
            continue
        if status == "IN_PROGRESS":
            in_progress.append(task)
            continue
        if status != "PENDING":
            continue
        dependencies = task.get("depends_on", [])
        dependency_states = {dep: by_id.get(dep, {}).get("status", "MISSING") for dep in dependencies}
        if all(state == "COMPLETED" for state in dependency_states.values()):
            ready.append(task)
        else:
            waiting.append({
                "task_id": task["id"],
                "title": task["title"],
                "waiting_on": [
                    {"task_id": dep, "status": state}
                    for dep, state in dependency_states.items() if state != "COMPLETED"
                ],
            })
    ready.sort(key=lambda task: (task.get("priority", 3), task.get("position", 0)))
    if not tasks:
        action = "PLAN_MISSION"
    elif ready:
        action = "EXECUTE_READY_TASKS"
    elif blocked:
        action = "RESOLVE_BLOCKERS"
    elif in_progress:
        action = "WAIT_FOR_ACTIVE_WORK"
    elif not waiting:
        action = "MISSION_COMPLETE"
    else:
        action = "REVIEW_DEPENDENCIES"
    return {
        "recommended_action": action,
        "ready_tasks": ready[:limit],
        "blocked_tasks": [{"task_id": task["id"], "title": task["title"]} for task in blocked],
        "in_progress_tasks": [{"task_id": task["id"], "title": task["title"]} for task in in_progress],
        "waiting_tasks": waiting[:limit],
        "counts": {
            "total": len(tasks),
            "ready": len(ready),
            "blocked": len(blocked),
            "in_progress": len(in_progress),
            "waiting": len(waiting),
            "completed": sum(1 for task in tasks if task.get("status") == "COMPLETED"),
        },
    }



def apply_source_inspection_gate(summary: dict, uninspected_finding_ids: list[str], limit: int = 5) -> dict:
    """Prevent declaring a mission complete while saved source URLs remain uninspected."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    result = dict(summary)
    if result.get("recommended_action") == "MISSION_COMPLETE" and uninspected_finding_ids:
        result["recommended_action"] = "INSPECT_SOURCES"
        result["uninspected_source_count"] = len(uninspected_finding_ids)
        result["uninspected_finding_ids"] = uninspected_finding_ids[:limit]
    return result
