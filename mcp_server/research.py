"""Bounded research execution using a pluggable search provider."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Protocol
from urllib.parse import urlparse


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, limit: int = 5) -> list[dict]:
        """Return results with title, url, content and optional published_date."""


class TavilySearchProvider:
    """Tavily adapter; API key is read from the environment and never persisted."""

    name = "tavily"

    def __init__(self, api_key: str | None = None, timeout: int = 20):
        self.api_key = (api_key or os.getenv("TAVILY_API_KEY", "")).strip()
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError("TAVILY_API_KEY is required to execute research tasks")

    def search(self, query: str, limit: int = 5) -> list[dict]:
        payload = json.dumps({
            "api_key": self.api_key,
            "query": query[:1000],
            "max_results": max(1, min(limit, 10)),
            "search_depth": "basic",
            "include_answer": False,
            "include_raw_content": False,
        }).encode("utf-8")
        request = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read(2_000_000).decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise RuntimeError(f"Search provider request failed: {exc}") from exc
        results = []
        for item in data.get("results", []):
            url = str(item.get("url", "")).strip()
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                continue
            results.append({
                "title": str(item.get("title", "Untitled source"))[:500],
                "url": url[:2000],
                "content": str(item.get("content", ""))[:12000],
                "published_date": str(item.get("published_date") or "")[:100],
                "score": item.get("score"),
            })
        return results


def _query_for_task(title: str, description: str) -> str:
    text = re.sub(r"\\s+", " ", f"{title}. {description}").strip()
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
    """Execute only dependency-ready tasks; each task is marked complete or blocked."""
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
        }
    selected = provider or TavilySearchProvider()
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
                content = result["content"]
                if result.get("published_date"):
                    content += f"\\nPublished: {result['published_date']}"
                if save_finding:
                    finding = save_finding(
                        mission_id, task["id"], result["title"], content,
                        result["url"], "secondary_source",
                    )
                    if finding:
                        saved.append(finding["id"])
            if set_status:
                set_status(task["id"], "COMPLETED", f"Saved {len(saved)} source records")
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
    }
