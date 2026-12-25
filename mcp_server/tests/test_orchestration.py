import unittest

from orchestration import apply_source_inspection_gate, summarize_next_work


class NextWorkTests(unittest.TestCase):
    def test_returns_priority_sorted_dependency_ready_tasks(self):
        tasks = [
            {"id": "later", "title": "Later", "status": "PENDING", "priority": 4,
             "position": 2, "depends_on": []},
            {"id": "first", "title": "First", "status": "PENDING", "priority": 1,
             "position": 1, "depends_on": []},
            {"id": "waiting", "title": "Waiting", "status": "PENDING", "priority": 1,
             "position": 3, "depends_on": ["first"]},
        ]
        result = summarize_next_work(tasks)
        self.assertEqual(result["recommended_action"], "EXECUTE_READY_TASKS")
        self.assertEqual([task["id"] for task in result["ready_tasks"]], ["first", "later"])
        self.assertEqual(result["waiting_tasks"][0]["waiting_on"][0]["task_id"], "first")

    def test_reports_blocked_work_when_no_task_is_ready(self):
        tasks = [
            {"id": "blocked", "title": "Blocked", "status": "BLOCKED", "priority": 1,
             "position": 1, "depends_on": []},
            {"id": "waiting", "title": "Waiting", "status": "PENDING", "priority": 2,
             "position": 2, "depends_on": ["blocked"]},
        ]
        result = summarize_next_work(tasks)
        self.assertEqual(result["recommended_action"], "RESOLVE_BLOCKERS")

    def test_reports_completion_when_no_pending_or_blocked_work_remains(self):
        result = summarize_next_work([
            {"id": "done", "title": "Done", "status": "COMPLETED", "depends_on": []}
        ])
        self.assertEqual(result["recommended_action"], "MISSION_COMPLETE")

    def test_reports_in_progress_work_instead_of_marking_mission_complete(self):
        result = summarize_next_work([
            {"id": "active", "title": "Active", "status": "IN_PROGRESS", "depends_on": []}
        ])
        self.assertEqual(result["recommended_action"], "WAIT_FOR_ACTIVE_WORK")
        self.assertEqual(result["counts"]["in_progress"], 1)

    def test_recommends_planning_when_mission_has_no_tasks(self):
        self.assertEqual(summarize_next_work([])["recommended_action"], "PLAN_MISSION")

    def test_source_inspection_prevents_premature_mission_completion(self):
        summary = summarize_next_work([
            {"id": "done", "title": "Done", "status": "COMPLETED", "depends_on": []}
        ])
        result = apply_source_inspection_gate(summary, ["finding-1", "finding-2"], limit=1)
        self.assertEqual(result["recommended_action"], "INSPECT_SOURCES")
        self.assertEqual(result["uninspected_source_count"], 2)
        self.assertEqual(result["uninspected_finding_ids"], ["finding-1"])

    def test_source_inspection_does_not_interrupt_ready_tasks(self):
        summary = summarize_next_work([
            {"id": "ready", "title": "Ready", "status": "PENDING", "priority": 1,
             "position": 1, "depends_on": []}
        ])
        result = apply_source_inspection_gate(summary, ["finding-1"])
        self.assertEqual(result["recommended_action"], "EXECUTE_READY_TASKS")

    def test_enforces_result_limit(self):
        with self.assertRaises(ValueError):
            summarize_next_work([], limit=0)


if __name__ == "__main__":
    unittest.main()
