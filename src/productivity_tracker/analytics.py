"""Pandas-based summaries and decision-support insights."""

from __future__ import annotations

import pandas as pd

from .storage import FIELDS


def task_frame(tasks: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(tasks, columns=FIELDS)
    for column in ("created_at", "due_date", "completed_at"):
        frame[column] = pd.to_datetime(frame[column].replace("", pd.NA), errors="coerce", utc=True)
    return frame


def productivity_summary(tasks: list[dict], *, today=None) -> dict:
    frame = task_frame(tasks)
    total = len(frame)
    done = int((frame["status"] == "Done").sum()) if total else 0
    now = pd.Timestamp(today or pd.Timestamp.now(tz="UTC").date(), tz="UTC")
    overdue = int(((frame["due_date"] < now) & frame["due_date"].notna() & (frame["status"] != "Done")).sum()) if total else 0
    completion_rate = round(done / total * 100, 1) if total else 0.0
    return {"total": total, "completed": done, "open": total - done, "overdue": overdue,
            "completion_rate": completion_rate,
            "by_status": frame["status"].value_counts().reindex(["To do", "In progress", "Done"], fill_value=0).to_dict(),
            "by_category": frame["category"].value_counts().sort_index().to_dict()}


def completion_trend(tasks: list[dict]) -> pd.Series:
    frame = task_frame(tasks)
    completed = frame.loc[frame["status"] == "Done", "completed_at"].dropna()
    if completed.empty:
        return pd.Series(dtype="int64", name="Completed tasks")
    trend = completed.dt.tz_convert(None).dt.normalize().value_counts().sort_index()
    trend.index.name = "Completion date"
    trend.name = "Completed tasks"
    return trend


def insight_messages(summary: dict) -> list[str]:
    if summary["total"] == 0:
        return ["Add a few tasks to unlock your productivity insights."]
    messages = [f"You have completed {summary['completion_rate']:.1f}% of your {summary['total']} tracked tasks."]
    if summary["overdue"]:
        messages.append(f"Review {summary['overdue']} overdue open task(s) and adjust priorities or due dates.")
    elif summary["open"]:
        messages.append("No open tasks are overdue. Keep momentum by working on your highest-priority task.")
    else:
        messages.append("All tracked tasks are complete. Celebrate the progress and plan your next goal.")
    if summary["by_category"]:
        category, count = max(summary["by_category"].items(), key=lambda item: (item[1], item[0]))
        messages.append(f"{category} is your most represented category ({count} task(s)).")
    return messages
