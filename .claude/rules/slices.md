# Implement Part 2 in slices, verified one at a time

Source of truth: the slices in `docs/part2-simulation/plan.md`, numbered by the brief's Part 2 question (Q1.1, Q1.2, Q2.1, … Q5.1, then D.1), in order.

1. **One slice per step.** Implement only the current ticket. Don't start the next one.
2. **Stop with a manual test.** After implementing, give the user a short checklist:
   - the exact commands to run;
   - what they should see (window, topic, value, file);
   - how it maps to the ticket's **"Done when"**.
3. **Wait for confirmation.** Continue only after the user says the slice works. If a test fails, fix the slice and log the problem in `docs/report/solution.md`.
4. **Mark progress after confirmation only.** Tick the ticket's checkboxes in `plan.md` only once the user has confirmed.
5. **Write the slice's README section** in the root `README.md`: the commands to run it and what to expect. It's part of every slice's "Done when", even if the ticket doesn't list it.
6. **Stay inside the slice.** Respect each ticket's **"Leave out"**.
7. **Check decisions first.** If a slice would conflict with `docs/part2-simulation/stack_decisions.md`, ask the user before changing the stack.
