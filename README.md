# Simulation of SLAM and navigation

For this task, a TurtleBot3 Burger was selected to map and navigate the TurtleBot3 House, an office-like world built for this robot, in a ROS 2 simulation that runs in Docker.

> **Branch `X2Ultra`.** This branch moves the project to the AgiBot X2 Ultra, slice by slice: X0–X8 in simulation, then R0–R5 on the real robot. It uses ROS 2 Humble, the release the robot runs, so the image is `x2nav:humble`. The TurtleBot tasks below need ROS 2 Jazzy: run them on `main` (`git checkout main`). On this branch their `make` targets stop working until the X2 slices replace them. The X2 steps are in [X2 Ultra extension](#x2-ultra-extension).

## Index

- [System Requirements](#system-requirements)
- [Install instructions](#install-instructions)
- [Instructions to run the tasks](#instructions-to-run-the-tasks)
  - [2.1 Setup](#21-setup)
  - [2.2 Mapping](#22-mapping)
  - [2.3 Navigation](#23-navigation)
  - [2.4 Precise arrival](#24-precise-arrival)
  - [2.5 Unexpected obstacle](#25-unexpected-obstacle)
- [X2 Ultra extension](#x2-ultra-extension)
  - [X0 Image: robot and sim targets](#x0-image-robot-and-sim-targets)
  - [X1 The X2 Ultra standing in the House world](#x1-the-x2-ultra-standing-in-the-house-world)
  - [X2 Motion through AgiBot's velocity message](#x2-motion-through-agibots-velocity-message)
  - [X3 Chest LiDAR](#x3-chest-lidar)
- [Exact versions](#exact-versions)
- [Repository layout](#repository-layout)
- [Available commands](#available-commands)

## System Requirements

ROS 2, Gazebo, the robot and the world all live in the Docker image, so the host only needs the items below.

| Requirement | Notes |
|---|---|
| Linux x86_64, Docker Engine with Compose, GNU Make | Tested: Docker 29.4.0, Compose v5.1.2. Your user must be in the `docker` group |
| Display (X11 or XWayland) and `xhost` | For the Gazebo and RViz windows; `make up` runs `xhost +local:docker` |
| Intel or AMD GPU with OpenGL ≥ 3.3 at `/dev/dri` | Used through Mesa by Gazebo's renderer and simulated LiDAR. Integrated graphics are enough |
| ~2 GB free RAM, ~4 GB disk | Measured: 0.8 GiB RAM without the Gazebo window, 1.8 GiB with it; image 3.15 GB |
| Internet | For `make build` and the first `make sim` (Gazebo Fuel models) |

**Tested on:** Intel Core i7-8565U (4 cores), 14 GiB RAM, Intel UHD Graphics 620 (OpenGL 4.6), Ubuntu 25.10.

## Install instructions

1. Download the repository:

   ```bash
   git clone https://github.com/cuycorp/Navigation-n-Slam-AgitBotX2Ultra.git
   ```

2. Move into its folder. All the following commands run from here:

   ```bash
   cd Navigation-n-Slam-AgitBotX2Ultra
   ```

3. Build the Docker image `x2nav:jazzy`. It contains the whole stack: ROS 2 Jazzy, the Gazebo Harmonic simulator, the TurtleBot3 robot and House world, slam_toolbox for mapping and Nav2 for navigation. Needed once:

   ```bash
   make build
   ```

4. Start the container and allow its windows on your screen. Run this again after a reboot:

   ```bash
   make up
   ```

5. Build this repository's ROS 2 package (`src/x2_nav`: the mapping route driver, the goal sender, the measurement nodes). Needed once:

   ```bash
   make ws
   ```

## Instructions to run the tasks

Each task starts its own simulation. Stop it with `Ctrl+C` in its first terminal before starting the next task.

### 2.1 Setup

A TurtleBot3 Burger in the TurtleBot3 House world.

1. Start the simulation with the Gazebo window, to see the robot in the house:

   ```bash
   make sim
   ```

2. In a second terminal, print the exact versions of the host, the container, ROS 2 and Gazebo:

   ```bash
   make versions
   ```

### 2.2 Mapping

Build a map of the house with slam_toolbox while the robot drives a fixed route. The map already saved in `maps/` was made this way, so this is only needed to rebuild it.

1. Start the simulation, slam_toolbox and RViz, which shows the map as it grows:

   ```bash
   make mapping GUI=0
   ```

2. In a second terminal, drive the mapping route automatically. It takes about 10 minutes and ends with `Route finished`:

   ```bash
   make auto-map
   ```

3. Save the map to `maps/house.pgm` and `maps/house.yaml`:

   ```bash
   make save-map
   ```

Check the map in RViz before saving: if the north-east rooms look smeared (walls drawn twice), start again from step 1.

### 2.3 Navigation

Send the robot from "reception" (its start point) to the "meeting room" (the south-east room) with Nav2, on the saved map.

1. Start the simulation, Nav2 and RViz. Wait until the terminal prints `Managed nodes are active`:

   ```bash
   make nav GUI=0
   ```

2. In a second terminal, send the robot to the meeting room. It drives there in about 80 s, then prints `Goal "meeting_room": SUCCEEDED`:

   ```bash
   make go
   ```

### 2.4 Precise arrival

Measure, 5 times, how far from the meeting-room goal the robot stops, against its true pose from Gazebo.

1. Start Nav2 and wait for `Managed nodes are active`:

   ```bash
   make nav GUI=0
   ```

2. In a second terminal, run the 5 trips. It takes about 12 minutes, prints one line per run, then a table with the mean and the largest errors, and saves them to `results/check.csv`. The measured results are in `results/arrival_baseline.csv` (before tuning) and `results/arrival_tuned.csv` (after):

   ```bash
   make runs OUT=check
   ```

### 2.5 Unexpected obstacle

Drop a box that isn't in the map on the robot's path, and watch Nav2 drive around it.

1. Start Nav2 and wait for `Managed nodes are active`:

   ```bash
   make nav GUI=0
   ```

2. In a second terminal, send the robot to the meeting room:

   ```bash
   make go
   ```

3. In a third terminal, about 20 s later, when the robot has gone through the entrance door, drop the box 2 m ahead of it. In RViz the box appears in the costmaps, the path bends around it, and `make go` still ends with `SUCCEEDED`:

   ```bash
   make obstacle
   ```

## X2 Ultra extension

Branch `X2Ultra`. The plan has 9 simulation slices (X0–X8), then 6 real-robot slices (R0–R5); each section below is added when its slice is done.

### X0 Image: robot and sim targets

One Dockerfile, [docker/Dockerfile](docker/Dockerfile), builds 2 images from 2 targets:

| Image | Target | Contents | Runs on |
|---|---|---|---|
| `x2nav:humble` | `sim` | ROS 2 Humble, Nav2 (11 packages, map server included), slam_toolbox, `pointcloud_to_laserscan`, Gazebo Fortress, RViz, teleop | This laptop |
| `x2nav:humble-robot` | `robot` | The same without Gazebo, RViz and teleop | The X2's development computer (PC2, arm64) |

The middleware is Humble's default, Fast DDS, the one the robot uses.

1. Build the laptop image. It prints its size at the end:

   ```bash
   make build
   ```

2. Start the container:

   ```bash
   make up
   ```

3. Print the versions. Expect Ubuntu 22.04, ROS 2 humble, `rmw_fastrtps_cpp` and Gazebo Fortress 6:

   ```bash
   make versions
   ```

4. Build the robot image for this laptop's processor, to compare its size with the laptop image:

   ```bash
   make build-robot
   ```

5. Let Docker run arm64 programs through QEMU emulation. Needed once after each reboot; it starts a privileged container that registers the emulator in the kernel:

   ```bash
   make arm64-setup
   ```

6. Build the robot image for arm64, the processor of the X2's PC2. It runs emulated, so it is slower than step 4. It ends by printing `linux/arm64` and the image size:

   ```bash
   make build-arm64
   ```

If any `make` target prints `not found: "/opt/ros/jazzy/local_setup.bash"`, the workspace was last built on `main`. Rebuild it under Humble:

```bash
make ws
```

Measured with `make versions` and `docker images` on 2026-12-02:

| Component | Version or size |
|---|---|
| Container OS | Ubuntu 22.04.5 LTS |
| ROS 2 | Humble |
| Middleware | `rmw_fastrtps_cpp` 6.2.11 (Fast DDS, Humble default) |
| Simulator | Gazebo Fortress 6.18.0 (`ros-humble-ros-gz-sim` 0.244.27) |
| slam_toolbox | 2.6.10 |
| Nav2 (`nav2_amcl`) | 1.1.20 |
| `pointcloud_to_laserscan` | 2.0.1 |
| `x2nav:humble` (laptop) | 3.19 GB |
| `x2nav:humble-robot` (this laptop's processor) | 1.78 GB |
| `x2nav:humble-robot-arm64` (PC2) | 1.67 GB; `make build-arm64` took 9 min 39 s, emulated |

### X1 The X2 Ultra standing in the House world

The robot is AgiBot's own URDF, v1.3.0 (the "X2 Ultra" nameplate), from [AgibotTech/agibot_x2_urdf](https://github.com/AgibotTech/agibot_x2_urdf) at a pinned commit, licence Mulan PSL v2. It is downloaded by `make model`, not stored in git. [models/make_x2_model.py](models/make_x2_model.py) turns it into a standing model:

- every joint is fixed at AgiBot's walking stance, so Gazebo treats the robot as 1 rigid body;
- collisions are AgiBot's simple shapes, with flat soles under the feet;
- a new root frame, `base_footprint`, sits on the floor, 0.641 m under `base_link` (the pelvis).

The robot does not move yet; walking commands come in X2.

1. Download the URDF and generate the model. It prints 42 links, 41 fixed joints, the pelvis 0.641 m and the LiDAR 0.978 m above the floor:

   ```bash
   make model
   ```

2. Start the simulation. The Gazebo window shows the X2 standing at reception, (-2.0, -0.8):

   ```bash
   make sim
   ```

3. In a second terminal, open RViz. It shows the robot model and its frame names. The chain to the chest LiDAR is `base_footprint → base_link → pelvis → waist_yaw_link → waist_pitch_link → torso_link → lidar_chest_front`:

   ```bash
   make rviz
   ```

4. Print the robot's true pose in Gazebo. Run it twice, 60 s apart; the 2 outputs should match:

   ```bash
   make pose
   ```

5. Print the real-time factor. Expect about 1.00 without the window; first restart the simulation with `make sim GUI=0`:

   ```bash
   make rtf
   ```

Measured on 2026-12-02 with `GUI=0`: real-time factor 1.00 (mean of 2,449 samples); position and orientation unchanged to 6 decimals over 60 s; TF `base_footprint → lidar_chest_front` = (0.103, 0.000, 0.978) m.

### X2 Motion through AgiBot's velocity message

On the real X2, a program asks the robot to walk by publishing AgiBot's message `McLocomotionVelocity` on `/aima/mc/locomotion/velocity`, which AgiBot's motion controller (MC) reads. This slice uses that same message in simulation:

- `velocity_adapter` turns the standard `/cmd_vel` (from teleop now, from Nav2 later) into `McLocomotionVelocity` at 50 Hz, with source `sdk_x2_nav`. It is the same node on the robot;
- `mc_sim` stands in for the MC: it reads that topic and moves the model through Gazebo's velocity plugin. Like the MC, it ignores speeds below the start thresholds (0.2 m/s forward and sideways, 0.1 rad/s turning) and caps them at the MC's limits (forward 0.8 m/s, back 1.0 m/s, sideways and turning 1.0);
- `src/aimdk_msgs` holds the 14 AgiBot message files these nodes need, copied unchanged from the AgiBot SDK v1.1.0, so the project builds without the SDK ([src/aimdk_msgs/README.md](src/aimdk_msgs/README.md)).

The model does not walk: it slides on frictionless soles at the commanded speed. Leg motion is not simulated.

1. Build the workspace, including AgiBot's messages (about 35 s the first time):

   ```bash
   make ws
   ```

2. Regenerate the robot model, which now includes the velocity plugin:

   ```bash
   make model
   ```

3. Start the simulation:

   ```bash
   make sim
   ```

4. In a second terminal, drive the robot. `i` forward, `,` back, `j`/`l` turn, Shift+`J`/`L` sideways, `k` stop. Hold the key down: teleop sends 1 message per key press, and the adapter stops the robot 0.5 s after the last one:

   ```bash
   make teleop
   ```

5. In a third terminal, watch the commands sent to the motion controller. Every message shows `source: sdk_x2_nav`, and no speed goes beyond the limits above:

   ```bash
   make mc-echo
   ```

Close teleop while the robot moves: it stops within 1 s.

### X3 Chest LiDAR

The X2's chest LiDAR is a RoboSense E1R. It sees 120° × 90°, but it is mounted on its side, so on the robot it covers **90° horizontally and 120° vertically** (AgiBot SDK, sensor FOV diagram). The simulation reproduces it:

- a Gazebo GPU LiDAR in AgiBot's `lidar_chest_front` frame, 0.978 m above the floor: 192 × 144 rays, 10 Hz, 0.1–30 m;
- its cloud is published where the real robot publishes it: topic `/aima/hal/sensor/lidar_chest_front/lidar_pointcloud`, frame `lidar_chest_front`, QoS RELIABLE + TRANSIENT_LOCAL;
- `pointcloud_to_laserscan` flattens the cloud into a 2D `/scan` (±45°, obstacles between 0.05 m and 1.80 m high) for mapping and navigation. It runs on the robot too.

1. Regenerate the robot model, which now includes the LiDAR:

   ```bash
   make model
   ```

2. Start the simulation:

   ```bash
   make sim
   ```

3. In a second terminal, open RViz. The cloud, coloured by height, covers the walls in front of the robot, and the red `/scan` points lie on the walls at chest height:

   ```bash
   make rviz
   ```

4. In a third terminal, put a box 1.5 m ahead and 0.4 m to the left of the robot. In RViz it appears in front of the robot, slightly to its left, in the cloud and in `/scan`:

   ```bash
   make box
   ```

5. Check that the cloud has the robot's QoS. Expect `RELIABLE` and `TRANSIENT_LOCAL`:

   ```bash
   make lidar-info
   ```

6. Remove the box:

   ```bash
   make box-clear
   ```

Measured on 2026-12-03 with `GUI=0`: real-time factor 1.00 (`make rtf`); 192 × 144 points per scan, 884,736 bytes (8.8 MB/s at 10 Hz; the SDK gives about 10 MB/s for the real LiDAR); box seen between +8.7° and +21.2° at 1.37–1.45 m, as the geometry predicts.

## Exact versions

Measured with `make versions` on 2026-11-08.

| Component | Version |
|---|---|
| Host OS | Ubuntu 25.10 |
| Docker | 29.4.0 (Compose v5.1.2) |
| Container OS | Ubuntu 24.04.5 LTS |
| ROS 2 | Jazzy |
| Simulator | Gazebo Sim (Harmonic) 8.15.0 |
| `ros-jazzy-ros-gz-sim` | 1.0.24 |
| `ros-jazzy-turtlebot3-gazebo` | 2.3.7 |

## Repository layout

<!-- D.1 -->

## Available commands

Run them from the repository folder. `make help` prints the same list.

| Command | Functionality | When to use it |
|---|---|---|
| `make help` | Lists the available targets | Whenever you forget a command |
| `make build` | Builds the laptop image (`x2nav:humble`, the `sim` target) and prints its size | Once after cloning, and after any change to `docker/Dockerfile` |
| `make build-robot` | Builds the robot image (`x2nav:humble-robot`, no simulator) for this laptop's processor and prints its size | To check the robot image builds, and to compare sizes (X0) |
| `make arm64-setup` | Registers QEMU so Docker can run arm64 programs (privileged container) | Once after each reboot, before `make build-arm64` |
| `make build-arm64` | Builds the robot image for arm64 (`x2nav:humble-robot-arm64`), emulated, and prints its platform and size | To prove the image builds for the X2's PC2 (X0), and after any change to the `robot` target |
| `make up` | Starts the container and allows its windows on your screen | Before any other target, after a reboot or a `make down` |
| `make model` | Downloads AgiBot's X2 URDF v1.3.0 (pinned commit, 112 MB) and generates the standing model `models/x2_ultra/x2_ultra_sim.urdf` | Once after cloning, and after any change to `models/make_x2_model.py` |
| `make sim` | Starts the X2 standing in the House world, with the Gazebo window | To see the simulated world (X1) |
| `make sim GUI=0` | Same, without the Gazebo window, about twice as fast | For long runs, when you don't need to see the world |
| `make sim X=2.0 Y=-2.0` | Same, with the robot spawned at another point of the world (default: X=-2.0 Y=-0.8) | For the square test, which needs open floor |
| `make pose` | Prints the X2's true position and orientation in Gazebo | Twice, 60 s apart, to check the robot does not drift (X1) |
| `make rtf` | Prints the real-time factor, averaged over 10 s | To check the simulation keeps up with real time (X1) |
| `make teleop` | Drives the X2 with the keyboard: `i` forward, `,` back, `j`/`l` turn, `J`/`L` (Shift) sideways, `k` stop. 0.3 m/s, 0.5 rad/s | To move the robot by hand (X2), for example while mapping |
| `make mc-echo` | Shows the commands the adapter sends to AgiBot's motion controller | To check `source: sdk_x2_nav` and the speed limits (X2) |
| `make rviz` | Opens RViz with the X2 model, its frames, the LiDAR cloud (coloured by height) and `/scan` (red) | To check the robot's frames (X1) and what the LiDAR sees (X3) |
| `make lidar-info` | Shows who publishes the LiDAR cloud and with which QoS | To compare with the robot's QoS, RELIABLE + TRANSIENT_LOCAL (X3) |
| `make box` | Puts a 0.3 m box 1.5 m ahead and 0.4 m to the left of the spawn point (`BX=`, `BY=` to move it) | To check the LiDAR's orientation (X3) |
| `make box-clear` | Removes the test box | After `make box` |
| `make ws` | Builds our ROS 2 packages, `src/x2_nav` and `src/aimdk_msgs`, with colcon | After cloning, and after adding a node, a message or changing `setup.py` |
| `make square` | Runs `square_driver`: drives a 1 m square without feedback and logs the start and end odometry | To test the first node and see odometry drift. Start the simulation with `make sim X=2.0 Y=-2.0` first |
| `make mapping GUI=0` | Starts the simulation, slam_toolbox and RViz, without the Gazebo window | To build the map (task 2.2), driving with `make auto-map` or `make teleop` |
| `make auto-map` | Drives the mapping route automatically, with smooth turns and a LiDAR safety stop (about 9–10 min) | Right after a fresh `make mapping`, with the robot at its spawn |
| `make save-map` | Saves the current map and pose graph to `maps/house.*` (`MAP=name` for another name) | When the map is complete, while `make mapping` is still running |
| `make nav GUI=0` | Starts the simulation, Nav2 on the saved map and RViz, without the Gazebo window | To send the robot to a goal (task 2.3) with RViz's "2D Goal Pose" |
| `make go` | Sends the robot to the meeting room with Nav2 and prints the result (`GOAL=reception` to go back) | While `make nav` is running, instead of clicking a goal in RViz |
| `make runs` | Drives 5 trips reception → meeting room and saves the arrival errors to `results/arrival_baseline.csv` | While `make nav` is running, to measure precise arrival (task 2.4) |
| `make obstacle` | Drops a 0.3 m box on the path to the meeting room (`OX= OY=` for another place, map coordinates) | During `make go`, to test an unexpected obstacle (task 2.5) |
| `make block-door` | Blocks the meeting room's only door with a 1.4 m panel | To see Nav2's recoveries and a failed goal |
| `make clear-obstacle` | Removes the box and the panel from the simulation | After an obstacle test |
| `make shell` | Opens a terminal inside the container, with ROS 2 ready | To run `ros2` commands (topics, nodes) |
| `make log` | Shows the container's status, its CPU and RAM use, and the simulation processes running | To check what is running, or to measure resource use |
| `make stop` | Stops any simulation still running in the container | After closing a terminal without `Ctrl+C`. `make sim` runs it first |
| `make versions` | Prints the exact versions of the host, container, ROS 2, middleware, Gazebo and the main packages | To fill in or check the [Exact versions](#exact-versions) table |
| `make down` | Stops and removes the container (the image stays) | When you're done for the day, to free its memory |
| `make clean` | Removes the container and the images built on this branch (laptop, robot, robot arm64) | To free disk space, or to test a fresh install. The next start needs `make build` |
