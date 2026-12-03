# Resources

SDK version used: **AimDK X2 v1.1.0**. This is still the latest version in the [changelog](https://x2-aimdk.agibot.com/en/latest/changelog.html), checked on 2026-11-07.

## From the assignment

These are the resources listed on page 3 of the [homework brief](Technical_homework_Navigation_SLAM_internship.pdf). The brief names them without links, so each link below points to the matching page of the AimDK X2 docs. Every link was checked and loads.

| Resource | Docs section | Used for |
|---|---|---|
| [Documentation home](https://x2-aimdk.agibot.com/en/latest/index.html) | – | Entry point |
| [Operation guide](https://x2-aimdk.agibot.com/en/latest/operation_guide/index.html) | 2 | Start-up, app, remote controller, shutdown |
| [Sensor overview](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/sensor_fov.html) | 1.6 | Part 1 Q1: sensors, field of view, range |
| [Coordinate system, URDF and calibration](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/coordinate_system.html) | 1.8 | Part 1 Q2: frame tree |
| [Get the SDK](https://x2-aimdk.agibot.com/en/latest/get_sdk/index.html) | 3 | SDK download |
| [Sensor interfaces (LiDAR, IMU)](https://x2-aimdk.agibot.com/en/latest/Interface/hal/sensor.html) | 5.4.1 | Part 1 Q3: sensor topics |
| [Locomotion control](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/locomotion.html) | 5.1.2 | Part 1 Q3: walking command |
| [SLAM module (optional)](https://x2-aimdk.agibot.com/en/latest/Interface/perception/SLAM.html) | 5.5.2 | Part 1 Q4: the vendor SLAM module |
| [Navigation module (optional)](https://x2-aimdk.agibot.com/en/latest/Interface/perception/navigation.html) | 5.5.3 | Part 1 Q4: the vendor navigation module |
| [Data visualization (RViz, Foxglove)](https://x2-aimdk.agibot.com/en/latest/Interface/perception/visualization.html) | 5.5.4 | Viewing robot data |
| [Changelog](https://x2-aimdk.agibot.com/en/latest/changelog.html) | – | Checking the latest SDK version |

## Other AimDK pages used in Part 1

| Resource | Docs section | Used for |
|---|---|---|
| [Quick start: prerequisites](https://x2-aimdk.agibot.com/en/latest/quick_start/prerequisites.html) | 4.1 | Terms and safety rules |
| [Develop in a container](https://x2-aimdk.agibot.com/en/latest/quick_start/container_dev.html) | 4.4 | Container requirement from v1.2.0 |
| [On-board computer](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/onboard_computer.html) | 1.3 | PC1, PC2 and PC3 roles |
| [Robot specifications](https://x2-aimdk.agibot.com/en/latest/about_agibot_X2/robot_specifications.html) | 1.2 | Hardware |
| [Motion mode switching](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/modeswitch.html) | 5.1.1 | `SetMcAction` |
| [MC control signal configuration](https://x2-aimdk.agibot.com/en/latest/Interface/control_mod/MC_control.html) | 5.1.3 | `SetMcInputSource` |
| [Python examples](https://x2-aimdk.agibot.com/en/latest/example/Python.html) | 6.1 | Example code for each interface |
| [X2 Sim + MC deployment (MuJoCo)](https://x2-aimdk.agibot.com/en/latest/sim_contents.html) | – | AgiBot's own X2 simulator |
| [Official X2 URDF / MuJoCo model](https://github.com/AgibotTech/agibot_x2_urdf) | – | Link names, sensor mounting poses |
| [RoboSense E1R specifications](https://openelab.com/products/robosense-e1r-solid-state-lidar) | – | LiDAR field of view and range |
| [Orbbec Gemini 335 specifications](https://orbbec.com/products/stereo-vision-camera/gemini-335) | – | RGB-D field of view and range |

## Other sources (from the learning notes)

These come from the learning notes. Their titles haven't been noted yet.

- https://www.youtube.com/watch?v=sJYlJlIEBpg
- https://www.youtube.com/watch?v=7TVWlADXwRw
- https://www.youtube.com/watch?v=Iyx646JGJJs
- https://agirobot.feishu.cn/wiki/BRInwKudcif4yHky08Xc3NnSn2e

## Still to add (Part 2)

The brief says that finding the ROS 2, SLAM and Nav2 documentation is part of the exercise. Add those links here as you use them.

## Part 2, Q2 (mapping)

| Resource | Used for |
|---|---|
| [slam_toolbox README and parameters](https://github.com/SteveMacenski/slam_toolbox) (Jazzy, 2.8.5) | `config/slam.yaml`, `min_pass_through`, map serialization |
| [Nav2 map_server / map_saver](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/map_server/configuring_map_server/) | `make save-map` |
| [Nav2 NavFn planner parameters](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/planners_plugins/configuring_navfn/) | `allow_unknown`: unknown cells and planning (for Q3) |
| [ROBOTIS e-Manual, TurtleBot3 SLAM](https://emanual.robotis.com/docs/en/platform/turtlebot3/slam/) | Driving advice for mapping |
| [turtlebot3_simulations](https://github.com/ROBOTIS-GIT/turtlebot3_simulations) (jazzy), `turtlebot3_house/model.sdf` | True walls used as ground truth |
| [MathWorks, Build map from 2D lidar scans using SLAM](https://www.mathworks.com/help/lidar/ug/build-map-from-2d-lidar-scans-using-slam.html) | Bad matches in repetitive spaces |
| [Marp Core docs: size directive, theme `@size`](https://github.com/marp-team/marp-core/blob/main/docs/theme-authoring.md) | A4 page size for the report |
| Claude (Anthropic) | Route options, measurement scripts, error analysis |

## Part 2, Q3 (navigation)

| Resource | Used for |
|---|---|
| [Nav2 navigation concepts](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/) | Role of each server |
| [AMCL](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/) | `set_initial_pose`, `laser_max_range` |
| [Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/) | Controller parameters, look-ahead (P-016) |
| [BT navigator](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_bt_navigator/) | Behaviour tree, `NavigateToPose` |
| [Velocity smoother](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_velocity_smoother/) | Speed and acceleration limits |
| [Costmap 2D](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/) | Global and local costmaps, cost values |
| [Inflation layer](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/inflation/) | Inflation and inscribed zones (RViz colours) |
| [Lifecycle manager](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_lifecycle_manager/) | Starting the servers without nav2_bringup |
| [Simple Commander API](https://docs.nav2.org/jazzy/configuration_and_development/simple_commander_api/simple_commander_api/) | `BasicNavigator` in `go_to.py` |
| [nav2_params.yaml, Nav2 1.3.13](https://github.com/ros-navigation/navigation2/blob/1.3.13/nav2_bringup/params/nav2_params.yaml) | Starting point of `config/nav2.yaml` |
| Claude (Anthropic) | Component explanations, debugging of P-016 and P-017 |

## Part 2, Q4 (precise arrival)

| Resource | Used for |
|---|---|
| [Simple goal checker](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/controller_server/controller_server_plugins/simple_goal_checker/) | `xy_goal_tolerance`, `yaw_goal_tolerance`, `stateful` |
| [Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/) | Slow approach, `rotate_to_heading_angular_vel` |
| [Velocity smoother](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_velocity_smoother/) | Braking limits behind the yaw overshoot (P-019) |
| [AMCL](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/) | `update_min_d`, `update_min_a` |
| [ros_gz_bridge (jazzy)](https://github.com/gazebosim/ros_gz/tree/jazzy/ros_gz_bridge) | Bridging Gazebo's true poses (`Pose_V` → `TFMessage`) |
| Claude (Anthropic) | Measurement scripts, tuning analysis |

## Part 2, Q5 (unexpected obstacle)

| Resource | Used for |
|---|---|
| [Costmap 2D, obstacle layer](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_plugins/obstacle/) | How scans mark obstacles, `obstacle_max_range` |
| [Behaviour server](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_behavior_server/) | Spin, back up, wait |
| [ros_gz_sim (jazzy)](https://github.com/gazebosim/ros_gz/tree/jazzy/ros_gz_sim) | `create` to spawn the box |
| Claude (Anthropic) | Test scripts and analysis |
