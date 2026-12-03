# Part 2 plan: SLAM and navigation in simulation, by question

Source of the decisions: [Part2_stack_decisions.pdf](Part2_stack_decisions.pdf) ([Markdown](stack_decisions.md)). This plan replaced the earlier ticket plan (P0, T1–T11, Humble + Gazebo Classic) on 2026-11-08.

**Stack:** ROS 2 **Jazzy** (Ubuntu 24.04, in Docker) · Gazebo **Harmonic** · **TurtleBot3 Burger** · **TurtleBot3 House** world · **slam_toolbox** · **Nav2** (AMCL + NavFn + Regulated Pure Pursuit).

**How we work:**
- **One slice at a time.** A slice is one numbered step, for example Q2.1. Each ends with a manual test, and its boxes get ticked only after you confirm it works.
- **Packages:** each slice adds only the packages it needs. Each one gets a comment in the Dockerfile.
- **README:** every slice's "Done when" includes writing its README section (the commands to run it and what to expect). The reviewers follow the README step by step.
- **Problems** go in [solution.md](../report/solution.md); **time** goes in [progress_notes.md](../report/progress_notes.md).
- **Core first:** Q1 to Q5, then delivery. Extras are listed in §5 and are only done if time remains.

## 1. Overview

| Question (brief) | Slices | Make targets | Evidence for the report | Estimate |
|---|---|---|---|---|
| **Q1 Setup** | Q1.1 Docker + simulator · Q1.2 drive and see | `build up down clean log shell versions sim` · `teleop rviz ws square` | Why this robot and world (3 lines), exact versions | 1.5 h |
| **Q2 Mapping** | Q2.1 build and save the map | `mapping save-map` | The map, plus a quality comment: good / wrong / why | 1.5 h |
| **Q3 Navigation** | Q3.1 Nav2 on the saved map · Q3.2 scripted goal | `nav go` | One navigation screenshot, the role of each component | 2 h |
| **Q4 Precise arrival** | Q4.1 ground truth · Q4.2 5 runs, baseline · Q4.3 tuning | `runs` | Error table (5 runs), how it was measured, what changed | 2.5 h |
| **Q5 Obstacle** | Q5.1 obstacle on the path | `obstacle clear-obstacle` | Screenshots before and after, what the robot does and why | 0.5 h |
| **Delivery** | D.1 README, report, fresh-clone test | – | Report, README, learning notes with time per part | 1.5 h |
| | | | **Total for Part 2** | **9.5 h** |

The brief's budget is 10–12 h for everything, with a hard stop at 15 h. Compare the actual time in `progress_notes.md` after each question.

## 2. Repository layout

The file names are final. Placeholders already exist, and each slice fills the files that carry its number.

```
.
├── Makefile  compose.yaml  docker/Dockerfile    Q1.1  (targets added by each slice)
├── config/
│   ├── view.rviz            Q1.2  RViz view: robot, TF, scan, odometry (Q2/Q3 add map, costmaps, path)
│   ├── slam.yaml            Q2.1  slam_toolbox parameters
│   ├── mapping.rviz         Q2.1  RViz view for mapping: map, scan, robot (fixed frame map)
│   ├── nav2.yaml            Q3.1  Nav2 parameters (tuned in Q4.3)
│   ├── goals.yaml           Q3.1  named poses: reception, meeting_room
│   └── obstacle_box.sdf     Q5.1  the box placed on the path
├── worlds/
│   └── house.world          Q1.1  copy of the TurtleBot3 House world with a 4 ms physics step (P-007)
├── launch/
│   ├── sim.launch.py        Q1.1  Gazebo (our world) + Burger + bridge; gui:=false without the window
│   ├── mapping.launch.py    Q2.1  sim.launch.py + slam_toolbox + RViz
│   └── navigation.launch.py Q3.1  sim.launch.py + Nav2 (saved map) + RViz (+ ground-truth bridge in Q4.1)
├── src/x2_nav/              ament_python package; package.xml + setup.py created in Q1.2
│   └── x2_nav/
│       ├── square_driver.py Q1.2  first node: drive a square on /cmd_vel
│       ├── auto_map.py      Q2.1  drives the mapping route (config/map_route.yaml)
│       ├── go_to.py         Q3.2  send the robot to a named goal
│       ├── ground_truth.py  Q4.1  true pose from Gazebo, in the map frame (measuring only)
│       └── arrival_runs.py  Q4.2  the 5 runs → results/*.csv
├── maps/                    Q2.1  house.pgm, house.yaml, house.posegraph, house.data
├── results/                 Q4    arrival_baseline.csv, arrival_tuned.csv
└── docs/                    local only (ignored by git); the report gets published in D.1
```

## 3. Facts the slices rely on (checked on 2026-11-08)

| Fact | Value | Where it was checked |
|---|---|---|
| Robot frames | `odom → base_footprint` (diff-drive plugin), `base_scan` about 0.17 m above the floor | `turtlebot3_burger/model.sdf` (jazzy) |
| LiDAR | 360°, **5 Hz** (simulation time) in the installed apt 2.3.7 (the GitHub branch says 10 Hz), 360 samples, **0.12–3.5 m**, noise σ = 0.01 m | installed `model.sdf`, in the container (P-007) |
| Physics | Stock world: 1 ms step, real-time factor 0.10–0.15. **Our `worlds/house.world`: 4 ms step**, real-time factor **0.98 without the window** (`/scan` 4.83 Hz); **0.39–0.64 with it** (`/scan` 2.2 Hz). Use `GUI=0` for mapping and the runs | measured (P-007) |
| Spawn pose in the world | x = −2.0, y = −0.5 (stock launch defaults, kept in `sim.launch.py`) | `turtlebot3_house.launch.py` |
| Gazebo world name | `default` | `turtlebot3_house.world`, in the container |
| Gazebo topics | `/world/default/dynamic_pose/info`, `/world/default/pose/info`, `/clock` | `gz topic -l`, in the container |
| Gazebo services | `/world/default/create`, `/remove`, `/set_pose` | `gz service -l`, in the container |
| Bridge | `gz.msgs.Pose_V ↔ tf2_msgs/msg/TFMessage` supported | `libros_gz_bridge.so`, in the container |
| ROS service types | `ros_gz_interfaces/srv/SpawnEntity`, `DeleteEntity`, `SetEntityPose` | `ros2 interface list`, in the container |
| Nav2 Jazzy defaults | MPPI controller, goal checker 0.25 m / 0.25 rad (`stateful`), AMCL `update_min_d` 0.25 / `update_min_a` 0.2, `robot_radius` 0.22 | `nav2_params.yaml` (jazzy) |
| Measured (Q1.1) | Image 2.47 GB. Stock world with the window: 1.8 GiB RAM, 390 % CPU. Our world without the window: 0.8 GiB RAM, 117 % CPU, `/scan` 4.87 Hz | `make build`, `make log`, `ros2 topic hz` |

## 4. Slices

Format: **Goal** · **Packages added** · **Do** · **Done when** · **Leave out** · **For the report**.

### Q1 · Setup (brief task 2.1)


#### Q1.1 · Docker and the simulator — ✅ confirmed on 2026-11-08
- [x] **Goal.** One command starts the Burger in the House world, and the versions are known.
- [x] **Packages added.** `ros:jazzy-ros-base`, `ros-jazzy-turtlebot3-gazebo`, `libgl1-mesa-dri`.
- [x] **Do.** `make build up`, `make versions`, `make sim` (and `make sim GUI=0`), `make log`. Added during the test: `worlds/house.world` + `launch/sim.launch.py` (4 ms step, P-007), `make stop` (P-005), `init: true` in `compose.yaml`.
- [x] **Done when.**
  - The Gazebo window shows the house and the Burger.
  - `ros2 topic hz /scan` shows about **5 Hz × the real-time factor** (wall clock), with regular gaps.
  - The README has the `make versions` output.
  - Image size, RAM, CPU and the real-time factor are noted.
- **Leave out.** The `libqt5svg5` package (P-004, cosmetic). Other physics changes beyond the step size.
- **For the report.** Three lines on why this robot and world; the versions table.

#### Q1.2 · Drive and see: teleop, RViz, first node — ✅ confirmed on 2026-11-09
Findings:
- `/cmd_vel` is **TwistStamped** (bridge file).
- The robot keeps its last command until it gets a new one (P-009).
- The image grew 2.47 → 2.52 GB.
- The default spawn (−2.0, −0.5) has an obstacle 0.23 m to the left, so the square runs from **(2.0, −2.0)**, 1.7 m clear all around (`make sim X=2.0 Y=-2.0`).
- Claude's headless run: true gap 0.9 cm / 1.0°, odometry gap 0.7 cm / 0.1°.
- User's run (2026-11-09): odometry end (0.003, −0.006, 0.1°); Gazebo end (2.00, −2.01, 0.02 rad). Same as the headless run, because the simulation is deterministic. Wall-clock time 142 s for 53 s of simulation with the window open.
- `command_at` written by Claude at the user's request.
- [x] **Goal.** Drive the robot, see what it senses, and write a first node.
- [x] **Packages added.** `ros-jazzy-teleop-twist-keyboard`, `ros-jazzy-rviz2`.
- [x] **Do.**
  1. **First:** run `ros2 topic info /cmd_vel` to check the message type (`Twist` or `TwistStamped`) before publishing.
  2. `make teleop`.
  3. Create `config/view.rviz` (RobotModel, TF, LaserScan, Odometry) and add `make rviz`.
  4. Create `src/x2_nav` as an `ament_python` package. Add `make ws` (`colcon build`).
  5. **You write** `square_driver.py`: drive 1 m forward and turn 90°, four times. Add `make square`.
- [x] **Done when.**
  - The scan stays aligned with the walls in RViz while driving.
  - The square driver ends near its start; note how far off it is (odometry drift, useful for Q4).
- **Leave out.** Closed-loop control. A safety-stop node: Nav2's `collision_monitor` covers that, and it's explained in Q5.

### Q2 · Mapping (brief task 2.2)

#### Q2.1 · Build and save the map — ✅ confirmed on 2026-11-12 (route D.1, final map = run 1, P-015)
Findings:
- Image 2.52 → 3.1 GB (P-010).
- `config/slam.yaml` differs from the defaults only in `max_laser_range: 3.5` and `use_sim_time: true`.
- Added `config/mapping.rviz` (fixed frame `map`), since `view.rviz` must keep working without SLAM.
- Headless test from open floor: `map → odom` correction 1 cm / 0.2°. A collision distorts the map (P-011).
- Beams that hit nothing within 3.5 m leave cells unknown.
- **Automated at the user's request (2026-11-09):** `auto_map` (`make auto-map`) drives `config/map_route.yaml` (25 waypoints from the floor plan) instead of teleop. Closed loop on odometry, LiDAR safety stop at 0.2 m.
- **Map saved by Claude's headless run** (`maps/house.*`, 500 s, no safety stops), 297 × 184 cells (14.9 × 9.2 m). Compared with the world file's walls: median 0.6 cm, 91.6 % of wall cells within 10 cm, 95th percentile 14.4 cm (the check excludes cells near furniture). Final `map → odom` correction 12.8 cm and 0.77°.
- **Remapped 2026-11-11 (P-012):** the first map had grey areas inside rooms and dotted walls. Denser scans (`minimum_travel_distance` and `minimum_travel_heading` 0.5 → 0.2) and 33 waypoints: unknown area inside the building 21.1 % → 1.3 %, occupied cells within 10 cm of a true wall 73.3 % → 85.6 %.
- **Route comparison 2026-11-11/12 (P-013):** 6 routes, 9 runs. Abrupt in-place turns broke routes B and C; `auto_map` gained `pass_through` and `angular_accel`. The user chose route D.1 on 2026-11-12: now `config/map_route.yaml` (153 waypoints, rounded corners), and `make auto-map` passes the smooth options.
- **D.1 repeatability (P-015):** clean in 1 of 3 runs (96.3 % of walls found, 95.8 % within 10 cm); the north-east smeared in the 2 runs through the make targets. Final map: run 1 (`maps/house.pgm`, `.yaml`), chosen by the user on 2026-11-12.
- Quality comment drafted in `report.md` (Part 2 §2) from the D.1 observations in `route_options/results.md`.
- [x] **Goal.** A saved map of the house, plus an honest quality comment.
- [x] **Packages added.** `ros-jazzy-slam-toolbox`, `ros-jazzy-nav2-map-server` (for `map_saver_cli`).
- [x] **Do.**
  1. `config/slam.yaml`: copy slam_toolbox's `mapper_params_online_async.yaml`, then set `base_frame: base_footprint`, `resolution: 0.05`, `use_sim_time: true`.
  2. `launch/mapping.launch.py`: simulator + slam_toolbox (online async) + RViz. Add `make mapping`.
  3. Start at the spawn pose, so that the map origin = reception = (0, 0). Drive slowly with `make teleop` through every room, and come back through the first room to close a loop.
  4. `make save-map`:
     - `map_saver_cli -f maps/house`;
     - then `/slam_toolbox/serialize_map` → `maps/house.posegraph` + `.data`.
- [x] **Done when.**
  - `maps/house.{pgm,yaml}` are saved, with a screenshot.
  - 5–8 lines for the report: what's good (walls, loop closed, scale), what's wrong, and why.
  - Things you'll probably see: gaps where walls are more than 3.5 m away; furniture appears only as legs, because the scan is 17 cm high.
- **Leave out.** Map editing, 3D maps.
- **For the report.** The map image, the comment, and the SLAM choice in two lines (see the PDF, §6).

### Q3 · Navigation (brief task 2.3)

#### Q3.1 · Nav2 on the saved map — ✅ confirmed on 2026-11-12
Findings:
- **Packages:** only the Nav2 servers used (amcl, planner + NavFn, controller + RPP, bt_navigator, behaviors, velocity_smoother, lifecycle_manager): 48 MB. `navigation2` + `nav2_bringup` would add 629 MB (OpenCV, VTK, docking, TurtleBot4 sim), so `launch/navigation.launch.py` starts the servers itself. Image 3.1 → 3.14 GB.
- `config/nav2.yaml`: Nav2 1.3.13 defaults; RPP instead of MPPI; `robot_radius` 0.14 (Burger, 0.135 m measured from `model.sdf`); `enable_stamped_cmd_vel: true` (TwistStamped bridge); AMCL `set_initial_pose` at reception, so no manual 2D Pose Estimate; smoother limits = Burger limits, ramped accelerations.
- `meeting_room: [7.7, -1.8, 0.0]`: south-east room, behind the entrance door and its own door, facing the cafe tables, 0.65 m clear.
- First test aborted at the entrance door (P-016); fixed with a shorter RPP look-ahead and cost-regulated speed. Headless test: `SUCCEEDED` in 107 s; arrival error 13.4 cm / 23.4° vs Gazebo truth.
- [x] **Goal.** Nav2 drives from "reception" to "meeting room" on the saved map.
- [x] **Packages added.** `ros-jazzy-navigation2`, `ros-jazzy-nav2-bringup`.
- [x] **Do.**
  1. `config/nav2.yaml`: copy Jazzy's default `nav2_params.yaml`, then:
     - set the controller `FollowPath` to **Regulated Pure Pursuit** (instead of MPPI);
     - set `robot_radius` to the Burger's size (to be measured from the URDF);
     - set `use_sim_time: true`.
  2. `config/goals.yaml`: `reception: [0.0, 0.0, 0.0]` (the map origin). Pick `meeting_room: [x, y, yaw]` on the map, in a room behind a door.
  3. `launch/navigation.launch.py`: simulator + Nav2 bringup with `maps/house.yaml` + RViz. Add `make nav`.
  4. In RViz: set the initial pose, then send a "Nav2 Goal".
- [x] **Done when.** The robot reaches the meeting room from reception.
- **Leave out.** Waypoints, keep-out zones, behaviour-tree changes.
- **For the report.** One line per component (the table in the PDF, §7).

#### Q3.2 · Scripted goal — ✅ confirmed on 2026-11-12
Findings:
- `ros-jazzy-nav2-simple-commander` (one package, image 3.15 GB). `make go GOAL=…` runs `go_to`.
- `go_to` doesn't set the initial pose: `waitUntilNav2Active()` would publish (0, 0, 0) first, wrong when the robot isn't at reception. It waits with `localizer='robot_localization'` (only bt_navigator) instead; AMCL starts at reception from `nav2.yaml`.
- Headless: 3 of 3 `SUCCEEDED` in a row (meeting room, reception, meeting room; 70–75 s each) after a first attempt was preempted by a second goal (P-017). Arrival error 8.5–26.7 cm, 23–42°.
- [x] **Goal.** The same trip, started by one command.
- [x] **Do.**
  - **You write** `go_to.py` with `nav2_simple_commander`: `BasicNavigator` → `setInitialPose` → `goToPose(goals[name])` → print the result.
  - Add `make go GOAL=meeting_room`.
- [x] **Done when.** 3 successful runs in a row, and **one navigation screenshot** saved for the report.

### Q4 · Precise arrival: 5 cm and 5° (brief task 2.4)

#### Q4.1 · Ground truth — ✅ confirmed on 2026-11-12
Findings:
- Bridge `/world/default/dynamic_pose/info` → `/gz_poses` in `navigation.launch.py`; `ground_truth.py` publishes `/ground_truth` (map frame = world − spawn).
- The bridge drops entity names; the first transform is the Burger (P-018). At reception: `/ground_truth` (−0.004, 0.000) = Gazebo (−2.004, −0.500) − spawn, so the conversion is exact.
- After driving about 12 m to the meeting room: AMCL and ground truth agree in x within 0.4–4.7 cm, but AMCL is 10–18 cm off in y. The frame offset is right (x agrees); the y offset is AMCL's own error.
- [x] **Goal.** The true robot pose in the `map` frame, used **only for measuring**.
- [x] **Do.**
  1. Bridge `/world/default/dynamic_pose/info` (`gz.msgs.Pose_V` → `tf2_msgs/msg/TFMessage`) in `navigation.launch.py`.
  2. **You write** `ground_truth.py`:
     - pick the Burger's entry;
     - convert from the world frame to the map frame. The map origin is the spawn pose (−2.0, −0.5, 0), if mapping started there;
     - publish `/ground_truth` (`PoseStamped`).
- [x] **Done when.** With the robot standing still after AMCL has converged, ground truth and AMCL agree to within a few centimetres. Check the frame offset by driving a known distance.
- **Leave out.** Using ground truth to steer the robot (see the PDF, §8).

#### Q4.2 · Five runs, baseline — ✅ confirmed on 2026-11-12
Findings:
- `arrival_runs.py` (`make runs`): 5 runs, each reception → meeting room, 2 s settle, then logs truth, AMCL and goal to `results/arrival_baseline.csv`, and prints the table.
- Baseline (5/5 `SUCCEEDED`, 64–74 s): arrival 6.5–12.7 cm (mean 10.1), yaw 34.7–36.7° (mean 35.9), AMCL error 10.5–18.5 cm (mean 15.6).
- Yaw overshoot is the biggest error (P-019); AMCL error limits position.
- The baseline CSV was overwritten by a 1-run test (P-022); re-run on 2026-11-12 with the untuned settings: 5/5, arrival 10.8 cm (max 15.0), yaw 37.5° (max 42.2°), AMCL error 18.1 cm. Same picture as the first baseline.
- [x] **Goal.** Real errors with the default settings, as the starting point.
- [x] **Do.**
  - **You write** `arrival_runs.py`. For 5 runs:
    1. drive to reception;
    2. drive to the meeting room;
    3. wait 2 s;
    4. log the ground truth, AMCL and the goal → `results/arrival_baseline.csv`.
  - The return trip is driven, not a teleport, so AMCL stays consistent. If needed, `/world/default/set_pose` exists as a fallback.
  - Errors:
    - **arrival** (ground truth − goal): `hypot(dx, dy)` and `wrap(yaw − goal_yaw)`;
    - **localization** (AMCL − ground truth);
    - **stopping** (AMCL − goal).
  - Add `make runs`.
- [x] **Done when.** The baseline table exists: run | dx | dy | distance (cm) | yaw error (°) | AMCL error (cm) | time (s), plus the mean and max.

#### Q4.3 · Tune toward 5 cm / 5° — ✅ confirmed on 2026-11-12 (your test: 2/2, yaw −1.9° and −0.7°)
Findings (one change at a time, 3 runs each, then 5 runs for the final setting):
- Step 1, goal checker 0.03 m / 0.05 rad: yaw 35.9° → 18.8°, position 13.4 cm.
- Step 2, slow approach (scaling 1.0 m, min 0.02 m/s): position 9.5 cm, yaw erratic (−23° to 33°).
- Step 3, final turn 1.8 → 0.4 rad/s: yaw 0.5° mean, max 1.2° (P-019 solved). Kept.
- Step 4, AMCL updates 0.05 m / 0.05 rad: AMCL error about 3 cm smaller, but 1 of 3 runs failed at the door (P-021). Not kept.
- Final (steps 1–3, `results/arrival_tuned.csv`, 5/5): position 14.3 cm mean (max 17.8), yaw 1.2° mean (max 2.7°). Heading target met; position not: the map is 10 cm off in the meeting room (P-020), the robot believes it is within 1.7–4.1 cm.
- [x] **Goal.** Get as close as possible to the target, changing one thing at a time.
- [x] **Do.** Try these in order, and stop when the target is met. After each step, rerun `make runs` and write one line: change → effect.
  1. Goal checker: `xy_goal_tolerance` 0.03, `yaw_goal_tolerance` 0.05, `stateful: true`.
  2. RPP slow approach: `approach_velocity_scaling_dist`, `min_approach_linear_velocity`.
  3. RPP `use_rotate_to_heading: true`.
  4. AMCL `update_min_d` 0.05, `update_min_a` 0.05.
  5. Only if still above target: Rotation Shim (`rotate_to_goal_heading`), the Graceful Controller, or a small final-approach node that you write.
- [x] **Done when.**
  - `results/arrival_tuned.csv` and the final table exist.
  - 3 lines on how the error was measured, and 3 lines on what changed.
  - If 5 cm / 5° isn't reached, say so and show the localization error that limits it.

### Q5 · Unexpected obstacle (brief task 2.5)

#### Q5.1 · Obstacle on the path — ✅ confirmed on 2026-11-12
Findings:
- `config/obstacle_box.sdf` (0.3 × 0.3 × 0.5 m, static), `config/obstacle_door.sdf` (1.4 m panel, optional case). `make obstacle OX= OY=` (map coordinates; `X`/`Y` are already the robot's spawn), `make block-door`, `make clear-obstacle` (Gazebo `remove` service).
- Box dropped 1.85 m ahead of the robot: costmap marks it, first path clear of it 2.7 s after the drop (spawn and 1 Hz costmap update included), goal `SUCCEEDED` in 91 s.
- Door blocked: robot reaches the door (46 s), 15 failed plans in 23 s, recoveries (global costmap cleared 10×, local 2×, spin 2×, back up 1×, wait 1×), abort after 6 retries: `FAILED`.
- `maps/house.*` checksums identical before and after.
- First try dropped the box by time while the robot was stuck at the entrance door (P-028); duplicate names don't spawn (P-029).
- [x] **Goal.** Show and explain the reaction to an object that isn't in the map.
- [x] **Do.**
  1. Write `config/obstacle_box.sdf` (a box about 0.3 m wide).
  2. Add `make obstacle X= Y=`: `ros2 run ros_gz_sim create -world default -file /ws/config/obstacle_box.sdf -x … -y …`. Add `make clear-obstacle` (Gazebo `remove`).
  3. During `make go`, drop the box on the path. *(Optional)* A second case: block the meeting-room door.
  4. Take screenshots of the costmaps and the path, before and after.
- [x] **Done when.** Screenshots plus 4–6 lines:
  - the obstacle layer marks the box from `/scan`;
  - inflation adds cost around it;
  - the planner replans within 1 s;
  - if the path is blocked: recoveries (clear the costmaps, spin, wait, back up), then abort;
  - the saved map never changes.
- **Leave out.** Moving obstacles.

### Delivery

#### D.1 · README, report, fresh-clone test
- [ ] **README:** requirements → `make build up` → one command per question → how to reproduce the 5 runs → the versions table.
- [ ] **Report** (2–3 pages):
  - Part 1 answers;
  - Part 2: the map, the navigation screenshot, the error table, the obstacle behaviour;
  - one more week;
  - learning notes with the time per part.
- [ ] **Publish the report:** add an exception for `docs/report/` in `.gitignore`.
- [ ] **Fresh-clone test:** clone into a new folder, `make clean`, then `make build up`, then every question's targets.
- [ ] Push at least 2 days before the meeting.

## 5. Not in the core: "one more week" candidates

- **X2 Ultra profile:** MuJoCo with the official model; `cmd_vel` → `McLocomotionVelocity` with the dead-bands; the 120° E1R LiDAR through `pointcloud_to_laserscan`.
- **3D SLAM** for the X2's LiDAR (RTAB-Map, or LiDAR-inertial odometry), and 3D obstacles in the costmap (desk tops at chest height).
- **Precise docking** at the reception desk with `opennav_docking` and a fiducial marker.
- **AgiBot's own simulator and walking controller** ("X2 Sim + MC Deployment").

## 6. Risks to watch

| # | Risk | Check | If it happens |
|---|---|---|---|
| R1 | RAM: only about 3 GiB free with desktop apps open | `make log` while the simulation runs | Close apps first, then run Gazebo headless with RViz only |
| R2 | First launch downloads Fuel models (needs internet) | Q1.1 | Say so in the README requirements |
| R3 | The 3.5 m LiDAR range leaves gaps in large rooms | Q2.1 map | Drive closer to the walls; mention it in the map comment |
| R4 | AMCL error larger than 5 cm | Q4.2 localization column | Q4.3 step 4, then slam_toolbox localization mode |
| R5 | World vs map frame offset | Q4.1 | Start mapping at the spawn pose; check by driving a known distance |
| R6 | `/cmd_vel` type (`Twist` vs `TwistStamped`) | Q1.2 | Match the type in teleop and in your own nodes |
