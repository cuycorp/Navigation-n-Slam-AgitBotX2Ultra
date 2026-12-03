---
name: slice
description: Implement one Part 2 slice (ticket) from docs/part2-simulation/plan.md, then stop with a manual test checklist for the user.
argument-hint: "[slice, e.g. Q1.2 or Q4.1; omit for the next one]"
disable-model-invocation: true
---

Implement slice $ARGUMENTS of `docs/part2-simulation/plan.md`. With no argument, take the first ticket whose checkboxes aren't ticked.

1. **Read the ticket**: Goal, Do, Done when, Leave out. Check that the previous slice is ticked as confirmed. If it isn't, ask before continuing.
2. **Check decisions**: if the slice would change the stack in `docs/part2-simulation/stack_decisions.md`, ask the user first.
3. **Implement the minimum** that meets "Done when". Follow `.claude/rules/tech-stack.md`: only the dependencies this slice needs, each justified in a comment.
4. **Check what you can yourself**, such as syntax, a build, or `docker compose config`. Don't claim a GUI or simulation result you couldn't observe.
5. **Log problems** met on the way in `docs/report/solution.md`.
6. **Stop and hand over** with:
   - **What changed**: the files, one line each.
   - **Manual test**: numbered steps, each with the exact command and the expected result.
   - **Done when**: the ticket's criterion, restated as a yes/no check.
   - **Sources used**, if any, tagged with the report question they support.
7. **Wait.** Don't start the next ticket, and don't tick checkboxes in `plan.md` until the user confirms the test passed.
