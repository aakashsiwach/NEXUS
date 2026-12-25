"""Provider-independent research planning primitives for NEXUS."""
from __future__ import annotations

import re
from typing import Protocol


class PlanningProvider(Protocol):
    """Contract implemented by deterministic or LLM-backed planning providers."""

    name: str

    def generate(self, objective: str, scope: str, max_tasks: int) -> list[dict]:
        """Return task definitions with zero-based dependency indexes."""


def _questions(objective: str) -> list[str]:
    parts = re.split(r"(?<=[?.!])\\s+|\\s*;\\s*", objective.strip())
    cleaned = []
    for part in parts:
        value = re.sub(r"\\s+", " ", part).strip(" \\t\\r\\n-")
        if value and value.lower() not in {item.lower() for item in cleaned}:
            cleaned.append(value)
    return cleaned or [objective.strip()]


class RuleBasedPlanner:
    """A predictable baseline planner; it makes no model or network calls."""

    name = "rule_based"

    def generate(self, objective: str, scope: str, max_tasks: int) -> list[dict]:
        questions = _questions(objective)
        tasks = [{
            "title": "Confirm mission scope and success criteria",
            "description": f"Translate the objective into answerable questions. Scope: {scope}",
            "priority": 1,
            "depends_on": [],
        }]
        question_task_indexes = []
        for question in questions:
            if len(tasks) + 3 >= max_tasks:
                break
            question_task_indexes.append(len(tasks))
            tasks.append({
                "title": f"Research: {question[:150]}",
                "description": (
                    "Find relevant primary and reputable secondary sources. Record source URLs, "
                    "publication dates, key evidence, and unresolved uncertainties."
                ),
                "priority": 2,
                "depends_on": [0],
            })
            evidence_index = len(tasks)
            tasks.append({
                "title": f"Test alternatives: {question[:130]}",
                "description": (
                    "Search for contradictory evidence, alternative explanations, source "
                    "limitations, and facts that could falsify the emerging answer."
                ),
                "priority": 2,
                "depends_on": [len(tasks) - 1],
            })
        if len(tasks) < max_tasks:
            tasks.append({
                "title": "Synthesize evidence and identify gaps",
                "description": (
                    "Combine findings by question. Separate verified facts, interpretations, "
                    "hypotheses, and unknowns; identify evidence gaps."
                ),
                "priority": 1,
                "depends_on": question_task_indexes or [0],
            })
        if len(tasks) < max_tasks:
            tasks.append({
                "title": "Run skeptical review and define completion",
                "description": (
                    "Check important claims against their sources, note confidence and "
                    "limitations, and list what remains unresolved."
                ),
                "priority": 1,
                "depends_on": [len(tasks) - 1],
            })
        return tasks[:max_tasks]


def build_plan(
    objective: str, scope: str, max_tasks: int = 20, provider: PlanningProvider | None = None
) -> dict:
    if not objective.strip():
        raise ValueError("objective is required")
    if not 1 <= max_tasks <= 20:
        raise ValueError("max_tasks must be between 1 and 20")
    selected = provider or RuleBasedPlanner()
    tasks = selected.generate(objective.strip(), scope.strip(), max_tasks)
    if not tasks or len(tasks) > max_tasks:
        raise ValueError("planner returned an invalid number of tasks")
    for index, task in enumerate(tasks):
        if not isinstance(task.get("title"), str) or not task["title"].strip():
            raise ValueError(f"task {index} has no title")
        dependencies = task.get("depends_on", [])
        if not isinstance(dependencies, list) or any(
            not isinstance(dep, int) or dep < 0 or dep >= index for dep in dependencies
        ):
            raise ValueError(f"task {index} has an invalid dependency; dependencies must point to earlier tasks")
        if not 1 <= int(task.get("priority", 3)) <= 5:
            raise ValueError(f"task {index} priority must be between 1 and 5")
    return {"provider": selected.name, "tasks": tasks}
