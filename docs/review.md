# Review: first commit (stack setup and project structure)

**Note (later on 2026-11-08):** the plan is now organized by brief question, so ticket **T1** here is now slice **Q1.1**. The placeholders changed too: `safety_stop.py` was removed, and config and launch placeholders were added (see `part2-simulation/plan.md` §2).

**Status: approved and implemented on 2026-11-08; not committed yet.** Waiting for the T1 manual test (§6). One fix was made during implementation: the GPU group fallback (P-003), already reflected below.
Date: 2026-11-08. Based on [Part2_stack_decisions.pdf](part2-simulation/Part2_stack_decisions.pdf).

## 1. What this step does

**In short:** two commits. All of `docs/` stays local, so git only gets the runnable project.

1. **Commit 1** lays out the project tree with placeholder files, plus the root files that already exist (`COMMITS.md`, `README.md`, `.gitignore`).
2. **Commit 2** adds the Docker setup (`docker/Dockerfile`, `compose.yaml`, `Makefile`) for **ROS 2 Jazzy + Gazebo Harmonic + TurtleBot3 Burger in the House world**. That is ticket **T1**, and it gets committed only after your manual test passes.

Approving this review also confirms the stack from the PDF:

| Layer | Choice | Exact package (checked on the Jazzy apt mirror, 2026-11-08) |
|---|---|---|
| Base image | `ros:jazzy-ros-base` (Ubuntu 24.04) | `ros-jazzy-ros-base` 0.11.0 |
| Simulator | Gazebo Harmonic | `ros-jazzy-gz-sim-vendor` 0.0.13, `ros-jazzy-ros-gz-sim` 1.0.24 |
| Robot + world | TurtleBot3 Burger, House world | `ros-jazzy-turtlebot3-gazebo` 2.3.7 |

**Later slices add** slam_toolbox (T5), Nav2 (P0/T6), RViz2 (T3) and teleop (T2), each when its slice needs it, following the light-stack rule.

## 2. File tree: current state and after this step

`+` new · `~` changed · unmarked = already there, unchanged · 🔒 = ignored by git (stays on your laptop)

```
.
├── .gitignore                   ~  already has .claude/, .vscode/, docs/; + colcon output and Python caches
├── COMMITS.md
├── README.md                    ~  empty now → outline: requirements, install, run each task, 5 runs, versions
├── compose.yaml                 +  (commit 2)
├── Makefile                     +  (commit 2)
├── docker/
│   └── Dockerfile               +  (commit 2)
├── config/                      +  .gitkeep — view.rviz (T3), slam.yaml (T5), nav2.yaml + goals.yaml (T6)
├── launch/                      +  .gitkeep — our launch files, from T6
├── src/x2_nav/x2_nav/           +  Python nodes, one file per task (placeholders, one docstring line each)
│   ├── __init__.py
│   ├── square_driver.py            T2  first node: drive a square
│   ├── safety_stop.py              T4  sense → act: stop before a wall
│   ├── go_to.py                    T6  send a Nav2 goal by name
│   ├── ground_truth.py             T7  true pose from Gazebo
│   └── arrival_runs.py             T7  the 5 measured runs → CSV
├── maps/                        +  .gitkeep — saved map (T5)
├── results/                     +  .gitkeep — arrival CSV and plots (T7)
├── .vscode/                     🔒 progress-note form
├── .claude/                     🔒 Claude Code setup
└── docs/                        🔒 all working documents, local only
    ├── README.md                ~  stack decision marked as decided; new documents indexed
    ├── review.md                   this file
    ├── assignment/
    │   ├── Technical_homework_Navigation_SLAM_internship.pdf
    │   └── resources.md
    ├── notes/
    │   ├── learning_notes.md  learning_notes.pdf
    │   └── images/ (3 figures)
    ├── part1-research/
    │   ├── x2_part1_answers.pdf  aimdk_x2_sdk_overview.pdf
    │   └── diagrams/x2_pipeline.md
    ├── part2-simulation/
    │   ├── plan.md              ~  note at the top: stack changed, see stack_decisions.md
    │   ├── stack_decisions.md
    │   └── Part2_stack_decisions.pdf
    └── report/
        ├── report.md  report_draft.pdf
        ├── progress_notes.md
        ├── solution.md          ~  P-002 status updated
        └── figures/             +  folder for the map, navigation screenshot, obstacle
```

**What git will contain after commit 1:**
- `.gitignore`, `COMMITS.md`, `README.md`;
- the `config/`, `launch/`, `maps/` and `results/` folders (each with a `.gitkeep`);
- the `src/x2_nav/x2_nav/` placeholders.

**Left out on purpose:**
- **`worlds/`:** the House world ships inside `turtlebot3_gazebo`, so there's nothing to store.
- **`src/x2_nav/package.xml` and `setup.py`:** they get created in T2, when the first node is written. An empty `package.xml` would break `colcon build`. Without one, colcon simply ignores the folder.
- **X2 / MuJoCo files (plan Phase 2):** optional extra, not part of the core.

## 3. File drafts (commit 2)

### `docker/Dockerfile`

```dockerfile
# ROS 2 Jazzy on Ubuntu 24.04. ros-base already includes robot_state_publisher, TF and rosbag2.
FROM ros:jazzy-ros-base
ENV DEBIAN_FRONTEND=noninteractive

# T1: robot + world + simulator. turtlebot3_gazebo pulls in ros_gz (bridge, sim) and Gazebo Harmonic (gz_*_vendor).
# libgl1-mesa-dri: GPU driver (Intel/AMD) so Gazebo renders through /dev/dri.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-turtlebot3-gazebo \
      libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

# Run as the host user, so files written into the repo (maps, results, build) aren't owned by root.
# The base image already has the user "ubuntu" (UID/GID 1000); make passes your real IDs.
ARG USER_UID=1000
ARG USER_GID=1000
RUN if [ "$USER_GID" != "1000" ]; then groupmod -g "$USER_GID" ubuntu; fi \
 && if [ "$USER_UID" != "1000" ]; then usermod -u "$USER_UID" ubuntu; fi

ENV TURTLEBOT3_MODEL=burger
RUN echo 'source /opt/ros/jazzy/setup.bash' >> /home/ubuntu/.bashrc \
 && echo '[ -f /ws/install/setup.bash ] && source /ws/install/setup.bash' >> /home/ubuntu/.bashrc
USER ubuntu
WORKDIR /ws
```

### `compose.yaml`

```yaml
name: x2nav

services:
  dev:
    build:
      context: .
      dockerfile: docker/Dockerfile
      args:
        USER_UID: ${USER_UID:-1000}
        USER_GID: ${USER_GID:-1000}
    image: x2nav:jazzy
    network_mode: host                  # ROS 2 discovery works as on the host
    ipc: host                           # DDS shared-memory transport
    environment:
      - DISPLAY=${DISPLAY:-:0}          # windows (Gazebo, later RViz) on your screen
      - QT_X11_NO_MITSHM=1
      - ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST   # keep ROS traffic off the office Wi-Fi
    group_add:                          # non-root access to the GPU device files
      - ${VIDEO_GID:-44}
      - ${RENDER_GID:-1000}             # no "render" group on the host: your own group (harmless)
    devices:
      - /dev/dri:/dev/dri               # GPU (Intel UHD 620), verified in P-001
    volumes:
      - /tmp/.X11-unix:/tmp/.X11-unix:rw
      - ./:/ws:rw                       # the repo is the ROS 2 workspace
    working_dir: /ws
    command: sleep infinity             # long-running; every step runs in it via make
```

### `Makefile`

```make
# Each README step is a make target. `make help` lists them.
DC := docker compose

# Host IDs passed to Docker: files stay yours; the GPU is reachable without root.
export USER_UID   := $(shell id -u)
export USER_GID   := $(shell id -g)
export VIDEO_GID  := $(or $(shell getent group video  | cut -d: -f3),44)
# No "render" group (older systems): fall back to your own group, so the two entries never clash.
export RENDER_GID := $(or $(shell getent group render | cut -d: -f3),$(USER_GID))

# Run a command inside the container, with ROS 2 and our workspace (once built) sourced.
ROS = $(DC) exec dev bash -c 'source /opt/ros/jazzy/setup.bash; \
      [ -f install/setup.bash ] && source install/setup.bash; $(1)'

.PHONY: help build up down shell versions sim
help:      ## list the targets
	@grep -E '^[a-z-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'
build:     ## build the Docker image and print its size
	$(DC) build
	docker images x2nav:jazzy
up:        ## start the container and allow its windows on your screen
	xhost +local:docker
	$(DC) up -d
down:      ## stop the container
	$(DC) down
shell:     ## open a shell inside the container
	$(DC) exec dev bash
versions:  ## print the exact versions for the README
	@echo "Host: $$(lsb_release -ds) · $$(docker --version)"
	@$(call ROS,. /etc/os-release; echo "Container: $$PRETTY_NAME · ROS 2 $$ROS_DISTRO"; \
	  gz sim --version | head -1; dpkg-query -W ros-jazzy-turtlebot3-gazebo ros-jazzy-ros-gz-sim)
sim:       ## T1: TurtleBot3 Burger in the House world (Gazebo window)
	$(call ROS,ros2 launch turtlebot3_gazebo turtlebot3_house.launch.py)
```

### `.gitignore` after this step

```
# Claude Code environment (local only, never committed)
.claude/
CLAUDE.md
CLAUDE.local.md
.mcp.json

# Personal editor setup (progress-note form)
.vscode/

# Working documents (local only for now). The report must be committed before hand-in.
docs/

# colcon build output (T2 onward)            ← added
build/
install/
log/
# Python caches                              ← added
__pycache__/
*.pyc
```

### `README.md` outline (headings only, filled slice by slice)

`Requirements` · `Install` · `Run each task (2.1–2.5)` · `Reproduce the 5 arrival runs` · `Exact versions` · `Repository layout`

## 4. Choices for you to approve

| # | Choice | My recommendation | Alternative |
|---|---|---|---|
| 1 | Container user | **Your host user** (UID 1000), so maps and CSVs in the repo stay yours | Root: simpler, but every saved map is owned by root, and you'd need `sudo` to delete it |
| 2 | Package scope | **T1 only** (`turtlebot3_gazebo` + GPU driver) | Install Nav2 and slam_toolbox now: faster later, but against the light-stack rule |
| 3 | Gazebo window | **On in T1**: the stock House launch always opens it, and you need to see the robot | Headless server + RViz: saves RAM, but needs our own launch file. Revisit only if the T1 RAM measurement is bad |
| 4 | Commits | **Two:** structure first (it marks the start of the 12 h clock), Docker after the T1 test passes | One single commit, as you first suggested. COMMITS.md asks for one concern per commit |
| 5 | Report at hand-in | **Decide later, but don't forget it.** The brief requires the report in the repo. Two ways: replace `docs/` with `docs/*` plus `!docs/report/` in `.gitignore`, or copy the final report to the root | Keep everything local: the hand-in would be incomplete |

`review.md` sits in `docs/`, so it's ignored automatically.

## 5. Commit messages (COMMITS.md, no co-author)

```
chore: start test with project structure

- Folder layout for Part 2 with one placeholder per task (T2–T7)
- README outline and commit conventions
- Ignore working documents, editor setup and build output
```

```
feat: add Docker setup for ROS 2 Jazzy and Gazebo Harmonic (T1)

- Dockerfile on ros:jazzy-ros-base with turtlebot3_gazebo only
- compose.yaml with GPU, X11 and host user; Makefile targets build/up/sim/versions
- Image size: <filled in from the test>
```

## 6. Manual test after implementation (T1)

| # | Run | You should see | Maps to T1 "Done when" |
|---|---|---|---|
| 1 | `make build` | Build finishes; the last line shows the `x2nav:jazzy` image and its size | Setup reproducible |
| 2 | `make up` | `docker compose ps` shows `dev` running | – |
| 3 | `make versions` | Ubuntu 24.04, ROS 2 jazzy, Gazebo Sim 8.x, turtlebot3_gazebo 2.3.7 | "README lists the versions" |
| 4 | `make sim` | A Gazebo window with the house and the Burger. **The first launch downloads "Ground Plane" and "Sun" from Gazebo Fuel**, so it needs internet | "`make sim` shows the robot in the office-like world" |
| 5 | Second terminal: `make shell`, then `ros2 topic hz /scan` | About 10 Hz; `ros2 topic list` shows `/scan`, `/odom`, `/tf`, `/cmd_vel` | Sensor data reaches ROS |
| 6 | `docker stats --no-stream` and the real-time factor (bottom right of Gazebo) | Note RAM in use and RTF (close to 1.0 is good) | Measurement for the report |
| 7 | In the shell: `touch /ws/results/x && ls -l results/x && rm results/x` | Owner is `francesca`, not `root` | Choice 1 works |

If a step fails: I fix it, log it in `docs/report/solution.md`, and we test again before commit 2.

## 7. Risks I can't check before running

- **Gazebo window under Wayland:** the window goes through XWayland (`DISPLAY=:0`), which P-001 verified for OpenGL but not for Gazebo itself.
- **`gz sim --version`:** may print more than one line. Only the `versions` output format is affected.
- **RAM:** with the browser and VS Code open, only 3.2 GiB was free. If Gazebo struggles, close apps first, then consider choice 3 (headless).
- **Hand-in:** with `docs/` ignored, the GitHub repo has no report until choice 5 is applied.

## 8. Sources

- [Jazzy apt index](http://packages.ros.org/ros2/ubuntu/dists/noble/main/binary-amd64/): package versions and the dependencies of `turtlebot3_gazebo`.
- [turtlebot3_simulations (jazzy)](https://github.com/ROBOTIS-GIT/turtlebot3_simulations/tree/jazzy): `turtlebot3_house.launch.py` (spawn at x −2.0, y −0.5; always starts the Gazebo window), and the `turtlebot3_house.world` Fuel URIs.
- Claude (Anthropic): file drafts, recommendations and the test plan.
