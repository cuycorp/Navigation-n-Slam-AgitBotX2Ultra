# X2 Ultra extension: time, problems and notes

Log for the X2 Ultra extension (branch `X2Ultra`), kept apart from the homework's `report/solution.md` and `report/progress_notes.md`. Plan: [plan.md](plan.md). Decisions: [X2_decisions.pdf](X2_decisions.pdf).

Rules, as in the homework:
- Log a problem as soon as it is understood: error, failed test, wrong assumption, version conflict, blocker. Quote exact messages and versions.
- Never delete entries. Unsolved problems stay `Open`, with what was tried and what to try next.
- Write time per activity, with the date. `?` means not recorded yet: fill it in.

## 1. Time

The table below gives each activity, the time it took, and the problems met on the way.

| Date | Activity | Time | Problems | Result |
|---|---|---|---|---|
| 2026-11-26 | X2 decisions, first version: walking options A–D, weighted table, Jazzy vs Humble | ? *(to fill in)* | – | `X2_decisions.pdf`, first version |
| 2026-12-01 | Decisions, second version: walking AI, Nav2 + slam_toolbox, SDK interfaces, measuring nodes; plan X0–X6 | ? *(to fill in)* | P-X01 | `X2_decisions.pdf` (11 pages), `plan.md` |
| 2026-12-01 | Plan corrections: SDK integration section, branch name; verified the "optional modules" claim | ? *(to fill in)* | P-X02, P-X03, P-X04 | `plan.md` §3, decisions §3 |
| 2026-12-01 | Real-robot review of the plan: SDK docs on computers, containers, network, LiDAR bandwidth; ROS apt index for arm64 | ? *(to fill in)* | P-X05, P-X06, P-X07, P-X08 | Plan rewritten (X4 odometry, X8 rehearsal, R0–R5); decisions §8 |
| 2026-12-01 | Decisions PDF readability: packed paragraphs split into lists, plainer table explanations, colour legends on Fig. 1–3 | ? *(to fill in)* | – | `X2_decisions.pdf` (16 pages) |
| 2026-12-02 | Decisions §3: what exactly is reused; overview and reuse diagrams (Fig. 1, Fig. 4) | ? *(to fill in)* | P-X09 | `X2_decisions.pdf`, `plan.md` §2 |
| 2026-12-02 | Decisions: exact numbers instead of vague quantities; "is the simulation a digital twin?" (§8) | ? *(to fill in)* | – | `X2_decisions.pdf` |
| 2026-12-02 | **X0** image with `robot` and `sim` targets: Dockerfile, compose, Makefile (`build-robot`, `arm64-setup`, `build-arm64`, `versions`), README section | ? *(to fill in)*; `make build` alone took 48 min 31 s (downloads) | P-X10, P-X11 | `x2nav:humble` 3.19 GB, `x2nav:humble-robot` 1.78 GB; `x2nav:humble-robot-arm64` 1.67 GB, built emulated in 9 min 39 s (2026-12-02), runs as `aarch64` |
| 2026-12-02 | **X1** X2 standing in the House: `make model` (URDF download + `make_x2_model.py`), House model copied, `house.world` ported to Fortress, `sim.launch.py`, `pose`/`rtf` targets, RViz view, README section | ? *(to fill in)* | P-X12, P-X13, P-X14, P-X15, P-X16 | Stands still 60 s at (-2.0, -0.8); real-time factor 1.00 with `GUI=0` (2,460 samples), about 0.92 with the window (1 reading); LiDAR frame 0.978 m above the floor. **Confirmed by the user 2026-12-02** |
| 2026-12-02 – 03 | **X2**: `aimdk_msgs` subset (14 files), `mc_sim.py`, `velocity_adapter.py` skeleton, `x2_interface.launch.py`, velocity plugin and bridge, `teleop` and `mc-echo` targets, README section | ? *(to fill in)* | P-X17, P-X18, P-X19 | `aimdk_msgs` built in 33.5 s; MC commands move the model on open floor; `shape()` (user's decisions, 2026-12-03): too fast → slowed to the limit, too slow → raised to the start threshold; `/cmd_vel` 0.1 m/s moved the robot 0.41 m in about 2 s. **Confirmed by the user 2026-12-03** |
| 2026-12-03 | **X3** chest LiDAR: `gpu_lidar` in the model, Sensors system, bridge with the robot's QoS, `pointcloud_to_laserscan`, RViz cloud and scan, `box` targets, README section | ? *(to fill in)* | P-X20 | Real-time factor 1.00 with `GUI=0`; cloud 192 × 144, 884,736 bytes (8.8 MB/s); RELIABLE + TRANSIENT_LOCAL; box test passed headless. **Confirmed by the user 2026-12-03** |
| | **Stage 1 total so far** | **?** | | Plan estimate for stage 1: 23.5 h |

## 2. Problems

The table below indexes every problem; details follow.

| ID | Date | Slice | Problem | Status |
|---|---|---|---|---|
| P-X01 | 2026-12-01 | Planning | Wrong claim: "the X2 turns at most 0.2 rad/s" | Solved |
| P-X02 | 2026-12-01 | Planning (X2) | The plan pointed to an incomplete copy of `aimdk_msgs` | Solved in the plan |
| P-X03 | 2026-12-01 | Planning | "AgiBot's modules are closed" was imprecise: the SDK and its docs are public | Solved: reworded |
| P-X04 | 2026-12-01 | X2 | The SDK's licence is not declared | Open; decided: commit only the 14 definition files we use (2026-12-02) |
| P-X05 | 2026-12-01 | Planning | Wrong assumption: Cyclone DDS "to match AgiBot"; the robot uses Fast DDS | Solved in the plan |
| P-X06 | 2026-12-01 | Planning (X4) | The real robot publishes no odometry, and no LiDAR odometry exists as a Humble apt package | Decided: KISS-ICP from source |
| P-X07 | 2026-12-01 | Planning (R2) | AgiBot's PC2 container mounts the robot's `/opt/ros` read-only: Nav2 installed in it would be hidden | Decided: run our own image under podman |
| P-X08 | 2026-12-01 | R2 | Running on PC2 needs SSH credentials that only AgiBot support gives | Open: ask early |
| P-X10 | 2026-12-02 | X0 | The colcon workspace built on `main` (Jazzy) was sourced in the Humble container | Solved: `make ws` |
| P-X11 | 2026-12-02 | X0 | slam_toolbox pulls RViz and Qt into the robot image: its layer is 971 MB | Open: accepted for now |
| P-X09 | 2026-12-02 | Planning (X5) | "Reuse slam_toolbox and Nav2" was ambiguous: it could be read as reusing the TurtleBot map | Solved: reworded |
| P-X12 | 2026-12-02 | X1 | Spawn refused: 5 joints have the same name as their child link | Solved: joints renamed `*_joint` |
| P-X13 | 2026-12-02 | X1 | AgiBot's 9 mesh collision shapes ran the simulation at 0.01x real time | Solved: primitive shapes only |
| P-X14 | 2026-12-02 | X1 | The standing X2 crept and turned on its 5 mm foot spheres | Solved: flat sole boxes |
| P-X15 | 2026-12-02 | X1 | The X2 drifted at main's spawn point: its arms touched Wall_108 | Solved: spawn moved 0.3 m to (-2.0, -0.8) |
| P-X16 | 2026-12-02 | X1 | Wrong assumption in the plan: URDF v1.4.0 is the "X2 Ultra -N", not our "X2 Ultra" | Solved: v1.3.0 |
| P-X17 | 2026-12-02 | X2 | Pushed by the velocity plugin, the frozen robot tripped on its feet and fell | Solved: frictionless soles |
| P-X18 | 2026-12-02 | X2 | The sole friction setting was silently dropped when Gazebo merged the links | Solved: collision named like its link |
| P-X20 | 2026-12-03 | X3 (Part 1, planning) | Wrong assumption: the LiDAR sees 120° horizontally. On the X2 it is mounted on its side: 90° horizontal, 120° vertical | Solved in the simulation and the X2 docs; Part 1 report to correct |
| P-X19 | 2026-12-02 | X2, X6 | The real MC ignores speeds below 0.2 m/s (forward, sideways) and 0.1 rad/s (turning) | Open: modelled in `mc_sim`; matters for Nav2's slow final approach |

### P-X01 · Wrong turn-speed limit
- **Problem.** The first decisions PDF said the X2 turns at most 0.2 rad/s, "five times slower than the TurtleBot", whichever walking option is chosen.
- **Cause.** The limit was read from the open-source walking policy's README (`extra/mc-rl`: tested range ±0.2 rad/s) and applied to the robot. The robot's built-in motion control (MC) has its own bounds: in LOW speed mode, forward −1.0 to 0.8 m/s, sideways ±1.0 m/s, turn ±1.0 rad/s (SDK 5.1.2).
- **Solution.** Decisions §2 corrected with a "two speed limits" box. The adapter takes its bounds as parameters (MC LOW by default; the policy's range for option B).

### P-X02 · Incomplete `aimdk_msgs`
- **Problem.** The plan and decisions §4 said to copy `aimdk_msgs` from `extra/x2_rl_deploy/aimdk_msgs`.
- **Cause.** The SDK ships two copies. `extra/x2_rl_deploy/aimdk_msgs` has 18 `.msg`/`.srv` files (only what the MuJoCo simulator needs) and has **no** `McLocomotionVelocity` or `SetMcInputSource`. The full package is `src/aimdk_msgs` (121 files). Found by counting the files and searching for the message names.
- **Solution.** The plan (§2, §3, X2) and decisions §4 now use `src/aimdk_msgs`.

### P-X03 · "Closed" was imprecise
- **Problem.** Decisions §3 said AgiBot's SLAM and navigation modules "are closed, need activation by after-sales support, and do not exist in any simulator". The SDK and its documentation are public online, so "closed" was unclear.
- **What was checked.**
  - Docs 5.5, 5.5.2 and 5.5.3, online and in the local copy: each page says "This is an optional component. To use the interfaces described on this page, please contact after-sales technical support." 5.5 adds that the X2 EDU does not support it.
  - The SDK contains the modules' **interface** (message definitions such as `PncTaskRequest` and `GetStoredMapByName`; client examples `slam.py`, `navigation.py`, `get_map.py`, `relocate.py`) but **no program** that does the mapping, localization or planning.
  - AgiBot's simulator configuration (`x2_rl_deploy_mujoco/configuration`) publishes only HAL joints, IMUs, `/aima/hal/odom/state` and a simulator-option topic: no `/slam/...`, `/integrated_command` or `/aima/te/...`.
- **Solution.** Decisions §3 now separates "public interface" from "program not shipped", with a verification table.

### P-X04 · SDK licence not declared
- **Problem.** `src/aimdk_msgs/package.xml` says `<license>TODO: License declaration</license>`. Only `extra/mc-rl` and `src/ruckig` carry a LICENSE file.
- **Impact.** It is unclear whether `aimdk_msgs` may be committed to a public repository.
- **Tried.** Searched the SDK for LICENSE files and licence fields.
- **Checked (2026-12-02).** The "3 Get the SDK" page gives no terms and no direct link: the SDK is downloaded from a button on AgiBot's docs site. So a build-time download cannot be pinned.
- **Decision (2026-12-02).** 4 options weighed: commit the whole SDK (508 MB), download it in the build (no stable link), `make sdk SDK=<path>` (a fresh clone fails from X2), or commit only the definitions we use. Chosen: the last. 14 of 121 files in X2 (3.4 KB), 29 in X8, copied unchanged and credited in `src/aimdk_msgs/README.md` (plan §3).
- **Next.** Ask AgiBot about the licence together with P-X08. If they object: gitignore `src/aimdk_msgs/` and add `make sdk SDK=<path>`.

### P-X05 · Cyclone DDS was the wrong middleware for the robot
- **Problem.** The decisions (§6) chose Cyclone DDS "to match AgiBot".
- **Cause.** The choice came from AgiBot's MuJoCo simulator (`start_sim.sh` sets `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`). The robot itself uses **Fast DDS**: AgiBot's container sets `FASTRTPS_DEFAULT_PROFILES_FILE=/etc/ros_dds_configuration.xml`, mounted from the firmware's `/home/agi/.aima/env/ros_dds_configuration.xml` (SDK 4.4).
- **Solution.** Stage 1 keeps Humble's default, Fast DDS (one package fewer). Cyclone only inside the optional MuJoCo stage, in its own container.

### P-X06 · No odometry on the real robot
- **Problem.** Nav2 and slam_toolbox need `odom → base`. The robot's topic list (`topics_and_services`, 82 entries) has no odometry and no `/tf`. `/slam/lidar_odom` is a pose in AgiBot's own map (optional module), not odometry.
- **Checked.** packages.ros.org, jammy, amd64 and arm64: Nav2, slam_toolbox, `pointcloud_to_laserscan`, `ros_gz`, `robot_localization` exist; **no** KISS-ICP or FAST-LIO2 package.
- **Decision.** KISS-ICP (LiDAR only, no IMU calibration) built from source, used in simulation from slice X4 so the simulation has the same drift as the robot. To confirm on the robot in R0: whether `/aima/hal/odom/state` exists there.

### P-X07 · AgiBot's container would hide Nav2
- **Problem.** SDK 4.4: from v1.2.0, programs on PC2 must run in a container. AgiBot's `run.sh` starts it with rootless podman and `-v /opt/ros:/opt/ros:ro`, so the robot's ROS replaces the image's. Nav2 and slam_toolbox installed in that image would be invisible.
- **Decision.** Run our own `robot` image (arm64, Humble, Nav2) under podman with `--network=host` and the Fast DDS profile, without the `/opt/ros` mount. To test in R2.

### P-X08 · SSH credentials for PC2
- **Problem.** SDK 4.3.1: "SSH login (credentials require technical support)". Without them nothing can be installed on PC2.
- **Impact.** Laptop-only work is limited to R0–R1: the SDK says LiDAR subscriptions across computers are "not recommended" (~10 MB/s), and a cable cannot follow a walking robot.
- **Next.** Ask AgiBot support for the credentials, the firmware version and the `ROS_DOMAIN_ID` as soon as robot access is planned.

### P-X09 · "Reuse" was ambiguous
- **Problem.** Decisions §2–3 said the project "reuses" slam_toolbox and Nav2, without saying what. Read as "reuse the map", it is wrong.
- **Cause.** The TurtleBot map (`maps/house`) was made by a 360° LiDAR under 0.2 m; the X2's LiDAR is at 0.978 m (measured in X1; first estimate 1.02 m) with 120°, so it sees different obstacles.
- **Solution.** Decisions §3 now separates: programs reused as is; settings and launch files reused with changes (`robot_radius` 0.14, laser range 3.5 m, stamped velocity, speeds); map rebuilt in X5. Fig. 1 (whole project) and Fig. 4 (§3) show it.

### P-X10 · Jazzy workspace sourced under Humble
- **Problem.** After switching to the Humble image, every `make` target printed `not found: "/opt/ros/jazzy/local_setup.bash"`.
- **Cause.** `install/setup.bash` (gitignored) was generated on `main` with Jazzy and records Jazzy as its underlay. The Makefile sources it after `/opt/ros/humble`.
- **Solution.** `make ws` rebuilds `x2_nav` under Humble (2.3 s) and rewrites `install/setup.bash`. After switching branches, run `make ws` again. If the message comes back, delete `build/`, `install/` and `log/` by hand and rebuild.

### P-X11 · slam_toolbox brings a GUI into the robot image
- **Measured** (`docker history x2nav:humble`, 2026-12-02):

  | Layer | Size |
  |---|---|
  | `ros:humble-ros-base` (base) | ~0.76 GB |
  | slam_toolbox + nav2_map_server | **971 MB** |
  | 10 Nav2 server packages | 44.9 MB |
  | `pointcloud_to_laserscan` | 5.1 MB |
  | user setup | 0.3 MB |
  | **`robot` image total** | **1.78 GB** |
  | Gazebo Fortress (`ros-humble-ros-gz`) + Mesa | 1.4 GB |
  | RViz2 + teleop (their libraries are already in) | 5.4 MB |
  | **`sim` image total** | **3.19 GB** (main's Jazzy image: 3.15 GB) |
- **Cause.** `ros-humble-slam-toolbox` 2.6.10 depends on `rviz_common`, `rviz_default_plugins`, `rviz_rendering`, `rviz_ogre_vendor`, `interactive_markers` and 4 Qt5 libraries (its RViz panel). apt cannot leave them out.
- **Impact.** The robot image carries about 0.9 GB of GUI libraries it never runs. PC2's free disk space is not known yet.
- **Next.** Check PC2's free space in R0. If it is too small: build slam_toolbox from source without its RViz plugin, or copy only the binaries into a smaller image.

### P-X12 · Duplicate frame names refuse the spawn
- **Problem.** `ros_gz_sim create` failed: `Non-unique name[lidar_chest_front] detected ... frame with name[lidar_chest_front] already exists`.
- **Cause.** AgiBot's URDF names 5 fixed joints exactly like their child link (`lidar_chest_front` and 4 cameras). Gazebo merges fixed joints into 1 body and turns both the joint and the link into frames, so the name appears twice. ROS accepts it, because joints and links live in separate namespaces there.
- **Solution.** `make_x2_model.py` renames those joints `<name>_joint`. TF frames come from link names, so no frame changes; `lidar_chest_front` still matches the SDK's LiDAR `frame_id`.

### P-X13 · Mesh collision shapes: 0.01x real time
- **Problem.** With AgiBot's `x2_ultra_simple_collision.urdf` as given, the real-time factor was 0.01.
- **Cause.** The "simple" file still has 9 mesh collision shapes, the largest 8.5 MB (torso) and 4.8 MB (knee). Mesh-to-mesh contact is expensive for the physics engine.
- **Solution.** Keep only the primitive shapes (spheres, cylinders, boxes): 40 shapes. Real-time factor 1.00 with `GUI=0`. Trade-off: the torso and knees have no collision; they matter only for touching walls, and Nav2's footprint keeps the robot away from walls anyway (X6).

### P-X14 · The standing robot crept on its foot spheres
- **Problem.** On open floor the frozen X2 turned by 0.34 rad in 30 s and leaned 4°.
- **Cause.** Each foot touches the floor through 12 spheres of 5 mm radius. Point contacts on a rigid 42 kg body give contact forces that never balance exactly, so the body slides a little every step.
- **Solution.** The spheres within 5 mm of the floor are replaced by 1 box per foot, 0.214 × 0.130 × 0.010 m, horizontal in the stance. A box on a plane gives 4 stable corner contacts. After the change: no turning on open floor.

### P-X15 · Drift at main's spawn point, next to Wall_108
- **Problem.** At (-2.0, -0.5), main's spawn and map origin, the X2 still drifted after P-X14. At (2.0, -2.0), on open floor, it did not.
- **Cause.** The spawn point is 0.25 m from Wall_108; the X2's collision shapes reach up to 0.47 m from its centre (an upper bound, arms included). The arms started inside the wall and were pushed out.
- **Solution.** Spawn at (-2.0, -0.8), the nearest point with at least 0.55 m clearance: position and orientation unchanged to 6 decimals over 60 s (2026-12-02). Default changed in the Makefile and `sim.launch.py`.
- **Impact.** The map origin moves 0.3 m south of main's. Goals and obstacle points copied from main must be shifted by +0.3 m in y in X5–X7.

### P-X16 · The plan named the wrong URDF version
- **Problem.** The plan said "URDF v1.4.0". `agibot_x2_urdf` has 2 folders: v1.3.0 for the "X2 Ultra" nameplate and v1.4.0 for the "X2 Ultra -N".
- **Check.** v1.3.0's LiDAR frame is `lidar_chest_front`, the `frame_id` of the SDK's LiDAR topic; v1.4.0 uses `lidar_chest_front_link`. GitHub's v1.3.0 matches the SDK's copy except 14 joint limits and 4 mesh filename cases; joint limits do not matter here, because the joints are fixed.
- **Solution.** Use v1.3.0, pinned to commit `575cc6b`. Confirm the robot's nameplate in R0.

### P-X17 · The robot tripped when pushed
- **Problem.** First drive test, 0.3 m/s forward for 3 s through `mc_sim`: the X2 moved 0.09 m instead of about 0.9 m and fell forward (pitch 1.04 rad, then 1.53 rad).
- **Cause.** Gazebo's VelocityControl sets the body's speed, while the feet grip the floor. Friction at the soles, 0.6 m below the centre of mass, makes a torque that tips the 42 kg rigid body forward.
- **Solution.** Friction 0 on both soles (`mu1 = mu2 = 0`): the plugin now slides the robot. On open floor (2.0, -2.0): forward, sideways and turning moved with roll and pitch 0.000000; no motion over 20 s with zero command.
- **Limit.** The robot is frictionless: if it touches a wall it rotates and tilts (seen at reception: roll -0.19 rad after the left arm hit the wall). Nav2's footprint keeps it away from walls from X6; teleop near walls should be slow.

### P-X18 · Friction setting silently dropped
- **Problem.** After adding `<gazebo reference="left_ankle_roll_link"><mu1>0</mu1>…` the converted SDF (`ign sdf -p`) had no `<mu>` at all, with no warning. Setting it on the root `base_footprint` gave 0 of 18 collisions either.
- **Cause.** Gazebo merges all fixed-joint links into `base_footprint`; its URDF converter then finds the merged collisions belonging to a `<gazebo reference>` by name. The sole box was named `left_ankle_roll_sole`, so nothing matched.
- **Solution.** Name each sole box like its link (`left_ankle_roll_link`). The SDF then shows `<mu>0</mu>` on both soles. Check with `ign sdf -p models/x2_ultra/x2_ultra_sim.urdf | grep "<mu>"`.

### P-X19 · Start thresholds of the real motion controller
- **Found.** The SDK example `mc_locomotion_velocity.py` refuses speeds between 0.005 and 0.2 m/s (forward, sideways) or 0.1 rad/s (turning): "mc has thresholds to start movement". The plan did not know this.
- **Impact.** Nav2's controller slows down near the goal. Below 0.2 m/s the real robot would not move, so it could stop short of the goal (X6, X7).
- **Done in X2.** `mc_sim` copies the thresholds (no motion below them), so the problem shows in simulation. `velocity_adapter.shape()` decides what to send below them. Test: 0.1 m/s and 0.05 rad/s moved nothing.
- **Decided (2026-12-03).** `shape()` raises a too-slow request to the threshold, keeping its sign (0.1 → 0.2 m/s), so the robot always moves when asked. Cost: it cannot move slower than 0.2 m/s, so it may overshoot a goal.
- **Next.** X6: check whether Nav2 reaches goals with these thresholds; R2: measure what the real robot does below them.

### P-X20 · The LiDAR's 120° is vertical, not horizontal
- **Problem.** Part 1, the plan and the decisions doc said the chest LiDAR sees 120° horizontally and 90° vertically, with the floor hidden within 1.0 m.
- **Found.** The SDK's sensor table (1.6.2) gives the E1R's own field of view, 120° × 90°. The SDK's FOV diagram (1.6.1) shows the X2's: **LiDAR VFOV 120°, LiDAR HFOV 90°**. The URDF's −90° roll of `lidar_chest_front` is the sensor turned on its side, and SDK 5.4.1 says the cloud is in that native frame ("no axis reordering").
- **Consequences.**
  - `/scan` covers ±45°, not ±60°: 145 beams of 0.625°.
  - The lowest ray points 60° down from 0.978 m, so the floor is seen from about 0.56 m ahead, not 1.0 m. The steeper corners of the view reach even closer (floor points at 0.27 m).
  - Even fewer walls per scan for slam_toolbox and AMCL (X5, X6).
- **Check in simulation.** A box 1.5 m ahead and 0.4 m to the left appears in `/scan` between +8.7° and +21.2° at 1.37–1.45 m. The geometry predicts +10.5° to +22.2° and 1.40 m at +15°.
- **Solution.** The Gazebo sensor sits in the `lidar_chest_front` frame with the E1R's own 120° × 90°, so the roll does the rest. Corrected: plan, decisions doc, Fig. 1 and Fig. 4. **Still to correct:** the Part 1 report (`docs/report/report.md`, sensor table row 1).

## 3. Notes and open questions

- ~~❓ Real-robot odometry~~: decided, KISS-ICP (P-X06).
- ❓ Does the robot publish `/tf`? AgiBot's Foxglove layout shows a TF tree, but `/tf` is not in the topic list. Check in R0.
- ❓ Do AgiBot's `slam`, `pnc` or `perception` apps run by default and publish `/map` or MC commands? Check in R0.
- `compose.yaml` sets `ROS_LOCALHOST_ONLY=1` (Humble has no `ROS_AUTOMATIC_DISCOVERY_RANGE`). On the robot it must be off, or our nodes cannot see AgiBot's: set in X8's robot launch.
- `McLocomotionVelocity.header` is AgiBot's `MessageHeader` (stamp, frame_id, sequence, meas_stamp), not `std_msgs/Header`.
- The SDK's own example names its input source `node.locomotion_velocity`, but the docs (5.1.3) ask for the `sdk_` prefix. We follow the docs: `sdk_x2_nav`.
