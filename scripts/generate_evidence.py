"""Regenerate chart and text evidence from the sample CSV."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

from productivity_tracker.analytics import completion_trend, insight_messages, productivity_summary
from productivity_tracker.storage import TaskStore

ROOT = Path(__file__).resolve().parents[1]
tasks = TaskStore(ROOT / "data" / "tasks.csv").load()
summary = productivity_summary(tasks, today=pd.Timestamp("2026-12-05").date())
reports = ROOT / "reports"
evidence = ROOT / "evidence"
reports.mkdir(exist_ok=True)
evidence.mkdir(exist_ok=True)

status = pd.Series(summary["by_status"], name="Tasks")
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(status.index, status.values, color=["#94a3b8", "#f59e0b", "#22c55e"])
ax.bar_label(bars, padding=4)
ax.set(title="Task distribution by status", xlabel="Task status", ylabel="Number of tasks")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(reports / "tasks_by_status.png", dpi=160)
plt.close(fig)

trend = completion_trend(tasks)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(trend.index, trend.values, marker="o", linewidth=2.5, color="#2563eb")
ax.set(title="Daily task completion trend", xlabel="Completion date", ylabel="Tasks completed")
ax.set_ylim(bottom=0)
ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.tick_params(axis="x", rotation=25)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(reports / "completion_trend.png", dpi=160)
plt.close(fig)

categories = pd.Series(summary["by_category"], name="Tasks").sort_values()
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(categories.index, categories.values, color="#4f7ee8")
ax.bar_label(bars, padding=4)
ax.set(title="Task workload by category", xlabel="Number of tasks", ylabel="Category")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(reports / "category_workload.png", dpi=160)
plt.close(fig)

lines = ["FocusTrack sample analysis — reference date 2026-12-05", f"Tasks tracked: {summary['total']}",
         f"Completed: {summary['completed']}", f"Open: {summary['open']}", f"Completion rate: {summary['completion_rate']:.1f}%",
         f"Overdue open tasks: {summary['overdue']}", "By status: " + ", ".join(f"{name}={count}" for name, count in summary["by_status"].items()),
         "By category: " + ", ".join(f"{name}={count}" for name, count in sorted(summary["by_category"].items())),
         "Insights:", *(f"- {message}" for message in insight_messages(summary))]
(evidence / "analysis_output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Generated 3 chart files and evidence/analysis_output.txt")
