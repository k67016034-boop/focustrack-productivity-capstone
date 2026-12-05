# FocusTrack — Productivity Tracker

**Capstone project · Python · Streamlit · pandas · CSV**

FocusTrack is one runnable Python application for organizing tasks and learning from completion patterns. It includes a clean task workspace, durable CSV storage, search and filters, three visual summaries, data validation, and automated tests.

## Start the application

Python 3.10 or newer is required.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
streamlit run app.py
```

Open the local address printed by Streamlit. The included `data/tasks.csv` has twelve realistic sample records so the dashboard is useful on first launch. New edits are saved to that file. To keep the sample intact, set a separate path before launching:

```powershell
$env:PRODUCTIVITY_DATA_FILE = "data/tasks.local.csv"
streamlit run app.py
```

## Features

- Create, update, complete, reopen, and delete tasks.
- Search task titles, descriptions, and categories; filter by status or category.
- Track title, description, category, priority, lifecycle status, creation date, due date, and completion date.
- Keep records in a human-readable CSV file with atomic saves and validation when loading.
- View task totals, completed count, completion rate, overdue work, status distribution, category workload, and a daily completion trend.
- Receive concise insights about current progress and overdue tasks.
- Use the reusable task and analytics modules independently of the Streamlit interface.

## Task rules and storage design

| Field | Rule |
| --- | --- |
| Title | Required, trimmed, 1–120 characters |
| Description | Optional, maximum 1,000 characters |
| Category | Study, Work, Personal, Health, or Other |
| Priority | Low, Medium, or High |
| Status | To do, In progress, or Done |
| Due date | Optional, strict `YYYY-MM-DD` |
| ID / timestamps | App-generated ID, UTC ISO timestamps |

Each row is one task. Completion timestamps are added when a task becomes Done and cleared if it is reopened. Task IDs must be unique. Invalid fields and malformed CSV are reported with an actionable message. Saves use a temporary file in the same folder and replace the destination only after the full CSV is written.

## Verification

Run the standard-library test suite from the project root:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

The suite covers create/read/update/delete persistence, search and filters, status transitions, invalid and boundary values, malformed CSV, empty analytics, completion rates, and overdue counts.

## Sample analysis

The supplied sample has 12 tasks: 5 complete, 3 in progress, and 4 to do, for a 41.7% completion rate. On the report's reference date (5 December 2026), two open tasks are overdue. Study is the most represented category with five tasks. The completion chart shows recorded completions across 3–5 December. These are illustrative records, not claims about a real user's productivity.

## Project structure

```text
app.py                         Streamlit application
src/productivity_tracker/      Task manager, CSV storage, and analytics
tests/                         Automated unit and boundary tests
data/tasks.csv                 Editable sample records
reports/                       Short capstone report and chart exports
evidence/                      Analysis output trace
```

## Capstone rubric map

| Phase | Evidence in this project |
| --- | --- |
| 1. Design and planning | Data dictionary, category/priority/status rules, CSV schema, workflow, and report |
| 2. Implementation and storage | Streamlit task UI, reusable CRUD service, validated atomic CSV storage |
| 3. Analysis and visualization | pandas metrics, workload chart, status chart, completion trend, generated insights |
| 4. Testing and exceptions | Unit tests for normal, invalid, missing, and boundary cases; user-facing error handling |
| 5. Report and demonstration | This README, short report, sample data, chart evidence, and output trace |

## Limitations

The app is designed for one local user and one CSV file. It does not include accounts, shared editing, or cloud synchronization. Back up the CSV before making manual edits.
