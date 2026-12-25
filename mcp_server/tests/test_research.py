import unittest
from unittest.mock import patch

from mcp_gateway import CapabilityUnavailable
from research import MCPToolSearchProvider, execute_mission


class FakeSearchProvider:
    name = "fake"

    def __init__(self):
        self.queries = []

    def search(self, query, limit=5):
        self.queries.append(query)
        return [{
            "title": "Example source",
            "url": "https://example.org/research",
            "content": "A search-result excerpt.",
            "published_date": "2026-01-01",
        }]


class ResearchExecutionTests(unittest.TestCase):
    def test_executes_only_dependency_ready_tasks_and_persists_findings(self):
        provider = FakeSearchProvider()
        statuses = {}
        findings = []

        def set_status(task_id, status, note=""):
            statuses[task_id] = status
            return {"id": task_id, "status": status}

        def save_finding(mission_id, task_id, title, content, url, evidence_type):
            finding = {
                "mission_id": mission_id,
                "task_id": task_id,
                "title": title,
                "content": content,
                "url": url,
                "evidence_type": evidence_type,
            }
            findings.append(finding)
            return {"id": f"finding-{len(findings)}"}

        tasks = [
            {"id": "scope", "title": "Scope", "description": "", "status": "PENDING",
             "priority": 1, "position": 1, "depends_on": []},
            {"id": "research", "title": "Research question", "description": "Find evidence",
             "status": "PENDING", "priority": 2, "position": 2, "depends_on": ["scope"]},
        ]
        result = execute_mission(
            "mission-1", tasks, provider=provider, max_tasks=2,
            set_status=set_status, save_finding=save_finding,
        )
        self.assertEqual(result["executed"], 2)
        self.assertEqual(statuses, {"scope": "COMPLETED", "research": "COMPLETED"})
        self.assertEqual(len(findings), 2)
        self.assertEqual(findings[0]["evidence_type"], "unverified")

    def test_blocked_dependency_prevents_downstream_execution(self):
        class FailingProvider:
            name = "failing"

            def search(self, query, limit=5):
                raise RuntimeError("provider unavailable")

        statuses = {}
        tasks = [
            {"id": "first", "title": "First", "description": "", "status": "PENDING",
             "priority": 1, "position": 1, "depends_on": []},
            {"id": "second", "title": "Second", "description": "", "status": "PENDING",
             "priority": 2, "position": 2, "depends_on": ["first"]},
        ]
        result = execute_mission(
            "mission-1", tasks, provider=FailingProvider(),
            set_status=lambda task_id, status, note="": statuses.update({task_id: status}),
        )
        self.assertEqual(result["executed"], 1)
        self.assertEqual(statuses, {"first": "BLOCKED"})
        self.assertEqual(result["remaining_pending"], 1)
        self.assertEqual(result["remaining_blocked"], 1)
        self.assertEqual(result["remaining_in_progress"], 0)

    def test_missing_mcp_search_capability_is_reported_as_resumable_gap(self):
        with patch("research.discover_capabilities", return_value={
            "discovered_tools": [], "errors": [], "configured_servers": 0
        }):
            with self.assertRaises(CapabilityUnavailable):
                MCPToolSearchProvider()

    def test_execution_limits_are_enforced(self):
        with self.assertRaises(ValueError):
            execute_mission("mission", [], provider=FakeSearchProvider(), max_tasks=21)


if __name__ == "__main__":
    unittest.main()
