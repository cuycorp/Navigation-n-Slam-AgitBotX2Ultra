# Documentation

Documents for the Navigation and SLAM internship homework (AgiBot X2 Ultra, AimDK v1.1.0).

```
docs/
├── README.md                      this index
├── assignment/                    what was asked
│   ├── Technical_homework_Navigation_SLAM_internship.pdf
│   └── resources.md               the brief's "Resources", with links, plus extra sources
├── part1-research/                Part 1: SLAM on the X2 (research)
│   ├── x2_part1_answers.pdf       answers to Q1–Q6, with figures
│   ├── aimdk_x2_sdk_overview.pdf  SDK modules, interfaces and gotchas
│   └── diagrams/
│       └── x2_pipeline.md         Q6 pipeline diagram (Mermaid)
├── part2-simulation/              Part 2: SLAM and navigation in simulation
│   ├── plan.md                    phases, tickets, repo layout, Docker setup
│   ├── stack_decisions.md         stack choice and technical decisions (+ PDF)
│   └── Part2_stack_decisions.pdf
├── code-guide/                    walkthrough of the pushed code (interview prep)
│   ├── code_walkthrough.pdf       bird's-eye view, modules, config files, Q&A
│   ├── code_guide.md              its source
│   ├── figs.py, figs/             the diagrams
│   └── print.css
├── X2Ultra/                       simulating the X2 Ultra (branch X2Ultra)
│   ├── X2_decisions.pdf           walking, Nav2 + slam_toolbox, SDK interfaces, OS
│   ├── x2_decisions.md            its source
│   ├── plan.md                    slices X0–X8, R0–R5; SDK (§3); sim to real (§4)
│   ├── learning_notes.md          time and problem log (P-X01 …)
│   ├── figs.py, figs/             the diagrams
│   └── print.css
├── review.md                      first setup step: structure + Docker (T1)
├── report/                        the deliverable
│   ├── report.md                  report skeleton, editable (from report_draft.pdf)
│   ├── report_draft.pdf           original export
│   ├── progress_notes.md          activity · time · blocker · solution
│   ├── solution.md                problem log
│   └── figures/                   screenshots for the report
└── notes/
    ├── learning_notes.md          own notes and open questions per task, editable
    ├── learning_notes.pdf         original export
    └── images/                    figures from the notes
```

## What each document is

| Document | Covers | Status |
|---|---|---|
| [Homework brief](assignment/Technical_homework_Navigation_SLAM_internship.pdf) | The full assignment | Reference |
| [Resources](assignment/resources.md) | Every source, with links | Part 2 sources still to add |
| [Part 1 answers](part1-research/x2_part1_answers.pdf) | Q1 sensors · Q2 frame tree · Q3 SDK interfaces · Q4 method · Q5 problems · Q6 pipeline | Complete draft |
| [SDK overview](part1-research/aimdk_x2_sdk_overview.pdf) | What the SDK offers, how each interface works, which SDK piece answers which question | Reference |
| [Code walkthrough](code-guide/code_walkthrough.pdf) | Index, what ROS 2 is, DDS middleware, minimum ROS 2 and what we add, run vs launch, how a node starts, bird's-eye view, folders and file types, Make → Compose → Dockerfile chain with layer sizes, every module with its config files, key code, interview Q&A (pushed code at `a8fb454`) | Complete |
| [X2 Ultra decisions](X2Ultra/X2_decisions.pdf) | Overview diagram (reused, changed, new), walking AI and walking policy, how the simulated X2 moves (4 options, weighted table), why Nav2 + slam_toolbox and what exactly is reused (programs and settings, not the map), AgiBot interfaces used and how, measuring nodes, Jazzy vs Humble, simulator under Humble, from simulation to the real robot | Draft for decision |
| [X2 Ultra plan](X2Ultra/plan.md) | Simulation slices X0–X8 (option A in Gazebo, ending with a real-robot rehearsal), real-robot slices R0–R5, where the SDK is integrated, sim-to-real differences, facts to check, risks | Not started |
| [X2 Ultra learning notes](X2Ultra/learning_notes.md) | Time per activity and problem log for the X2 extension | In progress: 20 problems, times to fill in; X0, X1 (2026-12-02) and X2 (2026-12-03) done; X3 done (2026-12-03) |
| [Pipeline diagram](part1-research/diagrams/x2_pipeline.md) | Part 1 Q6, as Mermaid (shows directly on GitHub) | Done |
| [Part 2 plan](part2-simulation/plan.md) | Slices by question: Q1.1–Q5.1, then delivery D.1 | Q1.1 implemented, test pending |
| [Report](report/report.md) | Final 2–3 page report | Empty tables, to fill |
| [Learning notes](notes/learning_notes.md) | Own notes, open questions (❓), tech stack draft, plan | In progress |

Edit the `.md` files. The `.pdf` files next to them are the original exports, kept for reference.

## Part 2 stack: decided on 2026-11-08

**ROS 2 Jazzy (Ubuntu 24.04, in Docker) + Gazebo Harmonic + TurtleBot3 Burger in the TurtleBot3 House world.** Why: [stack_decisions.md](part2-simulation/stack_decisions.md) ([PDF](part2-simulation/Part2_stack_decisions.pdf)). First setup step: [review.md](review.md). Problem log: [solution.md](report/solution.md). Progress notes: [progress_notes.md](report/progress_notes.md).

The earlier documents still disagree with this choice. They are kept as they were, for the record:

| Document | ROS 2 | Simulator | Robot |
|---|---|---|---|
| [Part 2 plan](part2-simulation/plan.md) | Humble (Ubuntu 22.04) | Gazebo Classic 11 (end of life) | TurtleBot3 Waffle |
| [SDK overview](part1-research/aimdk_x2_sdk_overview.pdf), p. 4–5 | Humble (Ubuntu 22.04) | Gazebo Fortress | TurtleBot 4 |
| [Learning notes](notes/learning_notes.pdf), p. 4 | Jazzy (Ubuntu 24.04) | Gazebo Harmonic | AgiBot X2 Ultra |
| [Report draft](report/report_draft.pdf), p. 4 | – | MuJoCo | AgiBot X2 Ultra (question) |

The robot itself runs ROS 2 Humble (Part 1 answers, p. 1). This laptop runs Ubuntu 25.10, so either distribution has to run in Docker.
