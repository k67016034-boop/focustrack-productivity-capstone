"""Task lifecycle operations."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from .storage import TaskStore, ValidationError, validate_task


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskManager:
    def __init__(self, store: TaskStore):
        self.store = store
        self._tasks = store.load()

    def list_tasks(self) -> list[dict]:
        return sorted(self._tasks, key=lambda task: (task["due_date"] or "9999-12-31", task["created_at"], task["id"]))

    def search(self, query: str = "", *, status: str = "All", category: str = "All") -> list[dict]:
        query = query.strip().casefold()
        return [task for task in self.list_tasks()
                if (not query or query in " ".join(task[k] for k in ("title", "description", "category")).casefold())
                and (status == "All" or task["status"] == status)
                and (category == "All" or task["category"] == category)]

    def add(self, data: dict) -> dict:
        task = validate_task(data)
        record = {"id": uuid4().hex[:12], **task, "created_at": utc_now(), "completed_at": ""}
        if record["status"] == "Done":
            record["completed_at"] = utc_now()
        self._tasks.append(record)
        self.store.save(self._tasks)
        return record.copy()

    def update(self, task_id: str, changes: dict) -> dict:
        task = self._find(task_id)
        merged = {key: task[key] for key in ("title", "description", "category", "priority", "status", "due_date")}
        merged.update(changes)
        normalized = validate_task(merged)
        task.update(normalized)
        if task["status"] == "Done" and not task["completed_at"]:
            task["completed_at"] = utc_now()
        elif task["status"] != "Done":
            task["completed_at"] = ""
        self.store.save(self._tasks)
        return task.copy()

    def delete(self, task_id: str) -> dict:
        task = self._find(task_id)
        self._tasks.remove(task)
        self.store.save(self._tasks)
        return task.copy()

    def _find(self, task_id: str) -> dict:
        for task in self._tasks:
            if task["id"] == task_id:
                return task
        raise KeyError(f"Task {task_id!r} was not found.")
