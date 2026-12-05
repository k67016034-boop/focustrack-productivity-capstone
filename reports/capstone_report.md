# FocusTrack Capstone Report

**Project:** Integrated Python Productivity Management System  
**Application:** FocusTrack  
**Reference dataset:** 12 sample tasks, 1–5 December 2026

## Problem and objective

Busy students and individuals often keep tasks in disconnected lists and have little feedback on how work is progressing. FocusTrack combines task capture, status tracking, and simple productivity analysis in one Python application. The intended outcome is a small, understandable tool that makes the next action visible and turns task records into useful summaries.

## Design and workflow

Users can add a task, assign a category and priority, optionally set a due date, update its details or status, search and filter the list, and remove tasks. Moving a task to Done records the completion time; reopening it clears that time. The application computes total, completed, open, overdue, and completion-rate measures, groups tasks by category and status, and charts completion counts by day.

Records use one CSV row per task. A generated ID ties updates to the correct record. Required enumerated values prevent inconsistent category, priority, and status labels. Dates use ISO formats. The storage layer validates every row and writes to a temporary file before replacing the saved CSV, reducing the chance of a partially written dataset.

## Implementation

The interface is built with Streamlit. Task lifecycle logic is isolated in `TaskManager`; validation and CSV persistence live in `TaskStore`; pandas-based metrics and trend data live in the analytics module. Matplotlib renders labeled status and completion charts, and Streamlit renders category workload. Separating these responsibilities keeps the core rules independently testable.

## Sample results and interpretation

The sample records contain 12 tasks: 5 Done, 3 In progress, and 4 To do. The overall completion rate is 41.7%. On the reference date of 5 December 2026, two open tasks are overdue. Study is the largest category (5 tasks). The daily trend records 1 completion on 3 December, 2 on 4 December, and 2 on 5 December.

These results demonstrate how the system summarizes a small dataset. They should not be interpreted as a performance judgment: tasks differ in size and difficulty, and the sample is fictional. A future version could track effort or estimate task size for more balanced comparisons.

## Testing and error handling

The included `unittest` suite checks persistent create/read/update/delete operations, case-insensitive search and filtering, completion timestamp transitions, invalid category/priority/date values, blank and overlong titles, exact accepted length boundaries, corrupted CSV headers, missing IDs, empty datasets, completion rates, and overdue calculations. The UI catches validation, storage, and missing-record errors and displays a readable message.

Run the tests from the project root with `PYTHONPATH=src python -m unittest discover -s tests -v`. The generated chart files and analysis trace in this project provide reviewable evidence for the included sample records.

## Conclusion

FocusTrack meets the project objective with a single integrated application, editable CSV data, reusable Python modules, pandas analysis, labeled visualizations, validation, and documented verification steps. The local, single-user storage model keeps setup accessible for a capstone demonstration while leaving clear room for future account or synchronization features.
