---
marp: true
theme: default
size: 16:9
paginate: true
headingDivider: 3
header: Learning notes · Navigation and SLAM internship
style: |
  section {
    font-size: 22px;
    padding: 50px 60px;
    justify-content: flex-start !important;
  }
  h1 { font-size: 40px; }
  h2 { font-size: 34px; }
  h3 { font-size: 28px; }
  blockquote { font-size: 18px; color: #555; }
  table { font-size: 18px; display: table; width: 100%; }
  td { height: 1.6em; }
  img:not(.emoji) { max-height: 480px; display: block; margin: 0 auto; }
  header { font-size: 14px; color: #888; }
---

# Learning notes

Organized from [learning_notes.pdf](learning_notes.pdf). The original's colours are kept as markers:

| Marker | Colour in the original | Meaning |
|---|---|---|
| (none) | green | Note or answer |
| ❓ | red | Open question, to check |
| 📌 | blue | To do |

## Part 1: SLAM on the X2

> Explain how you would build a map with the X2 and keep it localized on that map, using the documentation, the robot's URDF and the latest SDK. Keep each answer short: we value precise answers over long ones.

### 1. Sensors

> Which X2 sensors are useful for SLAM and navigation? Where are they on the robot, and what are their limits (field of view, blind spots, range)?

**Summarize SLAM and navigation**

- **SLAM:** Build map while estimating the robot's position, in the same
  - Maps and estimating the robot's position depend on each other.
- **Navigation:** starts from a map and a position → plans a path to a goal → follows the plan avoiding obstacles → arrives and stops in the goal

### 2. Robot model

> Using the URDF and the coordinate-system section, describe the coordinate frames you need between the map and the sensors. Draw the frame tree.

**What is the usefulness of having a coordinate frame between the map and the sensors**

- Have a real measurement, adapted/transformed from where the robot will move, center of gravity ❓ *[check]*

**What is a frame tree**

- graph of coordinates frames
- Each frame has one parent
- Each link between them is a transform

### 2. Robot model (cont.)

❓ **Static and dynamic links**

- ❓ In ROS context tf2: `ros2 run tf2_tools view_frames`

❓ **Summarize URDF**

- Unified Robot Description Format: XML file that describes a robot's body as a tree of links joined by joints.
- Used by `robot_state_publisher`

**Odometry**

- Estimates how robot moved since it started: adds up small incremental motion

📌 See ROS tutorial and integration with SLAM and navigation

### 2. Robot model (cont.)

![Humanoid kinematic chain](images/humanoid_kinematic_chain.png)

### 3. SDK interfaces

> Which interfaces give you the LiDAR and IMU data, and which one makes the robot walk? Name them as they appear in the SDK.

**What is an SDK Interface**

- API made by the manufacturer to read sensors and command the robot, without interacting with the drivers.

**Summarize functionality of LiDAR and IMU**

LiDAR:

- fires laser pulses and times the return. Scan gets distorted when robot moves during sweep.
- Gives a 3D point cloud of the surrounding at 10 Hz
- ❓ What is the parameter 10 Hz used for
- ❓ What is absolute geometry?

IMU:

- measures acceleration and rotation rate at [200–500] Hz
- ❓ What is absolute roll and pitch, and how does gravity give it?
- ❓ What is yaw and position and why do they drift when you integrate?

### 3. SDK interfaces (cont.)

❓ **IMU and LiDAR complement each other.**

- ❓ IMU removes motion blur from scans and fills the gap between them
- ❓ LiDAR corrects IMU's drift.
- ❓ NP (Not priority): Explain in more detail how they complement each other

### 4. Method

> Which SLAM approach would you choose for the X2, and why? Compare it with one other approach, in half a page at most. The SDK also documents an optional SLAM and navigation module: say what it offers and whether you would use it.

**Summarize SLAM**

System of two parts:

1. Front end: matches each new scan to the previous one and tracks motion.
2. The back end detects when you return to a known place and corrects drift (loop closure).
   - ❓ In what stage of the mapping are the known places marked?

❓ Do LiDAR and IMU map and feed each other simultaneously?

### 5. Problems

> Name the 3 most serious problems you expect when doing SLAM and navigation on a walking humanoid in an office, ranked. For each one, say how you would detect it or reduce it.

1. Walking motion corrupts perception
2. Walking commands are executed imprecisely: the interface is open-loop velocity control with no precise endpoint control
3. Limited field of view does not permit mapping outside the field of view of the sensor, whatever is changing to the sides is not stored. ❓ *[Difficult to understand how this occurs]*

### 6. Pipeline

> Draw your full pipeline, from the sensors to the walking commands.

- Give related pipelines examples with a description and evaluation of each one

## Part 2: SLAM and navigation in simulation

> Build a map and navigate in it, in a ROS 2 simulation you set up yourself.

### 1. Setup

> Choose a simulated robot and an indoor world that looks like an office. A standard robot and an existing world are fine: we look at what you do with them, not at the world itself. Explain your choice in a few lines and give the exact versions you used (OS, ROS 2 distribution, simulator).

- I want to use MuJoCo, what aspects of my computer should I verify to check that it will be able to handle running the software

### 2. Mapping

> Build a map with a SLAM package of your choice by driving the robot around. Save the map and comment on its quality: what is good, what is wrong, and why.

### 3. Navigation

> Send the robot from a "reception" point to a "meeting room" point on your map, with Nav2 or your own code. Explain the role of each component you used.

- What is Nav2

### 4. Precise arrival

> Make the robot stop as close as possible to the goal, in position and orientation. Target: within 5 cm and 5°. Run it 5 times and report the actual errors in a table. Explain how you measured the error, and what you changed to get closer to the target.

- What type of errors could occur?
- Are the errors measured just by dimension?

### 5. Unexpected obstacle

> After mapping, place an object on the path. Show and explain what the robot does.

## Technology stack

| Layer | Technology | Functionality | Requirements |
|---|---|---|---|
| OS | Ubuntu 24.04 | | |
| Container | Docker | Reproducible install, all services declared in a file | |
| Task runner | GNU Make | Short commands that wrap align docker compose | |
| Base image | `osrf/ros:jazzy-desktop-full-noble` | Official OSRF (the publisher) image with ROS 2 Jazzy and RViz preinstalled | |
| Visualization | RViz | | |
| Simulator | Gazebo Harmonic + ros_gz | | Gazebo version compatible with Jazzy |
| Robot | AgiBot X2 Ultra | | |
| World | office | | |
| Teleop | | | |

## Plan

1. Move the robot with simple computer commands
2. Add ROS 2 to the system, move the robot through
   1. ROS nodes
   2. Command velocity topic
3. Visualize data in RViz
   1. Add sensor: distance, camera,
4. Process data in the ROS 2 ecosystem: get data from robot and send velocity output to robot. Set publisher and subscriber
5. Processing sensor data: Sense, plan, act

### Plan: ROS 2 ecosystem (step 4)

![ROS 2 ecosystem](images/ros2_ecosystem_sketch.png)

## Robot

![AgiBot X2 Ultra, front and back](images/x2_ultra_front_back.png)
