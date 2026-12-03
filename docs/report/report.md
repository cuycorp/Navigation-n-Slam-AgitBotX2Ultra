---
marp: true
theme: a4-report
size: A4
paginate: true
header: Report · Navigation and SLAM internship
---

# Report: Technical test - Navigation and SLAM internship

| | |
|---|---|
| **Author** | Francesca Camarena |
| **15 h check** | Reached during Part 2, task 4 (precise arrival): tasks 1–3 coded and tested, the ground truth and baseline runs of task 4 started |
| **Finish check** | ≈ 21h15: after the 15 h mark, task 4 tuning and task 5 (obstacle) coded and tested, the one-week plan written, the README and the report polished and summarized |

<!-- Organized from report_draft.pdf. Notes in [brackets] are the author's own notes, still to resolve. -->

## Part 1: SLAM on the X2

**Building the map.** The robot first has to learn what the office looks like. It walks through it once, slowly, while a laser scanner on its chest measures the distance to the walls and furniture around it (Q1). Because the scanner moves with the robot's body, the robot's model tells where the scanner is at every moment (Q2), and the manufacturer's software gives access to the scanner and moves the robot (Q3). A mapping method stitches the scans together into one map of the office, which is saved (Q4).

**Staying localized.** Afterwards, the robot keeps comparing what its scanner sees with the saved map, like recognising a room from its walls, to know where it is. Between comparisons it estimates how far it has walked, and the map corrects the small errors that build up. If people or moved furniture confuse it, it can find itself again from a known place, the reception (Q5).

### 1. Sensors

The sensors useful for SLAM and navigation are summarized in the table, ranked by need; the location of each sensor on the robot is marked in the picture below.

| Rank | Sensor | Where (URDF) | Field of view | Range, rate | Limits |
|---|---|---|---|---|---|
| <span class="tag ess">1</span> | 3D LiDAR RoboSense E1R | Chest, `torso_link`, 1.02 m high, level | 120° × 90° | 0.1–30 m, 10 Hz | Front only; floor hidden within 1.0 m; glass, mirrors; arms can occlude |
| <span class="tag ess">2</span> | IMUs (6-axis) | Inside the LiDAR; torso, pelvis | – | 200 Hz (LiDAR), 500 Hz | Yaw drifts; gait vibration |
| <span class="tag ess">3</span> | Joint encoders | Every joint | – | Joint states | Leg odometry slips with the feet |
| <span class="tag rec">4</span> | RGB-D Orbbec Gemini 335 | Head, 1.19 m, tilted 40° down | 90° × 65° | 0.26–3 m, 30 Hz | Short range; moves with the head |
| <span class="tag opt">5</span> | Front RGB (stereo, centre) | Head front, 1.29 m | 156° × 120° | Images, 10 Hz | Images only, no depth from the SDK |
| <span class="tag opt">6</span> | Rear RGB | Back of the head | 156° × 120° | Images, 10 Hz | Images only |

<span class="tag ess">Essential</span> no SLAM without it · <span class="tag rec">Recommended</span> closes the blind strip in front of the feet · <span class="tag opt">Optional</span> adds images only

---

![Where the sensors are on the X2 Ultra (numbers as in the table)](figures/p1_q1_x2_sensors_ranked.png)

Together the sensors leave two blind spots, shown in the graph below: no range data in the **240°** behind and beside the robot (top view), and no sensor sees the floor closer than **0.44 m** (side view: the LiDAR first hits the floor 1.0 m ahead, the RGB-D from 0.44 m). A desk top at 0.74 m is also missed by any 2D slice at the LiDAR's height.

![Sensor coverage: top view and side view computed from the URDF](figures/p1_q1_sensor_coverage.png)

---

### 2. Robot model

Each sensor measures in its own coordinate frame: the LiDAR gives points relative to itself, but SLAM and navigation need them on the map. The frames between the map and the sensors make that possible. Each frame is linked to the next by a transform (a position and a rotation), and chaining the transforms from the map down to the LiDAR places every point on the map, even while the robot walks and its waist and head move.

A frame tree is the set of all these frames arranged as a tree: every frame has exactly one parent, and the link to it is either fixed (a bolted sensor) or changing (a joint, or the robot's own motion). In ROS it is called TF. It is built from the URDF, which describes the robot's links and joints, plus the frames that estimators publish (`map`, `odom`).

Between the map and each sensor there is one chain of frames. The map frame comes first, fixed to the building; under it the odometry frame (`odom`), then the robot's base, the pelvis. From the pelvis, the two waist links (yaw, then pitch) lead to the chest (`torso_link`), which carries the LiDAR (`lidar_chest_front_link`); from the chest, the two neck links lead to the head, which carries the RGB-D camera (`rgbd_head_front_link`).

Localization publishes `map → odom`, which is right over the whole building but can jump; LiDAR-inertial odometry publishes `odom → pelvis`, which is smooth but drifts. The waist and neck links change with the joint angles, so they are dynamic; the sensor mounts never move, so they are static, taken from the URDF and the factory calibration. The SDK names two frames differently from the URDF (its IMU frame `base_link` is the URDF's `pelvis`, and the cloud uses `lidar_chest_front`), so fixed identity transforms connect them. The frame tree:

![X2 Ultra frame tree, link names from the URDF v1.4.0](figures/p1_q2_frame_tree_v2.png)

---

### 3. SDK interfaces

The interfaces below are named as they appear in the SDK. An **interface** is the way a program talks to the robot without touching its drivers. On the X2 they are ROS 2 **topics**, continuous streams of data that a program reads or writes, and **services**, one-off requests that get an answer.

**Interfaces to obtain sensor data**

| Interface | Details |
|---|---|
| `/aima/hal/sensor/lidar_chest_front/lidar_pointcloud` | LiDAR point cloud, `sensor_msgs/PointCloud2`, 10 Hz |
| `/aima/hal/sensor/lidar_chest_front/imu` | IMU inside the LiDAR, `sensor_msgs/Imu`, 200 Hz |
| `/aima/hal/imu/chest/state`, `/aima/hal/imu/torso/state` | Body IMUs, `sensor_msgs/Imu`, 500 Hz, QoS best effort |

**Interfaces that make the robot walk**

Walking uses one topic, the velocity command. Three services must be called once before it: they don't appear in the topic list because they are services, not topics (`ros2 service list` shows them), but without them the robot ignores the velocity commands.

| Interface | Details |
|---|---|
| `/aima/mc/locomotion/velocity` | Topic, message `McLocomotionVelocity`: forward, lateral and angular velocity, about 50 Hz |
| `SetMcAction` | Service: puts the robot in stable stand (`STAND_DEFAULT`) |
| `SetMcInputSource` | Service: registers your program as a command source (name `sdk_…`, priority 20–39) |
| `SetMcLocomotionSpeedMode` | Service: speed limits (LOW: −1.0 to +0.8 m/s forward) |

### 4. Method

**LiDAR-inertial odometry (FAST-LIO2)**: a walking torso moves in 6-DoF, and LIO corrects every scan for that motion with the IMU; it keeps the 3D obstacles (table tops) and runs on the PC2 (Jetson Orin NX). A 2D grid projected from the 3D map (0.05–1.8 m height band) feeds Nav2. AgiBot's optional modules serve as a **baseline and fallback, not the final solution**: their arrival radius of at least 0.25 m is five times the 5 cm target.

Compared with 2D graph SLAM and with AgiBot's own module:

| SLAM approach | Benefits | Disadvantages |
|---|---|---|
| **LiDAR-inertial odometry, FAST-LIO2 (chosen)** | 6-DoF; scans de-skewed with the IMU, so walking does no harm; 3D obstacles kept; light enough for the PC2 | No loop closure (add a pose graph or use LIO-SAM); more integration work |
| 2D graph SLAM, slam_toolbox | Native to Nav2, loop closure built in, well documented | Assumes planar motion: the horizontal slice tilts with the torso, walls smear; misses table tops |
| AgiBot SLAM + navigation modules (optional) | Mapping, stored maps, relocalization, point-to-point navigation with obstacle avoidance; tuned for the X2 | Black box; arrival radius ≥ 0.25 m; must be enabled by after-sales support |

The vendor SLAM module maps on command (`/integrated_command`), stores maps and relocalizes from an initial pose, and publishes the pose on `/slam/lidar_odom`; the navigation module drives to a 2D pose (`PncTaskRequest`). I would use them for a quick first demo and as a reference to measure my own pipeline against, not for the final 5 cm arrival.

### 5. Problems

The table sums up the main problems when doing SLAM and navigation with a walking humanoid in an office. The most severe is rank 1, walking motion corrupting perception, because it corrupts the map that everything else uses.

| Rank | Problem | How it is detected | How it is reduced |
|---|---|---|---|
| 1 | **Walking motion corrupts perception:** the torso sways and pitches at every step, so scans distort and a 2D slice tilts into the floor | Thick or doubled walls in the map; LIO and leg odometry disagree; IMU peak at the step frequency | IMU de-skewing (LIO); height-band projection in the map frame; map in the LOW speed mode, head still |
| 2 | **Imprecise velocity execution:** the walking interface is open-loop, and small commands (below about 0.1 m/s) are ignored | Log commanded against measured velocity; arrival error over repeated runs | Command at least 0.1 m/s and stop on the measured pose; align the heading 0.5 m before the goal, then walk straight in |
| 3 | **Localization loss in a changing office:** people, moved chairs, glass, and 240° with no range data | Low scan-match score; growing pose covariance; jumps in `map → odom` | Remove moving points (people detection); relocalize at a known pose (reception); keep-out zones on glass; update the map |

---

### 6. Pipeline

Pipeline B, LIO + Nav2, in five stages: ① sensors → ② state estimation → ③ map and localization → ④ navigation (Nav2) → ⑤ robot. Everything except the gait controller runs on the PC2.

![Pipeline B: from the sensors to the walking commands](figures/p1_q6_pipeline.png)

- **① Sensors.** The chest LiDAR (10 Hz) and its IMU (200 Hz) feed the odometry; the joint encoders give the pose of the moving sensors; the head RGB-D watches the floor near the feet.
- **② State estimation.** FAST-LIO2 de-skews each scan with the IMU and outputs `odom → pelvis` at a high rate; `robot_state_publisher` turns the joint angles into the frame tree.
- **③ Map and localization.** In the one-time mapping run, LIO builds the 3D map, saved with a 2D grid. Afterwards, localization matches each scan to that map and publishes `map → odom`.
- **④ Navigation.** Nav2 plans on the costmaps (saved map + live 3D obstacles + inflation), follows the path, smooths and checks the velocities; a final-approach controller handles the last centimetres.
- **⑤ Robot.** An adapter turns Nav2's `cmd_vel` into `McLocomotionVelocity` at 50 Hz, clamped to the speed mode and above the dead-band; AgiBot's gait controller turns velocities into steps.

---

## Part 2: SLAM and navigation in simulation

### 1. Setup

The table sums up the technology stack and the reason for each choice.

| | Choice | Reason |
|---|---|---|
| Environment | **Docker** (Ubuntu 24.04 container) | ROS 2 isn't compatible with the development laptop's Ubuntu 25.10: Jazzy is only released for Ubuntu 24.04, so it runs in a container. Docker also makes the setup reproducible with one command on any Linux host |
| Robot | **TurtleBot3 Burger** | Standard ROS robot: 360° LiDAR (0.12–3.5 m, 5 Hz), wheel odometry and IMU. No camera to render, so it's lighter than the Waffle or the TurtleBot4 |
| World | **TurtleBot3 House** | Ships with the robot. Rooms, doors and furniture make it the most office-like stock world; the Nav2 depot and warehouse are open halls. The entrance plays "reception", and one room plays "meeting room" |
| ROS 2 | **Jazzy** | Long-term support until May 2029, and every package needed exists as a binary. Humble only pairs with older simulators, and Lyrical still lacks Nav2's main packages |
| Simulator | **Gazebo Harmonic** | The official pairing for Jazzy, with ready TurtleBot3 and Nav2 simulations |
| SLAM | **slam_toolbox** (online async) | Nav2's default: graph SLAM with loop closure, low CPU use, saves both the map and the pose graph |
| Navigation | **Nav2** (AMCL + Regulated Pure Pursuit) | The standard ROS 2 navigation stack. Regulated Pure Pursuit replaces the default MPPI controller, which is too heavy for a 4-core laptop |

---

### 2. Mapping

I mapped the TurtleBot3 House with **slam_toolbox** (online async, 5 cm cells) while a small node drove the Burger along a fixed route, and saved the map with Nav2's `map_saver`. 96 % of the true walls are found and 95 % of the map's wall cells lie within 10 cm of them. What's wrong: a 10–20 cm offset in one narrow room, and unknown cells under a table and behind a bin.

![Mapping pipeline: make mapping, make auto-map, make save-map](figures/q2_1_pipeline.png)

---

The files added or changed for mapping, and what each one contributes:

| File | Status | Contribution to mapping |
|---|---|---|
| `docker/Dockerfile` | Pre-existed, modified | Adds slam_toolbox and nav2_map_server (for `map_saver_cli`) |
| `Makefile` | Pre-existed, modified | `make mapping`, `make auto-map`, `make save-map` |
| `launch/mapping.launch.py` | Placeholder, written here | Starts the simulation, slam_toolbox and RViz |
| `config/slam.yaml` | Placeholder, written here | slam_toolbox settings: 3.5 m range, a scan every 0.2 m / 0.2 rad |
| `config/mapping.rviz` | New | RViz view: map, scan, robot |
| `config/map_route.yaml` | New | Route D.1, 153 waypoints with rounded corners |
| `src/x2_nav/x2_nav/auto_map.py` | New | Drives the route: ramped turns, LiDAR safety stop |
| `src/x2_nav/setup.py`, `package.xml` | Pre-existed, modified | Register `auto_map`; add its dependencies |
| `launch/sim.launch.py`, `worlds/house.world` | Pre-existed, used | The simulated Burger and house (§1) |
| `maps/house.pgm`, `maps/house.yaml` | New (output) | The saved map, used by Nav2 in §3 |
| `README.md` | Pre-existed, modified | Mapping steps |

**How.** `make mapping GUI=0`, `make auto-map`, `make save-map`. slam_toolbox defaults, except the 3.5 m LiDAR range and a scan every 0.2 m / 0.2 rad instead of 0.5, so the map has no grey gaps. The route sees every wall from two places, rounds its corners, ramps its turns, and drives narrow rooms only straight in and out, which avoided distorted maps. To measure quality, I laid the true walls from the world file (at the 17 cm scan height, red below) over the map and compared the final pose with Gazebo's true pose.

---

![The saved map, with the true walls in red](figures/q2_1_map_vs_walls.png)

The quality measures of the saved map:

| Grey inside the house | Walls found | Map wall cells within 10 cm | 95th percentile | End error SLAM / odometry |
|---|---|---|---|---|
| 2.0 % (1.7 m²) | 96.3 % | 95.8 % | 10 cm | 2.1 / 1.7 cm |

**Good.** Closed, straight walls in the right place, to within two cells. Small objects appear: 4 cm table columns as dots, the marble-table legs as squares. Every room is explored, and the robot ends where it started to within 2 cm.

**Wrong, and why.**
- **Southwest room 10–20 cm off:** 2.2 m wide and 5 m long, it acts like a corridor. Scans further along it look alike, so the matcher can't fix the position along its length, and no loop pins its far end.
- **Grey under the dining table (1.2 m²):** table and chair legs block the beams, and a cell turns free only after 2 beams cross it.
- **Grey wedge behind the north-room bin (0.2 m²):** no point of the route sees that corner.
- Not an error: the grey courtyard is open ground outside the house, where beams hit nothing within 3.5 m.

**In short.** slam_toolbox gives an accurate, usable map of the House when the robot drives slowly and smoothly. Accuracy drops in corridor-like rooms, and cluttered furniture leaves small unknown patches.

---

### 3. Navigation

Nav2 is the ROS 2 navigation stack, a set of servers that answer three questions in a loop: *where am I*, *how do I get there*, and *how do I move there safely*. Here it localizes the Burger on the saved map, plans a path from reception to the meeting room, follows it while checking for collisions, and recovers if the robot gets stuck. Each function is a separate server, so its algorithm can be swapped in the YAML file (MPPI was replaced by Regulated Pure Pursuit without touching anything else), each runs at its own rate, and a failure stays contained.

The diagram shows how Nav2 turns the map from §2, the live scans and a goal into wheel commands, with the robot's new scans and odometry closing the loop:

![Nav2 pipeline in this project: star = where am I, triangle = how do I get there, circle = how do I move safely](figures/q3_nav2_pipeline.png)

---

**What any navigation system needs, and what Nav2 provides.** The first column holds for any mobile robot; the others are what this project uses.

| Function (what it must do) | Nav2 component | Role of the component here | Setting here |
|---|---|---|---|
| **World model:** know where walls and obstacles are | `map_server`; global and local **costmaps** | `map_server` publishes the saved map. The global costmap (whole house) and the local costmap (3 × 3 m around the robot) mark walls and live obstacles and add a safety margin | `maps/house.yaml`; robot radius 0.14 m |
| **Localization:** estimate the robot's pose on the map | **AMCL** (Adaptive Monte Carlo Localization) | Particle filter: compares each laser scan with the map and publishes the transform `map → odom`, which corrects wheel-odometry drift | Starts at reception; LiDAR (laser scanner) range 3.5 m |
| **Global planning:** find a collision-free route to the goal | Planner server with **NavFn** (Navigation Function planner) | Lowest-cost path across the global costmap | Default |
| **Local control:** follow the route, avoid what is ahead | Controller server with **RPP** (Regulated Pure Pursuit) | Steers towards a point ahead on the path; slows in turns, near walls and at the goal | Look-ahead 0.4 m, so it no longer cuts the door corner; chosen over MPPI (Model Predictive Path Integral), too heavy for 4 cores |
| **Recovery:** get unstuck | Behaviour server | Spins, backs up or waits when the robot can't make progress | Default |
| **Coordination:** sequence planning, following and recovery | **BT navigator** (Behaviour Tree navigator) | Runs a behaviour tree behind the `NavigateToPose` action: replan every second, follow the path, retry with recoveries | Default tree |
| **Motion limits:** send commands the robot can follow | Velocity smoother | Caps speed and acceleration, then publishes `/cmd_vel` | 0.22 m/s, gentle accelerations |
| **System start-up:** start the servers in order | Lifecycle manager | Configures and activates the servers; stops them all if one fails | – |
| **Goal interface:** let a user or a program give goals | RViz (ROS visualizer) "2D Goal Pose"; `go_to.py` (Simple Commander API) | Sends a `NavigateToPose` goal and reports the result | `make go GOAL=meeting_room` |

---

Odometry (Gazebo's DiffDrive plugin) and the robot's frames (`robot_state_publisher`, TF = transform tree) are inputs, not part of Nav2. Nav2 also offers waypoint following, path smoothing, a collision monitor, keep-out and speed zones, docking, and other planners and controllers: Smac (hybrid-A* and lattice planners), MPPI, and DWB (Nav2's Dynamic Window Approach controller). One goal in a static house needed none of them.

![Global costmap in RViz colours while Nav2 drives to the meeting room; the planned path is drawn in green here](figures/q3_2_navigation.png)

**Reading the RViz view.** The grey, white and black layer is the saved map (unknown, free, wall). On top, each costmap cell gets a cost from its distance to the nearest obstacle:
- **Magenta:** an obstacle cell: a wall from the map, or a scan hit.
- **Cyan:** the *inscribed* zone, within the robot's radius (0.14 m) of an obstacle. With its centre there, the robot would touch the obstacle, so no path enters it.
- **Red fading to blue:** the *inflation* zone. Red is close to an obstacle and expensive, blue is farther away and cheap. The planner prefers cheap cells, so paths keep to the middle of doors and corridors.
- The global costmap covers the whole house and changes slowly; the local costmap is the brighter square that moves with the robot and shows obstacles from the live scan.
- The thin blue line is the planned path, and the orange arrow with its ellipse is AMCL's pose and its uncertainty.

---

The files added or changed for navigation, and what each one contributes:

| File | Status | Contribution to navigation |
|---|---|---|
| `docker/Dockerfile` | Pre-existed, modified | Adds the 9 Nav2 servers used (48 MB) and `nav2_simple_commander` |
| `Makefile` | Pre-existed, modified | `make nav`, `make go` |
| `launch/navigation.launch.py` | Placeholder, written here | Starts the simulation, the Nav2 servers, the lifecycle manager and RViz |
| `config/nav2.yaml` | Placeholder, written here | All Nav2 settings: RPP, robot radius, speed limits, AMCL start pose |
| `config/goals.yaml` | Placeholder, written here | Named poses: `reception`, `meeting_room` |
| `config/navigation.rviz` | New | RViz view: map, costmaps, path, AMCL pose, goal tool |
| `src/x2_nav/x2_nav/go_to.py` | Placeholder, written here | Sends a named goal and prints the result (`make go`) |
| `src/x2_nav/setup.py`, `package.xml` | Pre-existed, modified | Register `go_to`; add `nav2_simple_commander` |
| `maps/house.pgm`, `maps/house.yaml` | Pre-existed, used | The map from §2 |
| `launch/sim.launch.py`, `worlds/house.world` | Pre-existed, used | The simulated Burger and house (§1) |
| `README.md` | Pre-existed, modified | Navigation steps |

**What went wrong.** The first trip stopped in the entrance door: the controller cut the corner around a mailbox and its collision check halted it. A shorter look-ahead fixed it. Arrival is still 9–27 cm and 23–42° off the goal (§4).

**In short.** Navigation needs a world model, localization, global planning, local control, recovery and coordination. Nav2 provides each as a separate server: costmaps, AMCL, NavFn, Regulated Pure Pursuit, the behaviour server and the behaviour-tree navigator, plus a velocity smoother and a lifecycle manager. Configured for the Burger's size and speed, with a tighter path follower, it drives from reception to the meeting room reliably.

---

### 4. Precise arrival

*[What type of errors could occur?]*
*[Are the errors measured not just by dimension?]*

Over 5 runs each, measured against Gazebo's true pose, the robot stopped **10.8 cm and 37.5° off** the goal before tuning, and **14.3 cm and 1.2° off** after it. The heading target (±5°) is met in every run (max 2.7°). The position target (±5 cm) is not: the robot believes it stops 1.7–4.1 cm from the goal, but the map is about 10 cm off in that room, so its true position is 12–18 cm short.

**How the error was measured.** Gazebo's true pose of the robot is bridged to ROS and converted to the map frame (world minus the spawn point) on `/ground_truth`; Nav2 never uses it. `make runs` drives reception → meeting room 5 times, waits 2 s after each arrival, and logs the true pose, AMCL's pose and the goal (`results/*.csv`). Errors are measured in position *and* heading:

| Error | Measurement | Adjustment to reduce error |
|---|---|---|
| Arrival position | Distance between true pose and goal, `hypot(dx, dy)` | **Goal checker** (controller server): position tolerance 25 → 3 cm. **Path follower** (Regulated Pure Pursuit): starts slowing 1 m before the goal instead of 0.6 m, and crawls at 2 cm/s instead of 5. Still limited by a 10 cm map error |
| Arrival heading | True yaw − goal yaw, wrapped to ±180° | **Goal checker**: heading tolerance 14° → 3°. **Path follower**: the final turn on the spot slowed from 1.8 to 0.4 rad/s, because the robot overshot while braking |
| Localization | AMCL pose − true pose | **Localization** (AMCL): position updates every 5 cm and 3° instead of 25 cm and 11°: about 3 cm better, not kept because it caused a door failure |
| Stopping | AMCL pose − goal: where the robot *believes* it stopped | **Goal checker**: the tighter position and heading tolerances above |

Columns: the robot's true final position minus the goal, along the map's x axis (east) and y axis (north), and in total; the true heading minus the goal heading; how far AMCL's estimate was from the true position; how far the robot believed it was from the goal; and the time of the trip from reception to the meeting room.

Before tuning (`results/arrival_baseline.csv`, Q3 settings: goal tolerance 25 cm / 14°):

| Run | Position error along x (cm) | Position error along y (cm) | Position error, total (cm) | Heading error (°) | Localization error (cm) | Stopping error (cm) | Trip time (s) |
|---|---|---|---|---|---|---|---|
| 1 | -0.6 | 9.9 | 9.9 | 35.1 | 21.8 | 31.6 | 65.0 |
| 2 | -0.4 | 14.3 | 14.3 | 37.1 | 17.3 | 31.6 | 67.1 |
| 3 | 2.9 | 7.6 | 8.1 | 33.8 | 13.3 | 21.1 | 68.9 |
| 4 | -2.2 | 14.9 | 15.0 | 39.2 | 19.1 | 34.1 | 70.7 |
| 5 | -1.0 | 6.8 | 6.9 | 42.2 | 19.2 | 26.1 | 71.3 |
| **Mean** | -0.3 | 10.7 | 10.8 | 37.5 | 18.1 | 28.9 | 68.6 |
| **Max** | 2.9 | 14.9 | 15.0 | 42.2 | 21.8 | 34.1 | 71.3 |

---

After tuning (`results/arrival_tuned.csv`, steps 1–3 below):

| Run | Position error along x (cm) | Position error along y (cm) | Position error, total (cm) | Heading error (°) | Localization error (cm) | Stopping error (cm) | Trip time (s) |
|---|---|---|---|---|---|---|---|
| 1 | 1.6 | -11.9 | 12.0 | -0.4 | 16.1 | 4.1 | 99.1 |
| 2 | 2.1 | -14.9 | 15.0 | 0.9 | 16.7 | 1.7 | 84.6 |
| 3 | -1.4 | -15.0 | 15.1 | 2.7 | 14.2 | 2.5 | 125.6 |
| 4 | 2.3 | -17.6 | 17.8 | 2.0 | 16.7 | 3.3 | 92.6 |
| 5 | 1.6 | -11.5 | 11.6 | 0.7 | 10.8 | 2.1 | 78.7 |
| **Mean** | 1.2 | -14.2 | 14.3 | 1.2 | 14.9 | 2.7 | 96.1 |
| **Max** | 2.3 | -17.6 | 17.8 | 2.7 | 16.7 | 4.1 | 125.6 |

**What changed** (in `config/nav2.yaml`, one change at a time on top of the previous, 3 runs each):
1. Goal tolerance 25 cm / 14° → 3 cm / 3°: yaw 37° → 19°, position 10.8 → 13.4 cm: the robot now drives to where *it believes* the goal is, and that is off.
2. Slower final approach (start slowing 1.0 m before the goal, minimum 2 cm/s): position 9.5 cm, but yaw erratic (−23° to 33°).
3. Final turn 1.8 → 0.4 rad/s: yaw 0.5° on average. The velocity smoother brakes turns at 1.5 rad/s², so a turn stopped at 1.8 rad/s kept going for about 1 rad. Kept.
4. AMCL updates every 5 cm / 3° instead of 25 cm / 11°: AMCL error about 3 cm smaller, but 1 run of 3 failed at the entrance door. Not kept.

**Why 5 cm is not reached.** The stopping error is 1.7–4.1 cm: by its own estimate the robot meets the target. The rest is the map. In the meeting room its walls are drawn about 10 cm north of the true walls (5 cm in the hall), so AMCL, which aligns each scan to the map, places the robot about 15 cm north of where it is (AMCL error 10.8–16.7 cm). No Nav2 setting can remove an error that is in the map. Next steps: a more accurate map, checked against ground truth (§2), or a final approach that uses the room's walls directly.

**In short.** Measured against the true pose, a tight goal tolerance and a slow final turn cut the heading error from 37.5° to 1.2°, within the 5° target. The position error stays at 12–18 cm: the robot stops within 4 cm of where it thinks the goal is, but its map, and so its localization, is 10–15 cm off in that room.

---

### 5. Unexpected obstacle

The robot drives around it. A 0.3 m box, not in the map, was dropped on the path 1.85 m in front of the robot. The LiDAR saw it, the costmaps marked it, the planner drew a new path 0.5 m around it 2.7 s after the drop, and the robot reached the meeting room. When the only door was blocked instead, Nav2 found no path, ran its recoveries for 23 s, then gave up. The saved map never changed.

![A box dropped on the path: before and 6 s after](figures/q5_1_box_before_after.png)

**What happens, step by step.**
- **The obstacle layer marks it.** Both costmaps add obstacles from `/scan` within 2.5 m of the robot; the saved map stays the static layer under them. The box turned magenta in the global costmap at its next update (1 Hz).
- **Inflation adds a margin.** Cells within the robot's radius of the box turn cyan (no path may enter) and the cost fades from red to blue around them, so the new path keeps its distance.
- **The planner replans.** The behaviour tree asks for a new path every second; the first path clear of the box came 2.7 s after the drop (spawning the box and the 1 Hz costmap update included). The robot took 91 s instead of about 75 s.
- **The map is never edited.** `maps/house.pgm` and `.yaml` have the same checksum before and after; obstacles live only in the costmaps.

---

![The meeting room's door blocked by a 1.4 m panel](figures/q5_1_door_blocked.png)

**When there is no way through.** With the door blocked, the robot drove to it (46 s) and the planner failed 15 times in 23 s. The behaviour tree ran its recoveries in turn: clearing the global costmap (10 times) and the local one (2), spinning 90° (twice), backing up 0.3 m and waiting 5 s; each time the panel reappeared in the costmap. After 6 retries it aborted: `Goal "meeting_room": FAILED`. In the figure the green line is the last path planned before the panel was seen.

**What went wrong.** In the first try the box was dropped by time, while the robot was still stuck at the entrance door; at 3.6 m away the box was out of the costmaps' range, so nothing happened. The box is now dropped by the robot's position.

**In short.** Nav2 handles an unexpected obstacle in layers: the LiDAR marks it in the costmaps, inflation adds a safety margin, and the planner, called every second, routes around it, all without touching the saved map. If no route exists, the behaviour tree tries its recoveries and then reports failure instead of driving into the obstacle.

---

## Part 3: Plan of work with another week

With one more week I would do two things: learn, from the research literature, how to make mapping **repeatable** (Part 2's route gave a clean map in only 1 of 4 runs), and **implement the pipeline designed in Part 1** (Fig. 4) on the X2, by changing the current pipeline one stage at a time. The rules are tested first on the TurtleBot, where everything else already works, and then reused on the X2.

How the current pipeline changes, stage by stage:

| Stage (Fig. 4) | Now, in Part 2 | Change for the X2 | Why (Part 1) |
|---|---|---|---|
| Mapping route | Route D.1, clean in 1 of 4 runs | Route rules from the research (task 1), tested in Gazebo first | A map must come out right every time, not by chance |
| ① Sensors | TurtleBot's 2D LiDAR (360°, 3.5 m), wheel odometry, IMU, in Gazebo | X2's chest 3D LiDAR and its IMU, joint encoders, head RGB-D, in MuJoCo through a new sensor bridge | The X2's own sensors (Q1) |
| ② State estimation | Wheel odometry from Gazebo; `robot_state_publisher` with the TurtleBot model | FAST-LIO2 publishes `odom → pelvis`; `robot_state_publisher` with the X2 URDF moves the waist and neck frames | No wheels, and walking shakes every scan (Q2, Q4; problem 1 in Q5) |
| ③ Map and localization | slam_toolbox builds a 2D map; AMCL localizes on it | FAST-LIO2 builds a 3D map, projected to a 2D grid (0.05–1.8 m); scans are matched to the 3D map to localize | A 2D slice tilts with the torso and misses desk tops (Q4) |
| ④ Navigation | Nav2 with Regulated Pure Pursuit and 2D costmaps | Same Nav2, plus a voxel layer for 3D obstacles and a final-approach node | Desk tops; walking ignores small commands (problem 2 in Q5) |
| ⑤ Robot | `cmd_vel` to Gazebo's wheel plugin | Adapter `cmd_vel` → `McLocomotionVelocity` at 50 Hz, after `SetMcAction` and `SetMcInputSource`, to AgiBot's walking controller | The SDK's walking interface (Q3) |

The tasks, in order:

| Task | What I do | Result | Time | New tools |
|---|---|---|---|---|
| 1. Research repeatable mapping | Read the papers below; list what makes scan matching slip (long featureless rooms), when loop closures help, how route choice affects the map; turn it into route rules and a repeatability test | Route-design rules and a test: 5 runs, maps compared with the true walls | 6 h | – |
| 2. Apply the rules in the current setup | In Gazebo with the TurtleBot, change one factor at a time (route, speed, pauses, slam_toolbox's matching and loop-closure thresholds), 5 runs each; keep the best; remap the house | A route that gives a clean map in 5 of 5 runs, and a map without the 10 cm offset | 6 h | `evo` |
| 3. Stages ① and ⑤: the X2 in MuJoCo | Run AgiBot's X2 simulator and walking controller; write the sensor bridge (3D LiDAR rays, IMU, joints, clock, true pose) and the walking adapter | The X2 walks on `cmd_vel` and publishes its sensors in ROS 2 | 9 h | MuJoCo, AgiBot X2 Sim + MC, AimDK |
| 4. Stages ② and ③: LiDAR-inertial mapping | FAST-LIO2 on the chest LiDAR and IMU, driven with the route rules; 3D map → 2D grid; localization on the saved map; slam_toolbox on a 2D slice as the baseline; 3 runs against ground truth | A repeatable 3D map of the house from the walking robot | 9 h | FAST-LIO2, `pointcloud_to_laserscan` |
| 5. Stage ④: navigation and arrival | Nav2 on the new grid with a voxel layer; final approach that respects the walking dead-bands; 5 runs reception → meeting room | Arrival errors comparable with Part 2 | 6 h | Nav2 voxel layer |
| 6. Results | Table TurtleBot vs X2 (map repeatability, map quality, arrival error); report and README | | 2 h | |
| **Total** | | | **38 h** | |

**Why MuJoCo instead of Gazebo.** AgiBot ships the X2 model and its own walking controller for MuJoCo ("X2 Sim + MC deployment"), so the robot would walk with its real gait instead of one I would have to write, and MuJoCo simulates foot contacts accurately and fast. The extra design is the ROS 2 side that Gazebo gave for free: MuJoCo has no LiDAR model or ROS 2 bridge, so a node must cast the E1R's 120° × 90° rays from the chest, and publish the point cloud, IMU, joint states, clock and ground-truth pose; the Docker image must add MuJoCo and AgiBot's packages.

Reading list for task 1:

- [Zhang, Kaess, Singh (2016), On degeneracy of optimization-based state estimation problems](https://www.ri.cmu.edu/publications/on-degeneracy-of-optimization-based-state-estimation-problems/): why scan matching slips in corridors, and how to detect it.
- [Hess et al. (2016), Real-time loop closure in 2D LIDAR SLAM](https://research.google/pubs/real-time-loop-closure-in-2d-lidar-slam/): how loop closures are found and when they are trusted.
- [Macenski, Jambrecic (2021), SLAM Toolbox: SLAM for the dynamic world](https://doi.org/10.21105/joss.02783): the tool used in Part 2: its scan matching and loop-closure settings.
- [Placed et al. (2023), A survey on active SLAM](https://arxiv.org/abs/2207.00254): how to choose where the robot drives so the map comes out well.
- [Xu et al. (2022), FAST-LIO2](https://arxiv.org/abs/2107.06829): the LiDAR-inertial odometry chosen in Part 1.
- [Shan et al. (2020), LIO-SAM](https://arxiv.org/abs/2007.00258): LiDAR-inertial odometry with loop closure, if FAST-LIO2 drifts.

## Part 4: Learning notes with time marks

The table sums up, for each part, what I tried, what failed, and roughly how long it took (from the progress notes; ± 30 min where reconstructed).

| Part | What I tried | What failed | Solution | Time (rough) |
|---|---|---|---|---|
| Part 1: SLAM on the X2 | Learn the vocabulary (frame tree, URDF, SLAM); summarize the AimDK docs and the URDF; look at similar projects; answer Q1–Q6 with tables and figures | Too many new terms at once; the similar projects were too complex; AgiBot's MuJoCo simulator not used for Part 2 | Defined key terms only; used Gemini Live conversations to clear doubts quickly and build understanding; used the AimDK docs and the URDF as the main source; TurtleBot3 in Gazebo for Part 2 | ~3h00 (estimate: 1h20 recorded, plus reading) |
| Setup (Docker, simulator, first node) | ROS 2 Jazzy in Docker (no ROS 2 for Ubuntu 25.10); Gazebo Harmonic with the TurtleBot3 House; teleop, RViz, a square-driving node | Simulation at 0.1–0.15× real time; leftover Gazebo servers halved the scan rate; invalid `compose.yaml`; robot kept its last command | 4 ms physics step and no Gazebo window (0.98× real time); `make stop` before each start; fixed GPU group; every node ends with a zero command | ~3h00 (working time; 6h30 elapsed, with breaks) |
| Mapping | slam_toolbox with a scripted route; denser scans; 6 route options, 9 runs; smooth driving | First map incomplete (21 % unknown); routes with abrupt turns gave distorted maps; the chosen route was clean in only 1 of 4 runs | A scan every 0.2 m and a deeper route (1.3 % unknown); rounded corners and ramped turns; the clean run kept as the final map | ~5h15 (estimate: 3h45 recorded, plus ~1h30 for the first session) |
| Navigation | Nav2 with only the servers needed; Regulated Pure Pursuit; a script that sends named goals | Robot stopped in the entrance door ("collision ahead"); a second goal preempted the first; no RViz screenshot possible on Wayland | Shorter look-ahead and slower near walls; one navigation session at a time; figure drawn from Nav2's own data | ~2h45 |
| Precise arrival | Ground truth from Gazebo; 5-run baseline; 4 tuning steps, one at a time | 36° heading overshoot; position stuck at 12–18 cm by a map offset; faster AMCL updates caused a door failure; baseline file overwritten | Slower final turn (heading 1.2° on average); map offset left for a better map; faster AMCL updates not kept; baseline re-run | ~3h25, incl. ~70 min of runs |
| Unexpected obstacle | Box dropped on the path; meeting-room door blocked | First box dropped while the robot was stuck at the door, out of the costmap's range; a second box with the same name was never created | Box dropped by the robot's position; old box removed before placing a new one | ~1h50 |
| Report and README | Polished the README (minimal commands per task) and the report (figures, tables, layout); summarized it in a 3-page version | Marp PDF export hung (it waited for stdin); fixed-size pages wasted space | `--no-stdin`; report moved to a flowing A4 document | ~2h00 (working time, with breaks removed) |
| **Total** | | | | **≈ 21h15** of working time, estimated from the recorded times (budget 10–12 h, hard stop 15 h) |

## Resources

| Question | Resources |
|---|---|
| General reading (learning notes) | [Unitree G1 LiDAR, SLAM, navigation and control (sentdex)](https://www.youtube.com/watch?v=sJYlJlIEBpg) · [What Is ROS2? Framework overview (Raymond Andrade)](https://www.youtube.com/watch?v=7TVWlADXwRw) · [Learn ROS2 practically with a real robot (Robotisim)](https://www.youtube.com/watch?v=Iyx646JGJJs) · [AimDK: get the SDK](https://x2-aimdk.agibot.com/en/latest/get_sdk/index.html) · [AgiBot X2 wiki (Feishu)](https://agirobot.feishu.cn/wiki/BRInwKudcif4yHky08Xc3NnSn2e) |
| Part 1, overview | [AimDK X2 documentation (v1.1.0)](https://x2-aimdk.agibot.com/en/latest/index.html) · [On-board computers](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/onboard_computer.html) · [Quick start: prerequisites](https://x2-aimdk.agibot.com/en/latest/quick_start/prerequisites.html) · [Changelog](https://x2-aimdk.agibot.com/en/latest/changelog.html) |
| P1-Q1 Sensors | [Sensor overview](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/sensor_fov.html) · [Official X2 URDF / MuJoCo model](https://github.com/AgibotTech/agibot_x2_urdf) · [RoboSense E1R specifications](https://openelab.com/products/robosense-e1r-solid-state-lidar) · [Orbbec Gemini 335 specifications](https://orbbec.com/products/stereo-vision-camera/gemini-335) |
| P1-Q2 Robot model | [Coordinate system, URDF and calibration](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/coordinate_system.html) · [Official X2 URDF / MuJoCo model](https://github.com/AgibotTech/agibot_x2_urdf) |
| P1-Q3 SDK interfaces | [Sensor interfaces](https://x2-aimdk.agibot.com/en/latest/Interface/hal/sensor.html) · [Locomotion control](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/locomotion.html) · [Motion mode switching](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/modeswitch.html) · [MC control signal (input sources)](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/MC_control.html) · [Python examples](https://x2-aimdk.agibot.com/en/latest/example/Python.html) |
| P1-Q4 Method | [SLAM module (optional)](https://x2-aimdk.agibot.com/en/latest/Interface/perception/SLAM.html) · [Navigation module (optional)](https://x2-aimdk.agibot.com/en/latest/Interface/perception/navigation.html) |
| P1-Q5 Problems | [Locomotion control](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/locomotion.html) · [Sensor overview](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/sensor_fov.html) |
| P1-Q6 Pipeline | [Sensor interfaces](https://x2-aimdk.agibot.com/en/latest/Interface/hal/sensor.html) · [Locomotion control](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/locomotion.html) · [Nav2 navigation concepts](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/) |
| P2-Q1 Setup | [ROS 2 distributions](https://docs.ros.org/en/jazzy/Releases.html) · [Gazebo and ROS 2 pairings](https://gazebosim.org/docs/latest/ros_installation/) · [TurtleBot3 e-Manual, simulation](https://emanual.robotis.com/docs/en/platform/turtlebot3/simulation/) · [turtlebot3_simulations (jazzy)](https://github.com/ROBOTIS-GIT/turtlebot3_simulations/tree/jazzy) · [rosdistro issue #53937](https://github.com/ros/rosdistro/issues/53937) |
| P2-Q2 Mapping | [slam_toolbox](https://github.com/SteveMacenski/slam_toolbox) · [Nav2 map_server](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/map_server/configuring_map_server/) · [ROBOTIS e-Manual, SLAM](https://emanual.robotis.com/docs/en/platform/turtlebot3/slam/) · [turtlebot3_house model.sdf](https://github.com/ROBOTIS-GIT/turtlebot3_simulations) · [MathWorks, lidar SLAM](https://www.mathworks.com/help/lidar/ug/build-map-from-2d-lidar-scans-using-slam.html) |
| P2-Q3 Navigation | [Nav2 navigation concepts](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/) · [Costmap 2D](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/) · [Inflation layer](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/inflation/) · [Lifecycle manager](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_lifecycle_manager/) · [AMCL](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/) · [NavFn](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/planners_plugins/configuring_navfn/) · [Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/) · [BT navigator](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_bt_navigator/) · [Velocity smoother](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_velocity_smoother/) · [Simple Commander API](https://docs.nav2.org/jazzy/configuration_and_development/simple_commander_api/simple_commander_api/) · [nav2_params.yaml 1.3.13](https://github.com/ros-navigation/navigation2/blob/1.3.13/nav2_bringup/params/nav2_params.yaml) |
| P2-Q4 Precise arrival | [Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/) · [Simple goal checker](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/controller_server/controller_server_plugins/simple_goal_checker/) · [Velocity smoother](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_velocity_smoother/) · [AMCL](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/) · [ros_gz_bridge](https://github.com/gazebosim/ros_gz/tree/jazzy/ros_gz_bridge) |
| P2-Q5 Unexpected obstacle | [Costmap 2D, obstacle layer](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/obstacle/) · [Inflation layer](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/inflation/) · [BT navigator](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_bt_navigator/) · [Behaviour server](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_behavior_server/) · [ros_gz_sim create](https://github.com/gazebosim/ros_gz/tree/jazzy/ros_gz_sim) |
| Part 3 plan (reading list) | [On degeneracy of optimization-based state estimation (Zhang et al., 2016)](https://www.ri.cmu.edu/publications/on-degeneracy-of-optimization-based-state-estimation-problems/) · [Real-time loop closure in 2D LIDAR SLAM (Hess et al., 2016)](https://research.google/pubs/real-time-loop-closure-in-2d-lidar-slam/) · [SLAM Toolbox: SLAM for the dynamic world (Macenski, Jambrecic, 2021)](https://doi.org/10.21105/joss.02783) · [A survey on active SLAM (Placed et al., 2023)](https://arxiv.org/abs/2207.00254) · [FAST-LIO2 (Xu et al., 2022)](https://arxiv.org/abs/2107.06829) · [LIO-SAM (Shan et al., 2020)](https://arxiv.org/abs/2007.00258) |

<p class="footnote">Claude (Anthropic) was used as an assistant for explanations, scripts, measurement analysis and drafting help.</p>
