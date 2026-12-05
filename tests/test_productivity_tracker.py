from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from productivity_tracker.analytics import completion_trend, insight_messages, productivity_summary
from productivity_tracker.manager import TaskManager
from productivity_tracker.storage import TaskStore, ValidationError


def valid_task(**overrides):
    task = {"title": "Prepare capstone", "description": "Write the report", "category": "Study",
            "priority": "High", "status": "To do", "due_date": "2030-01-10"}
    task.update(overrides)
    return task


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "nested" / "tasks.csv"
        self.manager = TaskManager(TaskStore(self.path))

    def test_crud_persists_and_search_filters(self):
        task = self.manager.add(valid_task())
        self.assertEqual(len(TaskManager(TaskStore(self.path)).list_tasks()), 1)
        self.assertEqual(self.manager.search("CAPSTONE", status="To do")[0]["id"], task["id"])
        changed = self.manager.update(task["id"], {"status": "In progress", "priority": "Medium"})
        self.assertEqual(changed["status"], "In progress")
        self.assertEqual(changed["completed_at"], "")
        deleted = self.manager.delete(task["id"])
        self.assertEqual(deleted["id"], task["id"])
        self.assertEqual(self.manager.list_tasks(), [])

    def test_completion_transition_sets_and_clears_timestamp(self):
        task = self.manager.add(valid_task())
        done = self.manager.update(task["id"], {"status": "Done"})
        self.assertTrue(done["completed_at"])
        reopened = self.manager.update(task["id"], {"status": "To do"})
        self.assertEqual(reopened["completed_at"], "")

    def test_invalid_fields_and_boundary_inputs(self):
        for bad in (valid_task(title="  "), valid_task(title="x" * 121), valid_task(category="Travel"),
                    valid_task(priority="Urgent"), valid_task(due_date="2026-02-30"), valid_task(due_date="12/01/26")):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self.manager.add(bad)
        self.assertEqual(self.manager.list_tasks(), [])
        accepted = self.manager.add(valid_task(title="x" * 120, description="d" * 1000, due_date=""))
        self.assertEqual(len(accepted["title"]), 120)
        self.assertEqual(len(accepted["description"]), 1000)

    def test_search_delete_missing_id_and_csv_corruption(self):
        self.manager.add(valid_task())
        self.assertEqual(self.manager.search("nothing"), [])
        with self.assertRaises(KeyError):
            self.manager.delete("unknown")
        self.path.write_text("not,the,right,columns\n", encoding="utf-8")
        with self.assertRaisesRegex(ValidationError, "CSV columns"):
            TaskStore(self.path).load()

    def test_analytics_empty_and_overdue(self):
        empty = productivity_summary([], today=date(2026, 12, 5))
        self.assertEqual(empty["completion_rate"], 0.0)
        self.assertIn("Add", insight_messages(empty)[0])
        self.manager.add(valid_task(title="Overdue", due_date="2026-12-01"))
        completed = self.manager.add(valid_task(title="Done", status="Done", due_date="2026-12-02"))
        self.manager.add(valid_task(title="Due today", due_date="2026-12-05"))
        summary = productivity_summary(self.manager.list_tasks(), today=date(2026, 12, 5))
        self.assertEqual((summary["total"], summary["completed"], summary["open"], summary["overdue"]), (3, 1, 2, 1))
        self.assertEqual(summary["completion_rate"], 33.3)
        self.assertEqual(len(completion_trend(self.manager.list_tasks())), 1)
        self.assertTrue(completed["completed_at"])

    def test_included_sample_data_and_documented_metrics(self):
        root = Path(__file__).resolve().parents[1]
        sample = TaskStore(root / "data" / "tasks.csv").load()
        result = productivity_summary(sample, today=date(2026, 12, 5))
        self.assertEqual((result["total"], result["completed"], result["open"], result["overdue"]), (12, 5, 7, 2))
        self.assertEqual(result["completion_rate"], 41.7)
        self.assertEqual(result["by_status"], {"To do": 4, "In progress": 3, "Done": 5})
        self.assertEqual(result["by_category"]["Study"], 5)
        self.assertEqual(list(completion_trend(sample).values), [1, 2, 2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
