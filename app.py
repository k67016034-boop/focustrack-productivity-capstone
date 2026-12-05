"""Streamlit interface for the Productivity Tracker capstone."""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import streamlit as st

from productivity_tracker.analytics import completion_trend, insight_messages, productivity_summary
from productivity_tracker.manager import TaskManager
from productivity_tracker.storage import CATEGORIES, PRIORITIES, STATUSES, TaskStore, ValidationError

ROOT = Path(__file__).resolve().parent
DATA_PATH = Path(os.environ.get("PRODUCTIVITY_DATA_FILE", ROOT / "data" / "tasks.csv"))

st.set_page_config(page_title="FocusTrack | Productivity Tracker", page_icon="🎯", layout="wide")

@st.cache_resource
def manager_for(path: str) -> TaskManager:
    return TaskManager(TaskStore(path))

manager = manager_for(str(DATA_PATH))

def show_error(action):
    try:
        return action()
    except (ValidationError, OSError, KeyError) as exc:
        st.error(str(exc))
        return None

st.title("🎯 FocusTrack")
st.caption("A calm workspace for planning tasks and learning from your progress.")
tasks = manager.list_tasks()
summary = productivity_summary(tasks)

metric_cols = st.columns(4)
metric_cols[0].metric("Tasks tracked", summary["total"])
metric_cols[1].metric("Completed", summary["completed"])
metric_cols[2].metric("Completion rate", f"{summary['completion_rate']:.1f}%")
metric_cols[3].metric("Overdue", summary["overdue"], delta="Needs review" if summary["overdue"] else "On track", delta_color="inverse")

with st.sidebar:
    st.header("Add a task")
    with st.form("add_task", clear_on_submit=True):
        title = st.text_input("Task title", max_chars=120, placeholder="e.g. Review project notes")
        description = st.text_area("Description", max_chars=1000, placeholder="Optional details")
        category = st.selectbox("Category", CATEGORIES)
        priority = st.selectbox("Priority", PRIORITIES, index=1)
        due_date = st.date_input("Due date (optional)", value=None)
        submitted = st.form_submit_button("Add task", type="primary", use_container_width=True)
        if submitted:
            result = show_error(lambda: manager.add({"title": title, "description": description, "category": category,
                                                    "priority": priority, "status": "To do",
                                                    "due_date": due_date.isoformat() if due_date else ""}))
            if result:
                st.success(f"Added “{result['title']}”.")
                st.rerun()
    st.divider()
    st.caption(f"CSV storage: `{DATA_PATH}`")

tab_tasks, tab_insights = st.tabs(["Tasks", "Insights"])

with tab_tasks:
    st.subheader("Your task list")
    filter_cols = st.columns([2, 1, 1])
    query = filter_cols[0].text_input("Search", placeholder="Title, details, or category")
    status_filter = filter_cols[1].selectbox("Status", ["All", *STATUSES])
    category_filter = filter_cols[2].selectbox("Category", ["All", *CATEGORIES])
    visible = manager.search(query, status=status_filter, category=category_filter)
    if visible:
        table = pd.DataFrame(visible)[["title", "category", "priority", "status", "due_date"]].rename(
            columns={"title": "Task", "category": "Category", "priority": "Priority", "status": "Status", "due_date": "Due date"})
        st.dataframe(table, hide_index=True, use_container_width=True)
    else:
        st.info("No tasks match these filters. Add a task or adjust your search.")

    if tasks:
        st.markdown("#### Update or remove a task")
        task_by_label = {f"{t['title']} · {t['status']} · {t['id']}": t for t in tasks}
        selected_label = st.selectbox("Choose task", list(task_by_label))
        selected = task_by_label[selected_label]
        left, right = st.columns([3, 1])
        with left:
            with st.form("update_task"):
                c1, c2 = st.columns(2)
                edit_title = c1.text_input("Title", value=selected["title"], max_chars=120)
                edit_category = c2.selectbox("Category", CATEGORIES, index=CATEGORIES.index(selected["category"]))
                edit_description = st.text_area("Description", value=selected["description"], max_chars=1000)
                c3, c4, c5 = st.columns(3)
                edit_priority = c3.selectbox("Priority", PRIORITIES, index=PRIORITIES.index(selected["priority"]))
                edit_status = c4.selectbox("Status", STATUSES, index=STATUSES.index(selected["status"]))
                edit_due = c5.text_input("Due date (YYYY-MM-DD)", value=selected["due_date"], placeholder="Optional")
                if st.form_submit_button("Save changes"):
                    changed = show_error(lambda: manager.update(selected["id"], {"title": edit_title, "description": edit_description,
                        "category": edit_category, "priority": edit_priority, "status": edit_status, "due_date": edit_due}))
                    if changed:
                        st.success("Task updated.")
                        st.rerun()
        with right:
            st.write(" ")
            st.write(" ")
            st.write(" ")
            st.write(" ")
            if st.button("Delete selected task", type="secondary"):
                deleted = show_error(lambda: manager.delete(selected["id"]))
                if deleted:
                    st.success(f"Deleted “{deleted['title']}”.")
                    st.rerun()

with tab_insights:
    st.subheader("Productivity insights")
    for message in insight_messages(summary):
        st.info(message)
    if not tasks:
        st.info("Add tasks to see category and completion charts.")
    else:
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.markdown("#### Tasks by status")
            status_data = pd.Series(summary["by_status"], name="Tasks")
            fig, ax = plt.subplots(figsize=(6, 3.5))
            bars = ax.bar(status_data.index, status_data.values, color=["#94a3b8", "#f59e0b", "#22c55e"])
            ax.set_ylabel("Number of tasks")
            ax.set_xlabel("Task status")
            ax.set_title("Task distribution by status")
            ax.bar_label(bars, padding=3)
            ax.spines[["top", "right"]].set_visible(False)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        with chart_right:
            st.markdown("#### Completed tasks over time")
            trend = completion_trend(tasks)
            fig, ax = plt.subplots(figsize=(6, 3.5))
            if trend.empty:
                ax.text(.5, .5, "No completed tasks yet", ha="center", va="center", transform=ax.transAxes)
                ax.set_axis_off()
            else:
                ax.plot(trend.index, trend.values, marker="o", linewidth=2, color="#2563eb")
                ax.set_ylabel("Tasks completed")
                ax.set_xlabel("Completion date")
                ax.set_title("Daily completion trend")
                ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
                ax.tick_params(axis="x", rotation=30)
                ax.spines[["top", "right"]].set_visible(False)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        category_counts = pd.Series(summary["by_category"], name="Tasks").sort_values(ascending=False)
        st.markdown("#### Category workload")
        st.bar_chart(category_counts, horizontal=True, x_label="Number of tasks", y_label="Category")

st.divider()
st.caption("FocusTrack · Python + Streamlit + pandas · Your CSV remains on this device.")
