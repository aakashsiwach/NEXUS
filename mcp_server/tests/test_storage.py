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
