# Code walkthrough: SLAM and navigation in simulation

A guided tour of the repository as pushed to GitHub (`origin/main`, commit `a8fb454`, 40 files), for the technical interview. It starts with the big picture and analogies (section 0), then the bird's-eye view and the file types, then goes module by module: what each file does, which files configure it, and the lines worth knowing by heart. The last section lists likely interview questions with short answers.

<div class="answer"><b>In one breath.</b> Everything runs in one Docker container (ROS 2 Jazzy + Gazebo Harmonic), driven by <code>make</code>. The work has two phases. <b>Mapping:</b> a TurtleBot3 Burger drives a scripted route through the House world while <b>slam_toolbox</b> builds a 2D map, saved to <code>maps/</code>. <b>Navigation:</b> <b>Nav2</b> loads that map, localizes with <b>AMCL</b>, plans with NavFn and follows the path with Regulated Pure Pursuit. On top of navigation, two Python nodes measure how precisely the robot arrives (against Gazebo's true pose), and two SDF files drop obstacles to test replanning. Our own code is small: 3 launch files, 5 Python nodes, 2 parameter files; the rest is reused from installed packages.</div>

## Index

The guide has twelve sections. The table below gives, for each one, what it covers and the figures it contains; the section numbers are links.

| # | Section | What it covers | Figures |
|---|---|---|---|
| 0 | [Start here: the big picture](#s0) | What ROS 2 is (and isn't); the middleware (DDS); where rclpy's functions live; the minimum ROS 2 and what we add; why there is no single main file; the kitchen analogy; the four layers of files; how a node is started and what it triggers; one message followed end to end | 1–6 |
| 1 | [Bird's-eye view](#s1) | How one `make` command reaches each of the five modules | 7 |
| 2 | [Directory structure and file types](#s2) | What each folder holds; what `.launch.py`, `.yaml`, `.rviz`, `.world`, `.sdf`, `.pgm`… are and which tool reads them | 8, 9 |
| 3 | [Environment: Docker, Compose, Make](#s3) | Why a Dockerfile and a compose.yaml; how Make → Compose → Dockerfile build the image and the container; the architecture; why one container | 10, 11, 12 |
| 4 | [Launch files](#s4) | How the three launch files fit together, and what they reuse | 13 |
| 5 | [Simulation (Q1)](#s5) | Gazebo, the bridge, the TF tree, the first node | 14, 15 |
| 6 | [Mapping (Q2)](#s6) | slam_toolbox, the route, `auto_map.py`, saving the map | 16, 17 |
| 7 | [Navigation (Q3)](#s7) | The seven Nav2 servers, `nav2.yaml`, `go_to.py` | 18 |
| 8 | [Precise arrival (Q4)](#s8) | Ground truth, the three errors, the tuning | 19 |
| 9 | [Unexpected obstacles (Q5)](#s9) | Costmap layers, replanning, recoveries | 20 |
| 10 | [The ROS 2 package](#s10) | `package.xml`, `setup.py`, how `ros2 run` finds the nodes | – |
| 11 | [Interview questions](#s11) | 14 likely questions with short answers | – |

<a id="s0"></a>

## 0. Start here: the big picture, with analogies

<div class="ctx"><b>Context.</b> Before any file: how a ROS project is organised at all. It answers three questions: where is the "main" file, which files are the base everything stands on, and who calls whom. If the word <i>node</i> feels vague, this section is the one to read twice.</div>

**What ROS 2 is, and what it is not.** Despite its name (*Robot Operating System*), ROS 2 is **not an operating system**. The operating system here is Linux (Ubuntu 24.04, inside the container): Linux runs the processes and manages memory, files, the network and the GPU. ROS 2 is a **layer on top of Linux**: a set of libraries, agreed data formats and tools that let many separate programs work together as one robot.

Fig. 1 shows where ROS 2 sits, from the bottom up: the computer (or the simulator), Linux, then the three core layers of ROS 2 (middleware, message types, client libraries), and the programs on top. The tools and the ready-made packages are on the right.

![1| Where ROS 2 sits: on top of Linux, between the operating system and the programs that do the work, with its tools and ready-made packages beside it](figs/rosstack.svg)

"A tool to orchestrate different files at the same time" is close, with two corrections:

- **It coordinates programs, not files.** The files (`.yaml`, `.launch.py`) only configure and start the programs.
- **Starting programs together is the smallest part.** That is only what `ros2 launch` does. The main part is **communication while they run**: programs written by different people, in Python or C++, find each other automatically and exchange data in formats they all agree on. Gazebo's LiDAR plugin and slam_toolbox were written by different teams and know nothing about each other, yet slam_toolbox can read the scans, because both use the standard `LaserScan` message on `/scan`.

ROS 2 is made of six pieces. The table below names each one, says what it does, and points to where you can see it in this repo.

| Piece | What it does | Where you see it in this repo |
|---|---|---|
| **Middleware** (DDS) | Programs discover each other automatically and exchange messages. There is no central server: every program talks to the others directly | `compose.yaml`: `network_mode: host` and `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` control how far discovery reaches |
| **Message types** | Agreed data formats, so programs can understand each other without knowing each other | `LaserScan` on `/scan`, `Odometry` on `/odom`, `TwistStamped` on `/cmd_vel` |
| **Client libraries** | The Python (`rclpy`) or C++ (`rclcpp`) API you use to write a node | every node in `src/x2_nav` starts with `import rclpy` |
| **Conventions** | Shared rules: coordinate frames (TF), parameters, simulation time, node lifecycle | `map → odom`, `config/nav2.yaml`, `use_sim_time`, `lifecycle_manager` |
| **Tools** | Run, start together, inspect, build, visualise, record | `ros2 run`, `ros2 launch`, `colcon`, RViz |
| **Packages** | Thousands of ready-made nodes, installed with `apt` | Nav2, slam_toolbox, turtlebot3_gazebo: why our own code is small |

<div class="ex"><b>Analogies.</b> <b>A phone network:</b> Android or iOS runs each phone (that is Linux here); the phone network and a shared language let phones call each other and be understood (that is ROS 2). <b>The kitchen:</b> Linux is the building's electricity and plumbing; ROS 2 is the restaurant's way of working: the ticket rail and the standard ticket format (middleware and messages), the training every cook gets (client library), the house rules (conventions), the kitchen tools, and a staffing agency full of experienced cooks (packages).</div>

**Middleware: DDS, explained.** *Middleware* is software that sits between programs and the network, so the programs can exchange data without writing any networking code themselves. ROS 2 does not invent its own: it uses **DDS** (*Data Distribution Service*), an open publish/subscribe standard from the Object Management Group, also used in industrial and defence systems. The DDS in this container is eProsima **Fast DDS** (package `ros-jazzy-fastrtps` 2.14), the Jazzy default; `ros2 doctor --report` prints `middleware name: rmw_fastrtps_cpp`.

DDS does two jobs:

1. **Discovery.** When a node starts, it announces itself: "I am `auto_map`, I publish `/cmd_vel` of type `TwistStamped`." The other nodes answer with what they publish and read. Wherever the topic name, the message type and the QoS settings match, DDS connects the publisher to the subscriber. There is no central server; this is why ROS 2 has no `roscore`.
2. **Delivery.** Each message then travels straight from the publisher to every subscriber: through shared memory when both run on the same computer (our case, hence `ipc: host` in `compose.yaml`), otherwise over UDP.

Fig. 2 shows the layers every message passes through, for three real processes of the mapping run. Your code calls the **client library** (`rclpy` or `rclcpp`); both sit on **rcl**, one C core, so Python and C++ nodes behave the same. Under it, **rmw** (*ROS middleware interface*) is a fixed plug-in socket with one plug per DDS vendor; that is why the DDS can be swapped (Cyclone DDS, Connext) by setting `RMW_IMPLEMENTATION`, without changing a line of node code. The right-hand panel lists the settings that decide who can talk to whom.

![2| Middleware: the layers between your code and the operating system in each process, how DDS finds the other nodes and delivers messages, and the settings that control it](figs/dds.svg)

Three settings matter in this project:

- **`ROS_DOMAIN_ID`** (default 0) works like a radio channel: only nodes on the same number see each other. We leave it at 0.
- **`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`** (set in `compose.yaml`) makes the announcements stay on this computer, so the simulation never talks to other robots or laptops on the office Wi-Fi.
- **QoS** (*quality of service*) is set per topic. *Reliable* resends lost messages; *best effort* drops them, which suits fast sensor data (`auto_map.py` reads `/scan` with `qos_profile_sensor_data`). *Transient local* keeps the last message for late joiners: `/map` uses it, so RViz opened later still receives the map.

In the kitchen analogy, DDS is the ticket rail itself, plus the house rule that every cook who walks in calls out what they cook and what they need.

**A node in code.** This is all it takes to be a node, simplified from `square_driver.py`:

```
import rclpy                                # ROS 2 for Python: init(), spin()
from rclpy.node import Node                 # base class: create_publisher(), ...
from geometry_msgs.msg import TwistStamped  # msg type: a speed + time + frame
from nav_msgs.msg import Odometry           # msg type: pose + speed from wheels

class SquareDriver(Node):
    def __init__(self):
        super().__init__('square_driver')                               # my name
        self.pub = self.create_publisher(TwistStamped, '/cmd_vel', 10)  # I post here
        self.create_subscription(Odometry, '/odom', self.on_odom, 10)   # I read here
        self.create_timer(0.1, self.on_timer)                           # 10 times/s

def main():
    rclpy.init()                  # connect to the ROS 2 network
    rclpy.spin(SquareDriver())    # wait; run on_odom / on_timer when due
```

The node never calls Gazebo. It posts a speed on `/cmd_vel`; the bridge happens to listen and passes it on. On a real robot the motor driver would listen instead, and this code would not change.

**Where do `create_publisher`, `create_subscription`, `create_timer`, parameters and the clock live?** Not in this repository. They are methods of the `Node` class in **rclpy**, which `apt` installed in the Docker image (`ros-jazzy-rclpy` 7.1.12). Our code only *calls* them; `from rclpy.node import Node` is what brings them in. Python finds that folder because `source /opt/ros/jazzy/setup.bash` adds it to `PYTHONPATH`.

The table below takes each function our nodes call and gives the file that defines it inside the container, with what the function does.

| What our code calls | Where it is defined, inside the container | What it does |
|---|---|---|
| `rclpy.init()`, `rclpy.spin()` | `/opt/ros/jazzy/lib/python3.12/site-packages/rclpy/__init__.py` | Connects the process to ROS 2 (DDS); waits and runs callbacks |
| `create_publisher(...)` | `.../rclpy/node.py`, line 1509 | Makes a publisher; the real one is built in C (rcl → rmw → Fast DDS) |
| `create_subscription(...)` | `.../rclpy/node.py`, line 1583 | Makes a subscriber and registers the function to call on each message |
| `create_timer(...)` | `.../rclpy/node.py`, line 1750 | Calls a function every *n* seconds, on the node's clock |
| `declare_parameter(...)` | `.../rclpy/node.py`, line 357 (+ `parameter.py`) | Declares a setting; its value comes from `-p` or a `.yaml` |
| `get_clock()` | `.../rclpy/node.py`, line 349 (+ `clock.py`, `time_source.py`) | The node's clock; with `use_sim_time:=true` it follows the `/clock` topic from Gazebo |
| `TwistStamped`, `Odometry` | `.../site-packages/geometry_msgs/`, `.../nav_msgs/` | Message classes, generated from the message definitions |

`node.py` is a thin Python layer: each `create_*` call hands over to `_rclpy_pybind11…so`, a compiled C library, which goes down through rcl and rmw to Fast DDS (Fig. 2). To see it yourself: `make shell`, then `python3 -c "import rclpy.node; print(rclpy.node.__file__)"`.

**The minimum ROS 2, and what this project adds on top.** "Minimum" can mean four things: the minimum to install, to use ROS 2 in a shell, to write a node, and to make a package. The table below gives, for each, the bare minimum (middle column) and what this project adds on top of it (right column).

| Minimum to… | The minimum | What this project adds |
|---|---|---|
| **Install** | `ros-jazzy-ros-core`: rclpy and rclcpp, rcl, rmw + Fast DDS, the standard message types, launch, the `ros2` command, the build tools | We start one step up, from the `ros:jazzy-ros-base` image: ros-core plus TF, robot_state_publisher, URDF and rosbag2 (the image also adds colcon and rosdep). Then 16 packages, one `RUN` per question (Fig. 11). We skip `desktop` (RViz + demos + tutorials) and install `rviz2` alone |
| **Use it in a shell** | `source /opt/ros/jazzy/setup.bash` | `source install/setup.bash` for our package; `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`; `use_sim_time:=true` on every node |
| **Write a node** | `rclpy.init()`, one `Node`, `rclpy.spin()`: the code above | Parameters, publishers, subscriptions, timers; an action client in `go_to.py` (through `BasicNavigator`) |
| **Make a package** | `package.xml`, `setup.py`, `setup.cfg`, `resource/x2_nav` | Five entry points in `setup.py`, built with `make ws` (section 10) |

Fig. 3 stacks these layers from the bottom up. The blue layers are ROS 2 as installed; orange is what our Dockerfile adds; purple is what we wrote. The dashed box shows the `desktop` bundle we skipped.

![3| The minimum ROS 2 (ros-core), the ros-base image we start from, and what this project adds on top](figs/minimum.svg)

**Two facts worth knowing.** ROS 1 needed a central program (`roscore`) that every node registered with; ROS 2 has none, discovery is peer to peer. **Jazzy** is one ROS 2 release (May 2024, supported until 2029), built for Ubuntu 24.04; that pairing is why the project needs Docker on an Ubuntu 25.10 laptop.

**See it live.** With `make nav` running, open `make shell` in a second terminal and ask ROS 2 what is going on:

```
ros2 node list                      # every running program (node)
ros2 topic list                     # every message channel
ros2 topic info /cmd_vel --verbose  # who posts on it, who reads it, which message type
ros2 topic hz /scan                 # how many LiDAR scans per second
ros2 topic echo /odom --once        # print one message
```


**There is no single main file.** In an ordinary program, one `main()` calls functions and waits for their answers. A ROS system is a **team of separate programs**, called **nodes**, that run at the same time. After start-up they never call each other: they post and read messages on named channels called **topics**. A *node* is simply one of these programs: `amcl` is a node, `planner_server` is a node, our `auto_map.py` is a node.

Fig. 4 puts the two side by side. On the left, an ordinary program: one `main()` calls functions. On the right, this project: one launch file starts many nodes, which then only exchange messages. The legend under it explains the colours.

![4| An ordinary program (one main calling functions) next to this ROS system (one launch file starting many programs that talk through topics)](figs/callvsros.svg)

**The analogy: a restaurant kitchen.** Each ROS idea has a counterpart in a restaurant kitchen. The table below gives each ROS idea, its kitchen counterpart, and an example from this repo.

| ROS idea | In the kitchen | In this repo |
|---|---|---|
| **Node** (a program) | A cook with one job | `amcl` (works out where the robot is), `planner_server` (plans the route), `auto_map.py` (drives the route) |
| **Topic** | The ticket rail: a cook pins a ticket up, every cook who cares reads it. The one who pins doesn't know or care who reads | `/scan` (LiDAR), `/odom` (wheel odometry), `/cmd_vel` (speed commands), `/map` |
| **Message** | One ticket on the rail | one LiDAR scan, one speed command |
| **Action** | A long order with progress updates and a final "done" or "failed" | `NavigateToPose`: `go_to.py` asks `bt_navigator` to drive to a goal and gets "1.2 m to go" updates |
| **Service** | A quick question to one colleague, waiting for the answer | `/slam_toolbox/serialize_map` (used by `make save-map`) |
| **Parameter file** (`.yaml`) | The recipe card each cook reads when the shift starts | `config/nav2.yaml`, `config/slam.yaml` |
| **Launch file** (`.launch.py`) | The shift roster: who works today, with which recipe card | `launch/navigation.launch.py` |
| **Makefile** | The front desk: one button per dish on the menu | `make nav`, `make mapping` |
| **Docker image / container** | The fully equipped kitchen building / the kitchen open today | image `x2nav:jazzy` / container `dev` |
| **Gazebo + bridge** | A flight simulator that produces realistic "orders" (sensor data); the bridge is the interpreter between its language and ROS | `worlds/house.world`, the TurtleBot3 bridge |
| **TF** (frames) | Street addresses: where everything is, relative to everything else | `map → odom → base_footprint → base_scan` |
| **Our package** | The five cooks we hired ourselves, registered by name; all the others come from an agency (installed packages) | `src/x2_nav` |

**So which file is the "main" one?** It depends on the question you ask:

- *What do I run?* The **Makefile**: it is the front door for everything.
- *What decides which programs run together?* The module's **launch file**: the closest thing to a "main" for that module.
- *Where does one program start?* Its own `main()`: each of our five nodes has one at the bottom of its file in `src/x2_nav/x2_nav/`, registered by name in `setup.py`. The installed nodes (Nav2, slam_toolbox) have theirs inside their packages.

**The base, and what stands on it.** Every file belongs to one of four layers (Fig. 5). Reading order when something runs: you type `make` (layer 1), it runs a launch file (layer 2), the launch file starts the programs (layer 4), and each program reads its own settings (layer 3).

Fig. 5 stacks the four layers, with the foundation at the bottom and the programs at the top. The steps ① to ④ on the right give the order in which the layers come into play.

![5| The four layers of files: the base at the bottom, the programs at the top](figs/layers.svg)


**How a node is started, and what it triggers next (Fig. 6).** There are two ways in: `ros2 launch` starts many nodes from a launch file, `ros2 run` starts one node. Both go through the same five steps:

1. **The Makefile target** writes one command line: `ros2 launch <file>` or `ros2 run <package> <program>` (the difference is explained below).
2. **`docker compose exec`** runs it inside the container, after two `source` commands. ROS packages are just folders of files (`/opt/ros/jazzy/…` for the installed ones, `/ws/install/…` for ours), and a new shell does not know about them. `source setup.bash` runs a small script *inside the current shell* that adds those folders to the lists of places the shell and Python search (`PATH`, `PYTHONPATH`, `AMENT_PREFIX_PATH`). It is like adding contacts to a phone: the people existed before, but only now can you call them by name. Measured in the container: after the first `source`, `AMENT_PREFIX_PATH=/opt/ros/jazzy`; after the second, `/ws/install/x2_nav:/opt/ros/jazzy`. Skip the second, and `ros2 run x2_nav auto_map` answers *Package 'x2_nav' not found*.
3. **The name is turned into a file.** `ros2 launch` runs the function `generate_launch_description()` in the launch file. `ros2 run` looks the package up in the *ament index* and finds the program in `install/x2_nav/lib/x2_nav/`.
4. **Files call files, but only at this stage.** A launch file can *include* other launch files (ours include TurtleBot3's and slam_toolbox's) and hands each program its settings file. For our nodes, the small program colcon generated from `setup.py` imports our `.py` file and calls its `main()`.
5. **Each program becomes one Linux process.** From here on, nothing calls anything.

**`ros2 run` or `ros2 launch`?** The difference is not "ours" versus "installed": both work with both. The difference is **one program** versus **a group of programs**. The table below compares the two commands: what each starts, where its settings come from, how it finds what to run, and where this repo uses it.

| | `ros2 run <package> <program>` | `ros2 launch <file>` |
|---|---|---|
| Starts | Exactly one program | Every program the launch file lists, plus the launch files it includes |
| Settings | Typed on the command line: `--ros-args -p name:=value` | Written in the launch file: parameter files, remappings, arguments, conditions |
| Finds it by | Package name + program name, in the ament index | A path (`/ws/launch/sim.launch.py`), or a package name + file name (`ros2 launch slam_toolbox online_async_launch.py`) |
| Ours, in the Makefile | `square_driver`, `auto_map`, `go_to`, `arrival_runs` (package `x2_nav`) | `sim`, `mapping`, `navigation.launch.py` |
| Installed, in the Makefile | `teleop_twist_keyboard`, `map_saver_cli`, `ros_gz_sim create` | Only through ours: they include TurtleBot3's and slam_toolbox's launch files |

Our launch files are given by path because they live in `launch/` at the repo root and are not installed into the `x2_nav` package (section 2). Rule of thumb: `ros2 run` for one tool or one script, `ros2 launch` to bring up a whole module.

Fig. 6 follows the five steps for two real commands side by side: `make mapping` (a launch file, left) and `make auto-map` (`ros2 run`, right). The box at the bottom shows what happens inside every node once it runs (a–e).

![6| How a node is started: the two ways in (launch file or ros2 run), what each step opens, and the five moves inside every node](figs/nodestart.svg)

Inside the node, the code always makes the same five moves (a–e in Fig. 6): join the ROS 2 network (`rclpy.init()`), read its parameters, open its own data files if it has any, declare what it publishes and listens to, then wait (`spin`) and react. A node gets its files in one of two ways: ROS hands them over as parameters, or the node opens them itself. The table below gives, for each settings or data file, which program reads it and how the file reaches it.

| File | Read by | How it gets there |
|---|---|---|
| `config/slam.yaml`, `config/nav2.yaml` | slam_toolbox, each Nav2 server | **As ROS parameters.** The launch file passes the file (`--params-file`), and rclpy loads it before our code runs |
| `maps/house.yaml` | `map_server` | Its path is a parameter (`yaml_filename`), and map_server opens it |
| `config/map_route.yaml`, `config/goals.yaml` | `auto_map.py`, `go_to.py` | **Opened by our code** with `open()` + `yaml.safe_load()`. The route path is a parameter (`route_file`); the goals path is fixed in `go_to.py` |
| `worlds/house.world`, `config/*.rviz` | `gz sim`, `rviz2` | A command-line argument set in the launch file (`gz_args`, `-d`) |

So the "calling" goes one way only, and only at start-up: make → compose → launch file → included launch files → program → its own settings. Once the programs run, they work together only through topics, services and actions.

**The whole project as a story.** First a **surveyor** walks through a new building with a tape measure and draws the floor plan: that is **mapping** (`auto_map.py` drives, slam_toolbox draws, the plan is saved to `maps/`). Then a **courier** pins that plan to the wall and uses it to deliver parcels, recognising landmarks to know where they are: that is **navigation** (AMCL recognises the walls, the planner picks the route, the controller steers). Finally we time **how precisely the courier stops at the door** (precise arrival) and **put boxes in the corridor** to watch the detour (obstacles).

**Following one message, to see who "calls" whom.** During mapping, nobody calls anybody, yet things happen in order, 20 times a second:

1. `auto_map.py` posts a speed on `/cmd_vel`.
2. The bridge hands it to Gazebo, and the simulated wheels turn.
3. Gazebo posts the new wheel odometry on `/odom` and a fresh LiDAR scan on `/scan`.
4. slam_toolbox reads `/scan`, fits it to the map drawn so far, and posts the updated `/map` and the `map → odom` correction.
5. `auto_map.py` reads `/odom`, sees it is closer to its waypoint, and posts the next speed. Back to step 1.

RViz only reads `/map` and `/scan` to draw them on screen. Stop RViz and the robot keeps mapping; stop `auto_map.py` and the robot stops, but slam_toolbox keeps listening.

<div class="ex"><b>Four questions that decode any file in this repo.</b> (1) Which layer is it in (Fig. 5)? (2) Who starts or reads it: which <code>make</code> target, which launch file? (3) If it is a program: which topics does it read (<code>create_subscription</code>) and which does it post (<code>create_publisher</code>)? (4) Which settings file does it read?</div>

<a id="s1"></a>

## 1. Bird's-eye view

<div class="ctx"><b>Context.</b> Section 0 explained how a ROS project works in general; this one shows this project's shape: how a command you type reaches the code, and how the project splits into five modules that build on each other. Everything later in the guide is one row of Fig. 7 in detail. <i>Analogy:</i> A map of the restaurant: the front desk, the kitchen, and the five stations inside it.</div>

Read Fig. 7 top to bottom: you type a `make` target, the Makefile runs a command inside the container, and that command starts one module. Each module is one row, with its make targets, the files that configure it, and what it produces. The map made in the Mapping row is what the Navigation row drives on, and the last two rows run on top of navigation.

![7| Bird's-eye view: from your terminal to the five modules, with the files that configure each one](figs/birdseye.svg)

<div class="ex"><b>Example: what <code>make nav</code> does.</b> The Makefile first runs <code>make stop</code> (kills leftover simulations), then <code>docker compose exec dev bash -c 'source /opt/ros/jazzy/setup.bash; source install/setup.bash; ros2 launch /ws/launch/navigation.launch.py gui:=1 map:=/ws/maps/house.yaml'</code>. That launch file includes <code>sim.launch.py</code> (Gazebo + robot), then starts the seven Nav2 servers with <code>config/nav2.yaml</code>, the ground-truth nodes and RViz.</div>

<a id="s2"></a>

## 2. Directory structure and file types

<div class="ctx"><b>Context.</b> The repo follows the usual ROS 2 layout, sorted by <i>kind</i> of file rather than by module: launch files in one folder, configuration in another, our code in a package under <code>src/</code>. This section explains what each folder holds, what each file type is, and which tool reads it, so that any file you open makes sense. <i>Analogy:</i> The labels on the kitchen drawers: rosters in one drawer, recipe cards in another, the cooks we hired in a third.</div>

**The folders.** The repo itself is the ROS 2 workspace: Compose mounts it at `/ws`, colcon builds what is under `src/`, and the build output (`build/`, `install/`, `log/`) is git-ignored.

```
/ws  (the repo)
├── Makefile, compose.yaml, README.md   how to run everything
├── docker/       the image recipe
├── launch/       how to start each module (3 Python launch files)
├── config/       parameters, routes, goals, RViz layouts, obstacle models
├── worlds/       the Gazebo world
├── maps/         the saved map that Nav2 loads
├── src/x2_nav/   our ROS 2 package: the 5 Python nodes
├── results/      measured arrival errors (CSV)
└── build/ install/ log/   made by colcon, not in git
```

One choice worth knowing: `launch/`, `config/`, `worlds/` and `maps/` sit at the **repo root**, not inside the package. Usually they live in the package and get installed with it; here the launch files find them relative to their own location (`os.path.dirname(__file__)`) or at `/ws/…`, so editing a config file needs no rebuild. The cost: the package alone isn't reusable outside this repo.

Fig. 8 lists every pushed file, coloured by module (same colours as every figure in this guide).

![8| Every pushed file, coloured by module (build/, install/, log/ and docs/ are git-ignored)](figs/repo.svg)

**The file types.** Fig. 9 groups them by *when* they are read: once when building, at every start, or written as output by a run.

![9| Each file type, the tool that reads it, and what comes out](figs/filetypes.svg)

The table below goes through the same file types one by one: the format each file is written in, what it contains, and the files of that type in this repo.

| Type | Format | What is inside | In this repo |
|---|---|---|---|
| `.launch.py` | Python | A function `generate_launch_description()` returning a list of actions: declare arguments, include other launch files, start nodes with their parameters and remappings | `launch/sim`, `mapping`, `navigation` |
| `.yaml`, ROS parameters | YAML, fixed shape `node_name: ros__parameters: {…}` | Settings for one or more nodes, loaded once at start-up | `config/slam.yaml`, `config/nav2.yaml` |
| `.yaml`, plain data | YAML, any shape | Data our own nodes read with `yaml.safe_load` | `config/map_route.yaml`, `config/goals.yaml` |
| `.yaml`, map metadata | YAML, 7 keys | Which image, cell size, origin and thresholds (see the map guide) | `maps/house.yaml` |
| `.pgm` | Binary greyscale image (header `P5 299 210 255`) | One pixel per 5 cm cell: white free, black wall, grey unknown | `maps/house.pgm` |
| `.world` | SDF (XML) | A whole Gazebo world: physics, plugins, lights, models | `worlds/house.world` |
| `.sdf` | SDF (XML) | One model: shape, collision, colour | `config/obstacle_box.sdf`, `obstacle_door.sdf` |
| `.rviz` | YAML, written by RViz | A saved RViz window: the *fixed frame* (`map` or `odom`), the list of displays (Map, LaserScan, RobotModel, TF, Path…) and the topic each one shows. Made with File → Save Config, not by hand | `view.rviz` (fixed frame `odom`), `mapping.rviz`, `navigation.rviz` (`map`) |
| `.py` node | Python | A class derived from `rclpy` `Node`, plus a `main()` that `setup.py` registers as a command | `src/x2_nav/x2_nav/*.py` |
| `package.xml` | XML | Package name, version, dependencies (checked by rosdep) | `src/x2_nav/` |
| `setup.py`, `setup.cfg` | Python, INI | How colcon installs the package; the 5 entry points | `src/x2_nav/` |
| `Dockerfile`, `compose.yaml`, `Makefile` | Docker, YAML, Make | Image recipe, container settings, commands (section 3) | root, `docker/` |
| `.csv` | Text table | One row per run, 21 columns of poses and errors | `results/` |

The three kinds of `.yaml`, side by side (ROS only treats the first kind specially):

<div class="yamls"><pre><b>config/nav2.yaml</b>: ROS parameters
amcl:
  ros__parameters:
    laser_max_range: 3.5
    ...</pre><pre><b>config/goals.yaml</b>: our own data
reception: [0.0, 0.0, 0.0]
meeting_room: [7.7, -1.8, 0.0]</pre><pre><b>maps/house.yaml</b>: map metadata
image: house.pgm
resolution: 0.050
origin: [-5.465, -4.674, 0]
...</pre></div>

<a id="s3"></a>

## 3. Environment: Docker, Compose and Make

<div class="ctx"><b>Context.</b> The layer under everything: the Docker image that holds ROS 2 and Gazebo, the container that runs it with access to the GPU and the screen, and the Makefile that turns each README step into one command. Nothing robotic happens here, but every other section depends on it. <i>Analogy:</i> The building and the front desk: walls, power and equipment (Docker), the lease that connects water and electricity (Compose: GPU, screen, network), and the desk where you place an order (Make).</div>

**Why it exists.** The laptop runs Ubuntu 25.10, which has no ROS 2 packages, so ROS 2 runs in a container (P-001). The reviewers clone the repo and follow the README, so every step is one `make` target.

**Why a Dockerfile *and* a compose.yaml (and a Makefile)?** Each answers a different question. Keeping them apart is what makes the environment reproducible.

The table below compares the three files: the question each answers, what it builds, which command runs it, and what you would have to do without it.

| File | Answers | Builds | Run by | Without it |
|---|---|---|---|---|
| `docker/Dockerfile` | *What software is inside?* | The **image**, once (`make build`) | `docker compose build` | Everyone installs ROS 2, Gazebo and 16 packages by hand, in different versions ("works on my machine") |
| `compose.yaml` | *How does it run on this laptop?* | The **container** (`make up`) | `docker compose up` | A six-line `docker run` command, typed exactly right every time (shown below) |
| `Makefile` | *What do I want to do now?* | Nothing itself: it calls the two above | You | A long `docker compose exec … bash -c 'source …; …'` line for every step |

Why this matters for the project:

- **Reproducible.** A reviewer runs `make build` on a fresh clone and gets the same Ubuntu 24.04, the same ROS 2 release (Jazzy) and the same package list as on my laptop. This is how the reviewers will test the project: they clone the repo and follow the README.
- **Written down and versioned.** Every package in the Dockerfile has a comment naming the question that needed it, and git shows when and why the environment changed.
- **Separate concerns.** The image is the same on every computer. Only `compose.yaml` holds what belongs to *this* machine: the GPU device, the screen, your user ID. On a laptop with an NVIDIA GPU, the GPU lines of `compose.yaml` would change, not the package list.

**How the three chain together.** Fig. 10 shows the chain. The top row says what each file is for; each row below follows one `make` target from left to right:

- `make build` reads the `build:` block of `compose.yaml` and runs the Dockerfile. The result is an **image**.
- `make up` reads the rest of `compose.yaml` and starts a **container** from that image.
- Every other target only `exec`s a command into that container.

The bottom strip of Fig. 10 follows one value down the whole chain: the Makefile reads your user ID, `compose.yaml` passes it on as a build argument, and the Dockerfile applies it with `usermod`. As a result, maps and results written inside the container belong to you, not to root.

![10| Make, Compose and Docker: what each make target runs, what compose.yaml supplies, and what Docker builds](figs/dockerchain.svg)

**How the Dockerfile builds the image (Fig. 11).** Docker reads the Dockerfile from top to bottom:

- `FROM ros:jazzy-ros-base` starts from the official ROS image: Ubuntu 24.04 plus the ROS 2 core, 889 MB.
- Each `RUN apt-get install` installs one slice's packages and becomes one **layer**.
- The last lines make you the user and add ROS to `.bashrc`.

The sizes come from `docker history x2nav:jazzy`. Gazebo and the robot (1.59 GB) make up half of the image; slam_toolbox is next (580 MB). Installing the nine Nav2 servers instead of the `navigation2` metapackage kept navigation at 42 MB.

Fig. 11 lists the Dockerfile's instructions in order (left), what each one adds (middle) and the size of the layer it creates (right).

![11| How docker/Dockerfile builds the image x2nav:jazzy: one layer per instruction, with its measured size](figs/dockerlayers.svg)

**How compose.yaml builds the container (Fig. 12).** The result is three pieces, from the outside in:

- **The host** is your laptop. It has Docker, your repo folder, the GPU and the screen, but no ROS.
- **The image** `x2nav:jazzy` is a read-only template built once from `docker/Dockerfile` (`make build`): Ubuntu 24.04 with ROS 2, Gazebo and only the packages each question needed, stacked as layers.
- **The container** `dev` is one running copy of that image (`make up`). Its own command is only `sleep infinity`: it does no work by itself, it just stays alive so that every `make` target can run a command inside it with `docker compose exec`.

Fig. 12 shows the result once `make up` has run: the host and what it passes in (left), the one container with the processes each terminal starts (middle), the image (right), and `compose.yaml`, which holds all these settings (bottom).

![12| The architecture: one container, created from the image, with the repo, GPU, screen and network passed in from the host; compose.yaml holds all these settings](figs/arch.svg)


Each block of `compose.yaml` connects one thing from the host to the container. The table below gives each line, what it connects, and why the project needs it.

| Line in `compose.yaml` | What it connects | Why |
|---|---|---|
| `build:` + `args`, `image: x2nav:jazzy` | Where the Dockerfile is, your UID/GID, the image name | `make build` and `make up` use the same image |
| `volumes: ./:/ws` | Your repo folder, at `/ws` inside | Code edits are live; maps and results stay when the container is removed |
| `devices: /dev/dri` + `group_add` | The GPU | Gazebo renders on the Intel GPU instead of the CPU (P-001) |
| `volumes: /tmp/.X11-unix` + `DISPLAY` | Your screen | Gazebo and RViz windows open on the host |
| `network_mode: host`, `ipc: host` | The host network and shared memory | DDS discovery and shared-memory transport work as on the host |
| `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` | Nothing: it limits | ROS traffic stays on this computer, off the office Wi-Fi |
| `init: true` | tini as process 1 | Processes stopped with Ctrl-C are cleaned up (P-005) |
| `command: sleep infinity` | Nothing: it waits | Keeps the container alive so `exec` has somewhere to run |

**Is it only one container? Yes.** Every program of the project (Gazebo, slam_toolbox, the Nav2 servers, RViz, our nodes) runs as a separate **process** inside the same container. Each terminal you open adds processes to it: `make nav` in one terminal and `make go` in another both land in `dev`, and because they share it (and the host network), ROS 2 sees them as one team on the same topics. One container per program is possible, but it would add network set-up between containers for no gain on a single laptop.

**Why Docker Compose, for one container?** Compose is often used to run several containers together, but its other job is to **write a container's settings down in a file**. Without it, starting `dev` would take this command, typed exactly right every time:

```
docker build -f docker/Dockerfile -t x2nav:jazzy --build-arg USER_UID=$(id -u) --build-arg USER_GID=$(id -g) .
docker run -d --name dev --init --network host --ipc host \
  -e DISPLAY=$DISPLAY -e QT_X11_NO_MITSHM=1 -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST \
  --group-add $(getent group video | cut -d: -f3) --group-add $(getent group render | cut -d: -f3) \
  --device /dev/dri:/dev/dri -v /tmp/.X11-unix:/tmp/.X11-unix:rw -v "$PWD":/ws:rw -w /ws \
  x2nav:jazzy sleep infinity
```

`compose.yaml` holds the same settings in 28 readable, commented, version-controlled lines, and then the commands are short: `docker compose build`, `docker compose up -d`, `docker compose exec dev …`, `docker compose down`. The Makefile wraps those again, so you only type `make build`, `make up`, `make nav`.

<div class="ex"><b>Analogy.</b> The <b>Dockerfile</b> is the blueprint of a prefab kitchen; the <b>image</b> is the prefab unit delivered from the factory; the <b>container</b> is that unit installed and switched on. <b>compose.yaml</b> is the installation sheet: which pipes and cables to connect (repo folder, GPU, screen, network). The <b>Makefile</b> is the front desk: you say "<code>make nav</code>" and it walks into the kitchen and gives the order. Every cook (process) works in the same kitchen, whichever door (terminal) they came in through.</div>

**Why one long-running container, instead of a new one per command?** Starting a fresh container for each step would lose what the previous one was doing: `make go` must join the simulation that `make nav` started, and that only works if both run in the same container. Keeping `dev` alive also makes each command start instantly.

To finish this section, the table below gives the three environment files once more: what each one does, and the lines worth knowing by heart for the interview.

| File | What it does | Lines worth knowing |
|---|---|---|
| `docker/Dockerfile` | Builds image `x2nav:jazzy` (3.15 GB) from `ros:jazzy-ros-base`, adding packages slice by slice, each with a comment saying which question needs it | Only the 9 Nav2 server packages are installed, not the `navigation2` + `nav2_bringup` metapackages (+629 MB of OpenCV, VTK, TurtleBot4 sim). Runs as your host UID/GID so files written in the repo are yours |
| `compose.yaml` | Defines the one service `dev`, which sleeps forever; every step runs in it with `exec` | `network_mode: host` + `ipc: host` (DDS discovery and shared memory as on the host); `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` (no ROS traffic on Wi-Fi); `/dev/dri` + video/render groups (GPU); `./:/ws` (the repo is the workspace); `init: true` (tini reaps dead simulation processes, P-005) |
| `Makefile` | Every README step. Variables: `GUI`, `X`/`Y` (spawn), `MAP`, `GOAL`, `RUNS`/`OUT`, `OX`/`OY` (obstacle) | The `ROS` macro below; `stop` kills processes with patterns like `[g]z sim` so `pkill` doesn't match itself; `OBS_X = OX + X` converts map to world coordinates |

The one macro every target goes through:

```
ROS = $(DC) exec dev bash -c 'source /opt/ros/jazzy/setup.bash; \
      [ -f install/setup.bash ] && source install/setup.bash; $(1)'
sim: stop
	$(call ROS,ros2 launch /ws/launch/sim.launch.py gui:=$(GUI) x_pose:=$(X) y_pose:=$(Y))
```

**First run, in order:** `make build` → `make up` → `make ws` (colcon builds `src/x2_nav`, so `ros2 run` can find our nodes) → any module target.

<a id="s4"></a>

## 4. Launch files: what is ours and what is reused

<div class="ctx"><b>Context.</b> A launch file is the recipe that starts a set of nodes together. The repo has three; the simulation one is the base and the other two add mapping or navigation on top. Most of what they start comes from installed packages, so this section shows where our wiring ends and reused code begins. <i>Analogy:</i> The shift roster. It does no cooking itself; it says who comes in today and hands each cook their recipe card.</div>

`sim.launch.py` is the base; the other two include it and add their module. Most of the work is done by launch files from installed packages (dashed grey in Fig. 13); ours only wire them together and point them at our config files.

Fig. 13 shows which launch file includes which: ours with a solid border, the installed ones dashed grey.

![13| The three launch files of the repo (solid) and the installed launch files they reuse (dashed grey)](figs/launch.svg)

`navigation.launch.py` does **not** use Nav2's `bringup_launch.py`; it starts the same servers itself with one helper, so every server reads `config/nav2.yaml` and uses simulation time:

```
def nav2_node(package, executable, remappings=(), extra=None):
    return Node(package=package, executable=executable, name=executable, output='screen',
                parameters=[NAV2_PARAMS, sim_time, extra or {}], remappings=list(remappings))

nav2_node('nav2_controller', 'controller_server', remappings=[('cmd_vel', 'cmd_vel_nav')]),
nav2_node('nav2_velocity_smoother', 'velocity_smoother',
          remappings=[('cmd_vel', 'cmd_vel_nav'), ('cmd_vel_smoothed', 'cmd_vel')]),
```

The remappings build the velocity chain: the controller and the recoveries publish on `cmd_vel_nav`, the smoother limits it and publishes the result on `/cmd_vel`, which the bridge sends to Gazebo.

<a id="s5"></a>

## 5. Simulation (Q1.1, Q1.2)

<div class="ctx"><b>Context.</b> The virtual robot and world that replace real hardware. Gazebo simulates the House and the TurtleBot3 Burger (wheels, LiDAR, IMU) and a bridge turns its data into ROS topics. This section also covers the frame tree that every later module relies on, and the first node we wrote, which drives a square. <i>Analogy:</i> A flight simulator: a fake but realistic world that produces the same signals real hardware would.</div>

**Files:** `launch/sim.launch.py`, `worlds/house.world`, `config/view.rviz`, `src/x2_nav/x2_nav/square_driver.py`. **Targets:** `make sim`, `teleop`, `rviz`, `ws`, `square`.

Fig. 14 shows what the simulation publishes and the path each message takes: Gazebo talks to ROS only through the bridge.

![14| What the simulation publishes: Gazebo talks to ROS only through the bridge](figs/sim.svg)

- **`worlds/house.world`** is a copy of `turtlebot3_house.world` with one change: physics step 1 ms → 4 ms. At 1 ms the simulation ran at 0.10–0.15× real time on this laptop; at 4 ms, 0.62× (P-007). At 0.2 m/s the robot moves 0.8 mm per step, so 4 ms is still fine.
- **`sim.launch.py`** starts the Gazebo server (`-r -s`), the optional window (`-g`, only if `gui:=true`), and two TurtleBot3 launch files: `robot_state_publisher` and `spawn_turtlebot3` (spawns the Burger and starts the bridge). Spawn defaults to world (−2.0, −0.5): this point becomes the **map origin** later.
- **Gotcha found in Q1.2:** the bridge expects `/cmd_vel` as **`TwistStamped`**, not `Twist`. That is why teleop runs with `stamped:=true` and Nav2 with `enable_stamped_cmd_vel: true`.
- **Gotcha P-009:** Gazebo's DiffDrive has no command timeout, so the robot keeps driving at the last speed. Every node publishes a zero command in `finally:` before exiting.

**`square_driver.py`, the first node.** It drives a 1 m square **open loop**: no feedback, only timing (10 s straight at 0.1 m/s, 3.14 s turning at 0.5 rad/s, four times). It logs the odometry pose at start and end, to show drift. The logic is a pure function of elapsed simulation time:

```
segment = int(elapsed_s // self.segment_s)    # 0, 1, 2, 3 = which side we're on
if segment >= 4:
    return None                               # all 4 sides and corners done
into_segment = elapsed_s % self.segment_s
if into_segment < self.forward_s:
    return (self.linear_speed, 0.0)           # driving the straight side
return (0.0, self.angular_speed)              # turning the corner
```

It waits until the clock is non-zero, because with `use_sim_time` the clock reads 0 until the first `/clock` message.

Fig. 15 shows the TF tree every module relies on: each frame, which program publishes the link to it, and the rules worth knowing.

![15| The TF tree, who publishes each link, and the rules worth knowing](figs/tf.svg)

<a id="s6"></a>

## 6. Mapping (Q2.1)

<div class="ctx"><b>Context.</b> Building the map once, so the robot can navigate on it later. A node of ours drives a fixed route through the house; slam_toolbox listens to the LiDAR and odometry and draws the map; a save command writes it to <code>maps/</code>. The result of this section is the input of the next one. <i>Analogy:</i> A surveyor walking through a new building with a tape measure, drawing the floor plan as they go.</div>

**Files:** `launch/mapping.launch.py`, `config/slam.yaml`, `config/map_route.yaml`, `config/mapping.rviz`, `src/x2_nav/x2_nav/auto_map.py`. **Targets:** `make mapping`, `auto-map`, `save-map`. **Output:** `maps/house.pgm` + `maps/house.yaml`.

Fig. 16 shows the mapping data flow: `auto_map` drives the robot, slam_toolbox listens to the scans and builds the map, and `make save-map` writes it to disk.

![16| Mapping: auto_map drives, slam_toolbox listens to the scans and builds the map; make save-map writes it to disk](figs/mapping.svg)

**`config/slam.yaml`** is slam_toolbox 2.8.5's `mapper_params_online_async.yaml` with four changes. The table below gives each changed parameter, its default and our value, and why we changed it.

| Parameter | Default → ours | Why |
|---|---|---|
| `max_laser_range` | 20.0 → **3.5** m | the Burger's LiDAR only reaches 3.5 m |
| `use_sim_time` | → **true** | follow Gazebo's `/clock` |
| `minimum_travel_distance` | 0.5 → **0.2** m | add a scan every 0.2 m, so each floor cell is crossed by ≥ 2 beams (`min_pass_through`) and is drawn white, not grey (P-012) |
| `minimum_travel_heading` | 0.5 → **0.2** rad | same, for turns in place |

Kept defaults worth knowing: `mode: mapping`, `resolution: 0.05` (5 cm cells), `map_update_interval: 5.0` s, `do_loop_closing: true`, `loop_search_maximum_distance: 3.0` m, Ceres solver.

**`config/map_route.yaml`**: `spawn: [-2.0, -0.5]` and 153 waypoints in world coordinates, written `[x, y]` or `[x, y, seconds]` (stop there). Chosen after comparing 6 routes (P-013): narrow rooms are driven straight in and out, corners are arcs of short steps.

**`auto_map.py`** turns that file into motion, **closed loop on odometry**, as a small state machine run at 20 Hz (Fig. 17). It converts waypoints to the odometry frame by subtracting the spawn (`odom = world − spawn`, because odometry starts at zero where the robot spawned).

Fig. 17 draws that state machine: each state, and what moves the robot on to the next one.

![17| auto_map.py: the state machine behind make auto-map](figs/automap.svg)

The two lines that make the driving smooth (both switched on by `make auto-map`):

```
if limit and self.angular_accel > 0.0:              # angular_accel:=1.5
    step = self.angular_accel * 0.05                # the timer runs at 20 Hz
    angular = self.last_angular + clamp(angular - self.last_angular, step)
...
return abs(turn) > self.reheading_limit             # is_stop(): only sharp corners stop (pass_through)
```

The LiDAR safety stop exists because one collision during mapping bent the whole map (P-011). Exit code is 1 on abort, 0 at `Route finished`.

**`make save-map`** runs `map_saver_cli` (writes `.pgm` + `.yaml`) and calls `/slam_toolbox/serialize_map` (writes `.posegraph` + `.data`). The pushed `maps/` has only the `.pgm` and `.yaml`: the final map came from a route test that saved only those (P-030). How to read these files and the pose graph is covered in `maps2/map_and_pose_graph_guide.pdf`.

**Known limit (P-015).** The same route gives a clean map in only 1 of 5 runs: in the large north-east room the walls are beyond 3.5 m, scan matching slips and no loop closure corrects it. Run 1 is kept as the final map.

<a id="s7"></a>

## 7. Navigation (Q3.1, Q3.2)

<div class="ctx"><b>Context.</b> Using the saved map to send the robot to a named place. Nav2 is a set of seven cooperating servers: one loads the map, one localizes, one plans a path, one follows it, one runs recoveries, one coordinates them, one smooths the speed. This section shows how a goal flows through them, every parameter we changed, and our goal-sending node. <i>Analogy:</i> A courier with the floor plan pinned up: one colleague works out where they are by recognising landmarks, one plans the route, one steers, one has a plan B when the corridor is blocked.</div>

**Files:** `launch/navigation.launch.py`, `config/nav2.yaml`, `config/goals.yaml`, `config/navigation.rviz`, `src/x2_nav/x2_nav/go_to.py`. **Targets:** `make nav`, `make go GOAL=…`.

Fig. 18 shows the seven Nav2 servers, how a goal flows through them, and the velocity chain down to Gazebo.

![18| Navigation: the seven Nav2 servers, how a goal flows through them, and the velocity chain to Gazebo](figs/nav.svg)

How a goal flows: a goal sender calls the `NavigateToPose` action on **bt_navigator**. Its behaviour tree asks **planner_server** for a path (NavFn, on the global costmap), replans every second, and hands the path to **controller_server** (Regulated Pure Pursuit, on the local costmap). If planning or following fails, it runs recoveries from **behavior_server**. Meanwhile **amcl** keeps `map → odom` correct by matching scans to the map from **map_server**. **lifecycle_manager** configures and activates all seven in order; nothing works until it has.

**`config/nav2.yaml`** is Nav2 1.3.13's `nav2_params.yaml`, keeping only the servers we start. Every change carries a `Q3.1` or `Q4.3` comment. The table below lists the changes server by server, with the reason for each.

| Server | Change | Why |
|---|---|---|
| amcl | `laser_max_range` 100 → 3.5; `set_initial_pose: true` at (0, 0, 0) | Burger LiDAR; the robot spawns at the map origin, so no manual "2D Pose Estimate" |
| controller | **Regulated Pure Pursuit** instead of MPPI | MPPI samples 2000 trajectories per cycle: too heavy for 4 cores |
| controller | `controller_frequency` 20 → 10 Hz | the laptop reached only 6–8 Hz |
| controller | `lookahead_dist` 0.6 → 0.4, `use_cost_regulated_linear_velocity_scaling: true` | fewer cut corners and slower near walls in the 0.9 m doors (P-016) |
| controller, behaviors, smoother | `enable_stamped_cmd_vel: true` | the bridge expects `TwistStamped` |
| both costmaps | `robot_radius` 0.22 → 0.14 | the Burger's farthest point is 0.135 m from its centre |
| velocity_smoother | max 0.22 m/s, 2.84 rad/s; accel 1.0 m/s², 1.5 rad/s² | Burger limits; ramped turns keep odometry clean |

**`config/goals.yaml`**: `reception: [0.0, 0.0, 0.0]` (the spawn) and `meeting_room: [7.7, -1.8, 0.0]`, in the map frame (`map = world − spawn`).

**`go_to.py`** reads the goal by name, sends it with `BasicNavigator` (nav2_simple_commander), prints the remaining distance every 5 s and exits 0 on `SUCCEEDED`, 1 otherwise. One subtle line:

```
navigator.waitUntilNav2Active(localizer='robot_localization')
```

With the default `localizer='amcl'`, `BasicNavigator` would publish (0, 0, 0) as the initial pose again, which is wrong when the robot is still in the meeting room from the previous run. `'robot_localization'` only waits for `bt_navigator` to be active.

<a id="s8"></a>

## 8. Precise arrival (Q4.1 – Q4.3)

<div class="ctx"><b>Context.</b> Measuring how close to the goal the robot really stops, and tuning Nav2 to stop closer. In simulation Gazebo knows the true pose, so one node publishes it as a reference and another drives repeated trips and logs the errors to CSV. This section explains the three errors, the four tuning steps, and why the 5 cm target is not met. <i>Analogy:</i> Parking: measuring how far from the painted spot the car really stops, compared with where the driver thinks it stopped.</div>

**Files:** `src/x2_nav/x2_nav/ground_truth.py`, `src/x2_nav/x2_nav/arrival_runs.py`, `config/nav2.yaml` (tuning), `results/*.csv`. **Target:** `make runs RUNS=5 OUT=name`.

**`ground_truth.py` (Q4.1).** `navigation.launch.py` bridges Gazebo's `/world/default/dynamic_pose/info` to `/gz_poses`. The bridge drops the entity names (P-018), so the node takes the **first** transform (the Burger, the only moving model), subtracts the spawn and publishes `/ground_truth` in the map frame. Nav2 never subscribes to it: ground truth is for **measuring only**; the real X2 has none.

**`arrival_runs.py` (Q4.2).** Each run drives to reception, then to the meeting room (timed in simulation seconds), waits 2 s, and logs three poses: goal, truth, AMCL. From them it computes three errors (Fig. 19), each in distance and heading, and rewrites the CSV after every run so nothing is lost. The return trip is driven, not teleported, so AMCL stays consistent.

Fig. 19 draws the three errors on one arrival and gives the results before and after tuning.

![19| The three errors measured by arrival_runs.py, and the results before and after tuning](figs/errors.svg)

**Tuning (Q4.3)**, one change at a time, 3 runs each (`results/tuning_E1..E4.csv`):

1. Goal tolerance 25 cm / 14° → 3 cm / 3° (`general_goal_checker`).
2. Slower final approach: `approach_velocity_scaling_dist` 0.6 → 1.0 m, `min_approach_linear_velocity` 0.05 → 0.02 m/s.
3. Final turn `rotate_to_heading_angular_vel` 1.8 → 0.4 rad/s: the smoother brakes turns at 1.5 rad/s², so a turn stopped at 1.8 rad/s overshot by ~36° (P-019). **This fixed the heading.**
4. AMCL updates every 5 cm / 3°: ~3 cm better, but 1 of 3 runs failed at the door. Not kept (P-021).

**Result.** Heading 37.5° → 1.2° (target 5°: met). Position 10.8 → 14.3 cm (target 5 cm: not met). The stopping error is 2.7 cm, so the robot does stop where it *believes* the goal is; the map is ~10 cm off in that room, so AMCL is ~15 cm off (P-020). No Nav2 parameter fixes an error that is in the map.

<a id="s9"></a>

## 9. Unexpected obstacles (Q5.1)

<div class="ctx"><b>Context.</b> What Nav2 does when the world no longer matches the map. Two obstacle models are dropped into the running simulation: a box that can be driven around, and a panel that blocks the only door. No new code is involved; the behaviour comes from Nav2's costmaps, planner and recoveries, configured in <code>nav2.yaml</code>. <i>Analogy:</i> Road works on the usual route: the driver sees the barrier, takes a detour, and gives up only if every road is closed. The printed map is never changed.</div>

**Files:** `config/obstacle_box.sdf` (0.3 × 0.3 × 0.5 m, static), `config/obstacle_door.sdf` (1.4 m panel over the 0.9 m door). **Targets:** `make obstacle [OX= OY=]`, `make block-door`, `make clear-obstacle`. The Makefile spawns the models with `ros_gz_sim create` and removes them with a `gz service …/remove` call.

Fig. 20 shows how Nav2 reacts: the obstacle enters the costmap layers, then the planner either finds a way around it, or the recovery behaviours run and the goal fails.

![20| How Nav2 reacts: the obstacle enters the costmap layers, then the planner either finds a way around or the recoveries run and the goal fails](figs/obstacles.svg)

The saved map is never edited: `maps/house.*` had the same checksum before and after. Obstacles live only in the costmaps. Gotcha P-029: spawning a model whose name already exists prints success but creates nothing, so run `make clear-obstacle` first.

<a id="s10"></a>

## 10. The ROS 2 package `src/x2_nav`

<div class="ctx"><b>Context.</b> The packaging that turns our five Python files into ROS 2 commands. A ROS 2 package is a folder with a manifest (<code>package.xml</code>) and build instructions (<code>setup.py</code>); colcon builds it into <code>install/</code>, and <code>ros2 run x2_nav &lt;node&gt;</code> looks the node up there. <i>Analogy:</i> Registering the cooks we hired with the agency, so the roster can call them by name.</div>

The package is four files. The table below gives the role of each one.

| File | Role |
|---|---|
| `package.xml` | Package format 3, `ament_python`; run dependencies, each commented with the question that needs it (`rclpy`, `geometry_msgs`, `nav_msgs`, `sensor_msgs`, `python3-yaml`, `nav2_simple_commander`, `tf2_msgs`) |
| `setup.py` | Five `console_scripts` entry points: `square_driver`, `auto_map`, `go_to`, `ground_truth`, `arrival_runs`. This is what makes `ros2 run x2_nav go_to` work |
| `setup.cfg` | Puts the scripts in `lib/x2_nav`, where `ros2 run` looks |
| `resource/x2_nav` | Empty marker file that registers the package in the ament index |

`make ws` runs `colcon build --symlink-install`: the installed files are links to the sources, so editing a node needs no rebuild; adding a node to `setup.py` does. The build output is not in git, so a fresh clone needs `make ws` once. Every node follows the same pattern: parameters instead of hard-coded numbers, `use_sim_time:=true`, and a zero velocity command on exit.

<a id="s11"></a>

## 11. Interview questions, with short answers

<div class="ctx"><b>Context.</b> The questions a reviewer is most likely to ask about this code, each answered in one or two lines with the numbers from the sections above. <i>Analogy:</i> The rehearsal before opening night.</div>

The table below lists the likely questions, roughly in the order of the sections, each with a short answer you can say out loud.

| Question | Short answer |
|---|---|
| Walk me through `make nav`. | Make → `docker compose exec` → `navigation.launch.py`: includes `sim.launch.py` (Gazebo, Burger, bridge), starts map_server, AMCL, planner, controller, behaviors, bt_navigator, smoother with `config/nav2.yaml`; the lifecycle manager activates them in order; then ground truth and RViz. |
| Why Docker? | The host is Ubuntu 25.10, which has no ROS 2 packages. Docker also gives reviewers the exact same versions. GPU through `/dev/dri`. |
| Why TurtleBot3 Burger and the House world? | Office-like world, installs in one apt package, only renders a 2D LiDAR: light enough for a 14 GiB laptop with integrated graphics. Its limit: 3.5 m LiDAR range. |
| Why slam_toolbox (online async)? | Shortest path to a good 2D map, light on CPU, standard partner of Nav2. Async = it skips scans when busy instead of falling behind. |
| What publishes `map → odom`? | slam_toolbox while mapping, AMCL while navigating; never both. `odom → base_footprint` comes from Gazebo's DiffDrive. |
| Why AMCL and not slam_toolbox localization? | AMCL is Nav2's default, needs only the `.pgm` + `.yaml`, and is well documented. slam_toolbox localization was kept as a fallback. |
| Why Regulated Pure Pursuit, not MPPI? | MPPI samples 2000 trajectories per cycle; too heavy for 4 cores with Gazebo running. RPP is cheap and slows down near walls. |
| Why your own launch file instead of `nav2_bringup`? | The `navigation2` + `nav2_bringup` metapackages would add 629 MB (OpenCV, VTK, TurtleBot4 sim). Starting the 7 servers directly needs 48 MB and makes every server visible in one file. |
| Why the 4 ms physics step? | At 1 ms the sim ran at 0.10–0.15× real time; at 4 ms, 0.62×. Still 0.8 mm per step at 0.2 m/s. |
| How did you measure precision? | Gazebo's true pose → `/ground_truth` in the map frame; compared with the goal (arrival), with AMCL (localization) and AMCL vs goal (stopping), in cm and degrees, 5 runs each. |
| Why isn't 5 cm reached? | The robot stops within ~3 cm of where it thinks the goal is, but the map is ~10 cm off in that room, so AMCL is ~15 cm off. The fix is a better map, not Nav2 tuning. |
| What happens with an unexpected obstacle? | The LiDAR marks it in the obstacle layer, inflation adds a margin, the planner (called every second) goes around it. With the door blocked: recoveries for 23 s, then FAILED, no collision. The map file is never changed. |
| What failed? | Mapping repeatability (1 clean map in 5 runs, P-015); the first box test (dropped too early, P-028); AMCL tuning step 4 (door failure, P-021). All are logged with causes. |
| With another week? | Make mapping repeatable (research + one-factor-at-a-time tests), then move the pipeline to the X2: MuJoCo sim, FAST-LIO2 3D mapping, Nav2 with a voxel layer, a `cmd_vel` → walking adapter. |

## Sources

- This repository, `origin/main` at `a8fb454`: every file named above, and its problem log (P-001 … P-030) and report.
- `turtlebot3_gazebo` 2.3.7, installed in the image: `params/turtlebot3_burger_bridge.yaml` (bridged topics and types), `launch/spawn_turtlebot3.launch.py`.
- slam_toolbox 2.8.5 `config/mapper_params_online_async.yaml`; Nav2 1.3.13 `nav2_bringup/params/nav2_params.yaml` (the defaults our config files start from).
- ROS 2 Jazzy documentation, "Creating a package" and "Using parameters in a class (Python)" (package layout, `ros__parameters` files): <https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries.html>.
- Nav2 documentation (Jazzy): <https://docs.nav2.org/>.
- Claude (Anthropic): structure of this guide, the figures and the summaries.
