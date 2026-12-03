# X2 Ultra in simulation: technical decisions

This document makes two decisions before the TurtleBot3 is replaced by the AgiBot X2 Ultra:

- **How the simulated humanoid moves.**
- **Which operating system and ROS 2 release the container runs.**

Around them, it explains:

- what a walking AI is;
- why the project keeps Nav2 and slam_toolbox;
- which of AgiBot's interfaces it uses;
- how the measuring nodes work;
- how the work moves from simulation to the physical robot.

Written on 2026-11-26, extended on 2026-12-01, for the branch `X2Ultra`; nothing is implemented yet. The slices are in [plan.md](plan.md). Facts come from the AimDK X2 SDK v1.1.0 (local copy), the Part 1 answers, and the Gazebo and Nav2 documentation (see Sources).

<div class="answer">

**In short.**

- **Walking:** start with option A, the real X2 model sliding in Gazebo on a velocity plugin (score 3.50 / 5).
  - It keeps the whole SLAM + Nav2 pipeline, runs on this laptop, and the plan estimates it at 23.5 h (9 slices, X0–X8).
  - Option B, AgiBot's MuJoCo simulator driven by its walking policy, is more realistic (3.15 / 5) but needs a LiDAR and an office built by hand. It stays an optional stage, behind the same velocity interface.
- **Interfaces:** 7 from AgiBot's SDK, in 2 of its modules. The simulation copies their topic names, so moving to the robot changes none of our nodes:
  - HAL (3): the chest LiDAR cloud, its IMU, the joint states;
  - MC (4): the velocity command, the mode service, the input-source service, the status topic.
- **Real robot:** the same nodes run on the robot's development computer (PC2, arm64), in our own container.
  - Odometry comes from the LiDAR (KISS-ICP), because the robot publishes none.
  - The middleware is Fast DDS, as on the robot.
- **Operating system:** Ubuntu 22.04 + ROS 2 Humble, because the robot runs it. The price:
  - Humble support ends in May 2027;
  - its official simulator, Gazebo Fortress, is already end-of-life;
  - Nav2 must go back from `TwistStamped` to `Twist`.

</div>

**The whole project at a glance.** Fig. 1 shows every part of the X2 project, layer by layer, coloured by what happens to it:

- **green:** reused as is from the TurtleBot project;
- **orange:** reused, with changes;
- **blue:** new, written or added by us;
- **slate:** AgiBot's, on the robot or in the SDK;
- **grey, dashed:** dropped; it stays on `main`.

Only the bottom layer differs between simulation and the robot. The slice that makes each change is in brackets.

![1| The whole X2 project: what is reused from the TurtleBot version, what changes, what is new, and what is AgiBot's](figs/x2_overview.svg)

## Index

The document has nine sections. The table below gives, for each, the question it answers and its figures.

| # | Section | Question it answers | Figures |
|---|---|---|---|
| 1 | [Walking AI and walking policy](#s1) | What is a walking AI, what does it consist of, and what is a policy? | 2 |
| 2 | [How the simulated X2 moves](#s2) | Floating base, real walking policy, or something else? | 3 |
| 3 | [Why Nav2 and slam_toolbox](#s3) | Why keep them, what exactly is reused, and why not AgiBot's modules or our own code? | 4 |
| 4 | [AgiBot interfaces used](#s4) | Which SDK modules are used, exactly, and how? | – |
| 5 | [The measuring nodes](#s5) | How are the arrival errors measured, and what changes for the X2? | 5 |
| 6 | [Operating system and ROS 2](#s6) | Why Jazzy for the TurtleBot, why Humble now, and what changes | – |
| 7 | [How the decisions fit together](#s7) | Which simulator follows from Humble | – |
| 8 | [From simulation to the real robot](#s8) | What changes on the physical robot, and how the simulation prepares for it | – |
| 9 | [Next steps](#s9) | Where the plan is | – |

<a id="s1"></a>

## 1. Walking AI and walking policy

<div class="ctx"><b>Context.</b> Option B below runs AgiBot's "walking AI". The words hide a precise thing: a neural network (a multilayer perceptron), trained in simulation, that turns sensor readings into joint targets 50 times a second. This section explains what it is made of, so the comparison in section 2 is clear.</div>

**Direct answer.**

- A **walking policy** is the rule that decides, at every instant, what the joints should do next. It uses what the robot feels and the speed it is asked to walk at. On the X2 it is a neural network stored in one file, `policy.onnx`.
- The **walking AI** is that policy plus the ordinary code around it:
  - the controllers that move the motors;
  - a state machine that makes the robot stand up first;
  - safety limits.
- The policy was not programmed by hand: it was learned by trial and error in simulation (*reinforcement learning*).

**Policy, the word.** In reinforcement learning, the *policy* is whatever chooses the *action* from the *observation*:

- for a chess program, the observation is the board and the action is a move;
- for the X2, the observation is the robot's own state and the action is 29 joint targets.

"Policy" says nothing about how it is built; here, it happens to be a neural network.

Fig. 2 shows the two halves:

- **top:** the loop that runs on the robot (or in MuJoCo) 50 times a second;
- **bottom:** the training that produced the network once, offline.

![2| The walking policy: the 50 Hz loop on the robot (top) and the offline training that produced the network (bottom). Numbers from the SDK's mc-rl README](figs/x2_policy.svg)

**What it consists of**, piece by piece. The table below follows the loop in Fig. 2, with the numbers from AgiBot's code (`extra/mc-rl/README_en.md`).

| Piece | What it is | On the X2 |
|---|---|---|
| **Speed command** | What the robot is asked to do | Walk forward, walk sideways, turn (vx, vy, wz). It comes from a keyboard, a gamepad or, in our case, Nav2 |
| **Observation** | What the policy sees | What the robot feels right now: how fast the body turns, how much it tilts, the speed asked, each joint's angle and speed, and its own last output. 100 numbers per moment; the last 5 moments together make 500 |
| **Policy network** | The learned rule | A neural network made of layers of weighted sums (a multilayer perceptron), saved as `policy.onnx`, run 50 times a second |
| **Action** | What the policy outputs | A target angle for each of 29 joints (the two head joints are left out), given as an offset from the standing pose: target = action × 0.25 + standing angle |
| **PD controllers** | Turn targets into motor force | About 1000 times a second, each joint is pushed toward its target: the farther away, the harder the push; the faster it moves, the more it is braked. Strength per joint, e.g. knee 150 (push) and 5 (brake) |
| **State machine and safety** | Ordinary code around the network | Steps: relax, go to the default pose, stand up, walk. Outputs are capped; if the robot tilts too far, it stops at once |

**How it was trained**, step by step:

1. In Isaac Lab, 4096 simulated X2s try to walk at the same time.
2. The training algorithm (PPO, *Proximal Policy Optimization*) gives each try a score, the **reward**:
   - points for matching the requested speed;
   - penalties for torso sway, jerky joints, or a pelvis lower than 0.68 m;
   - a fall (pelvis below 0.3 m) ends the try.
3. After 40 000–50 000 rounds (15–19 h on an NVIDIA RTX 5090), the network walks.
4. It is exported to ONNX, checked in MuJoCo (*sim2sim*), then run on the robot (*sim2real*).

AgiBot reports it stable on the real robot within these speeds:

- forward: −0.3 to 0.5 m/s;
- sideways: ±0.3 m/s;
- turning: ±0.2 rad/s.

<div class="ex"><b>Analogy.</b> The policy is a reflex learned by practice, like riding a bicycle: no equations of balance are written down, only a reaction trained over millions of falls. The PD controllers are the muscles that carry out what the reflex asks; the state machine is the decision to get on the bike before pedalling.</div>

**Two policies, not one.**

- **The built-in one:** the real X2 walks with AgiBot's motion-control module (MC), driven through `/aima/mc/locomotion/velocity` (section 4).
- **The open-source one**, in `mc-rl`: a separate policy, published for research, with a narrower tested speed range.

Option B uses the open-source one, because the built-in MC does not run in AgiBot's simulator.

<a id="s2"></a>

## 2. How the simulated X2 moves

<div class="ctx"><b>Context.</b> The TurtleBot3 has wheels: Gazebo turns a speed command into motion with a built-in differential-drive plugin. The X2 is a 29-joint humanoid. On the real robot, AgiBot's MC module turns a speed command into steps. In simulation, something has to play that role. The choice decides how realistic the simulation is, and how much work it takes.</div>

**Direct answer.** Use **option A** first: the real X2 model and its chest LiDAR in Gazebo, moved by a velocity plugin instead of legs.

- **Strength:** it is the only option that reaches a working map and navigation in days on this laptop, so it scores highest.
- **Weakness:** realism. The robot glides, so the walking problems Part 1 predicted (shaking scans, imprecise steps) do not appear.
- **Later:** option B fixes that, without changing anything above the velocity interface.

**The four options.** Fig. 3 shows the three paths that matter side by side: option A, option B, and the real robot for reference.

- **Same in all three (top):** slam_toolbox, AMCL and Nav2, fed by a 2D `/scan` cut out of the 3D LiDAR cloud.
- **Different (bottom):** what turns `/cmd_vel` into motion, and what produces the LiDAR data.

The legend under the figure gives the meaning of each colour.

![3| Option A (Gazebo, floating base), option B (MuJoCo + AgiBot's walking policy) and the real X2 Ultra: the same navigation on top, three ways to move and to sense](figs/x2_paths.svg)

The four options, each by body, motion and sensing:

- **A · Gazebo, floating base.**
  - Body: the X2 URDF converted to Gazebo and kept standing rigidly.
  - Motion: Gazebo's `VelocityControl` plugin, driven by a node of ours (`mc_sim`) that stands in for the MC module.
  - LiDAR: a Gazebo `gpu_lidar` at the real mounting pose.
- **B · MuJoCo + AgiBot walking policy.**
  - Simulator: AgiBot's own (`aima-sim-app`, MuJoCo, in the SDK under `extra/x2_rl_deploy`).
  - Topics: joints, IMU and odometry on the real `/aima/hal/...` names.
  - Motion: the open-source walking policy of section 1.
- **C · Gazebo, full joints + walking policy.**
  - All 29 joints in Gazebo, running the same policy.
  - Risk: AgiBot trained it in Isaac Lab and checked it only in MuJoCo, so it may fall in Gazebo's different contact physics.
- **D · Isaac Sim / Isaac Lab.**
  - AgiBot's training environment, with a realistic LiDAR and a ROS 2 bridge.
  - Needs an NVIDIA RTX graphics card; this laptop has an Intel UHD 620. Not possible here.

**The criteria and their weights.** Each option is scored 1–5 on five criteria. The table below gives each criterion, its weight and why it weighs that much. The weights are a proposal: change them, and the totals follow.

| Criterion | Weight | Why this weight |
|---|---|---|
| **Time to a working result** | 25 % | The goal is navigation on the X2; weeks spent on walking delay everything else |
| **Realism** (walking, sensor shaking, real topics) | 25 % | It is the reason to switch to the X2 at all |
| **Fits this laptop** (4 cores, 14 GiB, no graphics card) | 20 % | If it does not run here, nothing else counts |
| **Reuse of the current software** | 15 % | The mapping and navigation programs, their settings, the measuring nodes and the Makefile already work. The map itself does not carry over (section 3) |
| **Path to the real robot** | 15 % | The same code should later drive the real X2 |

**The scores.** The table below gives each option's score per criterion (5 is best), the weighted total, and what decides each score (+ for, − against).

| Option | Time | Realism | Laptop | Reuse | Real robot | **Weighted** | What decides the score |
|---|---|---|---|---|---|---|---|
| **A · Gazebo, floating base** | 4 | 2 | 4 | 5 | 3 | **3.50** | + every piece installs ready-made<br>+ real shape, LiDAR position and speed limits<br>+ exact true position for free<br>− the robot glides: no steps, no sway, no slipping |
| **B · MuJoCo + walking policy** | 1 | 5 | 3 | 2 | 5 | **3.15** | + real walking and the robot's own topics<br>− no LiDAR set up and no office scene<br>− the walking script listens to a keyboard, not to Nav2<br>− the simulator's code is not available |
| **C · Gazebo, full joints + policy** | 1 | 3 | 2 | 3 | 3 | **2.30** | − same walking work as B<br>− the policy was never tried in Gazebo's physics: likely to fall<br>− 31 joints computed 1000 times a second is heavy for this laptop |
| **D · Isaac Sim / Lab** | 1 | 5 | 1 | 2 | 4 | **2.60** | + realistic<br>− needs an NVIDIA graphics card: cannot run here, whatever the score |

Weighted total = 0.25 × Time + 0.25 × Realism + 0.20 × Laptop + 0.15 × Reuse + 0.15 × Real robot.

**What option A cannot show, and how to soften it.** Part 1 named three problems specific to a walking robot. The table below says which ones option A reproduces.

| Part 1 problem | Shown by A? | How to imitate it in A |
|---|---|---|
| Walking shakes the LiDAR and blurs the scans | No: the robot glides | Rock the model in roll and pitch at about 2 Hz (the step rate), with the amplitude measured on the real robot in R1; or add random noise to the scan |
| The robot does not walk exactly at the speed asked (AgiBot's docs say so too) | No: the plugin is exact | Let `mc_sim` change the speed at random by up to ±10 %, and let odometry drift |
| Narrow view (90° horizontal), and the floor within 0.56 m is not seen (P-X20) | **Yes** | Nothing to add: it comes from the real LiDAR's position and limits |

**Why A first, then B.**

- Both need the same piece on top: an adapter that turns Nav2's `/cmd_vel` into the X2's three speeds, as the real `McLocomotionVelocity` message (section 4).
- Build it once, in A.
- Later, B replaces only what sits below it; on the real robot, AgiBot's MC replaces it again.
- Nothing in SLAM, Nav2 or the measuring nodes changes.

<div class="ex">

**Two speed limits to keep apart.**

- **The real MC module**, in its default LOW speed mode (SDK 5.1.2, "subject to the actual robot"): forward −1.0 to 0.8 m/s, sideways ±1.0 m/s, turning ±1.0 rad/s.
- **The open-source policy** (option B), tested only up to: forward 0.5 m/s, sideways ±0.3 m/s, turning ±0.2 rad/s.

So the adapter takes its limits as parameters: the MC limits for option A and the real robot, the policy's for option B. At 0.2 rad/s a half-turn takes 16 s instead of 3 s, so in option B Nav2 and every timeout in `arrival_runs.py` would need retuning.

</div>

<a id="s3"></a>

## 3. Why Nav2 and slam_toolbox

<div class="ctx"><b>Context.</b> The X2 already has its own SLAM and navigation modules, sold as options. The project could use them, write its own, or keep the open-source pair that already works on the TurtleBot. This section gives the reasons for the last choice, and its limits on a humanoid.</div>

**Direct answer.** Keep **slam_toolbox** for the map and **Nav2** for localization, planning and control, because they:

- already work and are measured in this repository;
- run the same in simulation and on the robot;
- show every parameter and intermediate result, which the measurements need;
- install as ready-made Humble packages.

AgiBot's own SLAM and navigation are different:

- the SDK publishes **how to talk to them** (messages and examples), but **not the programs themselves**;
- the programs run only on a real X2 Ultra, once AgiBot's after-sales support has enabled them;
- AgiBot's simulator does not include them.

So they could not be developed or tested on this laptop.

**What "keep" means, exactly.** Not the map. What carries over from the TurtleBot project is the software that makes and uses a map:

- **Reused as is: the programs.** slam_toolbox, and Nav2's map server, AMCL, NavFn planner, Regulated Pure Pursuit controller, costmaps and behaviour tree: the same packages, in their Humble build.
- **Reused, with changes: our settings and launch files.** `config/slam.yaml` and `config/nav2.yaml` are the tuned starting point; the values tied to the Burger change:
  - `robot_radius` 0.14 m (the Burger) → the X2's size;
  - laser range 3.5 m (the Burger's LiDAR) → the X2 LiDAR's range;
  - `enable_stamped_cmd_vel: true` → plain `Twist` (Humble);
  - speeds → the X2's limits.

  The launch files start the X2 layer instead of the TurtleBot simulation.
- **Not reused: the map.** `maps/house` was drawn by the Burger's 360° LiDAR, less than 0.2 m above the floor. The X2's LiDAR sits 0.978 m above the floor (measured in slice X1), sees 90° horizontally and 120° vertically, and its scan is cut from a 3D cloud, so tables and shelves can appear as walls. Slice X5 builds a new map of the same House and compares it with the TurtleBot's.
- **New around them:** what feeds them (the scan from the 3D cloud, odometry from KISS-ICP, the X2's frame tree) and what takes their output (the velocity adapter).

Fig. 4 shows these pieces: what feeds the programs on the left, the reused programs and settings in the middle, what they produce on the right.

![4| What is reused around slam_toolbox and Nav2: the programs and their settings, with new inputs and outputs for the X2. The map is rebuilt](figs/x2_reuse.svg)

**What "not available here" means, checked.** The SDK and its documentation are public online, so the earlier wording "closed modules" needs to be precise. An SDK can contain two different things:

- the **interface**: message types, topic names, example clients;
- the **implementation**: the program that actually builds the map or plans the path.

The table below checks each part of the claim against the SDK v1.1.0, online and in the local copy.

| Claim | Verified? | Evidence |
|---|---|---|
| The interface is public | **Yes** | The docs (5.5.2 SLAM, 5.5.3 navigation) list every topic and message. The SDK includes the message definitions (e.g. `PncTaskRequest`, `GetStoredMapByName`) and example clients (`slam.py`, `navigation.py`, `get_map.py`, `relocate.py`) |
| The implementation is not in the SDK | **Yes** | No program in the SDK builds maps, localizes or plans. The examples only send a command (e.g. the text `start_mapping` on `/integrated_command`) to a program that must already be running on the robot |
| It needs activation by AgiBot | **Yes** | Docs 5.5, 5.5.2 and 5.5.3 each say: *"This is an optional component. To use the interfaces described on this page, please contact after-sales technical support."* The X2 EDU does not support it at all |
| It is not in any simulator | **Yes, for AgiBot's simulator** | AgiBot's simulator publishes only joints, IMUs, odometry and one settings topic: none of the SLAM or navigation topics. The SDK ships no other simulator |
| "Closed" | **Reworded** | You can read the interface, but the program is not shipped: it cannot be inspected, run off the robot, or tuned. That is what matters here |

In short: you can write a client for AgiBot's SLAM on a laptop, but nothing will answer it until it runs on an activated robot. Nav2 and slam_toolbox answer on the laptop and on the robot alike.

The table below compares the three ways to give the X2 a map and navigation.

| | **slam_toolbox + Nav2** (chosen) | AgiBot SLAM + navigation modules | Our own code |
|---|---|---|---|
| Availability | Ready-made Humble packages | You can read how to talk to it; the program exists only on the robot, as an option enabled by AgiBot's support | To be written |
| In simulation | Yes, same as on the robot | **No**: AgiBot's simulator does not include it | Yes |
| Can we see inside? | Yes: every setting, the map graph, the cost maps, the planned path | No, only what goes in and out: commands are plain text, map positions are in pixels | Fully |
| Already measured here | Yes: 5-run arrival tables, tuned settings | No | No |
| How we talk to it | Standard ROS messages: `/scan`, `/map`, TF, `NavigateToPose` | AgiBot's own messages: `PncTaskRequest`, `/slam/lidar_odom` | Whatever we design |
| Effort | Settings only | Activation, then a robot for every test | Weeks, and worse results |

The main reasons, in order of importance:

1. **A fair comparison.** The TurtleBot results (arrival 14.3 cm / 1.2° after tuning) were measured with this exact software. Keeping it means any difference on the X2 comes from the robot (LiDAR, field of view, speeds, walking), not from a different navigation stack.
2. **Same code in simulation and on the robot.** A module whose program exists only on the real robot cannot be developed on a laptop.
3. **Measurable and explainable.** The brief values explaining failures. With open tools, a bad arrival can be traced to localization (AMCL), the path (planner) or the stop (controller); with a module that shows only its inputs and outputs, it cannot.
4. **Standard interfaces.** `go_to.py` and `arrival_runs.py` talk to Nav2's `NavigateToPose` action; they work unchanged on the X2.
5. **Room to grow.** Nav2's parts are plugins: the controller can later become MPPI with an omnidirectional motion model, to use the X2's sideways walking; the costmap can take the 3D cloud through a voxel layer.

**The limits on a humanoid**, and how to handle each:

- **2D only.** slam_toolbox and AMCL use one horizontal scan. `pointcloud_to_laserscan` can flatten every point between two heights (e.g. 0.05–1.80 m, the robot's own height) into that scan, so a desk top at 0.74 m becomes a wall in the scan instead of being missed.
- **90° horizontal field of view** (the E1R's 120° is vertical on the X2, P-X20). Fewer walls per scan than the Burger's 360°: scan matching and AMCL get less to work with. This is a real effect of the X2 and part of what the slices will measure.
- **Odometry.** Nav2 and slam_toolbox need an `odom → base` transform. The robot publishes none, so both in simulation and on the robot it comes from the LiDAR (KISS-ICP; section 4).

<a id="s4"></a>

## 4. AgiBot interfaces used

<div class="ctx"><b>Context.</b> AgiBot's SDK (AimDK X2 v1.1.0) exposes the robot as ROS 2 topics and services, grouped in modules: HAL (hardware: sensors and joints), MC (motion control), perception (SLAM, navigation, vision), interaction (speech, screen), and system health. This section lists exactly which ones the project uses, with their names, and how.</div>

**Direct answer.** The project uses **seven interfaces from two modules**.

From **HAL** (hardware):

1. the chest LiDAR point cloud: the main sensor;
2. the LiDAR's IMU: later, only if needed;
3. the joint states: to place the LiDAR in the robot's frame tree.

From **MC** (motion control):

4. the velocity command: the only way we move the robot;
5. the mode service: to put the robot in its stand-and-walk mode;
6. the input-source service: to register as a source of commands, so the robot accepts ours;
7. the status topic: to know when we are not in control.

What follows from this:

- **Not used:** everything else, including AgiBot's own SLAM and navigation.
- **In simulation (option A):** the names and messages of these interfaces are copied, so moving to the robot means removing the simulation stand-ins, not changing our nodes.

**Used.** The table below gives each interface, its exact name and message, and how it is used in simulation (option A) and on the real robot.

| Module · interface | Exact name and message | Simulation (option A) | Real robot |
|---|---|---|---|
| **HAL · LiDAR cloud** | `/aima/hal/sensor/lidar_chest_front/lidar_pointcloud` · `sensor_msgs/PointCloud2`, 10 Hz, RELIABLE + TRANSIENT_LOCAL, frame `lidar_chest_front` | Gazebo's LiDAR is sent to **this same topic and frame** | Read as is and flattened into `/scan`. Must run on PC2: the cloud is about 10 MB/s, and the SDK advises against reading it from another computer |
| **HAL · LiDAR IMU** | `/aima/hal/sensor/lidar_chest_front/imu` · `sensor_msgs/Imu`, 200 Hz, frame `lidar_imu_chest_front` (+ `/tf_static`) | Not used in slices X0–X8 | Later, only if odometry from the LiDAR alone drifts too much |
| **HAL · joint states** (read only) | `/aima/hal/joint/{leg,waist,arm,head}/state` · `JointStateArray` (aimdk_msgs) | Not needed: the joints do not move, and the standing pose is published once | Converted to the standard message, so the frame tree follows the waist, which carries the LiDAR |
| **MC · velocity** | `/aima/mc/locomotion/velocity` · `McLocomotionVelocity` {header, source, forward_velocity, lateral_velocity, angular_velocity}, BEST_EFFORT, 50 Hz recommended | Our adapter turns Nav2's `/cmd_vel` into it; `mc_sim` reads it and moves the model | The same adapter; AgiBot's MC walks. Speed limits depend on the speed mode (LOW: forward −1.0 to 0.8 m/s, turn ±1.0 rad/s) |
| **MC · input source** | `/aimdk_5Fmsgs/srv/SetMcInputSource` (ADD 1001, then ENABLE 2001, name `sdk_x2_nav`, priority, timeout) · `GetCurrentInputSource` | `mc_sim` copies only the safety timeout: no command for 1 s → stop | Required: commands from an unregistered source are ignored. The remote control (priority 80) always wins. Zero speeds do not count as commands for the timeout |
| **MC · mode** | `/aimdk_5Fmsgs/srv/SetMcAction` → `STAND_DEFAULT` (stand and walk are one mode since v0.8.0) · `GetMcAction` | Not needed | Called once at start-up, before navigating. Refused while the robot is falling or starting (codes 4–7) |
| **MC · status** | `/aima/mc/common/state` · `McCommonState`, 10 Hz: input source, FSM state, body pose, speed status | Optional, a simple copy from `mc_sim` | If we are not the active source, or the robot is not standing, the adapter stops and the Nav2 goal is cancelled |
| **Message definitions** | `aimdk_msgs` package (SDK, `src/aimdk_msgs`, 121 files; the copy in `extra/x2_rl_deploy` has only 18 and lacks the MC messages) | The 14 files we use (29 from X8) copied unchanged into our repository and compiled, because the SDK ships them ready-made only for the robot's processor (`aarch64`) and has no stable download link. So the adapter uses the real messages from day one. Plan §3 gives the steps | The same package in our arm64 image, where the SDK's ready-made `aarch64` build is used |

**Not used, and why.** The table below lists the remaining SDK modules and the reason each is left out.

| Module | Interfaces | Why not |
|---|---|---|
| **Perception · SLAM** (optional) | `/integrated_command` (`start_mapping`, `stop_mapping:<name>`, `start_relocalization:<id>`), `/relocalization_pose`, `/slam/lidar_odom`, `GetStoredMapByName` | Replaced by slam_toolbox (section 3). Could later give a second opinion on where the robot is |
| **Perception · navigation** (optional) | `/aima/te/pnc_task_request`, `/aima/pnc/pnc_task_response`, `/task_master/state` | Replaced by Nav2. It also sends its own walking commands, which would compete with ours |
| HAL · cameras, GNSS, touch | RGB-D, stereo and rear cameras; `/aima/hal/sensor/gnss`; `touch_head` | Not needed to navigate indoors on a flat map. The head depth camera could later see the floor the LiDAR misses (Part 1, Q1) |
| HAL · joint commands | `/aima/hal/joint/*/command` | We never send them: the SDK says they have no safety timeout. Only the walking policy uses them, in option B |
| MC · preset motions, arms, hands, head | `SetMcPresetMotion`, upper-body control | Not part of navigation |
| Interaction, system health | TTS, audio, face screen, LEDs; HDS diagnostics, PMU, system state | Not part of navigation. Speech could greet visitors at reception later |

**Decided: odometry from the LiDAR, in simulation and on the robot.** Nav2 and slam_toolbox need an `odom → base` transform: how far the robot has moved since it started.

- **The robot publishes no odometry.** AgiBot's simulator has `/aima/hal/odom/state`, but the robot's topic list does not (to confirm on the robot).
- **`/slam/lidar_odom` is not odometry.** It is a position in AgiBot's own map, needs the optional module, and would compete with slam_toolbox's map.
- **So we run KISS-ICP**, an odometry that uses only the LiDAR, on the chest cloud: in simulation from slice X4, and on the robot. The simulation then drifts the way the robot will.
- **How it is installed.** Neither KISS-ICP nor FAST-LIO2 is a ready-made Humble package. KISS-ICP is built from source; it is simpler than FAST-LIO2 because it needs no IMU calibration.
- **Gazebo's exact position** is kept only as ground truth.

<a id="s5"></a>

## 5. The measuring nodes

<div class="ctx"><b>Context.</b> Three of our nodes exist only to measure: <code>ground_truth.py</code>, <code>arrival_runs.py</code> and, as a building block, <code>go_to.py</code>. They produced the TurtleBot's arrival tables and will produce the X2's. This section shows how they connect, and what changes on the X2.</div>

**Direct answer.** Three nodes, each with one job:

- **`ground_truth.py`** turns Gazebo's exact pose of the robot into a map-frame pose on `/ground_truth`.
- **`arrival_runs.py`** runs the test five times. In each run it:
  1. sends the robot to reception, then to the meeting room, through Nav2;
  2. waits 2 s for the robot to settle;
  3. reads the goal, the true pose and AMCL's estimate;
  4. computes three errors: **arrival** (what the brief grades), **localization** and **stopping**.
- **`go_to.py`** sends a single goal and reports success.

Fig. 5 shows where each pose comes from and where it goes, from left to right:

- **left:** Gazebo and its bridge (green), and Nav2 (blue);
- **middle:** our nodes (purple);
- **right:** the three errors, computed in `arrival_runs.py`;
- **bottom (yellow):** what changes for the X2.

![5| The measuring nodes: the true pose from Gazebo, AMCL's estimate, the goals sent to Nav2, and the three errors written to results/](figs/x2_measure.svg)

The three errors split a bad arrival into two possible causes, because *arrival = stopping − localization* (as vectors):

- **Localization error:** the robot does not know where it is.
- **Stopping error:** the robot knows where it is, but stops in the wrong place.

On the TurtleBot, tuning cut the stopping error from 28.9 to 2.7 cm; of the 14.3 cm arrival error that remains, 2.7 cm is stopping and the rest comes from localization.

What changes for the X2 is listed in the table below, for each stage.

| Node | TurtleBot (now) | X2, option A | X2, real robot |
|---|---|---|---|
| `ground_truth.py` | Takes the Burger's true position from Gazebo and subtracts its start position | Same, with the X2 model. The pelvis is the part that floats, so its position is projected onto the floor | No Gazebo: the true position comes from floor marks and a tape measure, or from motion capture |
| `arrival_runs.py` | 5 runs, 2 s wait, results in a CSV file | Same; time limits recomputed from the X2's speed limits | Same steps; the measured true position is typed in or read from motion capture |
| `go_to.py` | `make go GOAL=…` | Unchanged | Unchanged |

In option B the pelvis rocks with every step, so a single true-pose sample is off by the pelvis's sway, an amount to measure in option B; average it over one stride (about 0.5 s) before computing the errors.

<a id="s6"></a>

## 6. Operating system and ROS 2

<div class="ctx"><b>Context.</b> The container runs one Ubuntu release and one ROS 2 release; they come as a pair (Jazzy needs Ubuntu 24.04, Humble needs 22.04). The choice decides which simulator, which Nav2 and which message definitions are available as ready-made packages. The host stays Ubuntu 25.10 with Docker either way.</div>

**Direct answer.** Ubuntu 22.04 + ROS 2 Humble is the right choice for the X2, because it is what the robot runs:

- AgiBot's messages, simulator and examples are all built for Humble;
- nodes written on the same release can move to the robot unchanged.

The cost is a shorter future and older tools:

- Humble support ends in May 2027;
- its official Gazebo is already end-of-life;
- Nav2 must go back to velocity messages without a time stamp.

**Why Jazzy was chosen for the TurtleBot.** The decision of 2026-11-08 (`docs/part2-simulation/stack_decisions.md`, section 4) compared Humble, Jazzy and Lyrical. In short:

- **Jazzy + Gazebo Harmonic was the only pair where every piece shipped as a maintained binary:** TurtleBot3 2.3.x, Nav2, slam_toolbox and the Gazebo bridge. No source builds, so the hours went to the graded tasks.
- **Humble pushed to an old simulator.** Its TurtleBot3 simulation used Gazebo Classic, which reached end-of-life in January 2025; the alternative was Gazebo Fortress.
- **Matching the X2 did not matter then.** The simulated robot was a TurtleBot, not an X2, so nothing had to run on the real robot.
- **Lyrical was too new:** Nav2's main packages were reported missing from apt.

**Why Humble now.** The robot changes, so the argument changes. The table below compares the two releases for the X2.

| | Ubuntu 22.04 + Humble | Ubuntu 24.04 + Jazzy (current) |
|---|---|---|
| **The real X2** | **Runs it** (Ubuntu 22.04 + Humble, SDK v1.1.0) | A different release |
| **AgiBot's code** | Messages, MuJoCo simulator and examples are all built for Humble | Messages must be rebuilt and re-tested; AgiBot's simulator is not supported |
| **Talking to the robot** | Same release on both sides | Different releases are not guaranteed to understand each other |
| **Support ends** | **May 2027** (6 months from now) | May 2029 |
| **Official Gazebo** | **Fortress: no more fixes since September 2026** | Harmonic, supported |
| **Nav2 speed message** | Only `Twist` (no time stamp) | `Twist` or `TwistStamped` |
| **Python** | 3.10 | 3.12 |

**What changes in this repository.** Moving to Humble touches more than the `FROM` line. The table below lists each piece that changes, as far as it can be told before building.

| Piece | Now (Jazzy) | With Humble | Work |
|---|---|---|---|
| `docker/Dockerfile` | `FROM ros:jazzy-ros-base` | `FROM ros:humble-ros-base` | One line; package names keep the same pattern |
| Simulator | Gazebo Harmonic (`gz sim`) | Fortress (`ign gazebo`) from apt, or Harmonic built from source (section 7) | Commands change from `gz` to `ign`, and plugin names from `gz-sim-…-system` to `ignition-gazebo-…-system` |
| Robot and world | `turtlebot3_gazebo` (Jazzy, Harmonic models) | X2 model from the SDK; the House model copied into the repo (Humble's TurtleBot3 targets Gazebo Classic) | Convert the robot description; copy the 3D models (113 MB) |
| AgiBot messages | – | `aimdk_msgs` (the 14–29 definitions we use) built from source with colcon | One package: an exception to the "ready-made packages only" rule, justified in section 4 |
| `/cmd_vel` | `TwistStamped` everywhere | `Twist` (Nav2 Humble), then the adapter → `McLocomotionVelocity` | Edit `config/nav2.yaml`, `go_to.py`, `square_driver.py` and the teleop options |
| `config/nav2.yaml`, `config/slam.yaml` | Nav2 1.3, slam_toolbox 2.8 | Nav2 1.1, slam_toolbox 2.6 | Check each setting against Humble's defaults |
| Middleware | Fast DDS (Jazzy default) | **Fast DDS** (Humble default), as on the robot, which uses its own settings file. Cyclone DDS only inside AgiBot's MuJoCo simulator (option B) | Nothing to install; on the robot, load its settings file |
| Sensors | 360° 2D LiDAR on `/scan` | 3D cloud (90° horizontal × 120° vertical) on the HAL topic → `pointcloud_to_laserscan` → `/scan` | One package, one node in the launch file |

<a id="s7"></a>

## 7. How the decisions fit together

**Direct answer.** The simulator follows from Humble:

- **Option A:** Gazebo **Fortress from apt**. It is the one official pairing with Humble, with ready-made packages, but it receives no more fixes.
- **Harmonic on Humble** is possible only by building the Gazebo bridge from source, against the project's "ready-made packages only" rule.
- **Option B** needs no Gazebo at all: AgiBot's simulator is MuJoCo, built for Humble.

The table below gives the three ways to get a simulator under Humble, with what each costs.

| Simulator under Humble | How it is installed | For | Cost |
|---|---|---|---|
| **Gazebo Fortress** | Ready-made apt packages (`ros-humble-ros-gz`), the official pairing | Option A | No more fixes since September 2026. Commands use `ign` instead of `gz`; plugin names use `ignition-gazebo-…` instead of `gz-sim-…` |
| Gazebo Harmonic | Build `ros_gz` from source; no official Humble package, and it clashes with the Fortress packages | Option A | Slower image build and extra code to maintain. Keeps today's world file and plugin names |
| MuJoCo (AgiBot's `aima-sim-app`) | Ready-made program in the SDK, plus Cyclone DDS | Option B | LiDAR and office to build; the program's code is not available |

**Recommendation.**

- Option A on Gazebo Fortress for the first slices.
- If a Fortress bug blocks a slice: log it in `learning_notes.md` and switch to Harmonic built from source. The X2 model and the adapter stay the same.

<a id="s8"></a>

## 8. From simulation to the real robot

<div class="ctx"><b>Context.</b> The goal is to run this project on the physical X2 Ultra. A plan that only works in simulation would hide the hard parts: where the code runs, how it joins the robot's network, where odometry comes from, and how to stay safe. This section checks each against the SDK and says how the simulation prepares for it.</div>

**Direct answer.** Yes, with four changes made in the plan:

1. **One set of nodes and launch files.** Only the bottom layer (Gazebo or the robot) is swapped.
2. **LiDAR odometry** (KISS-ICP) from slice X4, in simulation too, because the robot publishes no odometry.
3. **The nodes run on the robot's development computer (PC2)**, in our own arm64 container, because the SDK advises against reading the LiDAR from another computer.
4. **A rehearsal slice (X8)** tests the start-up, the safety stops and a topic check against fake AgiBot services, before the robot is touched.

Then the real-robot stage goes step by step, from read-only checks to measured arrivals.

**Is the simulation a digital twin?** No: it is a *software-in-the-loop* simulation. A digital twin copies the whole robot; this simulation copies the robot's **interfaces** and runs our software against them unchanged.

- **The same in simulation and on the robot: all of our code.** The top 4 layers of Fig. 1 (build, measuring nodes, mapping and navigation, the X2 layer) are the same files and the same launch file, `x2_interface.launch.py`. Both compile the same message definitions, `aimdk_msgs`, from the SDK.
- **Different: only the bottom layer**, the 2 things that stand below our code:
  1. what produces the LiDAR cloud: AgiBot's LiDAR driver on the robot; Gazebo's simulated LiDAR in simulation;
  2. what carries out the velocity command: AgiBot's walking controller (MC) on the robot; `mc_sim` and a velocity plugin in simulation.
- **The SDK is not the simulation tool.** It provides the message definitions and the topic names, used in both. Its only simulator is the MuJoCo one of option B.
- **Why the bottom layer cannot be the real one:** AgiBot's MC and LiDAR driver run only on the robot's computers and are not shipped as programs. The walking policy runs in MuJoCo (option B), but MuJoCo has no LiDAR or office set up yet.
- **What this costs:** in option A the robot glides, so the 2 walking effects of §2 (shaking scans, imprecise speeds) are missing until they are added on purpose.

**Where the code runs.** The X2 Ultra has three computers. The table below gives each, and whether our nodes may run there (SDK 1.3, 4.3, 4.4, 5.4.1).

| Computer | What it is | Our nodes? |
|---|---|---|
| PC1 · motion control (10.0.1.40) | Runs walking and balance | **Never**: the SDK forbids it ("strictly prohibited") |
| PC2 · development (10.0.1.41) | Jetson Orin NX, 8 ARM cores, 16 GB; has the LiDAR | **Yes, in the end.** Inside a container (required from SDK v1.2.0), using our own image: AgiBot's container would hide Nav2, because it puts the robot's own ROS over ours |
| Laptop, by Ethernet cable (10.0.1.2) | This computer | **Only for checks and recordings** (R0–R1): the LiDAR sends about 10 MB/s, the SDK advises against reading it from another computer, and a cable cannot follow a walking robot |

**What changes between simulation and the robot.** The table below lists each difference and the slice that prepares for it.

| | Simulation | Real robot | Prepared in |
|---|---|---|---|
| Moving | `mc_sim` → Gazebo | AgiBot's MC | X2 (same adapter) |
| Start-up | Fake start-up services (`SetMcInputSource`, `SetMcAction`, `McCommonState`) | The real services; the remote control always has priority | X8 |
| Odometry | KISS-ICP on the simulated cloud | KISS-ICP on the real cloud | X4 |
| Middleware | Fast DDS | Fast DDS with the robot's settings file and `ROS_DOMAIN_ID` | X0, X8 |
| Clock | Simulated time (`use_sim_time: true`) | Real time (`false`) | X8 (`robot.launch.py`) |
| Frame tree (TF) | Published by our `robot_state_publisher` | Maybe already published by the robot | X8 (can be switched off), checked in R0 |
| Processor | x86_64 | arm64 | X0, X8 (arm64 image) |
| Ground truth | Gazebo's exact position | Floor marks + tape measure | X8 (`arrival_runs.py --truth manual`) |
| Safety | Not needed | Low speeds; never backwards (nothing is seen behind); stop within 1 s | X6, X8 |

**The real-robot stage**, in order; each slice needs the one before it confirmed:

1. **R0 · Read-only check** from the laptop: what the robot really publishes (firmware version, rates, TF, odometry, other AgiBot apps). No commands.
2. **R1 · Real data, offline:** record the robot walking under the remote control; replay it on the laptop through our scan, odometry and SLAM.
3. **R2 · Deploy on PC2 and first motion:** start-up, teleop through the adapter at ≤ 0.2 m/s, stop and override tests.
4. **R3 · Map a real room**, checked with a tape.
5. **R4 · Navigate** to 3 goals.
6. **R5 · Measure** 5 arrivals with floor marks.

**What the SDK does not provide.** These must come from AgiBot or the lab, and the plan lists them:

- SSH credentials for PC2, from AgiBot's technical support;
- the robot's firmware version, since the SDK must match it;
- its `ROS_DOMAIN_ID`, the number that puts our nodes on the robot's network channel;
- a gantry to hold the robot during start-up;
- a clear room, with someone holding the remote control.

<a id="s9"></a>

## 9. Next steps

The slices are in [plan.md](plan.md), in the same format as the Part 2 plan: one slice at a time, each with a goal, the work, a "done when" test and what to leave out. The table below names them.

| Stage | Slices |
|---|---|
| 1 · Simulation, option A | X0 image (robot and sim targets) · X1 X2 model · X2 motion and adapter · X3 chest LiDAR · X4 LiDAR odometry · X5 mapping · X6 navigation · X7 precise arrival and obstacles · X8 real-robot rehearsal |
| 2 · Real robot | R0 read-only check · R1 real data offline · R2 deploy on PC2, first motion · R3 real map · R4 navigation · R5 real arrival errors |
| 3 · Option B in MuJoCo | Optional: only if robot access is delayed |

Where the SDK is integrated, step by step (plan.md §3):

- **X2:** `aimdk_msgs` is compiled into the workspace.
- **X3:** the HAL LiDAR topic and frame names are copied.
- **X8:** the start-up node calls the MC services, against fakes.
- **Stage 2:** the same calls, on the real robot.

<div class="answer">

**Complete answer.**

- **Walking policy:** a neural network (a multilayer perceptron) that turns what the robot feels (tilt, rotation, joint angles and speeds) and the requested speed into 29 joint targets, 50 times a second. With its controllers, start-up steps and safety limits it is the **walking AI**, learned by trial and error in simulation.
- **How the simulated X2 moves:** first **without** the policy, as a floating base in Gazebo (option A, 3.50 / 5). It has the real model, the real chest LiDAR (90° horizontal × 120° vertical) and the real speed limits, and moves through an adapter that publishes AgiBot's own `McLocomotionVelocity`.
- **Mapping and navigation:** keep **slam_toolbox and Nav2**.
  - They already work and are measured here, run the same in simulation and on the robot, and can be inspected.
  - AgiBot's SLAM and navigation publish only their interface: the programs run only on an activated robot and are not in AgiBot's simulator.
- **AgiBot interfaces:** only the **LiDAR cloud** (later its IMU), the **joint states**, and the **MC velocity, input-source, mode and status** interfaces, copied by name in simulation.
- **Measuring nodes:** unchanged. The true pose comes from Gazebo (on the robot: floor marks and a tape); `arrival_runs.py` computes the three errors.
- **Operating system:** **Ubuntu 22.04 + ROS 2 Humble** with **Gazebo Fortress**, knowing both are near or past end of life.
- **Real robot:**
  - LiDAR odometry (KISS-ICP) from the start;
  - Fast DDS, as on the robot;
  - start-up and safety stops rehearsed against fake AgiBot services;
  - the final nodes on PC2, in an arm64 container;
  - from a read-only check to measured arrivals, one step at a time.

</div>

## Sources

- AimDK X2 SDK v1.1.0, local copy:
  - `extra/mc-rl/README_en.md`: observation, action, gains, rates, training recipe, tested speed range.
  - `extra/x2_rl_deploy/README.md` and `x2_rl_deploy_mujoco/` (`start_sim.sh`, `configuration/.../simulator/default.yaml`, `libsensor_ray.so`): Humble, Cyclone DDS, simulator topics.
  - `topics_and_services`: the robot's topic and service list.
  - Docs 1.3 on-board computers, 2.1 start-up, 4.2.3 host PC mode, 4.3 network, 4.4 container development (podman, `/opt/ros` mount, Fast DDS profile), 5.4.1 LiDAR bandwidth note, 5.5.4 visualization.
  - `src/aimdk_msgs` (121 interface files, `package.xml`, CMake prebuilt fallback) and `src/py_examples` (`slam.py`, `navigation.py`, `get_map.py`, `relocate.py`, `mc_locomotion_velocity.py`, `set_mc_input_source.py`): what the SDK ships for SLAM, navigation and MC.
  - Interface docs (`docs/.../Interface/`): 5.1.1 mode switching, 5.1.2 locomotion, 5.1.3 MC input sources, MC status, joint control, 5.4.1 sensors, 5.5 perception, 5.5.2 SLAM, 5.5.3 navigation. Online: <https://x2-aimdk.agibot.com/en/latest/index.html>; the "optional component" notice checked on 2026-12-01 at <https://x2-aimdk.agibot.com/en/latest/Interface/perception/SLAM.html> and <https://x2-aimdk.agibot.com/en/latest/Interface/perception/navigation.html>
- Part 1 answers, `docs/part1-research/x2_part1_answers.pdf`: robot software, LiDAR model and pose, FAST-LIO2 recommendation.
- Part 2 stack decisions, `docs/part2-simulation/stack_decisions.md`, section 4: why Jazzy for the TurtleBot.
- This repository: `ground_truth.py`, `arrival_runs.py`, `go_to.py`, `launch/navigation.launch.py`, the arrival results.
- ROS 2 apt index for Ubuntu 22.04 (amd64, arm64), checked 2026-12-01: <http://packages.ros.org/ros2/ubuntu/dists/jammy/main/>
- KISS-ICP, LiDAR odometry with a ROS 2 wrapper: <https://github.com/PRBonn/kiss-icp>
- Gazebo, "Installing Gazebo with ROS": <https://gazebosim.org/docs/all/ros_installation>
- ros_gz README, ROS and Gazebo pairings: <https://github.com/gazebosim/ros_gz>
- Open Robotics forum, "Will Gazebo Harmonic ever be recommended for ROS 2 Humble?": <https://discourse.openrobotics.org/t/will-gazebo-harmonic-ever-be-recommended-for-ros2-humble/48820>
- Open Robotics forum, "Nav2 migrated to TwistStamped": <https://discourse.openrobotics.org/t/notice-nav2-migrated-to-twiststamped-to-replace-twist-for-cmd-vel-topics/40944>
- Claude (Anthropic): comparison, weighting, explanations, figures and this document.
