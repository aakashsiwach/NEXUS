import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.path_patcher = patch.object(storage, "DEFAULT_DB", self.db_path)
        self.path_patcher.start()
        storage.initialize()

    def tearDown(self):
        self.path_patcher.stop()
        self.temp_dir.cleanup()

    def test_create_and_update_mission(self):
        mission = storage.create_mission("Test", "Validate persistence", "Local test", 3, 2.5)
        self.assertEqual(mission["status"], "CREATED")
        updated = storage.set_status(mission["id"], "RESEARCHING")
        self.assertEqual(updated["status"], "RESEARCHING")

    def test_tasks_are_ordered_and_status_changes_are_persisted(self):
        mission = storage.create_mission("Test", "Plan research", "Local test", 3, 2.5)
        later = storage.create_task(mission["id"], "Second task", priority=4)
        first = storage.create_task(mission["id"], "First task", priority=1)
        tasks = storage.list_tasks(mission["id"])
        self.assertEqual([task["id"] for task in tasks], [later["id"], first["id"]])
        updated = storage.set_task_status(first["id"], "IN_PROGRESS", "Started")
        self.assertEqual(updated["status"], "IN_PROGRESS")
        self.assertEqual(storage.list_tasks(mission["id"])[1]["status"], "IN_PROGRESS")

    def test_task_creation_requires_existing_mission(self):
        self.assertIsNone(storage.create_task("missing", "Orphan task"))

    def test_invalid_task_status_is_rejected(self):
        with self.assertRaises(ValueError):
            storage.set_task_status("missing", "RUNNING")

    def test_task_dependencies_are_persisted(self):
        mission = storage.create_mission("Test", "Plan dependencies", "Local", 3, 1.0)
        first = storage.create_task(mission["id"], "First")
        second = storage.create_task(mission["id"], "Second")
        saved = storage.set_task_dependencies(second["id"], [first["id"]])
        self.assertEqual(saved, [first["id"]])
        self.assertEqual(storage.list_task_dependencies(second["id"]), [first["id"]])

    def test_task_dependencies_reject_cross_mission_and_cycles(self):
        mission_a = storage.create_mission("A", "A", "Local", 3, 1.0)
        mission_b = storage.create_mission("B", "B", "Local", 3, 1.0)
        task_a = storage.create_task(mission_a["id"], "Task A")
        task_b = storage.create_task(mission_a["id"], "Task B")
        foreign = storage.create_task(mission_b["id"], "Foreign")
        storage.set_task_dependencies(task_a["id"], [task_b["id"]])
        with self.assertRaises(ValueError):
            storage.set_task_dependencies(task_b["id"], [task_a["id"]])
        with self.assertRaises(ValueError):
            storage.set_task_dependencies(task_b["id"], [foreign["id"]])

    def test_findings_can_be_linked_to_their_originating_task(self):
        mission = storage.create_mission("Test", "Trace evidence", "Local", 3, 1.0)
        task = storage.create_task(mission["id"], "Research")
        finding = storage.add_finding(
            mission["id"], "Source excerpt", "Unverified snippet",
            "https://example.org", "unverified", task_id=task["id"],
        )
        self.assertEqual(finding["task_id"], task["id"])

    def test_finding_cannot_link_to_task_from_another_mission(self):
        mission_a = storage.create_mission("A", "A", "Local", 3, 1.0)
        mission_b = storage.create_mission("B", "B", "Local", 3, 1.0)
        task = storage.create_task(mission_b["id"], "Foreign task")
        with self.assertRaises(ValueError):
            storage.add_finding(
                mission_a["id"], "Invalid", "Cross-mission link",
                None, "unverified", task_id=task["id"],
            )

    def test_source_inspection_is_persisted_without_upgrading_finding_evidence(self):
        mission = storage.create_mission("Test", "Inspect source", "Local", 3, 1.0)
        task = storage.create_task(mission["id"], "Research")
        finding = storage.add_finding(
            mission["id"], "Search result", "Snippet", "https://example.org/page",
            "unverified", task_id=task["id"],
        )
        inspection = storage.add_source_inspection(
            mission["id"], finding["id"], finding["source_url"], finding["source_url"],
            "mcp:research.fetch_page", "Research page", "Full page text",
            "INSPECTED", "Page retrieved; claims not verified.",
        )
        self.assertEqual(inspection["inspection_status"], "INSPECTED")
        self.assertEqual(storage.get_finding(finding["id"])["evidence_type"], "unverified")
        listed = storage.list_source_inspections(mission["id"])
        self.assertEqual(listed[0]["id"], inspection["id"])
        self.assertEqual(listed[0]["content"], "Full page text")
        self.assertEqual(storage.list_inspected_finding_ids(mission["id"]), {finding["id"]})

    def test_source_inspection_rejects_cross_mission_finding(self):
        mission_a = storage.create_mission("A", "A", "Local", 3, 1.0)
        mission_b = storage.create_mission("B", "B", "Local", 3, 1.0)
        finding = storage.add_finding(
            mission_b["id"], "Other mission", "Snippet", "https://example.org", "unverified"
        )
        with self.assertRaises(ValueError):
            storage.add_source_inspection(
                mission_a["id"], finding["id"], "https://example.org", "https://example.org",
                "mcp:fetch", "Page", "Content", "INSPECTED", "Retrieved",
            )

    def test_findings_can_be_added_and_searched(self):
        mission = storage.create_mission("Test", "Find evidence", "Test scope", 2, 1.0)
        finding = storage.add_finding(
            mission["id"], "Primary result", "A sample evidence record", "https://example.org", "primary_source"
        )
        self.assertIsNotNone(finding)
        results = storage.search_findings("sample")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["mission_id"], mission["id"])


if __name__ == "__main__":
    unittest.main()
