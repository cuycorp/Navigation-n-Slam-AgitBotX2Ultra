# Part 2: technology stack and technical decisions

Navigation and SLAM internship homework (AgiBot X2 Ultra) · Francesca Camarena · 8 November 2026
Decision document, written before ticket T1. Facts were checked online on 2026-11-08 (see Resources).

> **In one line:** run **ROS 2 Jazzy** in Docker with **Gazebo Harmonic**, a **TurtleBot3 Burger** in the **TurtleBot3 House** world, **slam_toolbox** for the map, and **Nav2** (AMCL + Regulated Pure Pursuit) for navigation. Use **Gazebo's own pose** as the ground truth when measuring the arrival error.

## Decisions at a glance

| Layer | Decision | Version | Main reason |
|---|---|---|---|
| Host | Docker on Ubuntu 25.10 | already set up | The host has no ROS 2 packages (`solution.md`, P-001) |
| ROS 2 | **Jazzy Jalisco** (Ubuntu 24.04 in the container) | LTS, supported until May 2029 | All the needed packages exist as binaries, and it pairs with Gazebo Harmonic |
| Simulator | **Gazebo Harmonic** (gz-sim 8) | LTS | Official simulator for Jazzy. TurtleBot3 and Nav2 ship examples for it |
| Robot | **TurtleBot3 Burger** | `turtlebot3_gazebo` 2.3.x | Simulates a LiDAR and an IMU only, with no camera to render |
| World | **TurtleBot3 House** | ships with `turtlebot3_gazebo` | Rooms, doors and furniture, like an office. Nothing to build |
| SLAM | **slam_toolbox**, online async | Jazzy binary | Nav2's default. Saves the map and the pose graph |
| Localization | **AMCL** (Nav2) | Jazzy binary | Default. Fallback: slam_toolbox localization mode |
| Planner and controller | **NavFn** + **Regulated Pure Pursuit** | Nav2 Jazzy | Light on the CPU. Has settings for slow approach and turning in place |
| Ground truth | Gazebo pose publisher + `ros_gz_bridge` | gz-sim 8 | Gives the true pose, which is needed for the 5-run error table |
| Tools | RViz2, `teleop_twist_keyboard`, `rclpy` + `nav2_simple_commander`, Make + Compose | Jazzy | One standard tool per job |

---

## 1. The stack the brief makes mandatory

**Direct answer.** The brief fixes very little. It requires **ROS 2**, a **simulation you set up yourself**, **a SLAM package**, **Nav2 or your own code** for navigation, and a **Git repository** that reviewers can run from a fresh install. The distribution, simulator, robot, world and every package are your choice, but you must give their exact versions.

| Requirement | What the brief says | Consequence |
|---|---|---|
| ROS 2 | "in a ROS 2 simulation you set up yourself" | Any distribution. Report the exact one |
| Simulator | Not named; "give the exact versions (OS, ROS 2 distribution, simulator)" | Free choice. Report the version |
| Robot and world | "A standard robot and an existing world are fine", "an indoor world that looks like an office" | Reuse, don't build |
| SLAM | "a SLAM package of your choice"; save the map and comment on its quality | Must output a map you can save |
| Navigation | "with Nav2 or your own code"; explain each component | Nav2 is expected, but not imposed |
| Precise arrival | 5 cm and 5°, 5 runs, explain how the error was measured | Needs a ground-truth source |
| Obstacle | an object placed on the path after mapping | The simulator must let you add objects |
| Delivery | Git repository, README from a fresh install, launch and parameter files, code, saved map, report (PDF or MD) | Everything must be scripted and reproducible |

Your own setup adds two fixed pieces. **Docker**, because Ubuntu 25.10 has no ROS 2 packages and GPU passthrough is already verified (P-001). **Git and GitHub**, because the repository and remote already exist.

## 2. What is still missing, and what each piece does

**Direct answer.** Eight layers are still open: the ROS 2 distribution, simulator, robot, world, SLAM package, navigation plugins, ground-truth source and the small tools around them. Each one maps to a Part 2 task.

| Missing piece | What it provides | Needed for | Decided in |
|---|---|---|---|
| ROS 2 distribution and base image | The middleware, the package set and its versions | All tasks | §4 |
| Simulator | Physics, simulated LiDAR and odometry, a bridge to ROS | 2.1–2.5 | §4 |
| Robot model | URDF/SDF, LiDAR, differential drive, `odom → base_footprint` | 2.1–2.5 | §5 |
| Office-like world | Walls, rooms and doors to map and navigate | 2.1, 2.2 | §5 |
| SLAM package | Builds the map from `/scan` and odometry | 2.2 | §6 |
| Localization on the saved map | Publishes `map → odom` | 2.3, 2.4 | §6, §7 |
| Planner, controller, costmaps | Path, velocity commands, obstacle handling | 2.3, 2.4, 2.5 | §7 |
| Ground truth | The true pose, to compute the real arrival error | 2.4 | §8 |
| Teleoperation | Driving the robot while mapping | 2.2 | fixed: `teleop_twist_keyboard` |
| Visualization | Map, costmaps, path, screenshots for the report | 2.2–2.5 | fixed: RViz2 |
| Scripting | Sending goals; running and logging the 5 runs | 2.3, 2.4 | fixed: `rclpy` + `nav2_simple_commander` |
| Analysis | Error table: mean and max over 5 runs | 2.4 | fixed: CSV + a short Python script |
| Task runner | One command per step, which the README reuses | Delivery | fixed: Make + Docker Compose |

The "fixed" rows have one obvious standard tool each, so they aren't compared below. Adding a second tool for the same job would break the light-stack rule.

## 3. Your computer, and what it can run

**Direct answer.** The laptop can run the whole pipeline. **Memory is the real limit, not the CPU or the GPU.** Close the browser and other heavy apps while the simulation runs, render only what you need, and avoid plugins that use a lot of CPU.

| Component | Specification (measured on 2026-11-08) | Consequence |
|---|---|---|
| CPU | Intel i7-8565U: 4 cores and 8 threads, 1.8 GHz base and 4.6 GHz boost, 15 W laptop chip | Under sustained load it slows down to stay within 15 W. Physics, SLAM and Nav2 share 4 cores, so avoid CPU-heavy plugins. One example: Nav2 Jazzy's default controller, MPPI, samples 2000 trajectories of 56 steps at each control cycle |
| RAM | 14 GiB total. At the check: 11 GiB used, 3.2 GiB available, 2 of 4 GiB swap in use, with desktop apps open | **The main constraint.** Free memory before running the simulation, and measure it with `docker stats` in T1 |
| GPU | Intel UHD 620 (Mesa), OpenGL 4.6, `/dev/dri` passthrough verified | Gazebo Harmonic's renderer needs OpenGL 3.3 or newer, so it works. Without an NVIDIA RTX card, Isaac Sim is out. Avoid simulated cameras |
| Disk | 310 GB free | No constraint |
| OS | Ubuntu 25.10 | ROS 2 runs in Docker |

**Practical rules:**
- Run the Gazebo server headless and keep RViz as the only window, or open the Gazebo window only to place the obstacle.
- Pick a robot without a camera.
- Prefer Regulated Pure Pursuit to MPPI.
- Record RAM and the real-time factor once in T1, so the report has numbers rather than impressions.

## 4. Alternatives for each open layer

Each alternative is scored 1–3 (●●● is best) on your three criteria:
- **Ease:** how fast you get to a working result.
- **Growth:** how much room it leaves to add complexity later, for example the X2's constraints or 3D sensing.
- **Light:** CPU, RAM and GPU load on this laptop.

| Layer | Alternative | Ease | Growth | Light | Key fact | Pick |
|---|---|---|---|---|---|---|
| ROS 2 | Humble (Ubuntu 22.04) | ●●○ | ●●○ | ●●● | Same distribution as the X2. End of life May 2027. Gazebo Classic, used by the plan, reached end of life in January 2025 | |
| | **Jazzy (Ubuntu 24.04)** | ●●● | ●●● | ●●● | LTS until May 2029. Officially paired with Harmonic. TurtleBot3 2.3.x and Nav2 are maintained for it | ✔ |
| | Lyrical (Ubuntu 26.04) | ●○○ | ●●● | ●●● | Newest LTS (May 2026), but the `navigation2` and `nav2_bringup` packages are reported missing from apt ([rosdistro #53937](https://github.com/ros/rosdistro/issues/53937)) | |
| Simulator | **Gazebo Harmonic** | ●●● | ●●● | ●●○ | Standard for Jazzy. Official TurtleBot3 and Nav2 simulations. Ground-truth plugins built in | ✔ |
| | Webots | ●●○ | ●●○ | ●●● | Lighter GUI, and `webots_ros2` includes a TurtleBot3. Its navigation examples date from Foxy, and Nav2 docs rarely use it | |
| | MuJoCo | ●○○ | ●●● | ●●● | Has the official X2 model, but no ROS bridge and no LiDAR out of the box: you would write the simulation node and a ray-cast LiDAR yourself (plan Phase 2) | |
| Robot | **TurtleBot3 Burger** | ●●● | ●●○ | ●●● | LiDAR (360°, 10 Hz, 0.12–3.5 m) and IMU only. LiDAR about 17 cm above the floor | ✔ |
| | TurtleBot3 Waffle | ●●● | ●●○ | ●●○ | Same LiDAR, plus a camera that has to be rendered. Larger footprint | |
| | TurtleBot4 (Nav2 minimal simulation) | ●●○ | ●●● | ●●○ | Nav2's default demo robot on Jazzy. LiDAR range 0.164–20 m. Its worlds are a depot and a warehouse, not offices | |
| World | **TurtleBot3 House** | ●●● | ●●○ | ●●○ | Rooms, doors and furniture, installed with the robot | ✔ |
| | Nav2 depot or warehouse | ●●● | ●○○ | ●●○ | Ready for TurtleBot4, but large open halls, not an office | |
| | Custom generated office (plan's `make_office.py`) | ●○○ | ●●● | ●●● | Exact office layout, but never opened in Gazebo (plan risk U2) and would need porting to Harmonic | |
| SLAM | **slam_toolbox** | ●●● | ●●○ | ●●○ | Nav2's default. Graph SLAM with loop closure. Saves the map and the pose graph. Has a localization mode | ✔ |
| | Cartographer | ●○○ | ●●○ | ●●○ | Good maps, but the ROS fork is "only maintained in a limited capacity", and it has many parameters | |
| | RTAB-Map | ●○○ | ●●● | ●○○ | 3D with LiDAR or cameras. Heavy. Fits the X2's 3D LiDAR, so keep it for "one more week" | |
| Controller | **Regulated Pure Pursuit (RPP)** | ●●● | ●●○ | ●●● | Simple path follower. Slows down near the goal and can turn in place | ✔ |
| | MPPI (Jazzy default) | ●●○ | ●●● | ●○○ | Smooth paths, but samples 2000 trajectories at each control cycle | |
| | Graceful Controller | ●●○ | ●●○ | ●●● | Built to converge on the final pose. Fallback if RPP misses 5 cm / 5° | |
| Ground truth | **Gazebo pose publisher + `ros_gz_bridge`** | ●●○ | ●●● | ●●● | Exact pose from the simulator, as a ROS topic | ✔ |
| | Reading `gz topic` from a script | ●●○ | ●○○ | ●●● | Works, but the data stays outside ROS and is harder to log | |
| | Measuring in RViz by hand | ●●● | ●○○ | ●●● | Not rigorous enough for the error table | |

**Conclusion.** Jazzy and Harmonic are the only pair where every piece you need ships as a binary and is maintained today. Humble pushes you to the older Gazebo Fortress, or to an end-of-life simulator. Lyrical still lacks Nav2's main packages. Everything else follows the default Jazzy path, so you spend your hours on the graded tasks rather than on integration work. The one exception is the controller: RPP replaces the default MPPI because your laptop has only four cores.

---

## 5. Decision 1: robot and simulated world

| Criterion | TurtleBot3 Burger + House | TurtleBot4 + Nav2 depot | TurtleBot3 + custom office |
|---|---|---|---|
| Install | One apt package (`turtlebot3_gazebo`) | Nav2's own simulation packages | One package plus a world to port and debug |
| Looks like an office | Yes: rooms, doors, furniture | No: open warehouse | Yes, by design |
| LiDAR range vs world size | 3.5 m: enough indoors, short in big rooms | 20 m: comfortable | 3.5 m in an 18 × 12 m office: probable gaps |
| Rendering load | LiDAR only | Robot with cameras | LiDAR only |
| Nav2 examples | Many, for TurtleBot3 | Nav2's default (`tb4_simulation_launch.py`) | Same as TurtleBot3 |
| Risk for the 12 h budget | Low | Low | High: it has never been loaded (U2) |

**Decision: TurtleBot3 Burger in the TurtleBot3 House world.** It is the only option that is already office-like, installs in one step and renders nothing but a LiDAR. The short 3.5 m LiDAR range is a known limit: note it in the map-quality comment rather than working around it. Pick "reception" (the entrance) and "meeting room" (a room behind a door) on the map after mapping.

To check in T1:
- set `TURTLEBOT3_MODEL=burger`;
- see whether the first launch downloads models from Gazebo Fuel, which matters for the "fresh install" README;
- set Nav2's `robot_radius` (default 0.22 m) to the Burger's size.

## 6. Decision 2: SLAM package and the map

| Criterion | slam_toolbox | Cartographer | RTAB-Map |
|---|---|---|---|
| Method | Graph SLAM: scan matching plus pose-graph optimization | Submaps plus loop-closure search | Graph SLAM with LiDAR or camera features, 2D or 3D |
| Output | 2D occupancy grid, plus the serialized pose graph | 2D or 3D grid | 2D grid, 3D cloud, database |
| Loop closure | Yes | Yes | Yes |
| Jazzy binary | Yes | Yes, maintenance limited | Yes |
| Tuning effort | Low: the defaults work with TurtleBot3 | High | Medium to high |
| CPU and RAM | Low | Medium | High |
| Nav2 integration | Native (`slam:=True` in Nav2's bringup) | Manual | Manual |
| What you learn | The core loop: scans → graph → loop closure → map | The same, with more knobs | 3D and visual SLAM (useful for the X2 later) |

**Decision: slam_toolbox in online async mode.** It is the shortest path to a good 2D map, it uses little CPU, and it plugs straight into Nav2. Its localization mode is a ready fallback if AMCL turns out too imprecise in §8. RTAB-Map is the right next step for the X2's 3D LiDAR, so it goes under "one more week", not into this build.

### What the produced map is

- **Dimensionality: 2D.** A top view of a single horizontal slice at the LiDAR's height, about 17 cm above the floor on the Burger. Anything above or below that slice doesn't exist in the map.
- **Format:** `map.pgm` (a grayscale image) plus `map.yaml`, which holds:
  - `resolution` (0.05 m per pixel by default);
  - `origin` (the pose of the bottom-left pixel);
  - the thresholds `occupied_thresh` and `free_thresh`.
- **Cell values:** free, occupied or unknown.
- **Features:** walls, door frames and furniture legs, wherever the LiDAR slice crosses them.
- **What it doesn't contain:**
  - height (desk tops, for example);
  - meaning, such as "this is room B";
  - glass, if the LiDAR passes through it.
- **Extra files:** slam_toolbox can also save its pose graph (`.posegraph` + `.data`), so you can continue mapping later or localize against the graph.

### What makes a good map, and why it matters

| Property | What it looks like | Why it matters |
|---|---|---|
| Geometric accuracy | Correct scale, straight walls, right angles. A corridor measures its real width | A goal given in metres must land where it is in the real building |
| Global consistency | Loops closed, one sharp line per wall, no double walls | AMCL compares each scan with the walls. Two copies of a wall split the particles and make the pose jump |
| Completeness | No unknown holes where the robot drives | The planner has nothing reliable to plan through, and goals inside unknown space can fail |
| Static content only | No "ghost" obstacles from people or chairs that moved | Ghosts can block a doorway in the global plan |
| Distinctive geometry | Enough corners and openings, not only long uniform corridors | In a featureless corridor, localization can slide along the corridor axis |
| Suitable resolution | 5 cm cells as a baseline | Resolution limits how finely scans can be matched. 5 cm cells with a 5 cm target leaves no margin |

**Real use case.** A reception robot walks a visitor to meeting room B. During mapping, the corridor loop wasn't closed properly, so the door to room B appears twice, 30 cm apart. AMCL locks onto the wrong copy. The robot thinks it's centred in the doorway while it's actually 30 cm to one side: it brushes the door frame and stops 30 cm from the spot it was given. That is six times the 5 cm target, with a visitor watching. A second common case: chairs mapped overnight in the lobby are moved the next morning. The map now shows a blocked passage, so the robot takes a long detour or reports that no path exists.

For the X2 itself, a 2D slice at floor level misses desk tops at chest height. That is a direct link to Part 1: a humanoid needs 3D obstacle sensing in its costmap.

## 7. Nav2: what it is and how it works

**Direct answer.** Nav2 is ROS 2's navigation stack. It is a set of **servers**, each a lifecycle node that loads **plugins**, coordinated by a **behaviour tree**. Given a map, a pose estimate and a goal, it plans a path, follows it, avoids obstacles and tries recovery actions when it's stuck.

```
goal (RViz or script) ──► bt_navigator (behaviour tree: replan at 1 Hz, retry, recover)
                              ├─► planner_server ── global path, on the global costmap
                              ├─► controller_server ─ velocity commands, on the local costmap
                              │                       + goal checker ("arrived?") + progress checker
                              └─► behavior_server ── spin · back up · wait (recoveries)
controller ─► velocity_smoother ─► collision_monitor ─► /cmd_vel ─► robot

map_server ─► /map        amcl: /scan + /map + odometry ─► TF map → odom
robot (Gazebo) ─► /scan, TF odom → base_footprint
```

| Component | Role | Jazzy default | Our choice |
|---|---|---|---|
| `map_server` | Serves the saved map on `/map` | – | the saved map |
| `amcl` | Particle-filter localization. Publishes `map → odom` | 2000 particles max, likelihood-field laser model | default |
| Global costmap | Static map + obstacle layer + inflation, for planning | 0.05 m cells | default |
| Local costmap | Rolling window around the robot (voxel + inflation), for control | 0.05 m cells | default |
| `planner_server` | Computes the path from the robot to the goal | NavFn | NavFn |
| `controller_server` | Follows the path at 20 Hz. Also hosts the goal checker | MPPI; goal checker 0.25 m / 0.25 rad | **RPP**, tighter tolerances (§8) |
| `bt_navigator` | Runs the `NavigateToPose` tree: replans every second, retries, recovers | default tree | default |
| `behavior_server` | Recovery actions: Spin, BackUp, Wait, DriveOnHeading | – | default |
| `smoother_server`, `velocity_smoother` | Smooth the path, and limit acceleration | Simple smoother | default |
| `collision_monitor` | Slows or stops if something enters zones around the robot | in the default bringup | default |
| `lifecycle_manager` | Starts the servers in order and restarts them | – | default |

**One control cycle.**
1. The robot publishes `/scan` and odometry.
2. AMCL corrects the drift and publishes `map → odom`.
3. The costmaps add what the scan sees on top of the static map.
4. The behaviour tree asks the planner for a path once per second.
5. The controller turns the path into `/cmd_vel` 20 times per second.
6. The goal checker ends the task when the pose is within tolerance.

**Unexpected obstacle (task 2.5).**
1. The obstacle layer marks the object from `/scan`, and inflation adds a cost band around it.
2. The controller slows down, and at the next replan (within 1 s) the planner goes around it.
3. If no path exists, the tree runs its recoveries, then aborts: clear the costmaps, spin 90°, wait 5 s, back up 30 cm.

The saved map never changes: the object exists only in the costmaps.

**Scripting.** `nav2_simple_commander.BasicNavigator` provides `setInitialPose`, `goToPose`, `isTaskComplete` and `getResult`. That is enough for the "reception → meeting room" script and the 5 runs.

## 8. Measuring the error, and reducing it

**Direct answer.** Measure the **true** error by comparing the simulator's ground truth with the goal. Measure the **localization** error separately, by comparing AMCL with the ground truth. The robot stops where it *believes* the goal is, so the true error is roughly its stopping error plus its localization error.

Reduce the error first with parameters only: goal-checker tolerances, a slow final approach, a final turn in place, and more frequent AMCL updates. If that isn't enough, make one small change to the stack, such as a final-approach node.

### Three errors to keep apart

| Error | Computed as | Data | What it tells you |
|---|---|---|---|
| **Arrival (true)** | ground truth − goal | Gazebo pose via `ros_gz_bridge` | What the brief asks for |
| **Localization** | AMCL estimate − ground truth | `/amcl_pose` or TF `map → base_footprint`, vs Gazebo | Whether the map or AMCL is the limit |
| **Stopping** | AMCL estimate − goal | TF | Whether the controller or goal checker is the limit |

For each error, position error = `hypot(dx, dy)` and yaw error = `wrap(yaw − goal_yaw)` into (−180°, 180°]. **Align the frames first**: Gazebo reports poses in its world frame, Nav2 in `map`. Either spawn the robot at the map origin, or measure the fixed offset once and apply it.

### Typical ways of measuring

| Method | Where | Precision | Note |
|---|---|---|---|
| **Simulator ground truth** (pose publisher + bridge) | Simulation | Exact | **Our method** |
| TF lookup of the estimated pose | Simulation and real robot | Only as good as localization | Gives the localization and stopping errors only |
| Trajectory comparison with `evo` (APE/RPE) on a rosbag | Simulation and real robot | Whole trajectory, with statistics | Optional, to show localization along the full run |
| Motion capture (Vicon, OptiTrack) | Real lab | Millimetres | Gold standard on a real robot |
| Floor marks plus tape or laser measure, or a fiducial at the goal | Real office | About 1 cm | What a team like Botifull would use on site |

**Protocol for the 5 runs.**
1. Use the same start and the same goal each time, and reset the robot between runs.
2. Wait about 2 s after Nav2 reports success, so the robot has settled.
3. Write one CSV row per run.
4. Report each run, the mean and the max, plus the success rate and duration.
5. Do this once with the default settings (baseline), then again after tuning.

### Workarounds that keep the stack unchanged (parameters only)

| # | Change | Parameter (Nav2 Jazzy) | Why it helps | Cost |
|---|---|---|---|---|
| 1 | Tighten the goal checker | `xy_goal_tolerance` 0.25 → ~0.03 m, `yaw_goal_tolerance` 0.25 → ~0.05 rad (≈ 3°), `stateful: true` | The default accepts any stop within 25 cm and 14°. `stateful` keeps the XY result while the robot turns | If too tight, the robot oscillates or the goal times out |
| 2 | Slow final approach | RPP `approach_velocity_scaling_dist`, `min_approach_linear_velocity`, lower `desired_linear_vel` | Less overshoot when stopping | Slower runs |
| 3 | Turn in place to the final heading | RPP `use_rotate_to_heading` | Corrects the yaw without wide arcs | – |
| 4 | Keep AMCL updating near the goal | `update_min_d` 0.25 → 0.05 m, `update_min_a` 0.2 → 0.05 rad | By default AMCL updates only after 25 cm or 0.2 rad of motion, so the last centimetres use an out-of-date estimate | More CPU |
| 5 | Exact initial pose | `setInitialPose` at the true start pose | AMCL starts already converged | – |
| 6 | Finer map | slam_toolbox `resolution` 0.05 → 0.025 m, then remap | Finer scan matching | Bigger map, more CPU; remap needed |

**A limit to remember:** a tolerance tighter than your localization error doesn't help. If AMCL is 3 cm off, the true error stays around 3 cm, however tight the goal checker is. That is why the localization error goes in the table.

### Minimal changes to the stack, if parameters aren't enough

| Option | What changes | Effort | Note |
|---|---|---|---|
| A. Graceful Controller | Swap the controller plugin; use `prefer_final_rotation` | Configuration only | Designed to converge on the final pose. New tuning needed |
| B. Rotation Shim around RPP | Wrap RPP; use `rotate_to_goal_heading: true` | Configuration only | Takes over at the XY tolerance and turns to the final heading |
| C. Final-approach node | After Nav2 succeeds: turn toward the goal, creep straight, turn to the final yaw, in a closed loop on the AMCL pose | About 50 lines of `rclpy`, roughly 1 h | Good for learning, and fully explainable at the meeting |
| D. slam_toolbox localization instead of AMCL | Change the launch file and configuration; the package is already installed | Under 1 h | Scan matching against the pose graph. Can be more precise than particles |
| E. `opennav_docking` with a marker at the goal | Docking server plus a detector | Heavy: needs a camera and a detector | Against the light-stack rule here. A good "one more week" idea for the real X2 at a reception desk |

**Rule:** ground truth is for **measuring only**. Using it to steer the robot would hide the real problem, because the real X2 has no ground truth.

---

## 9. Compatibility checklist before T1

- **Jazzy pairs with Gazebo Harmonic only.** `plan.md` still uses Humble and Gazebo Classic. Its ground-truth tool also calls `/gazebo/get_entity_state`, a Gazebo Classic service that doesn't exist in Harmonic, so replace it with the pose publisher and `ros_gz_bridge`.
- **The TurtleBot3 LiDAR range is 3.5 m**, not the 20 m written in `plan.md`. This is checked in `model.sdf` on the `jazzy`, `humble` and `main` branches.
- **Base image:** start from `ros:jazzy-ros-base` and add packages slice by slice (light-stack rule). RViz2 then comes as an extra package (`ros-jazzy-rviz2`) instead of the whole desktop image.
- **Candidate packages,** to confirm when each slice needs them: `ros-jazzy-turtlebot3-gazebo`, `ros-jazzy-ros-gz`, `ros-jazzy-slam-toolbox`, `ros-jazzy-navigation2`, `ros-jazzy-nav2-bringup`, `ros-jazzy-teleop-twist-keyboard`.
- **Set `use_sim_time: true`** on every node.
- **Check the `/cmd_vel` message type** (`ros2 topic info /cmd_vel`) in T2, before writing your own publisher.

## Resources

Used for this document, by Part 2 question:

**P2-Q1 Setup (distribution, simulator, robot, world)**
- [ROS 2 releases (GitHub)](https://github.com/ros2/ros2/releases): Lyrical patch releases.
- [rosdistro issue #53937](https://github.com/ros/rosdistro/issues/53937): `navigation2` and `nav2_bringup` missing for Lyrical on Ubuntu 26.04.
- [ROS 2 distributions (docs.ros.org)](https://docs.ros.org/en/jazzy/Releases.html): support windows of Humble and Jazzy.
- [Gazebo and ROS 2 pairings (gazebosim.org)](https://gazebosim.org/docs/latest/ros_installation/): Jazzy ↔ Harmonic.
- [TurtleBot3 e-Manual, simulation](https://emanual.robotis.com/docs/en/platform/turtlebot3/simulation/): House world launch command.
- [turtlebot3_simulations, `jazzy` branch](https://github.com/ROBOTIS-GIT/turtlebot3_simulations/tree/jazzy): `package.xml` 2.3.7, the Burger, Waffle and Waffle Pi `model.sdf` files (LiDAR 0.12–3.5 m, 10 Hz, 360 samples; LiDAR height; sensors), and the worlds list.
- [turtlebot3_gazebo changelog (Jazzy)](https://docs.ros.org/en/jazzy/p/turtlebot3_gazebo/__CHANGELOG.html): Jazzy support for the World and House worlds.
- [nav2_minimal_turtlebot_simulation](https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation): TurtleBot4 LiDAR 0.164–20 m; depot and warehouse worlds.
- [Nav2 `tb4_simulation_launch.py` (Jazzy)](https://api.nav2.org/nav2-jazzy/html/tb4__simulation__launch_8py_source.html): default depot world.
- [TurtleBot3 and Webots (ROS Discourse)](https://discourse.ros.org/t/turtlebot3-and-webots/17880): Foxy-era navigation examples.

**P2-Q2 Mapping**
- [Cartographer repository](https://github.com/googlecartographer/cartographer): the ROS fork is "only maintained in a limited capacity".
- [Nav2 Jazzy `nav2_params.yaml`](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_bringup/params/nav2_params.yaml): costmap resolution 0.05 m.

**P2-Q3 Navigation**
- [Nav2 Jazzy `nav2_params.yaml`](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_bringup/params/nav2_params.yaml): default plugins (MPPI with `batch_size` 2000 and `time_steps` 56, NavFn, behaviours), AMCL defaults, `robot_radius` 0.22.
- [Nav2 Jazzy `navigate_to_pose_w_replanning_and_recovery.xml`](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_bt_navigator/behavior_trees/navigate_to_pose_w_replanning_and_recovery.xml): 1 Hz replanning and the recovery sequence.
- [Nav2 Jazzy `navigation_launch.py`](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_bringup/launch/navigation_launch.py): servers started by default, including `collision_monitor`.
- [Nav2 setup guide for Gazebo](https://docs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/gazebo/).

**P2-Q4 Precise arrival and error**
- [Nav2 Jazzy `nav2_params.yaml`](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_bringup/params/nav2_params.yaml): goal checker 0.25 m / 0.25 rad, `stateful`; AMCL `update_min_d` 0.25 and `update_min_a` 0.2.
- [Graceful Controller configuration (Nav2)](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_graceful_motion_controller/): `prefer_final_rotation`.
- [Rotation Shim Controller configuration (Nav2)](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_rotation_shim_controller/): `rotate_to_goal_heading`.
- [Gazebo Sim 8 OdometryPublisher](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1OdometryPublisher.html) and [ros_gz_bridge README](https://docs.ros.org/en/rolling/p/ros_gz_bridge/__README.html): ground truth in Harmonic.
- [Ground-truth position of a model (Open Robotics Discourse)](https://discourse.openrobotics.org/t/ground-truth-position-of-a-model/48761): replacing the Gazebo Classic `p3d` plugin.

**All questions**
- Claude (Anthropic), 2026-11-08:
  - the comparison criteria and scores;
  - the explanations of Nav2's architecture, map quality and error decomposition;
  - the real use-case examples;
  - the hardware analysis, which combines the specifications with a `free -h` / `lscpu` check on this laptop.
