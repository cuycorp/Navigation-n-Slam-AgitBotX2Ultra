---
name: report-section
description: Write or revise one question of docs/report/report.md, top-down and ending with its Resources list.
argument-hint: "[question, e.g. P1-Q3 or P2-Q4]"
disable-model-invocation: true
---

Write or revise report question $ARGUMENTS in `docs/report/report.md`.

1. **Gather material**:
   - the matching section of `docs/notes/learning_notes.md`;
   - `docs/part1-research/` (Part 1) or the Part 2 results and `docs/report/solution.md` (Part 2);
   - the relevant docs. Note every source used.
2. **Keep the author's own notes and decisions.** Fill the existing tables and placeholders; don't replace them with a different structure.
3. **Write top-down**, following `.claude/rules/report-writing.md`:
   1. direct answer;
   2. details and subtopics;
   3. only the necessary examples;
   4. complete answer.
4. **End with `**Resources**`**: every source behind content that isn't the author's own reasoning, Claude included. Add new ones to `docs/assignment/resources.md`.
5. **Watch the length.** The whole report must stay within 2–3 pages, so tell the user roughly how much space this question now takes.
6. **No invented data.** Use `TODO` until a result exists.
