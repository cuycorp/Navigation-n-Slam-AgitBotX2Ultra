# Navigation and SLAM internship homework (AgiBot X2 Ultra)

Technical homework for Botifull: research SLAM on the AgiBot X2 Ultra (Part 1), then build SLAM and navigation in a ROS 2 simulation (Part 2). The reviewers clone the repo and follow the README step by step, so everything must run from a fresh install.

## Key files

- Assignment: `docs/assignment/Technical_homework_Navigation_SLAM_internship.pdf` (budget 10–12 h, hard stop at 15 h)
- Sources: `docs/assignment/resources.md`
- Part 2 plan, slices by brief question (Q1.1 … Q5.1, then D.1): `docs/part2-simulation/plan.md`
- Part 2 stack decisions: `docs/part2-simulation/stack_decisions.md` (+ `Part2_stack_decisions.pdf`)
- Progress notes (activity, time, blocker, solution): `docs/report/progress_notes.md`
- Report (2–3 pages when exported): `docs/report/report.md`
- Problem and solution log: `docs/report/solution.md`
- Index of all documents: `docs/README.md`
- `docs/` and `.claude/` are committed (since 2026-12-03), except the files listed in `.gitignore` (the brief's PDF, unrelated documents, `settings.local.json`).

## Environment

- The host runs Ubuntu 25.10, which has no ROS 2 packages, so ROS 2 runs in Docker. GPU passthrough with `/dev/dri` is verified (Intel UHD 620, OpenGL 4.6).
- The laptop is an i7-8565U with 14 GiB RAM and no NVIDIA GPU, which is another reason to keep the stack light.
- Stack decided on 2026-11-08: ROS 2 Jazzy (in Docker) + Gazebo Harmonic + TurtleBot3 Burger in the TurtleBot3 House world, slam_toolbox, Nav2 (AMCL + RPP). Run everything through `make` (`make help`).

## How we work

The rules in `.claude/rules/` always apply. Skills: `/slice`, `/log-problem`, `/report-section`. Agents: `report-reviewer`, `dependency-auditor`.
