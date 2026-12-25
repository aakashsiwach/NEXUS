"""Bounded research execution through configured, read-only MCP capabilities."""
from __future__ import annotations

import re
from typing import Protocol

from mcp_gateway import (
    CapabilityUnavailable,
    build_search_arguments,
    choose_search_tool,
    discover_capabilities,
    invoke_read_only_tool,
    normalize_search_results,
)


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, limit: int = 5) -> list[dict]:
        """Return source records with title, URL, content and optional date."""


class MCPToolSearchProvider:
    """Adapts an explicitly allowlisted read-only MCP search tool to the worker."""

    def __init__(self):
        capability_report = discover_capabilities()
        self.tool = choose_search_tool(capability_report["discovered_tools"])
        if not self.tool:
            errors = capability_report.get("errors") or []
            detail = f"; connection errors: {errors}" if errors else ""
            raise CapabilityUnavailable(
                "No configured read-only MCP search capability is available. "
                "Configure NEXUS_MCP_SERVERS with an allowed search tool in read_only_tools."
                + detail
            )
        self.name = f"mcp:{self.tool['server']}.{self.tool['name']}"

    def search(self, query: str, limit: int = 5) -> list[dict]:
        arguments = build_search_arguments(self.tool, query, limit)
        payload = invoke_read_only_tool(self.tool["server"], self.tool["name"], arguments)
        return normalize_search_results(payload)[:limit]


def _query_for_task(title: str, description: str) -> str:
    text = re.sub(r"\s+", " ", f"{title}. {description}").strip()
    return text[:1000]


def execute_mission(
    mission_id: str,
    tasks: list[dict],
    provider: SearchProvider | None = None,
    max_tasks: int = 5,
    results_per_task: int = 5,
    set_status=None,
    save_finding=None,
) -> dict:
    """Execute dependency-ready tasks using the configured MCP capability gateway."""
    if not 1 <= max_tasks <= 20:
        raise ValueError("max_tasks must be between 1 and 20")
    if not 1 <= results_per_task <= 10:
        raise ValueError("results_per_task must be between 1 and 10")
    by_id = {task["id"]: dict(task) for task in tasks}
    outcomes = []
    executed = 0
    initially_ready = any(
        task["status"] == "PENDING"
        and all(by_id.get(dep, {}).get("status") == "COMPLETED" for dep in task.get("depends_on", []))
        for task in by_id.values()
    )
    if not initially_ready:
        return {
            "mission_id": mission_id, "provider": getattr(provider, "name", "not_started"),
            "executed": 0, "outcomes": [],
            "remaining_pending": sum(1 for task in by_id.values() if task["status"] == "PENDING"),
            "remaining_in_progress": sum(1 for task in by_id.values() if task["status"] == "IN_PROGRESS"),
            "remaining_blocked": sum(1 for task in by_id.values() if task["status"] == "BLOCKED"),
        }
    selected = provider or MCPToolSearchProvider()
    while executed < max_tasks:
        eligible = [
            task for task in by_id.values()
            if task["status"] == "PENDING"
            and all(by_id.get(dep, {}).get("status") == "COMPLETED" for dep in task.get("depends_on", []))
        ]
        if not eligible:
            break
        task = sorted(eligible, key=lambda item: (item["priority"], item["position"]))[0]
        query = _query_for_task(task["title"], task.get("description", ""))
        if set_status:
            set_status(task["id"], "IN_PROGRESS", "Research worker started")
        task["status"] = "IN_PROGRESS"
        try:
            results = selected.search(query, results_per_task)
            saved = []
            for result in results:
                content = str(result.get("content", "")).strip()
                if not content:
                    content = "Search capability returned a source record without an excerpt."
                if result.get("published_date"):
                    content += f"\nPublished: {result['published_date']}"
                if save_finding:
                    finding = save_finding(
                        mission_id, task["id"], result.get("title", "Untitled source"),
                        content, result.get("url") or None, "unverified",
                    )
                    if finding:
                        saved.append(finding["id"])
            if set_status:
                set_status(task["id"], "COMPLETED", f"Saved {len(saved)} unverified source records")
            task["status"] = "COMPLETED"
            outcomes.append({
                "task_id": task["id"], "status": "COMPLETED",
                "results_found": len(results), "findings_saved": len(saved),
            })
        except Exception as exc:
            if set_status:
                set_status(task["id"], "BLOCKED", str(exc)[:500])
            task["status"] = "BLOCKED"
            outcomes.append({"task_id": task["id"], "status": "BLOCKED", "error": str(exc)[:500]})
        executed += 1
    return {
        "mission_id": mission_id, "provider": selected.name,
        "executed": executed, "outcomes": outcomes,
        "remaining_pending": sum(1 for task in by_id.values() if task["status"] == "PENDING"),
        "remaining_in_progress": sum(1 for task in by_id.values() if task["status"] == "IN_PROGRESS"),
        "remaining_blocked": sum(1 for task in by_id.values() if task["status"] == "BLOCKED"),
    }
