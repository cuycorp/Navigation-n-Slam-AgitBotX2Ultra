# Each README step is a make target. `make help` lists them.
DC := docker compose
# X0: ROS 2 release and image names. sim = this laptop (compose service dev); robot = the X2's PC2 (no simulator).
DISTRO      := humble
SIM_IMAGE   := x2nav:$(DISTRO)
ROBOT_IMAGE := x2nav:$(DISTRO)-robot
# X1: AgiBot's open-source X2 URDF (Mulan PSL v2), pinned commit; v1.3.0 = robots with the "X2 Ultra" nameplate.
URDF_REPO   := AgibotTech/agibot_x2_urdf
URDF_COMMIT := 575cc6b988f976c23550e0db85aa1e5475d3652d
URDF_DIR    := models/agibot_x2_urdf
# A literal comma, for commands passed through $(call ROS,...), which splits its arguments on commas.
comma := ,

# Host IDs passed to Docker: files stay yours; the GPU is reachable without root.
export USER_UID   := $(shell id -u)
export USER_GID   := $(shell id -g)
export VIDEO_GID  := $(or $(shell getent group video  | cut -d: -f3),44)
# No "render" group (older systems): fall back to your own group, so the two entries never clash.
export RENDER_GID := $(or $(shell getent group render | cut -d: -f3),$(USER_GID))

# Gazebo window on (1) or off (0): make sim GUI=0
GUI ?= 1
# Robot spawn position in the world. Default: reception, 0.3 m south of main's spawn (-2.0, -0.5):
# there the X2's arms were 0.25 m from Wall_108 and it drifted; here it has 0.55 m clearance (P-X15).
# For the square test use an open spot: make sim X=2.0 Y=-2.0 (1.7 m clear all around, measured).
X ?= -2.0
Y ?= -0.8

# Simulation processes that can outlive a closed terminal. The [x] brackets stop pkill from
# matching its own command line.
SIM_PROCS := [r]os2 launch|[i]gn gazebo|[g]z sim|[c]reate -world|[p]arameter_bridge|[r]obot_state_publisher|[r]viz2|[s]quare_driver|[a]sync_slam_toolbox_node|[a]uto_map|[m]ap_server|[a]mcl|[p]lanner_server|[c]ontroller_server|[b]ehavior_server|[b]t_navigator|[v]elocity_smoother|[l]ifecycle_manager|[g]o_to|[g]round_truth|[a]rrival_runs|[v]elocity_adapter|[m]c_sim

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
# X3: test box position, in the world: 1.5 m ahead and 0.4 m to the left of the spawn point
BX = $(shell awk 'BEGIN{print $(X) + 1.5}')
BY = $(shell awk 'BEGIN{print $(Y) + 0.4}')
OBS_X = $(shell awk 'BEGIN{print $(OX) + ($(X))}')
OBS_Y = $(shell awk 'BEGIN{print $(OY) + ($(Y))}')

# Run a command inside the container, with ROS 2 and our workspace (once built) sourced.
ROS = $(DC) exec dev bash -c 'source /opt/ros/$(DISTRO)/setup.bash; \
      [ -f install/setup.bash ] && source install/setup.bash; $(1)'

.PHONY: help build build-robot arm64-setup build-arm64 up down clean log stop shell versions model pose rtf sim teleop rviz ws square mapping auto-map save-map nav go runs obstacle block-door clear-obstacle
help:      ## list the targets
	@grep -E '^[a-z0-9-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'
build:     ## X0: build the laptop image (sim target: robot + Gazebo Fortress, RViz, teleop) and print its size
	$(DC) build
	docker images $(SIM_IMAGE)
build-robot: ## X0: build the robot image (no simulator) for this laptop's processor and print its size
	docker build --target robot -f docker/Dockerfile -t $(ROBOT_IMAGE) \
	  --build-arg USER_UID=$(USER_UID) --build-arg USER_GID=$(USER_GID) .
	docker images $(ROBOT_IMAGE)
arm64-setup: ## X0: once per boot, let Docker run arm64 programs through QEMU emulation (needed by build-arm64)
	docker run --privileged --rm tonistiigi/binfmt:qemu-v9.2.2 --install arm64
build-arm64: ## X0: build the robot image for the X2's PC2 (arm64), emulated, and print its platform and size (slow)
	docker buildx build --platform linux/arm64 --target robot -f docker/Dockerfile -t $(ROBOT_IMAGE)-arm64 --load .
	docker image inspect $(ROBOT_IMAGE)-arm64 --format 'arm64 image: {{.Os}}/{{.Architecture}}, {{.Size}} bytes'
up:        ## start the container and allow its windows on your screen
	xhost +local:docker
	$(DC) up -d
down:      ## stop the container
	$(DC) down
clean:     ## remove the container and the images built here (next start needs make build)
	$(DC) down --rmi local
	-docker image rm $(ROBOT_IMAGE) $(ROBOT_IMAGE)-arm64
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
versions:  ## X0: print the exact versions for the README: host, Ubuntu, ROS 2, middleware, Gazebo, main packages
	@echo "Host: $$(lsb_release -ds) · $$(docker --version)"
	@$(call ROS,. /etc/os-release; echo "Container: $$PRETTY_NAME · ROS 2 $$ROS_DISTRO"; \
	  echo "Middleware: $${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp (Humble default)}"; \
	  echo "Simulator: Gazebo Fortress $$(ign gazebo --versions 2>/dev/null | head -1)"; \
	  dpkg-query -W ros-$(DISTRO)-ros-gz-sim ros-$(DISTRO)-slam-toolbox ros-$(DISTRO)-nav2-amcl \
	    ros-$(DISTRO)-pointcloud-to-laserscan ros-$(DISTRO)-rmw-fastrtps-cpp)
model:     ## X1: download AgiBot's X2 URDF v1.3.0 (pinned, 112 MB of meshes) and generate the standing model
	@if [ ! -f $(URDF_DIR)/X2_URDF-v1.3.0/x2_ultra.urdf ]; then \
	  echo "Downloading $(URDF_REPO) at $(URDF_COMMIT) ..."; mkdir -p $(URDF_DIR) && \
	  curl -sSfL https://codeload.github.com/$(URDF_REPO)/tar.gz/$(URDF_COMMIT) | tar -xz -C $(URDF_DIR) \
	    --strip-components=1 agibot_x2_urdf-$(URDF_COMMIT)/X2_URDF-v1.3.0 agibot_x2_urdf-$(URDF_COMMIT)/LICENSE; \
	else echo "$(URDF_DIR) already downloaded"; fi
	$(call ROS,python3 models/make_x2_model.py)
pose:      ## X1: print the X2's true pose in Gazebo (make sim must be running); twice, 60 s apart, to check drift
	$(call ROS,ign model -m x2_ultra -p | tail -n 7)
rtf:       ## X1: print the simulation's real-time factor, averaged over 10 s (make sim must be running)
	$(call ROS,timeout 10 ign topic -e -t /stats | grep real_time_factor | \
	  awk "{s+=\$$2; n++} END {if (n) printf \"real-time factor: %.2f (mean of %d samples)\n\"$(comma) s/n$(comma) n}")
sim: stop  ## X1: the X2 Ultra standing in the House world (Gazebo Fortress). GUI=0: no window; X= Y=: spawn position
	$(call ROS,ros2 launch /ws/launch/sim.launch.py gui:=$(GUI) x_pose:=$(X) y_pose:=$(Y))
teleop:    ## X2: drive the X2 with the keyboard (Twist on /cmd_vel; Shift+J/L: sideways)
	$(call ROS,ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args \
	  -p speed:=0.3 -p turn:=0.5 -p use_sim_time:=true)
lidar-info: ## X3: show the LiDAR cloud's publisher and its QoS (make sim must be running)
	$(call ROS,ros2 topic info -v /aima/hal/sensor/lidar_chest_front/lidar_pointcloud | grep -E "Node name|Reliability|Durability|count")
box:       ## X3: put a 0.3 m box 1.5 m ahead and 0.4 m left of the spawn point (BX= BY= to move it); make sim must be running
	$(call ROS,ros2 run ros_gz_sim create -world default -file /ws/config/obstacle_box.sdf -name box -x $(BX) -y $(BY) -z 0.25)
box-clear: ## X3: remove the test box
	$(call ROS,ign service -s /world/default/remove --reqtype ignition.msgs.Entity --reptype ignition.msgs.Boolean --timeout 3000 --req "name: \"box\" type: MODEL")
mc-echo:   ## X2: show the commands the adapter sends to AgiBot's motion controller (make sim must be running)
	$(call ROS,ros2 topic echo --qos-reliability best_effort /aima/mc/locomotion/velocity)
rviz:      ## X3: RViz with the X2 model, its frames, the LiDAR cloud and /scan (fixed frame base_footprint)
	$(call ROS,rviz2 -d /ws/config/view.rviz --ros-args -p use_sim_time:=true)
ws:        ## X2: build our ROS 2 packages (src/x2_nav, src/aimdk_msgs) with colcon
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
