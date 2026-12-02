# X2 Ultra extension (branch X2Ultra), slice X0: one Dockerfile, two targets.
#   robot: what will run on the X2's development computer (PC2, arm64) and under the simulation:
#          ROS 2 Humble (the robot's release), Nav2, slam_toolbox, pointcloud_to_laserscan. No simulator, no GUI.
#   sim:   robot + Gazebo Fortress (Humble's official pairing), teleop and RViz, for this laptop.
# Middleware: Humble's default, Fast DDS, as on the robot (P-X05). Nothing to install.
# ros-base already includes robot_state_publisher, TF and rosbag2.

# ---------- robot ----------
FROM ros:humble-ros-base AS robot
ENV DEBIAN_FRONTEND=noninteractive

# X5: build the map (slam_toolbox) and save it to disk (map_saver_cli, from nav2_map_server).
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-slam-toolbox \
      ros-humble-nav2-map-server \
    && rm -rf /var/lib/apt/lists/*

# X6: navigate on the saved map. Only the Nav2 servers our launch files start, as on main
# (the navigation2 + nav2_bringup metapackages pull in hundreds of MB we don't use).
# X6-X7: nav2_simple_commander gives BasicNavigator to go_to.py and arrival_runs.py.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-nav2-amcl \
      ros-humble-nav2-planner \
      ros-humble-nav2-navfn-planner \
      ros-humble-nav2-controller \
      ros-humble-nav2-regulated-pure-pursuit-controller \
      ros-humble-nav2-bt-navigator \
      ros-humble-nav2-behaviors \
      ros-humble-nav2-velocity-smoother \
      ros-humble-nav2-lifecycle-manager \
      ros-humble-nav2-simple-commander \
    && rm -rf /var/lib/apt/lists/*

# X3: turn the X2's 3D chest LiDAR cloud into the 2D /scan that slam_toolbox and AMCL read.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-pointcloud-to-laserscan \
    && rm -rf /var/lib/apt/lists/*

# Run as the host user, so files written into the repo (maps, results, build) aren't owned by root.
# Unlike the Ubuntu 24.04 base on main, the 22.04 base has no "ubuntu" user: create it with your real IDs.
ARG USER_UID=1000
ARG USER_GID=1000
RUN groupadd -g "$USER_GID" ubuntu \
 && useradd -m -u "$USER_UID" -g "$USER_GID" -s /bin/bash ubuntu \
 && echo 'source /opt/ros/humble/setup.bash' >> /home/ubuntu/.bashrc \
 && echo '[ -f /ws/install/setup.bash ] && source /ws/install/setup.bash' >> /home/ubuntu/.bashrc
USER ubuntu
WORKDIR /ws

# ---------- sim ----------
FROM robot AS sim
USER root

# X0-X1: Gazebo Fortress and its ROS bridge. ros_gz is the official Humble + Fortress pairing (decisions §7).
# libgl1-mesa-dri: GPU driver (Intel/AMD) so Gazebo renders through /dev/dri.
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-ros-gz \
      libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

# X1-X2: see the robot's frames and sensors (RViz2) and drive it by keyboard (teleop_twist_keyboard).
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-humble-rviz2 \
      ros-humble-teleop-twist-keyboard \
    && rm -rf /var/lib/apt/lists/*

USER ubuntu
WORKDIR /ws
