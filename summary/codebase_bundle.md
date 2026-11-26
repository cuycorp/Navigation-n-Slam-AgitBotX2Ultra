# Codebase bundle: Navigation-n-Slam-AgitBotX2Ultra

ROS 2 Jazzy + Gazebo Harmonic simulation, run in Docker: a TurtleBot3 Burger maps the TurtleBot3 House world with slam_toolbox, then navigates to named goals with Nav2 (AMCL + Regulated Pure Pursuit). Measures arrival precision against Gazebo ground truth and tests an unexpected obstacle. The `docs/` folder (report, notes) is left out on purpose.

Contents: 1. File structure · 2. Modules and their files · 3. Source code, grouped by module.

## 1. File structure

```
Navigation-n-Slam-AgitBotX2Ultra/
├── config/
│   ├── goals.yaml
│   ├── map_route.yaml
│   ├── mapping.rviz
│   ├── nav2.yaml
│   ├── navigation.rviz
│   ├── obstacle_box.sdf
│   ├── obstacle_door.sdf
│   ├── slam.yaml
│   └── view.rviz
├── docker/
│   └── Dockerfile
├── launch/
│   ├── mapping.launch.py
│   ├── navigation.launch.py
│   └── sim.launch.py
├── maps/
│   ├── house.pgm
│   └── house.yaml
├── results/
│   ├── arrival_baseline.csv
│   ├── arrival_tuned.csv
│   ├── tuning_E1.csv
│   ├── tuning_E2.csv
│   ├── tuning_E3.csv
│   └── tuning_E4.csv
├── src/
│   └── x2_nav/
│       ├── resource/
│       │   └── x2_nav
│       ├── x2_nav/
│       │   ├── __init__.py
│       │   ├── arrival_runs.py
│       │   ├── auto_map.py
│       │   ├── go_to.py
│       │   ├── ground_truth.py
│       │   └── square_driver.py
│       ├── package.xml
│       ├── setup.cfg
│       └── setup.py
├── worlds/
│   └── house.world
├── .gitignore
├── COMMITS.md
├── Makefile
├── README.md
└── compose.yaml
```

## 2. Modules and their files

| Module | What it does | Files |
|---|---|---|
| Infrastructure (task 2.1 Setup) | Docker image with ROS 2 Jazzy, Gazebo Harmonic, TurtleBot3, slam_toolbox, Nav2; every command goes through make | `docker/Dockerfile`<br>`compose.yaml`<br>`Makefile`<br>`.gitignore`<br>`COMMITS.md` |
| Simulation (task 2.1) | TurtleBot3 Burger in the TurtleBot3 House world, Gazebo, ROS-Gazebo bridge | `launch/sim.launch.py`<br>`worlds/house.world`<br>`config/view.rviz`<br>`src/x2_nav/x2_nav/square_driver.py` |
| Mapping (task 2.2) | slam_toolbox online async + a scripted 153-waypoint route; the saved map | `launch/mapping.launch.py`<br>`config/slam.yaml`<br>`config/map_route.yaml`<br>`src/x2_nav/x2_nav/auto_map.py`<br>`config/mapping.rviz`<br>`maps/house.yaml`<br>`maps/house.pgm` |
| Navigation (task 2.3) | Minimal Nav2 stack (map_server, AMCL, NavFn planner, RPP controller, behaviors, bt_navigator, velocity smoother) + named goals sent with BasicNavigator | `launch/navigation.launch.py`<br>`config/nav2.yaml`<br>`config/goals.yaml`<br>`src/x2_nav/x2_nav/go_to.py`<br>`config/navigation.rviz` |
| Precise arrival (task 2.4) | Gazebo true pose bridged to ROS, 5 repeated trips, arrival error vs goal, tuning experiments | `src/x2_nav/x2_nav/ground_truth.py`<br>`src/x2_nav/x2_nav/arrival_runs.py`<br>`results/arrival_baseline.csv`<br>`results/arrival_tuned.csv`<br>`results/tuning_E1.csv`<br>`results/tuning_E2.csv`<br>`results/tuning_E3.csv`<br>`results/tuning_E4.csv` |
| Unexpected obstacle (task 2.5) | Box and door panel spawned/removed in Gazebo during a navigation goal (make obstacle / block-door / clear-obstacle) | `config/obstacle_box.sdf`<br>`config/obstacle_door.sdf` |
| ROS 2 package metadata | ament_python package x2_nav that installs the nodes above as console scripts | `src/x2_nav/package.xml`<br>`src/x2_nav/setup.py`<br>`src/x2_nav/setup.cfg`<br>`src/x2_nav/resource/x2_nav`<br>`src/x2_nav/x2_nav/__init__.py` |
| User documentation | How to install and run each task | `README.md` |

## 3. Source code

### Infrastructure (task 2.1 Setup)

#### `docker/Dockerfile`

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

# Q1.2: drive the robot by keyboard (teleop_twist_keyboard) and see its sensors and frames (RViz2).
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-teleop-twist-keyboard \
      ros-jazzy-rviz2 \
    && rm -rf /var/lib/apt/lists/*

# Q2.1: build the map (slam_toolbox) and save it to disk (map_saver_cli, from nav2_map_server).
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-slam-toolbox \
      ros-jazzy-nav2-map-server \
    && rm -rf /var/lib/apt/lists/*

# Q3.1: navigate on the saved map. Only the Nav2 servers launch/navigation.launch.py starts (48 MB);
# the navigation2 + nav2_bringup metapackages would add 629 MB (OpenCV, VTK, docking, TurtleBot4 sim).
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-nav2-amcl \
      ros-jazzy-nav2-planner \
      ros-jazzy-nav2-navfn-planner \
      ros-jazzy-nav2-controller \
      ros-jazzy-nav2-regulated-pure-pursuit-controller \
      ros-jazzy-nav2-bt-navigator \
      ros-jazzy-nav2-behaviors \
      ros-jazzy-nav2-velocity-smoother \
      ros-jazzy-nav2-lifecycle-manager \
    && rm -rf /var/lib/apt/lists/*

# Q3.2: send goals from Python (BasicNavigator in nav2_simple_commander, used by go_to.py). One small package.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-nav2-simple-commander \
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

#### `compose.yaml`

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
    init: true                          # tini as PID 1: cleans up stopped simulation processes (P-005)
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

#### `Makefile`

```makefile
# Each README step is a make target. `make help` lists them.
DC := docker compose

# Host IDs passed to Docker: files stay yours; the GPU is reachable without root.
export USER_UID   := $(shell id -u)
export USER_GID   := $(shell id -g)
export VIDEO_GID  := $(or $(shell getent group video  | cut -d: -f3),44)
# No "render" group (older systems): fall back to your own group, so the two entries never clash.
export RENDER_GID := $(or $(shell getent group render | cut -d: -f3),$(USER_GID))

# Gazebo window on (1) or off (0): make sim GUI=0
GUI ?= 1
# Robot spawn position in the world. Default: the stock House spawn (the map origin, "reception").
# For the square test use an open spot: make sim X=2.0 Y=-2.0 (1.7 m clear all around, measured).
X ?= -2.0
Y ?= -0.5

# Simulation processes that can outlive a closed terminal. The [x] brackets stop pkill from
# matching its own command line.
SIM_PROCS := [r]os2 launch|[g]z sim|[p]arameter_bridge|[r]obot_state_publisher|[r]viz2|[s]quare_driver|[a]sync_slam_toolbox_node|[a]uto_map|[m]ap_server|[a]mcl|[p]lanner_server|[c]ontroller_server|[b]ehavior_server|[b]t_navigator|[v]elocity_smoother|[l]ifecycle_manager|[g]o_to|[g]round_truth|[a]rrival_runs

# Name of the map files in maps/: make save-map MAP=house
MAP ?= house
# Named goal from config/goals.yaml: make go GOAL=reception
GOAL ?= meeting_room
# Arrival runs (Q4.2): make runs RUNS=5 OUT=arrival_baseline -> results/$(OUT).csv
RUNS ?= 5
OUT ?= arrival_baseline
# Obstacle (Q5.1), in map coordinates like config/goals.yaml. Default: on the path to the meeting room.
OX ?= 5.5
OY ?= 1.3
# Map -> world: the map origin is the spawn point (X, Y).
OBS_X = $(shell awk 'BEGIN{print $(OX) + ($(X))}')
OBS_Y = $(shell awk 'BEGIN{print $(OY) + ($(Y))}')

# Run a command inside the container, with ROS 2 and our workspace (once built) sourced.
ROS = $(DC) exec dev bash -c 'source /opt/ros/jazzy/setup.bash; \
      [ -f install/setup.bash ] && source install/setup.bash; $(1)'

.PHONY: help build up down clean log stop shell versions sim teleop rviz ws square mapping auto-map save-map nav go runs obstacle block-door clear-obstacle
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
clean:     ## remove the container and the image built here (next start needs make build)
	$(DC) down --rmi local
log:       ## status of the container, its CPU and RAM use, and the simulations running in it
	$(DC) ps -a
	@ids=$$($(DC) ps -q); \
	  if [ -n "$$ids" ]; then docker stats --no-stream $$ids; \
	    echo "Simulation processes:"; \
	    procs=$$($(DC) exec -T dev pgrep -af "$(SIM_PROCS)"); \
	    if [ -n "$$procs" ]; then echo "$$procs" | cut -c1-100; else echo "  none"; fi; \
	  else echo "No container running: make up"; fi
stop:      ## stop any simulation still running in the container (e.g. after closing a terminal)
	@$(DC) exec -T dev bash -c 'pkill -INT -f "$(SIM_PROCS)" && sleep 3; \
	  pkill -KILL -f "$(SIM_PROCS)"; echo "Simulation processes stopped."'
shell:     ## open a shell inside the container
	$(DC) exec dev bash
versions:  ## print the exact versions for the README
	@echo "Host: $$(lsb_release -ds) · $$(docker --version)"
	@$(call ROS,. /etc/os-release; echo "Container: $$PRETTY_NAME · ROS 2 $$ROS_DISTRO"; \
	  gz sim --version | head -1; dpkg-query -W ros-jazzy-turtlebot3-gazebo ros-jazzy-ros-gz-sim)
sim: stop  ## Q1.1: Burger in the House world (4 ms physics step). GUI=0: no window; X= Y=: spawn position
	$(call ROS,ros2 launch /ws/launch/sim.launch.py gui:=$(GUI) x_pose:=$(X) y_pose:=$(Y))
teleop:    ## Q1.2: drive the robot with the keyboard (/cmd_vel is TwistStamped here)
	$(call ROS,ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
	  -p stamped:=true -p frame_id:=base_footprint -p speed:=0.2 -p turn:=1.0 -p use_sim_time:=true)
rviz:      ## Q1.2: RViz with the robot, its frames, the LiDAR scan and odometry
	$(call ROS,rviz2 -d /ws/config/view.rviz --ros-args -p use_sim_time:=true)
ws:        ## Q1.2: build our ROS 2 package (src/x2_nav) with colcon
	$(call ROS,colcon build --symlink-install)
square:    ## Q1.2: run square_driver: a 1 m square, open loop (start with: make sim X=2.0 Y=-2.0)
	$(call ROS,ros2 run x2_nav square_driver --ros-args -p use_sim_time:=true)
mapping: stop  ## Q2.1: simulation + slam_toolbox + RViz; drive with make teleop. GUI=0: no Gazebo window
	$(call ROS,ros2 launch /ws/launch/mapping.launch.py gui:=$(GUI) x_pose:=$(X) y_pose:=$(Y))
auto-map:  ## Q2.1: drive the mapping route automatically, smooth turns (right after a fresh make mapping)
	$(call ROS,ros2 run x2_nav auto_map --ros-args -p use_sim_time:=true -p route_file:=/ws/config/map_route.yaml \
	  -p pass_through:=true -p angular_accel:=1.5)
save-map:  ## Q2.1: save the current map to maps/$(MAP).pgm/.yaml and the pose graph (make mapping must be running)
	$(call ROS,ros2 run nav2_map_server map_saver_cli -f /ws/maps/$(MAP) --ros-args -p use_sim_time:=true -p save_map_timeout:=10.0 \
	  && ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph "{filename: /ws/maps/$(MAP)}")
nav: stop  ## Q3.1: simulation + Nav2 on maps/$(MAP).yaml + RViz; send a goal with "2D Goal Pose". GUI=0: no Gazebo window
	$(call ROS,ros2 launch /ws/launch/navigation.launch.py gui:=$(GUI) map:=/ws/maps/$(MAP).yaml)
go:        ## Q3.2: send the robot to GOAL (default meeting_room) from config/goals.yaml (make nav must be running)
	$(call ROS,ros2 run x2_nav go_to $(GOAL) --ros-args -p use_sim_time:=true)
runs:      ## Q4.2: RUNS trips reception -> meeting room, arrival errors vs ground truth -> results/$(OUT).csv (make nav must be running)
	$(call ROS,ros2 run x2_nav arrival_runs $(OUT) $(RUNS) --ros-args -p use_sim_time:=true)
obstacle:  ## Q5.1: drop a 0.3 m box at map OX, OY (default 5.5, 1.3: on the path to the meeting room); make nav must be running
	$(call ROS,ros2 run ros_gz_sim create -world default -file /ws/config/obstacle_box.sdf -name obstacle -x $(OBS_X) -y $(OBS_Y) -z 0.25)
block-door: ## Q5.1: block the meeting room's only door with a 1.4 m panel; make nav must be running
	$(call ROS,ros2 run ros_gz_sim create -world default -file /ws/config/obstacle_door.sdf -name door_block -x 6.22 -y 0.25 -z 0.25)
clear-obstacle: ## Q5.1: remove the box and the door panel from the simulation
	$(call ROS,for e in obstacle door_block; do gz service -s /world/default/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 3000 --req "name: \"$$e\" type: MODEL"; done)
```

#### `.gitignore`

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

# colcon build output (T2 onward)
build/
install/
log/
# Python caches
__pycache__/
*.pyc
```

#### `COMMITS.md`

````markdown
## Format
Follow Conventional Commits:

```
<type>: <short description>

<optional body: what changed and why, list subtasks if milestone commit>
```

# Types
- `feat:` new feature
- `fix:` bug fix
- `refactor:` restructuring without behavior change
- `docs:` documentation only
- `chore:` tooling, deps, config
- `test:` tests
- `style:` formatting only


## Examples

Good:
```
feat: placeholder substitution

- Added sensitive field list to persona.ts
- Replaced phone, address, email with placeholders before prompt construction
- Injected real values into LaTeX output post-generation
```
````

### Simulation (task 2.1)

#### `launch/sim.launch.py`

```python
"""Q1.1: TurtleBot3 Burger in the House world, with a 4 ms physics step.

Same as turtlebot3_gazebo's launch/turtlebot3_house.launch.py (2.3.7), except:
  - the world is our copy, worlds/house.world (physics step 1 ms -> 4 ms, see P-007);
  - the Gazebo window is optional: gui:=false runs the simulation without it.

Usage (inside the container):  ros2 launch /ws/launch/sim.launch.py [gui:=false] [x_pose:=-2.0] [y_pose:=-0.5]
Later launch files (mapping, navigation) include this one as their first part.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

# Our world file, found relative to this launch file: <repo>/worlds/house.world
WORLD = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'worlds', 'house.world'))


def generate_launch_description():
    tb3_gazebo = get_package_share_directory('turtlebot3_gazebo')
    tb3_launch = os.path.join(tb3_gazebo, 'launch')
    gz_sim_launch = os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')

    gui = LaunchConfiguration('gui')
    x_pose = LaunchConfiguration('x_pose')
    y_pose = LaunchConfiguration('y_pose')

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='Open the Gazebo window (true/false)'),
        # Spawn pose: the stock House launch's defaults. Mapping starts here, so it becomes the map origin.
        DeclareLaunchArgument('x_pose', default_value='-2.0', description='Robot spawn x in the world'),
        DeclareLaunchArgument('y_pose', default_value='-0.5', description='Robot spawn y in the world'),

        # Lets Gazebo find model://turtlebot3_house (the house itself) and the robot models.
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(tb3_gazebo, 'models')),

        # 1. Gazebo server: physics and sensors, running our world (-r: start unpaused).
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_sim_launch),
            launch_arguments={'gz_args': f'-r -s -v2 {WORLD}', 'on_exit_shutdown': 'true'}.items(),
        ),
        # 2. Gazebo window: only when gui:=true.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_sim_launch),
            launch_arguments={'gz_args': '-g -v2', 'on_exit_shutdown': 'true'}.items(),
            condition=IfCondition(gui),
        ),
        # 3. robot_state_publisher: robot model and fixed frames (reused from turtlebot3_gazebo).
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(tb3_launch, 'robot_state_publisher.launch.py')),
            launch_arguments={'use_sim_time': 'true'}.items(),
        ),
        # 4 + 5. Spawn the Burger and start the ROS <-> Gazebo bridge (reused from turtlebot3_gazebo).
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(tb3_launch, 'spawn_turtlebot3.launch.py')),
            launch_arguments={'x_pose': x_pose, 'y_pose': y_pose}.items(),
        ),
    ])
```

#### `worlds/house.world`

```xml
<?xml version="1.0"?>
<!--
  Copy of turtlebot3_gazebo 2.3.7 worlds/turtlebot3_house.world (ROS 2 Jazzy).
  Only change: physics step 1 ms -> 4 ms (1000 -> 250 steps per simulated second).
  Why: at 1 ms the simulation ran at 0.10-0.15x real time on this laptop; 4 ms gave 0.62x (P-007).
  4 ms is enough for a wheeled robot at 0.2 m/s (0.8 mm per step).
-->
<sdf version="1.8">
  <world name="default">
    <scene>
      <shadows>0</shadows>
    </scene>

    <gui fullscreen='0'>
      <camera name='user_camera'>
        <pose frame=''>0.319654 -0.235002 9.29441 0 1.5138 0.009599</pose>
        <view_controller>orbit</view_controller>
        <projection_type>perspective</projection_type>
      </camera>
    </gui>

    <physics type="ode">
      <real_time_update_rate>250.0</real_time_update_rate>  <!-- was 1000.0 -->
      <max_step_size>0.004</max_step_size>                  <!-- was 0.001 -->
      <real_time_factor>1</real_time_factor>
      <ode>
        <solver>
          <type>quick</type>
          <iters>150</iters>
          <precon_iters>0</precon_iters>
          <sor>1.400000</sor>
          <use_dynamic_moi_rescaling>1</use_dynamic_moi_rescaling>
        </solver>
        <constraints>
          <cfm>0.00001</cfm>
          <erp>0.2</erp>
          <contact_max_correcting_vel>2000.000000</contact_max_correcting_vel>
          <contact_surface_layer>0.01000</contact_surface_layer>
        </constraints>
      </ode>
    </physics>
    <plugin
      filename="gz-sim-physics-system"
      name="gz::sim::systems::Physics">
    </plugin>
    <plugin
      filename="gz-sim-user-commands-system"
      name="gz::sim::systems::UserCommands">
    </plugin>
    <plugin
      filename="gz-sim-scene-broadcaster-system"
      name="gz::sim::systems::SceneBroadcaster">
    </plugin>
    <plugin
      filename="gz-sim-sensors-system"
      name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <plugin
      filename="gz-sim-imu-system"
      name="gz::sim::systems::Imu">
    </plugin>

    <include>
      <uri>https://fuel.gazebosim.org/1.0/OpenRobotics/models/Ground Plane</uri>
    </include>

    <include>
      <uri>https://fuel.gazebosim.org/1.0/OpenRobotics/models/Sun</uri>
    </include>

    <model name="turtlebot3_house">
      <static>1</static>
      <include>
        <uri>model://turtlebot3_house</uri>
      </include>
    </model>

  </world>
</sdf>
```

#### `config/view.rviz`

_(RViz window layout (displays and panels), no logic; content omitted)_

#### `src/x2_nav/x2_nav/square_driver.py`

```python
"""Q1.2: first node. Drives a square, open loop, by publishing velocity commands on /cmd_vel.

Open loop = no feedback: the node drives straight for a computed time, turns for a computed
time, four times, and trusts the robot to follow. It logs the odometry pose at the start and
at the end, so you can see how far from its start the robot thinks it is (and compare with
the true pose in Gazebo). That gap is drift, and it comes back in Q4 (precise arrival).

Run (inside the container, simulation running):
    ros2 run x2_nav square_driver --ros-args -p use_sim_time:=true
"""
import math

import rclpy
from geometry_msgs.msg import TwistStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node


class SquareDriver(Node):

    def __init__(self):
        super().__init__('square_driver')

        # Parameters: no topic names or numbers hard-coded in the logic (plan rule).
        self.declare_parameter('cmd_topic', '/cmd_vel')
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('side', 1.0)           # m, length of one side
        self.declare_parameter('linear_speed', 0.1)   # m/s (Burger max is about 0.22)
        self.declare_parameter('angular_speed', 0.5)  # rad/s

        self.side = self.get_parameter('side').value
        self.linear_speed = self.get_parameter('linear_speed').value
        self.angular_speed = self.get_parameter('angular_speed').value

        # Time needed for each motion, at constant speed: time = distance / speed.
        self.forward_s = self.side / self.linear_speed             # 1.0 / 0.1 = 10 s
        self.turn_s = (math.pi / 2) / self.angular_speed           # 1.571 / 0.5 = 3.14 s
        self.segment_s = self.forward_s + self.turn_s              # one side + one corner

        # /cmd_vel is TwistStamped in this simulation (see turtlebot3_burger_bridge.yaml).
        self.pub = self.create_publisher(TwistStamped, self.get_parameter('cmd_topic').value, 10)
        self.create_subscription(Odometry, self.get_parameter('odom_topic').value, self.on_odom, 10)

        self.last_odom = None   # latest odometry pose, for the start/end log
        self.start_time = None  # set at the first timer tick with a valid clock
        self.done = False
        self.timer = self.create_timer(0.1, self.on_timer)  # 10 Hz, on simulation time

    def command_at(self, elapsed_s):
        """Return the command (linear m/s, angular rad/s) for `elapsed_s` seconds after the start.

        Return None once the square is finished.

        The square is 4 identical segments. Each segment lasts self.segment_s seconds:
          - first self.forward_s seconds: drive straight  -> (self.linear_speed, 0.0)
          - then  self.turn_s seconds:    turn left in place -> (0.0, self.angular_speed)
        After 4 segments: None.

        Example with the defaults (forward 10 s, turn 3.14 s, segment 13.14 s):
          elapsed  5.0 -> (0.1, 0.0)     side 1, driving
          elapsed 11.0 -> (0.0, 0.5)     corner 1, turning
          elapsed 14.0 -> (0.1, 0.0)     side 2, driving
          elapsed 53.0 -> None           done (4 × 13.14 = 52.6 s)
        """
        segment = int(elapsed_s // self.segment_s)    # 0, 1, 2, 3 = which side we're on
        if segment >= 4:
            return None                               # all 4 sides and corners done
        into_segment = elapsed_s % self.segment_s     # seconds since this side started
        if into_segment < self.forward_s:
            return (self.linear_speed, 0.0)           # still driving the straight side
        return (0.0, self.angular_speed)              # side done: turn the corner

    def on_odom(self, msg):
        self.last_odom = msg.pose.pose

    def log_pose(self, label):
        if self.last_odom is None:
            self.get_logger().warn(f'{label}: no odometry received yet')
            return
        p, q = self.last_odom.position, self.last_odom.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        self.get_logger().info(f'{label}: x={p.x:.3f} m  y={p.y:.3f} m  yaw={math.degrees(yaw):.1f}°')

    def publish(self, linear, angular):
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_footprint'
        msg.twist.linear.x = float(linear)
        msg.twist.angular.z = float(angular)
        self.pub.publish(msg)

    def on_timer(self):
        now = self.get_clock().now()
        if self.start_time is None:
            # With use_sim_time, the clock reads 0 until the first /clock message arrives.
            if now.nanoseconds == 0 or self.last_odom is None:
                return
            self.start_time = now
            self.log_pose('Start (odometry)')

        elapsed_s = (now - self.start_time).nanoseconds * 1e-9
        command = self.command_at(elapsed_s)
        if command is None:
            self.publish(0.0, 0.0)  # stop the robot
            self.log_pose('End   (odometry)')
            self.done = True
            return
        self.publish(*command)


def main():
    rclpy.init()
    node = SquareDriver()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.publish(0.0, 0.0)  # never leave the robot driving
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
```

### Mapping (task 2.2)

#### `launch/mapping.launch.py`

```python
"""Q2.1: the simulation + slam_toolbox (online async) + RViz, to build a map while driving.

Usage (inside the container):
    ros2 launch /ws/launch/mapping.launch.py [gui:=false] [rviz:=false] [x_pose:=-2.0] [y_pose:=-0.5]
Drive with teleop in another terminal, then save with `make save-map`.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# Files of this repository, found relative to this launch file.
REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
SIM_LAUNCH = os.path.join(REPO, 'launch', 'sim.launch.py')
SLAM_PARAMS = os.path.join(REPO, 'config', 'slam.yaml')
RVIZ_CONFIG = os.path.join(REPO, 'config', 'mapping.rviz')


def generate_launch_description():
    slam_launch = os.path.join(
        get_package_share_directory('slam_toolbox'), 'launch', 'online_async_launch.py')

    gui = LaunchConfiguration('gui')
    rviz = LaunchConfiguration('rviz')
    x_pose = LaunchConfiguration('x_pose')
    y_pose = LaunchConfiguration('y_pose')

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='Open the Gazebo window'),
        DeclareLaunchArgument('rviz', default_value='true', description='Open RViz'),
        # Mapping starts at the spawn pose, which becomes the origin of the map ("reception").
        DeclareLaunchArgument('x_pose', default_value='-2.0', description='Robot spawn x in the world'),
        DeclareLaunchArgument('y_pose', default_value='-0.5', description='Robot spawn y in the world'),

        # 1. The simulation: Gazebo, the Burger, the ROS <-> Gazebo bridge.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(SIM_LAUNCH),
            launch_arguments={'gui': gui, 'x_pose': x_pose, 'y_pose': y_pose}.items(),
        ),
        # 2. slam_toolbox: builds /map from /scan and odometry, and publishes TF map -> odom.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(slam_launch),
            launch_arguments={'use_sim_time': 'true', 'slam_params_file': SLAM_PARAMS}.items(),
        ),
        # 3. RViz: the map as it grows, the scan and the robot.
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', RVIZ_CONFIG],
            parameters=[{'use_sim_time': True}],
            condition=IfCondition(rviz),
        ),
    ])
```

#### `config/slam.yaml`

```yaml
# Q2.1: slam_toolbox parameters, copied from slam_toolbox 2.8.5 config/mapper_params_online_async.yaml.
# Changes from the defaults: max_laser_range (3.5 m), use_sim_time (true),
# minimum_travel_distance and minimum_travel_heading (0.5 -> 0.2, P-012).
slam_toolbox:
  ros__parameters:

    # Plugin params
    solver_plugin: solver_plugins::CeresSolver
    ceres_linear_solver: SPARSE_NORMAL_CHOLESKY
    ceres_preconditioner: SCHUR_JACOBI
    ceres_trust_strategy: LEVENBERG_MARQUARDT
    ceres_dogleg_type: TRADITIONAL_DOGLEG
    ceres_loss_function: None

    # ROS Parameters
    use_sim_time: true # added: follow the simulation clock (/clock)
    odom_frame: odom
    map_frame: map
    base_frame: base_footprint
    scan_topic: /scan
    use_map_saver: true
    mode: mapping #localization

    # if you'd like to immediately start continuing a map at a given pose
    # or at the dock, but they are mutually exclusive, if pose is given
    # will use pose
    #map_file_name: test_steve
    # map_start_pose: [0.0, 0.0, 0.0]
    #map_start_at_dock: true

    debug_logging: false
    throttle_scans: 1
    transform_publish_period: 0.02 #if 0 never publishes odometry
    map_update_interval: 5.0
    resolution: 0.05
    restamp_tf: false
    min_laser_range: 0.0 #for rastering images
    max_laser_range: 3.5 # was 20.0. The Burger LiDAR reaches 3.5 m (model.sdf)
    minimum_time_interval: 0.5
    transform_timeout: 0.2
    tf_buffer_duration: 30.0
    stack_size_to_use: 40000000 #// program needs a larger stack size to serialize large maps
    enable_interactive_mode: true


    # General Parameters
    use_scan_matching: true
    use_scan_barycenter: true
    minimum_travel_distance: 0.2 # was 0.5. Add a scan every 0.2 m, so each cell is crossed by >= 2 beams (min_pass_through) and stays free, not grey (P-012)
    minimum_travel_heading: 0.2 # was 0.5 rad. Same reason, for turns in place (P-012)
    check_min_dist_and_heading_precisely: false
    scan_buffer_size: 10
    scan_buffer_maximum_scan_distance: 10.0
    link_match_minimum_response_fine: 0.1  
    link_scan_maximum_distance: 1.5
    loop_search_maximum_distance: 3.0
    do_loop_closing: true 
    loop_match_minimum_chain_size: 10           
    loop_match_maximum_variance_coarse: 3.0  
    loop_match_minimum_response_coarse: 0.35    
    loop_match_minimum_response_fine: 0.45

    # Correlation Parameters - Correlation Parameters
    correlation_search_space_dimension: 0.5
    correlation_search_space_resolution: 0.01
    correlation_search_space_smear_deviation: 0.1 

    # Correlation Parameters - Loop Closure Parameters
    loop_search_space_dimension: 8.0
    loop_search_space_resolution: 0.05
    loop_search_space_smear_deviation: 0.03

    # Scan Matcher Parameters
    distance_variance_penalty: 0.5      
    angle_variance_penalty: 1.0    

    fine_search_angle_offset: 0.00349     
    coarse_search_angle_offset: 0.349   
    coarse_angle_resolution: 0.0349        
    minimum_angle_penalty: 0.9
    minimum_distance_penalty: 0.5
    use_response_expansion: true
    min_pass_through: 2
    occupancy_threshold: 0.1
```

#### `config/map_route.yaml`

```yaml
# Q2.1: route driven by auto_map (route D.1), in world coordinates (metres), taken from the House floor plan.
# Chosen on 2026-11-12 after comparing 6 routes: the most accurate map (P-013).
# Run it with pass_through:=true and angular_accel:=1.5 (make auto-map does): the robot drives through
# the rounded corners (arcs of short steps, radius 0.45 m) without stopping, and ramps up its turns.
# [x, y, s] = stop there for s seconds, so slam_toolbox gets steady scans.
# Narrow rooms (north, southwest) are only driven straight in and out: loops in corridor-like rooms gave bad matches.
spawn: [-2.0, -0.5]          # must match the spawn of `make mapping` (the default)

waypoints:
  # Courtyard: short pause, around the mailbox at (0.88, -0.58), then through the entrance door (x 0.66..1.56)
  - [-0.5, -1.0, 3.0]
  - [1.3, -1.0]
  - [1.265, -0.022]
  - [1.247, 0.089]
  - [1.202, 0.192]
  - [1.132, 0.281]
  - [1.043, 0.35]
  - [0.939, 0.394]
  - [0.828, 0.411]
  - [-0.525, 0.448]
  - [-0.599, 0.456]
  - [-0.671, 0.476]
  # Hall, then the west rooms
  - [-2.6, 1.2, 3.0]
  - [-3.928, 1.434]
  - [-4.028, 1.464]
  - [-4.119, 1.517]
  - [-4.195, 1.588]
  - [-4.252, 1.676]
  - [-4.288, 1.774]
  - [-4.3, 1.878]
  - [-4.3, 2.85]
  - [-4.311, 2.95]
  - [-4.345, 3.045]
  - [-4.398, 3.131]
  - [-4.469, 3.202]
  - [-4.555, 3.255]
  - [-4.65, 3.289]
  - [-4.75, 3.3]
  - [-6.3, 3.3, 3.0]
  # Deep into the southwest room and straight back: no loop inside this narrow room
  - [-6.3, -3.0, 3.0]
  - [-6.3, 3.3, 3.0]
  # North of the dining table at (-2.66, 2.42), then back to the hall
  - [-2.6, 4.0, 3.0]
  - [-1.341, 3.685]
  - [-1.248, 3.651]
  - [-1.165, 3.597]
  - [-1.095, 3.526]
  - [-1.043, 3.441]
  - [-1.011, 3.347]
  - [-1.0, 3.249]
  - [-1.0, 1.312]
  - [-0.987, 1.203]
  - [-0.947, 1.101]
  - [-0.723, 0.681]
  - [-0.67, 0.603]
  - [-0.602, 0.537]
  - [-0.521, 0.487]
  - [-0.432, 0.455]
  - [-0.338, 0.443]
  # East hall, then south and east of the marble table at (4.88, 2.93)
  - [1.25, 0.4]
  - [2.73, 0.49]
  - [2.836, 0.509]
  - [2.935, 0.554]
  - [3.021, 0.621]
  - [3.6, 1.2, 3.0]
  - [6.081, 1.371]
  - [6.191, 1.393]
  - [6.293, 1.441]
  - [6.379, 1.513]
  - [6.445, 1.604]
  - [6.486, 1.709]
  - [6.5, 1.82]
  - [6.5, 4.2, 3.0]
  # North room through its door (x 2.3, y 4.2..5.1), down to the trash can and straight back
  - [3.5, 4.3]
  - [1.708, 4.534]
  - [1.599, 4.535]
  - [1.493, 4.509]
  - [1.396, 4.459]
  - [1.314, 4.387]
  - [1.252, 4.298]
  - [1.213, 4.196]
  - [1.2, 4.087]
  - [1.2, 2.2, 3.0]
  - [1.2, 4.087]
  - [1.213, 4.196]
  - [1.252, 4.298]
  - [1.314, 4.387]
  - [1.396, 4.459]
  - [1.493, 4.509]
  - [1.599, 4.535]
  - [1.708, 4.534]
  - [3.108, 4.351]
  - [3.213, 4.324]
  - [3.308, 4.274]
  - [3.388, 4.202]
  - [3.449, 4.113]
  - [3.487, 4.012]
  - [3.5, 3.905]
  - [3.5, 1.536]
  - [3.515, 1.422]
  - [3.558, 1.315]
  - [3.627, 1.223]
  - [3.717, 1.151]
  - [3.822, 1.105]
  - [5.878, 0.495]
  - [5.983, 0.449]
  - [6.073, 0.377]
  - [6.142, 0.285]
  - [6.185, 0.178]
  - [6.2, 0.064]
  - [6.2, -0.584]
  - [6.189, -0.684]
  - [6.156, -0.779]
  - [6.102, -0.864]
  - [6.031, -0.935]
  # Southeast room through its door (x 5.77..6.67): one smooth loop around the two cafe tables at x 6.36
  - [5.45, -1.4, 3.0]
  - [5.45, -3.75]
  - [5.461, -3.85]
  - [5.495, -3.945]
  - [5.548, -4.031]
  - [5.619, -4.102]
  - [5.705, -4.155]
  - [5.8, -4.189]
  - [5.9, -4.2]
  - [6.67, -4.2]
  - [6.77, -4.189]
  - [6.865, -4.155]
  - [6.951, -4.102]
  - [7.022, -4.031]
  - [7.075, -3.945]
  - [7.109, -3.85]
  - [7.12, -3.75]
  - [7.12, -1.85]
  - [7.109, -1.75]
  - [7.075, -1.655]
  - [7.022, -1.569]
  - [6.951, -1.498]
  - [6.865, -1.445]
  - [6.77, -1.411]
  - [6.67, -1.4]
  - [5.45, -1.4, 3.0]
  - [6.031, -0.935]
  - [6.102, -0.864]
  - [6.156, -0.779]
  - [6.189, -0.684]
  - [6.2, -0.584]
  - [6.2, -0.037]
  - [6.185, 0.078]
  - [6.142, 0.184]
  - [6.073, 0.277]
  - [5.983, 0.349]
  - [5.877, 0.395]
  - [5.764, 0.413]
  # Back through the hall and the entrance door to the spawn (closes the big loop)
  - [2.9, 0.5]
  - [1.688, 0.427]
  - [1.575, 0.405]
  - [1.47, 0.355]
  - [1.382, 0.28]
  - [1.316, 0.185]
  - [1.276, 0.076]
  - [1.266, -0.039]
  - [1.3, -1.0]
  - [-0.5, -1.0, 3.0]
  - [-2.0, -0.5]
```

#### `src/x2_nav/x2_nav/auto_map.py`

```python
"""Q2.1: drives the robot through a fixed route, so the map can be built without teleop.

For each waypoint of config/map_route.yaml: turn in place to face it, then drive to it, steering
with the odometry pose (closed loop). A waypoint written [x, y, seconds] also makes the robot stand
still there for that long, to give slam_toolbox time to close a loop (route options C and D).

Smooth driving (both off by default, used by route options D.1 and D.2):
- `pass_through`: don't stop at a waypoint when the next one is less than `reheading_limit` away in
  heading; keep driving and curve toward it. Rounded corners in the route file then give smooth turns.
- `angular_accel`: limit how fast the turn rate may change (rad/s^2), so no turn starts at full rate. The LiDAR is a safety stop: if anything is closer than
`stop_distance` in front while driving, the robot stops and the node aborts, because a collision
would corrupt the map (P-011).

This node only moves the robot. The map itself is built by slam_toolbox (`make mapping`).

Run (inside the container, right after a fresh `make mapping`, with the robot at its spawn):
    ros2 run x2_nav auto_map --ros-args -p use_sim_time:=true -p route_file:=/ws/config/map_route.yaml
"""
import math
import sys

import rclpy
import rclpy.duration
import yaml
from geometry_msgs.msg import TwistStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


def wrap(angle):
    """Wrap an angle to [-pi, pi)."""
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def clamp(value, limit):
    return max(-limit, min(limit, value))


class AutoMap(Node):

    def __init__(self):
        super().__init__('auto_map')

        self.declare_parameter('route_file', '/ws/config/map_route.yaml')
        self.declare_parameter('cmd_topic', '/cmd_vel')
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('scan_topic', '/scan')
        self.declare_parameter('linear_speed', 0.2)        # m/s (Burger max is about 0.22)
        self.declare_parameter('angular_speed', 0.8)       # rad/s
        self.declare_parameter('waypoint_tolerance', 0.10)  # m
        self.declare_parameter('heading_tolerance', 0.06)  # rad: stop turning, start driving
        self.declare_parameter('reheading_limit', 0.5)     # rad: while driving, go back to turning
        self.declare_parameter('stop_distance', 0.20)      # m: safety stop, in front of the LiDAR
        self.declare_parameter('front_half_angle', 20.0)   # deg: width of the safety sector
        self.declare_parameter('waypoint_timeout', 120.0)  # s of simulation time per waypoint
        self.declare_parameter('pass_through', False)      # don't stop at gentle corners
        self.declare_parameter('angular_accel', 0.0)       # rad/s^2, 0 = no limit

        get = lambda name: self.get_parameter(name).value
        self.linear_speed = get('linear_speed')
        self.angular_speed = get('angular_speed')
        self.waypoint_tolerance = get('waypoint_tolerance')
        self.heading_tolerance = get('heading_tolerance')
        self.reheading_limit = get('reheading_limit')
        self.stop_distance = get('stop_distance')
        self.front_half_angle = math.radians(get('front_half_angle'))
        self.waypoint_timeout = get('waypoint_timeout')
        self.pass_through = get('pass_through')
        self.angular_accel = get('angular_accel')
        self.last_angular = 0.0

        with open(get('route_file'), encoding='utf-8') as f:
            route = yaml.safe_load(f)
        # Odometry starts at zero at the spawn, with heading 0, so odom = world - spawn.
        sx, sy = route['spawn']
        # Each waypoint is [x, y] or [x, y, pause_seconds].
        self.waypoints = [(w[0] - sx, w[1] - sy) for w in route['waypoints']]
        self.pauses = [float(w[2]) if len(w) > 2 else 0.0 for w in route['waypoints']]
        self.stop_at = [self.is_stop(i) for i in range(len(self.waypoints))]

        self.pub = self.create_publisher(TwistStamped, get('cmd_topic'), 10)
        self.create_subscription(Odometry, get('odom_topic'), self.on_odom, 10)
        self.create_subscription(
            LaserScan, get('scan_topic'), self.on_scan, qos_profile_sensor_data)

        self.pose = None          # (x, y, yaw) from odometry
        self.front_range = None   # closest obstacle in the front sector, m
        self.index = 0
        self.turning = True       # True: turn in place. False: drive toward the waypoint.
        self.waypoint_start = None
        self.pause_until = None   # simulation time when the current pause ends
        self.finished = False
        self.failed = False
        self.create_timer(0.05, self.on_timer)  # 20 Hz, on simulation time

    def is_stop(self, i):
        """True if the robot must stop at waypoint i: last one, a pause, or a sharp corner."""
        if not self.pass_through or i == len(self.waypoints) - 1 or self.pauses[i] > 0.0 or i == 0:
            return True
        (x0, y0), (x1, y1), (x2, y2) = self.waypoints[i - 1], self.waypoints[i], self.waypoints[i + 1]
        turn = wrap(math.atan2(y2 - y1, x2 - x1) - math.atan2(y1 - y0, x1 - x0))
        return abs(turn) > self.reheading_limit

    def on_odom(self, msg):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        self.pose = (p.x, p.y, yaw)

    def on_scan(self, msg):
        closest = math.inf
        for i, r in enumerate(msg.ranges):
            if math.isfinite(r) and abs(wrap(msg.angle_min + i * msg.angle_increment)) <= self.front_half_angle:
                closest = min(closest, r)
        self.front_range = closest

    def publish(self, linear, angular, limit=True):
        if limit and self.angular_accel > 0.0:
            step = self.angular_accel * 0.05   # the timer runs at 20 Hz
            angular = self.last_angular + clamp(angular - self.last_angular, step)
        self.last_angular = angular
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_footprint'
        msg.twist.linear.x = float(linear)
        msg.twist.angular.z = float(angular)
        self.pub.publish(msg)

    def stop(self, failed=False):
        self.publish(0.0, 0.0, limit=False)
        self.finished = True
        self.failed = failed

    def on_timer(self):
        now = self.get_clock().now()
        if self.finished or self.pose is None or self.front_range is None or now.nanoseconds == 0:
            return

        if self.pause_until is not None:
            if now < self.pause_until:
                self.publish(0.0, 0.0)
                return
            self.pause_until = None
            self.waypoint_start = now
            if self.index == len(self.waypoints):
                self.get_logger().info('Route finished. Save the map with: make save-map')
                self.stop()
                return

        if self.waypoint_start is None:
            self.waypoint_start = now
        if (now - self.waypoint_start).nanoseconds * 1e-9 > self.waypoint_timeout:
            self.get_logger().error(f'Waypoint {self.index + 1}: timeout, stopping')
            self.stop(failed=True)
            return

        x, y, yaw = self.pose
        target_x, target_y = self.waypoints[self.index]
        dx, dy = target_x - x, target_y - y
        distance = math.hypot(dx, dy)

        if distance < self.waypoint_tolerance:
            self.get_logger().info(
                f'Waypoint {self.index + 1}/{len(self.waypoints)} reached: odom x={x:.2f} y={y:.2f}')
            pause = self.pauses[self.index]
            stop_here = self.stop_at[self.index]
            self.index += 1
            self.turning = stop_here
            self.waypoint_start = now
            if not stop_here:
                return   # gentle corner: keep driving toward the next waypoint
            if pause > 0.0:
                self.pause_until = now + rclpy.duration.Duration(seconds=pause)
                self.publish(0.0, 0.0)
                return
            if self.index == len(self.waypoints):
                self.get_logger().info('Route finished. Save the map with: make save-map')
                self.stop()
            else:
                self.publish(0.0, 0.0)
            return

        heading_error = wrap(math.atan2(dy, dx) - yaw)

        if self.turning:
            if abs(heading_error) < self.heading_tolerance:
                self.turning = False
            else:
                turn = clamp(1.5 * heading_error, self.angular_speed)
                self.publish(0.0, math.copysign(max(abs(turn), 0.15), turn))
                return
        elif abs(heading_error) > self.reheading_limit:
            self.turning = True
            self.publish(0.0, 0.0)
            return

        if self.front_range < self.stop_distance:
            self.get_logger().error(
                f'Obstacle {self.front_range:.2f} m ahead on the way to waypoint {self.index + 1} '
                f'(odom x={x:.2f} y={y:.2f}): stopping')
            self.stop(failed=True)
            return

        if self.stop_at[self.index]:
            speed = min(self.linear_speed, max(0.08, 0.6 * distance))   # slow down before stopping
        else:
            speed = self.linear_speed
        self.publish(speed, clamp(1.5 * heading_error, 0.5))


def main():
    rclpy.init()
    node = AutoMap()
    try:
        while rclpy.ok() and not node.finished:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.publish(0.0, 0.0)  # never leave the robot driving (P-009)
        failed = node.failed
        node.destroy_node()
        rclpy.try_shutdown()
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
```

#### `config/mapping.rviz`

_(RViz window layout (displays and panels), no logic; content omitted)_

#### `maps/house.yaml`

```yaml
image: house.pgm
mode: trinary
resolution: 0.050
origin: [-5.465, -4.674, 0]
negate: 0
occupied_thresh: 0.65
free_thresh: 0.196
```

#### `maps/house.pgm`

_(binary occupancy-grid image of the map, omitted)_

### Navigation (task 2.3)

#### `launch/navigation.launch.py`

```python
"""Q3.1: the simulation + Nav2 on the saved map + RViz, to send the robot to a goal.
Q4.1: plus the ground-truth pose from Gazebo on /ground_truth, for measuring the arrival error.

Usage (inside the container):
    ros2 launch /ws/launch/navigation.launch.py [gui:=false] [rviz:=false] [map:=/ws/maps/house.yaml]
Then send a goal with RViz's "2D Goal Pose" tool.

Nav2's own bringup package is not used: it pulls in 629 MB of extras (Q3.1). This file starts the
same servers directly, with config/nav2.yaml.
"""
import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# Files of this repository, found relative to this launch file.
REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
SIM_LAUNCH = os.path.join(REPO, 'launch', 'sim.launch.py')
NAV2_PARAMS = os.path.join(REPO, 'config', 'nav2.yaml')
DEFAULT_MAP = os.path.join(REPO, 'maps', 'house.yaml')
RVIZ_CONFIG = os.path.join(REPO, 'config', 'navigation.rviz')

# Nav2 servers started below, in the order the lifecycle manager brings them up.
NAV2_NODES = ['map_server', 'amcl', 'planner_server', 'controller_server',
              'behavior_server', 'bt_navigator', 'velocity_smoother']


def generate_launch_description():
    gui = LaunchConfiguration('gui')
    rviz = LaunchConfiguration('rviz')
    map_file = LaunchConfiguration('map')
    sim_time = {'use_sim_time': True}

    def nav2_node(package, executable, remappings=(), extra=None):
        return Node(package=package, executable=executable, name=executable, output='screen',
                    parameters=[NAV2_PARAMS, sim_time, extra or {}], remappings=list(remappings))

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='Open the Gazebo window'),
        DeclareLaunchArgument('rviz', default_value='true', description='Open RViz'),
        DeclareLaunchArgument('map', default_value=DEFAULT_MAP, description='Map yaml file'),

        # 1. The simulation, with the robot at its default spawn = reception = map origin.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(SIM_LAUNCH),
            launch_arguments={'gui': gui}.items(),
        ),
        # 2. Localization: the saved map, and AMCL (publishes TF map -> odom).
        nav2_node('nav2_map_server', 'map_server', extra={'yaml_filename': map_file}),
        nav2_node('nav2_amcl', 'amcl'),
        # 3. Planning and control: global path (NavFn), path following (Regulated Pure Pursuit),
        #    recoveries (spin, back up, wait), and the behaviour tree that ties them together.
        nav2_node('nav2_planner', 'planner_server'),
        nav2_node('nav2_controller', 'controller_server', remappings=[('cmd_vel', 'cmd_vel_nav')]),
        nav2_node('nav2_behaviors', 'behavior_server', remappings=[('cmd_vel', 'cmd_vel_nav')]),
        nav2_node('nav2_bt_navigator', 'bt_navigator'),
        # 4. Velocity smoother: limits speed and acceleration, then drives the robot on /cmd_vel.
        nav2_node('nav2_velocity_smoother', 'velocity_smoother',
                  remappings=[('cmd_vel', 'cmd_vel_nav'), ('cmd_vel_smoothed', 'cmd_vel')]),
        # 5. Lifecycle manager: configures and activates the servers above, in order.
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_navigation', output='screen',
             parameters=[sim_time, {'autostart': True, 'node_names': NAV2_NODES}]),
        # 6. Ground truth, for measuring only (Q4.1): Gazebo's true poses bridged to /gz_poses,
        #    then the robot's pose converted to the map frame on /ground_truth.
        Node(package='ros_gz_bridge', executable='parameter_bridge', name='ground_truth_bridge',
             arguments=['/world/default/dynamic_pose/info@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V'],
             remappings=[('/world/default/dynamic_pose/info', '/gz_poses')], parameters=[sim_time]),
        Node(package='x2_nav', executable='ground_truth', name='ground_truth', parameters=[sim_time]),
        # 7. RViz: map, costmaps, planned path, robot; goals with "2D Goal Pose".
        Node(package='rviz2', executable='rviz2', arguments=['-d', RVIZ_CONFIG],
             parameters=[sim_time], condition=IfCondition(rviz)),
    ])
```

#### `config/nav2.yaml`

```yaml
# Q3.1: Nav2 parameters. Copied from Nav2 1.3.13 (Jazzy) nav2_bringup/params/nav2_params.yaml, keeping only
# the servers that launch/navigation.launch.py starts. Every change from the defaults has a "Q3.1" comment.
# use_sim_time is set by the launch file. The map file is given to map_server by the launch file.

amcl:
  ros__parameters:
    alpha1: 0.2
    alpha2: 0.2
    alpha3: 0.2
    alpha4: 0.2
    alpha5: 0.2
    base_frame_id: "base_footprint"
    beam_skip_distance: 0.5
    beam_skip_error_threshold: 0.9
    beam_skip_threshold: 0.3
    do_beamskip: false
    global_frame_id: "map"
    lambda_short: 0.1
    laser_likelihood_max_dist: 2.0
    laser_max_range: 3.5 # Q3.1: the Burger LiDAR range (was 100.0)
    laser_min_range: -1.0
    laser_model_type: "likelihood_field"
    max_beams: 60
    max_particles: 2000
    min_particles: 500
    odom_frame_id: "odom"
    pf_err: 0.05
    pf_z: 0.99
    recovery_alpha_fast: 0.0
    recovery_alpha_slow: 0.0
    resample_interval: 1
    robot_model_type: "nav2_amcl::DifferentialMotionModel"
    save_pose_rate: 0.5
    sigma_hit: 0.2
    tf_broadcast: true
    transform_tolerance: 1.0
    update_min_a: 0.2
    update_min_d: 0.25
    z_hit: 0.5
    z_max: 0.05
    z_rand: 0.5
    z_short: 0.05
    scan_topic: scan
    set_initial_pose: true # Q3.1: the robot spawns at reception = map origin, so no manual 2D Pose Estimate
    initial_pose: {x: 0.0, y: 0.0, z: 0.0, yaw: 0.0}

bt_navigator:
  ros__parameters:
    global_frame: map
    robot_base_frame: base_link
    odom_topic: /odom
    bt_loop_duration: 10
    default_server_timeout: 20
    wait_for_service_timeout: 1000
    action_server_result_timeout: 900.0
    navigators: ["navigate_to_pose", "navigate_through_poses"]
    navigate_to_pose:
      plugin: "nav2_bt_navigator::NavigateToPoseNavigator"
    navigate_through_poses:
      plugin: "nav2_bt_navigator::NavigateThroughPosesNavigator"
    # 'default_nav_through_poses_bt_xml' and 'default_nav_to_pose_bt_xml' are use defaults:
    # nav2_bt_navigator/navigate_to_pose_w_replanning_and_recovery.xml
    # nav2_bt_navigator/navigate_through_poses_w_replanning_and_recovery.xml
    # They can be set here or via a RewrittenYaml remap from a parent launch file to Nav2.

    # plugin_lib_names is used to add custom BT plugins to the executor (vector of strings).
    # Built-in plugins are added automatically
    # plugin_lib_names: []

    error_code_names:
      - compute_path_error_code
      - follow_path_error_code

controller_server:
  ros__parameters:
    controller_frequency: 10.0 # Q3.1: was 20.0; the laptop only reached 6-8 Hz with the simulation running
    costmap_update_timeout: 0.30
    min_x_velocity_threshold: 0.001
    min_y_velocity_threshold: 0.5
    min_theta_velocity_threshold: 0.001
    failure_tolerance: 0.3
    progress_checker_plugins: ["progress_checker"]
    goal_checker_plugins: ["general_goal_checker"] # "precise_goal_checker"
    controller_plugins: ["FollowPath"]
    use_realtime_priority: false
    enable_stamped_cmd_vel: true # Q3.1: our bridge expects TwistStamped on /cmd_vel (found in Q1.2)

    # Progress checker parameters
    progress_checker:
      plugin: "nav2_controller::SimpleProgressChecker"
      required_movement_radius: 0.5
      movement_time_allowance: 10.0
    # Goal checker parameters
    #precise_goal_checker:
    #  plugin: "nav2_controller::SimpleGoalChecker"
    #  xy_goal_tolerance: 0.25
    #  yaw_goal_tolerance: 0.25
    #  stateful: True
    general_goal_checker:
      stateful: True
      plugin: "nav2_controller::SimpleGoalChecker"
      xy_goal_tolerance: 0.03 # Q4.3 step 1: was 0.25
      yaw_goal_tolerance: 0.05 # Q4.3 step 1: was 0.25 rad (14 deg)
    # Q3.1: Regulated Pure Pursuit instead of MPPI (MPPI samples 2000 trajectories per cycle, too heavy
    # for 4 cores). Values are the Nav2 docs' defaults, except where marked.
    FollowPath:
      plugin: "nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController"
      desired_linear_vel: 0.2 # was 0.5
      lookahead_dist: 0.4 # Q3.1: was 0.6. A shorter look-ahead cuts fewer corners in the 0.9 m doors
      min_lookahead_dist: 0.25 # was 0.3
      max_lookahead_dist: 0.6 # was 0.9
      lookahead_time: 1.5
      rotate_to_heading_angular_vel: 0.4 # Q4.3 step 3: was 1.8; the smoother's braking turned 1.8 rad/s into a 36 deg overshoot (P-019)
      transform_tolerance: 0.1
      use_velocity_scaled_lookahead_dist: false
      min_approach_linear_velocity: 0.02 # Q4.3 step 2: was 0.05, slower final approach
      approach_velocity_scaling_dist: 1.0 # Q4.3 step 2: was 0.6, start slowing earlier
      use_collision_detection: true
      max_allowed_time_to_collision_up_to_carrot: 1.0
      use_regulated_linear_velocity_scaling: true
      use_fixed_curvature_lookahead: false
      curvature_lookahead_dist: 0.25
      use_cost_regulated_linear_velocity_scaling: true # Q3.1: was false; slow down close to walls
      regulated_linear_scaling_min_radius: 0.9
      regulated_linear_scaling_min_speed: 0.25
      use_rotate_to_heading: true
      allow_reversing: false
      rotate_to_heading_min_angle: 0.785
      max_angular_accel: 3.2
      max_robot_pose_search_dist: 10.0

local_costmap:
  local_costmap:
    ros__parameters:
      update_frequency: 5.0
      publish_frequency: 2.0
      global_frame: odom
      robot_base_frame: base_link
      rolling_window: true
      width: 3
      height: 3
      resolution: 0.05
      robot_radius: 0.14 # Q3.1: Burger, farthest point 0.135 m from base_footprint (model.sdf); was 0.22
      plugins: ["voxel_layer", "inflation_layer"]
      inflation_layer:
        plugin: "nav2_costmap_2d::InflationLayer"
        cost_scaling_factor: 3.0
        inflation_radius: 0.70
      voxel_layer:
        plugin: "nav2_costmap_2d::VoxelLayer"
        enabled: True
        publish_voxel_map: True
        origin_z: 0.0
        z_resolution: 0.05
        z_voxels: 16
        max_obstacle_height: 2.0
        mark_threshold: 0
        observation_sources: scan
        scan:
          topic: /scan
          max_obstacle_height: 2.0
          clearing: True
          marking: True
          data_type: "LaserScan"
          raytrace_max_range: 3.0
          raytrace_min_range: 0.0
          obstacle_max_range: 2.5
          obstacle_min_range: 0.0
      static_layer:
        plugin: "nav2_costmap_2d::StaticLayer"
        map_subscribe_transient_local: True
      always_send_full_costmap: True

global_costmap:
  global_costmap:
    ros__parameters:
      update_frequency: 1.0
      publish_frequency: 1.0
      global_frame: map
      robot_base_frame: base_link
      robot_radius: 0.14 # Q3.1: Burger, farthest point 0.135 m from base_footprint (model.sdf); was 0.22
      resolution: 0.05
      track_unknown_space: true
      plugins: ["static_layer", "obstacle_layer", "inflation_layer"]
      obstacle_layer:
        plugin: "nav2_costmap_2d::ObstacleLayer"
        enabled: True
        observation_sources: scan
        scan:
          topic: /scan
          max_obstacle_height: 2.0
          clearing: True
          marking: True
          data_type: "LaserScan"
          raytrace_max_range: 3.0
          raytrace_min_range: 0.0
          obstacle_max_range: 2.5
          obstacle_min_range: 0.0
      static_layer:
        plugin: "nav2_costmap_2d::StaticLayer"
        map_subscribe_transient_local: True
      inflation_layer:
        plugin: "nav2_costmap_2d::InflationLayer"
        cost_scaling_factor: 3.0
        inflation_radius: 0.7
      always_send_full_costmap: True

planner_server:
  ros__parameters:
    expected_planner_frequency: 20.0
    planner_plugins: ["GridBased"]
    costmap_update_timeout: 1.0
    GridBased:
      plugin: "nav2_navfn_planner::NavfnPlanner"
      tolerance: 0.5
      use_astar: false
      allow_unknown: true

behavior_server:
  ros__parameters:
    local_costmap_topic: local_costmap/costmap_raw
    global_costmap_topic: global_costmap/costmap_raw
    local_footprint_topic: local_costmap/published_footprint
    global_footprint_topic: global_costmap/published_footprint
    cycle_frequency: 10.0
    behavior_plugins: ["spin", "backup", "drive_on_heading", "assisted_teleop", "wait"]
    spin:
      plugin: "nav2_behaviors::Spin"
    backup:
      plugin: "nav2_behaviors::BackUp"
    drive_on_heading:
      plugin: "nav2_behaviors::DriveOnHeading"
    wait:
      plugin: "nav2_behaviors::Wait"
    assisted_teleop:
      plugin: "nav2_behaviors::AssistedTeleop"
    local_frame: odom
    global_frame: map
    robot_base_frame: base_link
    transform_tolerance: 0.1
    simulate_ahead_time: 2.0
    max_rotational_vel: 1.0
    min_rotational_vel: 0.4
    rotational_acc_lim: 3.2
    enable_stamped_cmd_vel: true # Q3.1: TwistStamped, as above

velocity_smoother:
  ros__parameters:
    smoothing_frequency: 20.0
    stamp_smoothed_velocity_with_smoothing_time: False
    scale_velocities: False
    feedback: "OPEN_LOOP"
    max_velocity: [0.22, 0.0, 2.84] # Q3.1: Burger limits (was 0.5, 2.0)
    min_velocity: [-0.22, 0.0, -2.84]
    max_accel: [1.0, 0.0, 1.5] # Q3.1: Gazebo DiffDrive limit 1.0 m/s2; ramped turns keep odometry clean (P-013). Was 2.5, 3.2
    max_decel: [-1.0, 0.0, -1.5]
    odom_topic: "odom"
    odom_duration: 0.1
    deadband_velocity: [0.0, 0.0, 0.0]
    velocity_timeout: 1.0
    enable_stamped_cmd_vel: true # Q3.1: TwistStamped, as above
```

#### `config/goals.yaml`

```yaml
# Q3.1: named poses on maps/house.yaml, in the map frame: [x (m), y (m), yaw (rad)].
# The map origin is the robot's spawn point, world (-2.0, -0.5), so map = world - spawn.
reception: [0.0, 0.0, 0.0]        # where the robot starts (the spawn), in the courtyard
meeting_room: [7.7, -1.8, 0.0]    # south-east room, behind two doors, facing the two cafe tables; 0.65 m clear all around
```

#### `src/x2_nav/x2_nav/go_to.py`

```python
"""Q3.2: send the robot to a named goal from config/goals.yaml, with Nav2, and print the result.

Usage (inside the container, with `make nav` running):
    ros2 run x2_nav go_to meeting_room --ros-args -p use_sim_time:=true
or simply: make go GOAL=meeting_room

Exit code 0 if the goal succeeded, 1 otherwise, so scripts (Q4.2) can count successes.
"""
import math
import sys
import time

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.utilities import remove_ros_args

GOALS_FILE = '/ws/config/goals.yaml'


def make_pose(navigator, x, y, yaw):
    """A PoseStamped in the map frame, from [x, y, yaw] as written in goals.yaml."""
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(x)
    pose.pose.position.y = float(y)
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose


def navigate(navigator, goals, goal_name):
    """Drive to goals[goal_name] and return the TaskResult (SUCCEEDED, CANCELED or FAILED).

    The initial pose is not set here. AMCL already starts at reception (set_initial_pose in
    config/nav2.yaml), and waitUntilNav2Active() with its default localizer='amcl' would publish
    (0, 0, 0) again before waiting: wrong when the robot is still in the meeting room from the
    previous run. localizer='robot_localization' skips that step and only waits for bt_navigator,
    which the lifecycle manager activates after AMCL.
    """
    navigator.waitUntilNav2Active(localizer='robot_localization')

    navigator.goToPose(make_pose(navigator, *goals[goal_name]))
    last_print = 0.0
    while not navigator.isTaskComplete():
        feedback = navigator.getFeedback()
        if feedback and time.monotonic() - last_print >= 5.0:    # every 5 s (wall clock)
            print(f'{feedback.distance_remaining:.2f} m to go', flush=True)
            last_print = time.monotonic()
    return navigator.getResult()


def main():
    rclpy.init()
    args = remove_ros_args(sys.argv)[1:]
    goal_name = args[0] if args else 'meeting_room'

    with open(GOALS_FILE) as f:
        goals = yaml.safe_load(f)
    if goal_name not in goals:
        print(f'Unknown goal "{goal_name}". Known goals: {", ".join(goals)}')
        sys.exit(2)

    navigator = BasicNavigator(node_name='go_to')
    result = navigate(navigator, goals, goal_name)
    print(f'Goal "{goal_name}": {result.name}')

    navigator.destroy_node()
    rclpy.shutdown()
    sys.exit(0 if result == TaskResult.SUCCEEDED else 1)


if __name__ == '__main__':
    main()
```

#### `config/navigation.rviz`

_(RViz window layout (displays and panels), no logic; content omitted)_

### Precise arrival (task 2.4)

#### `src/x2_nav/x2_nav/ground_truth.py`

```python
"""Q4.1: publish the robot's true pose from Gazebo, in the map frame, on /ground_truth.

For measuring only: nothing in the navigation stack subscribes to it.

Input: /gz_poses (tf2_msgs/TFMessage), bridged from Gazebo's /world/default/dynamic_pose/info by
launch/navigation.launch.py. The bridge drops the entity names; the first transform is the
Burger model in the world frame (the only dynamic model in the House world), the others are its
links relative to it.

The map frame is the world frame shifted to the spawn pose, because mapping started there
(config/goals.yaml: reception = map origin = world (-2.0, -0.5)).
"""
import math

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from tf2_msgs.msg import TFMessage


def yaw_from_quaternion(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class GroundTruth(Node):
    def __init__(self):
        super().__init__('ground_truth')
        # Spawn pose in the world = origin of the map (Makefile X, Y; mapping started there).
        self.declare_parameter('spawn_x', -2.0)
        self.declare_parameter('spawn_y', -0.5)
        self.declare_parameter('spawn_yaw', 0.0)
        self.sx = self.get_parameter('spawn_x').value
        self.sy = self.get_parameter('spawn_y').value
        self.syaw = self.get_parameter('spawn_yaw').value

        self.pub = self.create_publisher(PoseStamped, 'ground_truth', 10)
        self.create_subscription(TFMessage, 'gz_poses', self.on_poses, 10)

    def on_poses(self, msg):
        if not msg.transforms:
            return
        robot = msg.transforms[0].transform          # the Burger model, world frame
        wx = robot.translation.x - self.sx
        wy = robot.translation.y - self.sy
        c, s = math.cos(-self.syaw), math.sin(-self.syaw)
        yaw = yaw_from_quaternion(robot.rotation) - self.syaw

        out = PoseStamped()
        out.header.stamp = self.get_clock().now().to_msg()
        out.header.frame_id = 'map'
        out.pose.position.x = c * wx - s * wy
        out.pose.position.y = s * wx + c * wy
        out.pose.orientation.z = math.sin(yaw / 2.0)
        out.pose.orientation.w = math.cos(yaw / 2.0)
        self.pub.publish(out)


def main():
    rclpy.init()
    node = GroundTruth()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
```

#### `src/x2_nav/x2_nav/arrival_runs.py`

```python
"""Q4.2: measure the arrival error at the meeting room over several runs, and save it as CSV.

Each run: drive to reception, drive to the meeting room (timed), wait 2 s, then log
the true pose (/ground_truth, Q4.1), AMCL's estimate (/amcl_pose) and the goal.
The return trip is driven, not teleported, so AMCL stays consistent.

Usage (inside the container, with `make nav` running):
    ros2 run x2_nav arrival_runs [name] [runs] --ros-args -p use_sim_time:=true
or: make runs                     (5 runs -> results/arrival_baseline.csv)
    make runs OUT=arrival_tuned   (Q4.3)

Errors, all in the map frame:
    arrival      = ground truth - goal   (what the brief asks: target 5 cm and 5 deg)
    localization = AMCL - ground truth   (how wrong the robot's own estimate is)
    stopping     = AMCL - goal           (how far from the goal the robot *thinks* it stopped)
"""
import csv
import math
import os
import sys

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.utilities import remove_ros_args

from x2_nav.go_to import make_pose

GOALS_FILE = '/ws/config/goals.yaml'
RESULTS_DIR = '/ws/results'
START, GOAL = 'reception', 'meeting_room'
SETTLE_S = 2.0


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def xy_yaw(pose):
    q = pose.orientation
    yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
    return pose.position.x, pose.position.y, yaw


def error(a, b):
    """(dx, dy, distance in cm, yaw difference in degrees) of pose a minus pose b."""
    dx, dy = a[0] - b[0], a[1] - b[1]
    return dx, dy, 100.0 * math.hypot(dx, dy), math.degrees(wrap(a[2] - b[2]))


class ArrivalRuns:
    def __init__(self, navigator):
        self.nav = navigator
        self.truth = None
        self.amcl = None
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        navigator.create_subscription(PoseStamped, 'ground_truth',
                                      lambda m: setattr(self, 'truth', xy_yaw(m.pose)), 10)
        navigator.create_subscription(PoseWithCovarianceStamped, 'amcl_pose',
                                      lambda m: setattr(self, 'amcl', xy_yaw(m.pose.pose)), latched)

    def sim_now(self):
        return self.nav.get_clock().now().nanoseconds / 1e9

    def drive(self, goal):
        """Drive to goal = [x, y, yaw]; return (TaskResult, duration in simulated seconds)."""
        start = self.sim_now()
        self.nav.goToPose(make_pose(self.nav, *goal))
        while not self.nav.isTaskComplete():
            pass
        return self.nav.getResult(), self.sim_now() - start

    def settle(self, seconds):
        end = self.sim_now() + seconds
        while self.sim_now() < end:
            rclpy.spin_once(self.nav, timeout_sec=0.1)


def main():
    rclpy.init()
    args = remove_ros_args(sys.argv)[1:]
    name = args[0] if args else 'arrival_baseline'
    runs = int(args[1]) if len(args) > 1 else 5
    with open(GOALS_FILE) as f:
        goals = yaml.safe_load(f)
    goal = goals[GOAL]

    navigator = BasicNavigator(node_name='arrival_runs')
    navigator.waitUntilNav2Active(localizer='robot_localization')   # don't reset AMCL (see go_to)
    exp = ArrivalRuns(navigator)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, name + '.csv')
    rows = []
    for run in range(1, runs + 1):
        back, _ = exp.drive(goals[START])
        result, duration = exp.drive(goal)
        exp.settle(SETTLE_S)
        truth, amcl = exp.truth, exp.amcl
        if truth is None or amcl is None:
            print('No /ground_truth or /amcl_pose received: is make nav running?')
            break
        adx, ady, adist, ayaw = error(truth, goal)
        _, _, ldist, lyaw = error(amcl, truth)
        _, _, sdist, syaw = error(amcl, goal)
        rows.append({
            'run': run, 'result': result.name, 'return_result': back.name,
            'time_s': round(duration, 1),
            'goal_x': goal[0], 'goal_y': goal[1], 'goal_yaw_deg': round(math.degrees(goal[2]), 2),
            'truth_x': round(truth[0], 4), 'truth_y': round(truth[1], 4),
            'truth_yaw_deg': round(math.degrees(truth[2]), 2),
            'amcl_x': round(amcl[0], 4), 'amcl_y': round(amcl[1], 4),
            'amcl_yaw_deg': round(math.degrees(amcl[2]), 2),
            'arrival_dx_cm': round(100 * adx, 1), 'arrival_dy_cm': round(100 * ady, 1),
            'arrival_dist_cm': round(adist, 1), 'arrival_yaw_deg': round(ayaw, 1),
            'amcl_err_cm': round(ldist, 1), 'amcl_err_deg': round(lyaw, 1),
            'stop_err_cm': round(sdist, 1), 'stop_err_deg': round(syaw, 1),
        })
        r = rows[-1]
        print(f'Run {run}: {r["result"]}, {r["time_s"]} s, arrival {r["arrival_dist_cm"]} cm '
              f'{r["arrival_yaw_deg"]} deg, AMCL error {r["amcl_err_cm"]} cm', flush=True)
        with open(path, 'w', newline='') as f:              # rewrite after every run: nothing lost
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    print_table(rows, path)
    navigator.destroy_node()
    rclpy.shutdown()
    ok = rows and all(r['result'] == TaskResult.SUCCEEDED.name for r in rows)
    sys.exit(0 if ok else 1)


def print_table(rows, path):
    if not rows:
        return
    cols = [('run', 'Run'), ('arrival_dx_cm', 'dx (cm)'), ('arrival_dy_cm', 'dy (cm)'),
            ('arrival_dist_cm', 'Distance (cm)'), ('arrival_yaw_deg', 'Yaw error (°)'),
            ('amcl_err_cm', 'AMCL error (cm)'), ('time_s', 'Time (s)')]
    print(f'\nSaved {path}\n')
    print('| ' + ' | '.join(h for _, h in cols) + ' |')
    print('|' + '---|' * len(cols))
    for r in rows:
        print('| ' + ' | '.join(str(r[k]) for k, _ in cols) + ' |')
    for label, fn in (('Mean', lambda v: sum(v) / len(v)), ('Max', lambda v: max(v, key=abs))):
        cells = [label] + [f'{fn([r[k] for r in rows]):.1f}' for k, _ in cols[1:]]
        print('| ' + ' | '.join(cells) + ' |')


if __name__ == '__main__':
    main()
```

#### `results/arrival_baseline.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,SUCCEEDED,SUCCEEDED,65.0,7.7,-1.8,0.0,7.6939,-1.7014,35.13,7.6767,-1.4845,32.14,-0.6,9.9,9.9,35.1,21.8,-3.0,31.6,32.1
2,SUCCEEDED,SUCCEEDED,67.1,7.7,-1.8,0.0,7.6957,-1.6569,37.13,7.6732,-1.4856,34.64,-0.4,14.3,14.3,37.1,17.3,-2.5,31.6,34.6
3,SUCCEEDED,SUCCEEDED,68.9,7.7,-1.8,0.0,7.729,-1.7242,33.83,7.7285,-1.5909,31.18,2.9,7.6,8.1,33.8,13.3,-2.7,21.1,31.2
4,SUCCEEDED,SUCCEEDED,70.7,7.7,-1.8,0.0,7.6783,-1.6514,39.15,7.6675,-1.4605,37.21,-2.2,14.9,15.0,39.2,19.1,-1.9,34.1,37.2
5,SUCCEEDED,SUCCEEDED,71.3,7.7,-1.8,0.0,7.6901,-1.7317,42.19,7.6698,-1.5412,36.45,-1.0,6.8,6.9,42.2,19.2,-5.7,26.1,36.4
```

#### `results/arrival_tuned.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,SUCCEEDED,SUCCEEDED,99.1,7.7,-1.8,0.0,7.7158,-1.9193,-0.41,7.7022,-1.7588,-10.48,1.6,-11.9,12.0,-0.4,16.1,-10.1,4.1,-10.5
2,SUCCEEDED,SUCCEEDED,84.6,7.7,-1.8,0.0,7.7214,-1.9487,0.86,7.6931,-1.784,2.46,2.1,-14.9,15.0,0.9,16.7,1.6,1.7,2.5
3,SUCCEEDED,SUCCEEDED,125.6,7.7,-1.8,0.0,7.6855,-1.95,2.72,7.6764,-1.8085,7.99,-1.4,-15.0,15.1,2.7,14.2,5.3,2.5,8.0
4,SUCCEEDED,SUCCEEDED,92.6,7.7,-1.8,0.0,7.7232,-1.9763,1.97,7.7318,-1.8091,-1.88,2.3,-17.6,17.8,2.0,16.7,-3.8,3.3,-1.9
5,SUCCEEDED,SUCCEEDED,78.7,7.7,-1.8,0.0,7.7163,-1.9149,0.66,7.6831,-1.8119,-1.84,1.6,-11.5,11.6,0.7,10.8,-2.5,2.1,-1.8
```

#### `results/tuning_E1.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,SUCCEEDED,SUCCEEDED,72.8,7.7,-1.8,0.0,7.7148,-1.9372,25.55,7.6937,-1.8095,24.98,1.5,-13.7,13.8,25.6,12.9,-0.6,1.1,25.0
2,SUCCEEDED,SUCCEEDED,75.5,7.7,-1.8,0.0,7.6932,-1.9072,12.73,7.6677,-1.7531,5.98,-0.7,-10.7,10.7,12.7,15.6,-6.7,5.7,6.0
3,SUCCEEDED,SUCCEEDED,79.4,7.7,-1.8,0.0,7.7359,-1.9513,18.15,7.7305,-1.8086,16.34,3.6,-15.1,15.6,18.2,14.3,-1.8,3.2,16.3
```

#### `results/tuning_E2.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,SUCCEEDED,SUCCEEDED,76.3,7.7,-1.8,0.0,7.7261,-1.886,-23.54,7.6884,-1.6973,-19.45,2.6,-8.6,9.0,-23.5,19.2,4.1,10.3,-19.4
2,SUCCEEDED,SUCCEEDED,80.3,7.7,-1.8,0.0,7.7144,-1.9093,1.24,7.6797,-1.7589,-2.77,1.4,-10.9,11.0,1.2,15.4,-4.0,4.6,-2.8
3,SUCCEEDED,SUCCEEDED,79.0,7.7,-1.8,0.0,7.6827,-1.8846,33.17,7.6562,-1.7268,32.67,-1.7,-8.5,8.6,33.2,16.0,-0.5,8.5,32.7
```

#### `results/tuning_E3.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,SUCCEEDED,SUCCEEDED,75.6,7.7,-1.8,0.0,7.6886,-1.9436,-0.78,7.6724,-1.8166,-12.12,-1.1,-14.4,14.4,-0.8,12.8,-11.3,3.2,-12.1
2,SUCCEEDED,SUCCEEDED,83.1,7.7,-1.8,0.0,7.6991,-1.9536,0.54,7.6594,-1.781,0.44,-0.1,-15.4,15.4,0.5,17.7,-0.1,4.5,0.4
3,SUCCEEDED,SUCCEEDED,82.6,7.7,-1.8,0.0,7.7022,-1.9311,-1.23,7.6941,-1.814,-4.2,0.2,-13.1,13.1,-1.2,11.7,-3.0,1.5,-4.2
```

#### `results/tuning_E4.csv`

```csv
run,result,return_result,time_s,goal_x,goal_y,goal_yaw_deg,truth_x,truth_y,truth_yaw_deg,amcl_x,amcl_y,amcl_yaw_deg,arrival_dx_cm,arrival_dy_cm,arrival_dist_cm,arrival_yaw_deg,amcl_err_cm,amcl_err_deg,stop_err_cm,stop_err_deg
1,FAILED,SUCCEEDED,43.3,7.7,-1.8,0.0,2.635,-0.2447,25.06,2.6518,-0.172,26.82,-506.5,155.5,529.8,25.1,7.5,1.8,530.4,26.8
2,SUCCEEDED,SUCCEEDED,78.5,7.7,-1.8,0.0,7.7176,-1.9167,1.96,7.6965,-1.7907,1.9,1.8,-11.7,11.8,2.0,12.8,-0.1,1.0,1.9
3,SUCCEEDED,SUCCEEDED,83.2,7.7,-1.8,0.0,7.7245,-1.8864,0.2,7.6994,-1.7818,-2.13,2.5,-8.6,9.0,0.2,10.8,-2.3,1.8,-2.1
```

### Unexpected obstacle (task 2.5)

#### `config/obstacle_box.sdf`

```xml
<?xml version="1.0"?>
<!-- Q5.1: a box that is not in the saved map, dropped on the robot's path with `make obstacle`.
     0.3 x 0.3 m, 0.5 m tall (the LiDAR scans at 0.17 m). Static, so the robot can't push it away. -->
<sdf version="1.9">
  <model name="obstacle">
    <static>true</static>
    <link name="box">
      <collision name="collision">
        <geometry><box><size>0.3 0.3 0.5</size></box></geometry>
      </collision>
      <visual name="visual">
        <geometry><box><size>0.3 0.3 0.5</size></box></geometry>
        <material><ambient>0.8 0.3 0.1 1</ambient><diffuse>0.8 0.3 0.1 1</diffuse></material>
      </visual>
    </link>
  </model>
</sdf>
```

#### `config/obstacle_door.sdf`

```xml
<?xml version="1.0"?>
<!-- Q5.1 (optional case): a 1.4 m panel that blocks the meeting room's only door (0.9 m wide),
     placed with `make block-door`. Static, 0.5 m tall. -->
<sdf version="1.9">
  <model name="door_block">
    <static>true</static>
    <link name="panel">
      <collision name="collision">
        <geometry><box><size>1.4 0.3 0.5</size></box></geometry>
      </collision>
      <visual name="visual">
        <geometry><box><size>1.4 0.3 0.5</size></box></geometry>
        <material><ambient>0.8 0.3 0.1 1</ambient><diffuse>0.8 0.3 0.1 1</diffuse></material>
      </visual>
    </link>
  </model>
</sdf>
```

### ROS 2 package metadata

#### `src/x2_nav/package.xml`

```xml
<?xml version="1.0"?>
<?xml-model href="http://download.ros.org/schema/package_format3.xsd" schematypens="http://www.w3.org/2001/XMLSchema"?>
<package format="3">
  <name>x2_nav</name>
  <version>0.1.0</version>
  <description>Nodes for the SLAM and navigation homework: square driver (Q1.2), goal sender (Q3.2), ground truth (Q4.1), arrival runs (Q4.2).</description>
  <maintainer email="cuycorp@gmail.com">Francesca Camarena</maintainer>
  <license>MIT</license>

  <!-- Q1.2: Python client library and the TwistStamped / Odometry messages used by square_driver -->
  <exec_depend>rclpy</exec_depend>
  <exec_depend>geometry_msgs</exec_depend>
  <exec_depend>nav_msgs</exec_depend>
  <!-- Q2.1: LiDAR safety stop and route file in auto_map -->
  <exec_depend>sensor_msgs</exec_depend>
  <exec_depend>python3-yaml</exec_depend>
  <!-- Q3.2: BasicNavigator, to send goals to Nav2 from go_to -->
  <exec_depend>nav2_simple_commander</exec_depend>
  <!-- Q4.1: Gazebo's true poses arrive as TFMessage (ground_truth) -->
  <exec_depend>tf2_msgs</exec_depend>

  <export>
    <build_type>ament_python</build_type>
  </export>
</package>
```

#### `src/x2_nav/setup.py`

```python
from setuptools import setup

package_name = 'x2_nav'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        # Registers the package with ament, so `ros2 run x2_nav ...` can find it.
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Francesca Camarena',
    maintainer_email='cuycorp@gmail.com',
    description='Nodes for the SLAM and navigation homework.',
    license='MIT',
    entry_points={
        'console_scripts': [
            # One line per node, added by the slice that implements it.
            'square_driver = x2_nav.square_driver:main',  # Q1.2
            'auto_map = x2_nav.auto_map:main',            # Q2.1
            'go_to = x2_nav.go_to:main',                  # Q3.2
            'ground_truth = x2_nav.ground_truth:main',    # Q4.1
            'arrival_runs = x2_nav.arrival_runs:main',    # Q4.2
        ],
    },
)
```

#### `src/x2_nav/setup.cfg`

```ini
[develop]
script_dir=$base/lib/x2_nav
[install]
install_scripts=$base/lib/x2_nav
```

#### `src/x2_nav/resource/x2_nav`

_(empty file)_

#### `src/x2_nav/x2_nav/__init__.py`

_(empty file)_

### User documentation

#### `README.md`

````markdown
# Simulation of SLAM and navigation

For this task, a TurtleBot3 Burger was selected to map and navigate the TurtleBot3 House, an office-like world built for this robot, in a ROS 2 simulation that runs in Docker.

## Index

- [System Requirements](#system-requirements)
- [Install instructions](#install-instructions)
- [Instructions to run the tasks](#instructions-to-run-the-tasks)
  - [2.1 Setup](#21-setup)
  - [2.2 Mapping](#22-mapping)
  - [2.3 Navigation](#23-navigation)
  - [2.4 Precise arrival](#24-precise-arrival)
  - [2.5 Unexpected obstacle](#25-unexpected-obstacle)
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
| `make build` | Builds the Docker image and prints its size | Once after cloning, and after any change to `docker/Dockerfile` |
| `make up` | Starts the container and allows its windows on your screen | Before any other target, after a reboot or a `make down` |
| `make sim` | Starts the robot in the House world, with the Gazebo window | To see the simulated world (task 2.1) |
| `make sim GUI=0` | Same, without the Gazebo window, about twice as fast | For long runs, when you don't need to see the world |
| `make sim X=2.0 Y=-2.0` | Same, with the robot spawned at another point of the world (default: X=-2.0 Y=-0.5) | For the square test, which needs open floor |
| `make teleop` | Drives the robot with the keyboard (`i` forward, `j`/`l` turn, `k` stop) | To move the robot by hand, for example while mapping |
| `make rviz` | Opens RViz with the robot model, its frames, the LiDAR scan and odometry | To see what the robot senses |
| `make ws` | Builds our ROS 2 package `src/x2_nav` with colcon | After cloning, and after adding a node or changing `setup.py` |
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
| `make versions` | Prints the exact versions of the host, container, ROS 2 and Gazebo | To fill in or check the [Exact versions](#exact-versions) table |
| `make down` | Stops and removes the container (the image stays) | When you're done for the day, to free its memory |
| `make clean` | Removes the container and the image | To free 3 GB of disk, or to test a fresh install. The next start needs `make build` |
````
