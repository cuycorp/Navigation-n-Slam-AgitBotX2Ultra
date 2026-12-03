# X2 Ultra plan: SLAM and navigation in simulation, then on the real robot

Source of the decisions: [X2_decisions.pdf](X2_decisions.pdf) ([Markdown](x2_decisions.md)). Written on 2026-12-01; revised the same day so the work can move to the physical X2 Ultra. Nothing is implemented yet.

**Goal.** Build SLAM and navigation for the X2 Ultra in simulation, then run **the same nodes** on the physical robot. The simulation exists to get there safely, so every stage-1 choice is checked against what the robot really offers (§4).

**Stack:** ROS 2 **Humble** (Ubuntu 22.04, in Docker) · Gazebo **Fortress** (simulation only) · **AgiBot X2 Ultra** model (floating base, option A) · **TurtleBot3 House** world · **slam_toolbox** · **Nav2** (AMCL + NavFn + Regulated Pure Pursuit) · **KISS-ICP** LiDAR odometry · **Fast DDS** (the robot's middleware) · `aimdk_msgs`: the SDK definitions we use, committed unchanged (14 files in X2, 29 in X8).

**Branch:** `X2Ultra` (already created from `main`). `main` keeps the submitted TurtleBot version.

**How we work** (same rules as Part 2):
- **One slice at a time.** Each ends with a manual test; its boxes get ticked only after you confirm it works.
- **Packages:** each slice adds only what it needs, with a comment in the Dockerfile. Measure the image after each change.
- **README:** every slice's "Done when" includes its README section on the branch.
- **Problems and time** go in [learning_notes.md](learning_notes.md), in this folder (IDs `P-X01`, `P-X02`, …).
- **Interface parity:** where the simulation touches an AgiBot interface, it uses the robot's exact topic name, message, QoS and frame. Simulation-only nodes are named `*_sim` and are the only thing removed on the robot.
- **Safety first on the robot:** no slice of stage 2 moves the robot before the slice before it is confirmed (§7).

## 1. Overview

The table below gives each slice, its make targets, whether it touches the AgiBot SDK, and a rough estimate. Estimates are guesses until X0 and X1 are done; correct them then.

| Stage | Slice | Make targets | SDK used (§3) | Evidence | Estimate |
|---|---|---|---|---|---|
| **1 · Simulation (option A)** | X0 Image: robot and sim targets | `build up versions` | – | Versions, both image sizes, arm64 build | 2 h |
| | X1 X2 model in the House | `sim rviz` | – (URDF only) | Screenshot, TF tree, real-time factor | 3 h |
| | X2 Motion and adapter | `ws teleop` | **Yes**: `aimdk_msgs`, MC velocity | Speeds on the topics, stop on timeout | 3 h |
| | X3 Chest LiDAR | `sim rviz` | **Names only**: HAL LiDAR topic, QoS, frame | Cloud and scan over the walls | 2 h |
| | X4 LiDAR odometry | `sim odom-check` | – | Drift against Gazebo's true pose | 3 h |
| | X5 Mapping | `mapping auto-map save-map` | – | The map, compared with the TurtleBot map | 2.5 h |
| | X6 Navigation | `nav go` | – | Reaches the meeting room, robot-safe settings | 2.5 h |
| | X7 Precise arrival and obstacles | `runs obstacle` | – | 5-run table next to the TurtleBot's | 2.5 h |
| | X8 Real-robot rehearsal | `robot-check start` | **Yes**: MC services and status (mocked) | Start-up, checks and arm64 image pass in simulation | 3 h |
| | | | | **Stage 1 total** | **23.5 h** |
| **2 · Real robot** | R0–R5 in §7 | `robot-*` | All of §3 | Check report, bag, real map, real arrival table | ~6 sessions with the robot |
| **3 · Option B (optional)** | Outline in §8 | – | Simulator and its messages | – | Only if robot access is delayed |

## 2. Repository changes

The diagram below (Fig. 1 of the decisions) shows every part of the project, coloured by what happens to it: reused as is (green), reused with changes (orange), new (blue), AgiBot's (slate), dropped (grey, dashed). The slice that makes each change is in brackets.

![The whole X2 project: reused, changed, new, AgiBot's and dropped parts](figs/x2_overview.svg)

The table below lists the files each slice adds or changes on `X2Ultra`. Files not listed stay as on `main`.

| File | Slice | Change |
|---|---|---|
| `docker/Dockerfile` | X0 | Two targets: `robot` (no Gazebo, also builds for arm64) and `sim` (`FROM robot` + Gazebo, teleop, RViz) |
| `compose.yaml`, `Makefile` | X0, X8 | `sim` and `robot` services; `robot-*` targets; Fast DDS profile mounted for the robot |
| `src/aimdk_msgs/` | X2, X8 | AgiBot's message package, cut down: only the definitions we use, copied unchanged from the SDK's **`src/aimdk_msgs`** (14 of 121 files in X2, 29 in X8), with our own `package.xml` and `CMakeLists.txt`; committed, built with colcon (§3) |
| `src/aimdk_msgs/README.md` | X2 | Source (AimDK v1.1.0, `src/aimdk_msgs/interface`), the file list, licence status (P-X04), how to add a file |
| `src/x2_nav/package.xml` | X2 | `<depend>aimdk_msgs</depend>`, with a comment |
| `models/x2_ultra/`, `models/turtlebot3_house/`, `worlds/house.world` | X1 | X2 URDF and meshes; House model; Fortress world |
| `launch/x2_interface.launch.py` | X2–X4 | **Shared by sim and robot:** adapter, `pointcloud_to_laserscan`, KISS-ICP, `robot_state_publisher` (switchable) |
| `launch/sim.launch.py` | X1, X3 | Simulation only: Gazebo, bridges, `mc_sim` |
| `launch/robot.launch.py` | X8 | Robot only: start-up node, then `x2_interface` with `use_sim_time:=false` |
| `src/x2_nav/x2_nav/velocity_adapter.py` | X2 | `/cmd_vel` → `McLocomotionVelocity`, with a watchdog |
| `src/x2_nav/x2_nav/mc_sim.py` | X2, X8 | Simulation only: velocity → Gazebo; in X8 also fake input-source and mode services and `McCommonState` |
| `src/kiss_icp/` (source) | X4 | KISS-ICP ROS 2 wrapper, built with colcon: no Humble apt package exists (§5) |
| `src/x2_nav/x2_nav/mc_startup.py` | X8 | Registers `sdk_x2_nav` and sets `STAND_DEFAULT` |
| `src/x2_nav/x2_nav/robot_check.py` | X8 | Checks topics, types, rates, QoS, frames, TF, other publishers; passes in sim and on the robot |
| `config/slam.yaml`, `config/nav2.yaml`, `config/nav2_robot.yaml` | X5, X6, X8 | Humble versions; the robot file only lowers speeds and adds margins |
| `src/x2_nav/x2_nav/{auto_map,go_to,ground_truth,arrival_runs}.py` | X5–X8 | `Twist`, X2 entry; `arrival_runs.py --truth manual` for the robot |

## 3. Where the AgiBot SDK comes in

The SDK (AimDK X2 v1.1.0) gives three kinds of things, and the project uses each in a different way:

1. **Message definitions** (`aimdk_msgs`): the ones we use are **copied unchanged into our repository and compiled**, so our nodes send and receive AgiBot's real message types.
2. **Topic names, frames and QoS** from the interface docs: **copied** into the simulation, so our nodes subscribe and publish where the robot does.
3. **Services** (input source, mode): **called** by `mc_startup.py`. In simulation, `mc_sim` answers them with fake servers (X8), so the start-up is tested before the robot.

Everything above the adapter (Nav2, slam_toolbox, AMCL, KISS-ICP, our measuring nodes) never sees an AgiBot type: it uses ROS standards only (`/scan`, `/odom`, TF, `/cmd_vel`). The diagram below shows where the SDK boundary is, in simulation and on the robot.

```
Nav2 ──/cmd_vel (Twist)──▶ velocity_adapter.py ──/aima/mc/locomotion/velocity (McLocomotionVelocity)──▶ ┌ simulation: mc_sim.py → Gazebo VelocityControl
                           (ours, X2)                                                                     └ real robot: AgiBot MC → walking
/scan, /odom ◀── pointcloud_to_laserscan, KISS-ICP ◀──/aima/hal/sensor/lidar_chest_front/lidar_pointcloud◀ ┌ simulation: Gazebo gpu_lidar via ros_gz bridge (X3)
                                                                                                          └ real robot: AgiBot HAL, RoboSense E1R
mc_startup.py ──SetMcInputSource, SetMcAction──▶ ┌ simulation: fake servers in mc_sim (X8)
                                                 └ real robot: AgiBot MC
```

The table below gives, slice by slice, which SDK piece is used and exactly how.

| Slice | SDK piece | How it is integrated |
|---|---|---|
| X0 | – | Nothing from the SDK. The image has what is needed to build a message package (`rosidl_default_generators`, part of `ros-humble-ros-base`). |
| X2 | `aimdk_msgs` (SDK **`src/aimdk_msgs/interface`**) | `src/aimdk_msgs/` in our repository holds 14 of the SDK's 121 definition files, copied **unchanged**: `McLocomotionVelocity`, `SetMcInputSource`, `SetMcAction` and the 11 files they depend on (`MessageHeader`, `CommonRequest`, `CommonResponse`, `CommonState`, `CommonTaskResponse`, `RequestHeader`, `ResponseHeader`, `McInputAction`, `McInputSource`, `McAction`, `McActionCommand`); 3.4 KB, only dependency `builtin_interfaces`. Our own `package.xml` and `CMakeLists.txt` (package name **`aimdk_msgs`**, unchanged); `make ws` builds it with colcon. A fresh clone builds without the SDK. **Why it talks to the real MC:** Humble matches a type by package name, message name and fields (type hashes only arrived in Iron), so identical definitions are the same type on the wire. **Not** the copy in `extra/x2_rl_deploy/aimdk_msgs` (P-X02). **The SDK version must match the robot's firmware** (SDK 4.2.3): check it in R0 and diff our files against the matching SDK. |
| X2 | MC velocity: `/aima/mc/locomotion/velocity`, `McLocomotionVelocity` | `velocity_adapter.py` imports `from aimdk_msgs.msg import McLocomotionVelocity, MessageHeader`. It fills `header` with AgiBot's own `MessageHeader` (stamp, frame_id, sequence, meas_stamp), **not** `std_msgs/Header`; `source = "sdk_x2_nav"` (`sdk_` prefix, SDK 5.1.3); `forward_velocity`, `lateral_velocity`, `angular_velocity` from `Twist.linear.x`, `.linear.y`, `.angular.z`, clamped. 50 Hz timer (as the SDK example `mc_locomotion_velocity.py`), BEST_EFFORT. Watchdog: no `/cmd_vel` for 0.5 s → publish zeros. |
| X3 | HAL LiDAR: topic, QoS, frame, rate | No SDK code. The `ros_gz` bridge publishes on `/aima/hal/sensor/lidar_chest_front/lidar_pointcloud`, RELIABLE + TRANSIENT_LOCAL, frame **exactly** `lidar_chest_front`, 10 Hz. Gazebo's cloud has no per-point time (the robot sends PointXYZIRT); neither `pointcloud_to_laserscan` nor KISS-ICP without deskewing needs it. |
| X4–X7 | – | Nothing new: the adapter is the only SDK touch point while moving. |
| X8 | MC input source, mode, status | `mc_startup.py`, written after the SDK examples `set_mc_input_source.py` and `set_mc_action.py`: `SetMcInputSource` ADD (1001) then ENABLE (2001), name `sdk_x2_nav`, priority 40 (below the remote control's 80), timeout 1000 ms; then `SetMcAction` → `STAND_DEFAULT`; success when `response.header.code == 0`. The adapter reads `/aima/mc/common/state` and publishes nothing while `sdk_x2_nav` is not the active source. `mc_sim` gets fake servers with the same names and types, and ignores velocity from unregistered sources, as the real MC does. |
| R0–R5 | All of the above, plus HAL joint states | Same nodes, against the real MC and HAL. `JointStateArray` → `sensor_msgs/JointState` → `robot_state_publisher`, only if the robot does not already publish TF (checked in R0). |

**SDK files in the repository** (decided 2026-12-02, option D of 4). The SDK's `package.xml` says `<license>TODO: License declaration</license>` (P-X04), and the SDK has no stable download link (only a button on AgiBot's docs site), so neither committing it whole (508 MB) nor downloading it in the build works. We commit only the interface definitions we use, unchanged, credited in `src/aimdk_msgs/README.md`. Fallback, if AgiBot or Botifull object: gitignore `src/aimdk_msgs/` and add `make sdk SDK=<path>` to copy the same files from a local SDK.

## 4. From simulation to the real robot

The principle: **one set of nodes, two bottom layers.** `x2_interface.launch.py` and everything above it are identical in simulation and on the robot; only `sim.launch.py` or `robot.launch.py` differs. The table below lists every point where the two differ, and how stage 1 prepares for it.

| Topic | Simulation (stage 1) | Real robot (stage 2) | How stage 1 prepares |
|---|---|---|---|
| **Where our nodes run** | Laptop, x86_64, Docker | **PC2**, the development unit: Jetson Orin NX, 8-core ARM (arm64), 16 GB (SDK 1.3.2), in a container | The `robot` image target builds for arm64 too (X0, X8) |
| **Why PC2, not the laptop** | – | The SDK says LiDAR subscriptions across computers are "not recommended" (~10 MB/s); RViz needs a wired link, and a cable cannot follow a walking robot. PC1 (motion control) is forbidden for our code | The laptop is used only for R0–R1 (robot not walking), via cable |
| **Container on PC2** | Docker | Rootless **podman**; AgiBot's own image mounts the robot's `/opt/ros` read-only, which would hide our Nav2 | Run **our own** `robot` image with podman instead, `--network=host`, without the `/opt/ros` mount (X8, R2) |
| **Middleware** | Fast DDS (Humble default) | **Fast DDS** with the firmware's profile `/home/agi/.aima/env/ros_dds_configuration.xml` and the robot's `ROS_DOMAIN_ID` | No Cyclone in stage 1 (P-X05); mount the profile when present |
| **Clock** | `use_sim_time:=true` | `false` | One launch argument, set by `sim.launch.py` / `robot.launch.py` |
| **Moving** | `mc_sim` → Gazebo | AgiBot MC | Same adapter; real speed bounds as parameters; `nav2_robot.yaml` lower (§7) |
| **Start-up** | Fake services in `mc_sim` | Real `SetMcInputSource`, `SetMcAction` | `mc_startup.py` tested against the fakes (X8) |
| **Odometry** | **KISS-ICP** on the simulated cloud | **KISS-ICP** on the real cloud | The same node from X4 on; Gazebo's exact odometry is used only as ground truth. The robot publishes no leg odometry (P-X06) |
| **TF** | `robot_state_publisher`, fixed joints | Maybe already published by the robot (AgiBot's Foxglove layout shows a TF tree) | `robot_state_publisher` switchable; frames named exactly as on the robot (`lidar_chest_front`) |
| **Other AgiBot apps** | None | AgiBot's `slam`, `pnc`, `perception` may run and publish (`/map`?, TF?) | `robot_check.py` lists every other publisher on our topics (R0) |
| **Map and goals** | House world | A real room | `go_to.py` reads goals from a file per environment |
| **Ground truth** | Gazebo pose | Floor marks + tape measure (±1–2 cm, ±2°) | `arrival_runs.py --truth manual` asks for the measured offsets (X8) |
| **Sensor field of view** | 90° horizontal, front only (P-X20) | Same: blind behind and to the sides | No reversing in Nav2 (`allow_reversing: false`); footprint padding |
| **Walking effects** | None (rigid, sliding) | Torso sway, step vibration, imprecise speed tracking | Perturb speed ±10 % in `mc_sim` (X7); option B if needed (§8) |

**What must come from AgiBot or the lab** before stage 2 (none of it is in the SDK):
- robot access, a gantry for start-up (SDK 2.1.1, "recommended for SDK use"), the remote control, and a clear room;
- the robot's firmware version (to match the SDK) and its `ROS_DOMAIN_ID`;
- **SSH credentials for PC2** ("credentials require technical support", SDK 4.3.1);
- a wired Ethernet link from the laptop (static IP 10.0.1.2; PC2 is 10.0.1.41). The laptop may need a USB Ethernet adapter.

## 5. Facts the slices rely on

The table below gives the facts each slice depends on, where they come from, and whether they are checked. Unchecked ones are the first thing to verify in their slice.

| Fact | Source | Status |
|---|---|---|
| The robot runs Ubuntu 22.04 + Humble | Part 1, SDK v1.1.0 | Checked |
| Velocity command: `/aima/mc/locomotion/velocity`, `McLocomotionVelocity`, 50 Hz, BEST_EFFORT | SDK 5.1.2 | Checked |
| MC LOW speed bounds: forward −1.0 to 0.8 m/s, sideways ±1.0, turn ±1.0 rad/s | SDK 5.1.2 ("subject to the actual robot") | Checked in the docs |
| MC start thresholds: no motion below 0.2 m/s forward or sideways, 0.1 rad/s turning | SDK example `mc_locomotion_velocity.py` | Found in X2 (P-X19); **measure on the robot in R2** |
| Input-source names use the `sdk_` prefix | SDK 5.1.3 | Checked in the docs |
| LiDAR cloud: topic above, 10 Hz, RELIABLE + TRANSIENT_LOCAL, frame `lidar_chest_front`, ~10 MB/s, "cross-unit subscriptions are not recommended" | SDK 5.4.1 | Checked |
| LiDAR: E1R 120° × 90° in its own frame, mounted rolled −90°: **90° horizontal × 120° vertical** on the robot; 0.1–30 m; 0.978 m high in the walking stance | SDK 1.6.1–1.6.2 (FOV diagram), URDF v1.3.0 | Checked in X3 (P-X20); height measured in X1 |
| The full `aimdk_msgs` is the SDK's `src/aimdk_msgs` (121 files) | SDK v1.1.0, counted | Checked |
| PC2: Jetson Orin NX, 8-core ARM, 16 GB; PC1 forbidden for our programs | SDK 1.3 | Checked |
| From SDK v1.2.0, programs on PC2 must run in a container; AgiBot's container uses podman, Fast DDS profile, `/opt/ros` mounted read-only | SDK 4.4 | Checked |
| The robot's topic list has no `/tf` and no odometry topic | SDK `topics_and_services` | Checked (list only; **check on the robot in R0**) |
| Nav2, slam_toolbox, `pointcloud_to_laserscan`, `ros_gz` exist as Humble apt packages for amd64 **and arm64** | packages.ros.org, jammy index | Checked |
| No KISS-ICP or FAST-LIO2 apt package for Humble | packages.ros.org, jammy index | Checked |
| KISS-ICP builds from source on Humble, amd64 and arm64 | – | **To check in X4, X8** |
| Our 14-file `aimdk_msgs` builds on x86_64 and arm64 | Own `CMakeLists.txt` | **To check in X2, X8** |
| SDK licence allows committing `aimdk_msgs` | `package.xml`: "TODO" | **Open** (P-X04): committed as a credited subset; ask AgiBot with P-X08 |
| Fortress from apt for Humble; `VelocityControl` and `gpu_lidar` work on the UHD 620 | Gazebo docs | **To check in X0–X3** |
| The X2 URDF loads in Fortress; its licence allows copying the meshes | `agibot_x2_urdf` repository | Checked in X1 (P-X12; Mulan PSL v2) |
| Our image runs under rootless podman on PC2 and sees the robot's topics | – | **To check in R2** |

## 6. Slices, stage 1 (simulation, option A)

### X0 · Image: robot and sim targets
- [x] **Goal.** One Dockerfile with two targets: `robot` (Humble, Nav2, slam_toolbox, `pointcloud_to_laserscan`; no Gazebo) and `sim` (`robot` + Gazebo Fortress, teleop, RViz).
- [x] **Do.**
  1. `FROM ros:humble-ros-base AS robot`; `FROM robot AS sim` adds `ros-humble-ros-gz`. Each package with a comment.
  2. Keep the Humble default middleware (Fast DDS); no Cyclone (P-X05).
  3. `make versions` prints Ubuntu 22.04, Humble, Fortress.
  4. `docker buildx build --platform linux/arm64 --target robot` once, to prove the robot image builds for PC2.
- [x] **Done when.** `make versions` is right; both image sizes are recorded in `learning_notes.md`; the arm64 `robot` image builds.
- **Leave out.** The X2 model, any node, the SDK.

### X1 · X2 model in the House world
- [x] **Goal.** The X2 stands in the House world, and RViz shows its frame tree.
- [x] **Do.**
  1. `make model` downloads the X2 URDF **v1.3.0** (the "X2 Ultra" nameplate, P-X16) and its meshes to `models/agibot_x2_urdf/` (pinned commit, gitignored); `models/make_x2_model.py` writes `models/x2_ultra/x2_ultra_sim.urdf` with AgiBot's simple collision shapes, primitives only (P-X13), and flat soles (P-X14).
  2. Fix the joints at the walking stance (floating base). Add `base_footprint` as the new root, on the floor, above `base_link`.
  3. Copy the House model to `models/turtlebot3_house/`; port `worlds/house.world` to Fortress.
  4. `sim.launch.py`: start Fortress, publish `robot_description`, spawn the X2 at reception, (-2.0, -0.8) (P-X15).
- [x] **Done when.**
  - The X2 stands in the House, with no drift for 60 s.
  - RViz shows `base_footprint → base_link → pelvis → … → torso_link → lidar_chest_front`, with the robot's frame names.
  - The real-time factor with `GUI=0` is measured.
- **Leave out.** Motion, LiDAR.
- **Evidence** (`evidence/`, 2026-12-02):
  - `X1_gazebo_standing.png`: the X2 standing at reception in the Gazebo window; the window showed 91.57 % real time at that moment (1 reading, not an average).
  - User's test (2026-12-02): `make pose` twice, 60 s apart: identical outputs; `make rtf` with `GUI=0`: 1.00 (mean of 2,460 samples).
  - `X1_rviz_frames.png`: RViz, fixed frame `base_footprint`, robot model and TF names from `base_footprint` to the head, `lidar_chest_front` on the chest.

### X2 · Motion through the real velocity message (SDK integrated here)
- [x] **Goal.** The X2 moves forward, sideways and turning, commanded through `McLocomotionVelocity`, as on the robot.
- [x] **Do.**
  1. Copy the 14 definition files (§3) unchanged from the SDK's `src/aimdk_msgs/interface` into `src/aimdk_msgs/`; write its `package.xml`, `CMakeLists.txt` and `README.md`; `make ws` builds it. Check: `ros2 interface show aimdk_msgs/msg/McLocomotionVelocity` matches the SDK file, and `diff` against the SDK shows no change.
  2. **You write** `velocity_adapter.py` (details in §3): subscribe to `/cmd_vel`; clamp to bounds given as parameters; publish `McLocomotionVelocity` at 50 Hz with `MessageHeader` and `source: sdk_x2_nav`; zeros after 0.5 s without `/cmd_vel`.
  3. `mc_sim.py`: subscribe to the MC topic, drive Gazebo's `VelocityControl`; stop when nothing arrives for 1 s.
  4. `launch/x2_interface.launch.py` starts the adapter; `sim.launch.py` includes it.
  5. `make teleop` publishes `Twist`; `make mc-echo` shows the MC topic.
  - Added during X2: frictionless soles (P-X17, P-X18); `mc_sim` copies the MC's start thresholds, 0.2 m/s and 0.1 rad/s (P-X19).
- [x] **Done when.**
  - `aimdk_msgs` builds from a fresh clone, without the SDK; the build time is noted.
  - The X2 moves with the keyboard in all three directions.
  - `ros2 topic echo /aima/mc/locomotion/velocity` shows `source: sdk_x2_nav` and never exceeds the bounds.
  - It stops within 1 s when teleop is closed.
- **Leave out.** The LiDAR; the start-up services (X8).
- **Result** (confirmed by the user 2026-12-03): `aimdk_msgs` (14 files) builds in 33.5 s, 0 files differ from the SDK; teleop moves the X2 forward, back, turning and sideways; `mc-echo` shows `source: sdk_x2_nav` at 50 Hz; the robot stops when teleop closes. `shape()`: too fast → slowed to the limit, too slow → raised to the start threshold (P-X19).

### X3 · Chest LiDAR
- [x] **Goal.** A simulated chest LiDAR on the robot's own topic, QoS and frame, and a 2D `/scan` for SLAM and Nav2.
- [x] **Do.**
  1. A Fortress `gpu_lidar` in the `lidar_chest_front` frame: 120° × 90° in the sensor's own frame, which the −90° roll turns into 90° horizontal × 120° vertical (P-X20); 192 × 144 rays, 10 Hz, 0.1–30 m.
  2. Bridge it to `/aima/hal/sensor/lidar_chest_front/lidar_pointcloud`, RELIABLE + TRANSIENT_LOCAL, frame `lidar_chest_front`.
  3. `pointcloud_to_laserscan` in `x2_interface.launch.py`: target frame `base_footprint`, height band 0.05–1.80 m, ±45° → `/scan`.
  4. `make box` / `make box-clear` for the orientation test; RViz shows the cloud and `/scan`.
- [x] **Done when.**
  - In RViz the cloud and the scan lie on the walls.
  - A box placed in front of the robot appears in front (the −90° roll, Part 1).
  - `ros2 topic info -v` shows the same QoS as SDK 5.4.1.
  - The real-time factor with the LiDAR is measured.
- **Leave out.** The LiDAR IMU, walking noise.
- **Result** (confirmed by the user 2026-12-03): cloud and scan on the walls in RViz; box seen front-left; QoS RELIABLE + TRANSIENT_LOCAL; real-time factor 1.00 with `GUI=0`.

### X4 · LiDAR odometry
- [ ] **Goal.** `/odom` and `odom → base_footprint` come from the LiDAR, as they will on the robot, not from Gazebo.
- [ ] **Do.**
  1. Build the KISS-ICP ROS 2 wrapper from source in the `robot` target (the one source build besides `aimdk_msgs`; justified in P-X06).
  2. Run it on the HAL cloud, deskewing off; `base_frame: base_footprint`. It is in `x2_interface.launch.py`.
  3. Gazebo's pose stays available only for ground truth (`make odom-check`: KISS-ICP pose against Gazebo's, over a 2-minute teleop loop).
- [ ] **Done when.** Drift over the loop is measured and noted (position and heading); KISS-ICP runs at 10 Hz without lagging the simulation.
- **Leave out.** LiDAR IMU fusion; tuning beyond defaults unless drift is above 2 %.

### X5 · Mapping
- [ ] **Goal.** A saved map of the House, built with the X2's LiDAR and LiDAR odometry.
- [ ] **Do.**
  1. `config/slam.yaml` for slam_toolbox on Humble.
  2. Adapt `auto_map.py`: `Twist`, the X2's speeds, the route from `config/map_route.yaml`.
  3. `make save-map` into `maps/x2/`.
- [ ] **Done when.** The saved map is compared with the TurtleBot map: walls, doors, and gaps from the 90° horizontal field of view.
- **Leave out.** Navigation.

### X6 · Navigation
- [ ] **Goal.** Nav2 drives the X2 from reception to the meeting room, with settings that would also be safe on the robot.
- [ ] **Do.**
  1. `config/nav2.yaml`: `Twist`, the X2 footprint plus padding, speed limits below the MC bounds (0.3 m/s, 0.5 rad/s), `allow_reversing: false` (nothing is seen behind).
  2. AMCL with the 90° scan; goals from `config/goals_house.yaml`.
  3. `make go GOAL=meeting_room`.
- [ ] **Done when.** `make go` ends with `SUCCEEDED`; the path goes through the doors; the robot never moves backwards.
- **Leave out.** Sideways motion in the controller (MPPI omni).

### X7 · Precise arrival and obstacles
- [ ] **Goal.** The X2's arrival errors, measured as for the TurtleBot, with imperfect motion.
- [ ] **Do.**
  1. `ground_truth.py`: the X2's entry, `base_footprint` projected to the floor.
  2. `mc_sim`: scale and perturb executed speed (±10 %), as the real MC is imprecise.
  3. `arrival_runs.py`: 5 runs → `results/x2_arrival.csv`; `make obstacle`, `make block-door`.
- [ ] **Done when.** The 5-run table is next to the TurtleBot's, with localization and stopping errors explained.
- **Leave out.** Tuning beyond one round.

### X8 · Real-robot rehearsal in simulation
- [ ] **Goal.** Everything the robot needs is written and tested in simulation; only the bottom layer is left to swap.
- [ ] **Do.**
  1. Add `McCommonState` and its 14 dependencies to `src/aimdk_msgs/` (29 files in total, 8.5 KB). `mc_sim`: fake `SetMcInputSource` and `SetMcAction` servers, `McCommonState` at 10 Hz, ignore velocity from unregistered sources.
  2. `mc_startup.py` (ADD, ENABLE, `STAND_DEFAULT`; §3). The adapter publishes only while `sdk_x2_nav` is active.
  3. `robot_check.py` (`make robot-check`): each expected topic with type, rate, QoS and frame; TF from `base_footprint` to `lidar_chest_front`; **other publishers** on `/map`, `/tf`, `/scan`, `/odom`, `/cmd_vel`; MC state and active source. Writes a report to `results/robot_check_<date>.md`.
  4. `robot.launch.py`: `use_sim_time:=false`, `config/nav2_robot.yaml` (0.2 m/s, 0.3 rad/s), `robot_state_publisher` switchable, Fast DDS profile when present.
  5. `arrival_runs.py --truth manual`: after each run, asks for the measured dx, dy, dyaw.
  6. Build the arm64 `robot` image with everything; save it to a file (`docker save`) for `podman load` on PC2.
- [ ] **Done when.**
  - `make robot-check` passes against the simulation.
  - Navigation does not start until `mc_startup.py` succeeds; killing the adapter stops the robot within 1 s; a second fake source with priority 80 takes over and ours stops.
  - The arm64 image file exists; its size is noted.
- **Leave out.** Anything that needs the robot.

## 7. Stage 2 · Real robot

Each slice needs the one before it confirmed. In every slice that moves the robot: a person holds the remote control (priority 80, overrides us), the room is clear, and speeds are those of `nav2_robot.yaml`. Start-up follows AgiBot's procedure, on the gantry (SDK 2.1.1).

### R0 · Read-only check, from the laptop
- [ ] **Goal.** Know what the real robot publishes before any of our nodes moves it.
- [ ] **Do.** Cable to the SDK Ethernet port (laptop 10.0.1.2); set `ROS_DOMAIN_ID`; copy the Fast DDS profile if given. Run `make robot-check` with the `robot` image, **without** the adapter or start-up.
- [ ] **Done when.** The report answers: firmware and SDK version; our topics with real rates and QoS; whether `/tf`, odometry (`/aima/hal/odom/state`?) and `/map` exist and who publishes them; which AgiBot apps run (`ros2 node list`).
- **Leave out.** Any command to the robot.

### R1 · Real data, offline
- [ ] **Goal.** Run our sensing on real data without the robot.
- [ ] **Do.** Record a 2-minute bag (cloud, LiDAR IMU, joint states, MC state) while the robot walks under the **remote control**. On the laptop, replay it through `pointcloud_to_laserscan`, KISS-ICP and slam_toolbox.
- [ ] **Done when.** The scan lies on the real walls; KISS-ICP follows the walk without jumps; a partial map is built. Differences from the simulation are logged.
- **Leave out.** Our velocity commands.

### R2 · Deploy on PC2, then first motion
- [ ] **Goal.** Our image runs on PC2 and moves the robot through the adapter.
- [ ] **Do.**
  1. SSH to PC2 (credentials from AgiBot support); `podman load` the arm64 image; run it with `--network=host`, the DDS profile, no `/opt/ros` mount. `make robot-check` again, on PC2.
  2. `mc_startup.py`; teleop through the adapter at ≤ 0.2 m/s.
  3. Tests, in this order: stop on teleop exit (≤ 1 s); remote control takes over; forward 1 m, turn 90°: commanded against KISS-ICP-measured speed.
- [ ] **Done when.** All three tests pass; the speed-tracking ratio is noted (it sets the real `mc_sim` perturbation).
- **Leave out.** Nav2.

### R3 · Map a real room
- [ ] **Goal.** A slam_toolbox map of the test room.
- [ ] **Do.** Teleop mapping at ≤ 0.2 m/s; `make save-map` into `maps/real/`; measure two room sizes with a tape.
- [ ] **Done when.** The map's sizes match the tape within 5 cm.
- **Leave out.** Navigation.

### R4 · Navigation on the robot
- [ ] **Goal.** Nav2 drives the real X2 to 3 goals in the room.
- [ ] **Do.** Goals in `config/goals_real.yaml`; `nav2_robot.yaml`; AMCL initial pose from RViz (laptop, wired) or a fixed start mark.
- [ ] **Done when.** 3 of 3 goals `SUCCEEDED` without remote-control takeover.
- **Leave out.** Obstacles, tuning.

### R5 · Real arrival errors
- [ ] **Goal.** The real 5-run arrival table, next to the simulated one.
- [ ] **Do.** Tape a goal mark (cross + heading line); 5 runs with `arrival_runs.py --truth manual`; measure each stop with a tape and a protractor.
- [ ] **Done when.** Three tables side by side (TurtleBot sim, X2 sim, X2 real), with the sim-to-real gap explained.
- **Leave out.** Tuning beyond one round.

## 8. Stage 3 · Option B, outline (optional)

Only if robot access is delayed, or R1–R2 show walking effects the simulation misses. The adapter stays; what is below it changes.

1. Run `aima-sim-app` (MuJoCo) in a Humble container (it uses Cyclone DDS; keep it in its own container).
2. Drive the open-source walking policy with the adapter's command, clamped to its tested range.
3. Configure the `ray_caster_lidar` plugin to publish on the HAL LiDAR topic; build the House in MuJoCo.
4. Repeat X5–X7 and compare with option A.

## 9. Risks to watch

The table below lists what could stop the work, and the fallback for each.

| Risk | Slice | Fallback |
|---|---|---|
| A Fortress bug or missing feature (end-of-life) | X1–X3 | Build Harmonic's `ros_gz` from source (decisions §7) |
| The SDK licence forbids committing our `aimdk_msgs` subset | X2 | Gitignore `src/aimdk_msgs/`; `make sdk SDK=<path>` copies the same files from a local SDK |
| `gpu_lidar` with 90° vertical field of view too slow on the UHD 620 | X3 | Fewer vertical rays |
| KISS-ICP fails to build, or drifts with a 90° view | X4 | `rf2o_laser_odometry` on `/scan` (source); or fuse the LiDAR IMU |
| slam_toolbox or AMCL struggle with a 90° view | X5, X6 | Slower route, more stops; more particles |
| The arm64 build is slow under emulation | X0, X8 | Build on PC2 with podman |
| **No SSH credentials for PC2** | R2 | Stay at R0–R1 (laptop, robot under remote control); ask AgiBot support early |
| **Robot firmware newer than SDK v1.1.0** | R0 | Diff our `aimdk_msgs` files against the SDK matching the firmware; copy the changed ones; rebuild |
| **AgiBot apps already publish `/map`, TF or MC commands** | R0 | Remap or namespace ours; ask support to stop `pnc` during tests |
| **The robot publishes TF with different frame names** | R0 | Turn off our `robot_state_publisher`; add one static transform |
| Our Fast DDS cannot talk to the robot's (profile, shared memory) | R2 | Use the firmware profile; turn off shared-memory transport |
| The real MC tracks speed worse than ±10 % | R2, R4 | Lower speeds; tighten the goal checker less; measure and document it |
