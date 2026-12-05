"""Validated CSV persistence for the productivity tracker."""

from __future__ import annotations

import csv
import os
import tempfile
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

FIELDS = ["id", "title", "description", "category", "priority", "status", "created_at", "due_date", "completed_at"]
CATEGORIES = ("Study", "Work", "Personal", "Health", "Other")
PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("To do", "In progress", "Done")
MAX_TITLE_LENGTH = 120
MAX_DESCRIPTION_LENGTH = 1000
DATE_FORMAT = "%Y-%m-%d"


class ValidationError(ValueError):
    """Raised when a task field is invalid."""


def validate_task(data: dict, *, partial: bool = False) -> dict:
    """Return normalized task fields or raise a useful ValidationError."""
    allowed = {"title", "description", "category", "priority", "status", "due_date"}
    unknown = set(data) - allowed
    if unknown:
        raise ValidationError(f"Unknown field(s): {', '.join(sorted(unknown))}.")
    result = {}
    for field, choices in (("category", CATEGORIES), ("priority", PRIORITIES), ("status", STATUSES)):
        if field in data:
            value = str(data[field]).strip()
            if value not in choices:
                raise ValidationError(f"{field.title()} must be one of: {', '.join(choices)}.")
            result[field] = value
        elif not partial:
            raise ValidationError(f"{field.title()} is required.")
    if "title" in data:
        title = str(data["title"]).strip()
        if not title:
            raise ValidationError("Title is required.")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValidationError(f"Title must be {MAX_TITLE_LENGTH} characters or fewer.")
        result["title"] = title
    elif not partial:
        raise ValidationError("Title is required.")
    if "description" in data:
        description = str(data["description"]).strip()
        if len(description) > MAX_DESCRIPTION_LENGTH:
            raise ValidationError(f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer.")
        result["description"] = description
    elif not partial:
        result["description"] = ""
    if "due_date" in data:
        raw_date = str(data["due_date"]).strip()
        if raw_date:
            try:
                parsed = datetime.strptime(raw_date, DATE_FORMAT).date()
            except ValueError as exc:
                raise ValidationError("Due date must use YYYY-MM-DD.") from exc
            if parsed.isoformat() != raw_date:
                raise ValidationError("Due date must use YYYY-MM-DD.")
            result["due_date"] = raw_date
        else:
            result["due_date"] = ""
    elif not partial:
        result["due_date"] = ""
    return result


def _validate_record(row: dict) -> dict:
    normalized = validate_task({key: row.get(key, "") for key in ("title", "description", "category", "priority", "status", "due_date")})
    task_id = str(row.get("id", "")).strip()
    if not task_id or len(task_id) > 80:
        raise ValidationError("Task ID is missing or invalid.")
    created_at = str(row.get("created_at", "")).strip()
    try:
        datetime.fromisoformat(created_at)
    except ValueError as exc:
        raise ValidationError("Created date is invalid.") from exc
    completed_at = str(row.get("completed_at", "")).strip()
    if completed_at:
        try:
            datetime.fromisoformat(completed_at)
        except ValueError as exc:
            raise ValidationError("Completion date is invalid.") from exc
    if normalized["status"] == "Done" and not completed_at:
        raise ValidationError("Completed tasks need a completion date.")
    if normalized["status"] != "Done" and completed_at:
        raise ValidationError("Only completed tasks may have a completion date.")
    return {"id": task_id, **normalized, "created_at": created_at, "completed_at": completed_at}


class TaskStore:
    """Read and atomically write task records to one CSV file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self.path.open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != FIELDS:
                raise ValidationError(f"CSV columns must be: {', '.join(FIELDS)}.")
            records = []
            seen = set()
            for line_number, row in enumerate(reader, start=2):
                try:
                    task = _validate_record(row)
                    if task["id"] in seen:
                        raise ValidationError("Duplicate task ID.")
                    seen.add(task["id"])
                    records.append(task)
                except ValidationError as exc:
                    raise ValidationError(f"Invalid data on CSV line {line_number}: {exc}") from exc
            return records

    def save(self, tasks: Iterable[dict]) -> None:
        records = [_validate_record(task) for task in tasks]
        ids = [task["id"] for task in records]
        if len(ids) != len(set(ids)):
            raise ValidationError("Task IDs must be unique.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile("w", newline="", encoding="utf-8", dir=self.path.parent, delete=False) as stream:
                temp_path = Path(stream.name)
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(records)
                stream.flush()
                os.fsync(stream.fileno())
            temp_path.replace(self.path)
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()
