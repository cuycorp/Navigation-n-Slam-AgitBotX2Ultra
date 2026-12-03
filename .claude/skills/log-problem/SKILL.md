---
name: log-problem
description: Add or update an entry in docs/report/solution.md (problem met, cause, what was tried, solution, status). Use whenever an error, failed test, wrong assumption or blocker comes up during the project.
argument-hint: "[short description of the problem, or an ID like P-003 to update]"
---

Record this problem in `docs/report/solution.md`: $ARGUMENTS

- **New problem**: take the next ID (`P-001`, `P-002`, …), add a row to the index table, and add a section using the entry template at the bottom of the file.
- **Existing ID**: update that entry's cause, tried, solution and status, plus its index row. Keep the history: add to the entry, don't erase.
- Fill in only what is known. Leave unknown fields as `?`; never guess a cause.
- Quote exact error messages, commands and versions.
- Show the user the entry you wrote.
