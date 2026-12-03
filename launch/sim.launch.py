"""X1: the AgiBot X2 Ultra standing in the TurtleBot3 House world (Gazebo Fortress, ROS 2 Humble).

Starts:
  1. the Gazebo server with our world, worlds/house.world (4 ms physics step);
  2. the Gazebo window, only with gui:=true;
  3. robot_state_publisher with the standing X2 model, models/x2_ultra/x2_ultra_sim.urdf
     (made by `make model`: all joints fixed at AgiBot's walking stance, so every frame goes to /tf_static);
  4. the spawner: puts the X2 at reception (the map origin on main), feet on the floor;
  5. the /clock bridge, so ROS nodes with use_sim_time follow Gazebo's clock;
  6. X2: mc_sim, standing in for AgiBot's motion controller, and the bridge of its output to Gazebo's
     VelocityControl (/model/x2_ultra/cmd_vel);
  7. X2: x2_interface.launch.py, our side of the AgiBot interface (velocity_adapter, X3: /scan), as on the robot;
  8. X3: the chest LiDAR bridge: Gazebo's cloud -> the robot's own topic, QoS and frame.

Usage (inside the container):  ros2 launch /ws/launch/sim.launch.py [gui:=false] [x_pose:=-2.0] [y_pose:=-0.8]
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
WORLD = os.path.join(REPO, 'worlds', 'house.world')
MODEL = os.path.join(REPO, 'models', 'x2_ultra', 'x2_ultra_sim.urdf')
LIDAR_TOPIC = '/aima/hal/sensor/lidar_chest_front/lidar_pointcloud'  # X3: the robot's HAL topic (SDK 5.4.1)


def generate_launch_description():
    if not os.path.isfile(MODEL):
        raise RuntimeError(f'{MODEL} not found: run "make model" first')
    with open(MODEL) as f:
        robot_description = f.read()
    gz_sim_launch = os.path.join(get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')

    gui = LaunchConfiguration('gui')
    x_pose = LaunchConfiguration('x_pose')
    y_pose = LaunchConfiguration('y_pose')

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true', description='Open the Gazebo window (true/false)'),
        # Spawn pose: reception, 0.3 m south of main's spawn (-2.0, -0.5). At -0.5 the X2's arms were
        # 0.25 m from Wall_108 and the robot drifted; at -0.8 it has 0.55 m clearance and stays still (P-X15).
        DeclareLaunchArgument('x_pose', default_value='-2.0', description='Robot spawn x in the world'),
        DeclareLaunchArgument('y_pose', default_value='-0.8', description='Robot spawn y in the world'),

        # Lets Fortress find model://turtlebot3_house in models/.
        AppendEnvironmentVariable('IGN_GAZEBO_RESOURCE_PATH', os.path.join(REPO, 'models')),

        # 1. Gazebo server: physics, running our world (-r: start unpaused; -s: no window).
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
        # 3. The robot's frames (all fixed: /tf_static) and /robot_description for the spawner and RViz.
        Node(
            package='robot_state_publisher', executable='robot_state_publisher', output='screen',
            parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        ),
        # 4. Spawn the X2 from /robot_description. base_footprint is on the soles: drop it from 1 cm.
        Node(
            package='ros_gz_sim', executable='create', output='screen',
            arguments=['-world', 'default', '-topic', 'robot_description', '-name', 'x2_ultra',
                       '-x', x_pose, '-y', y_pose, '-z', '0.01'],
        ),
        # 5. Gazebo's clock -> /clock (Fortress message names: ignition.msgs).
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', output='screen',
            arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'],
        ),
        # 6. X2: the motion controller's stand-in, and its velocity output -> Gazebo (']' = ROS to Gazebo only).
        Node(
            package='x2_nav', executable='mc_sim', output='screen',
            parameters=[{'use_sim_time': True}],
        ),
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', name='velocity_bridge', output='screen',
            arguments=['/model/x2_ultra/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist'],
        ),
        # 8. X3: chest LiDAR cloud, on the topic, QoS and frame the robot's HAL uses (SDK 5.4.1):
        #    RELIABLE + TRANSIENT_LOCAL, frame lidar_chest_front (set in the model), 10 Hz.
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', name='lidar_bridge', output='screen',
            arguments=['/lidar_chest_front/points@sensor_msgs/msg/PointCloud2[ignition.msgs.PointCloudPacked',
                       '--ros-args', '-r', f'/lidar_chest_front/points:={LIDAR_TOPIC}',
                       '-p', f'qos_overrides.{LIDAR_TOPIC}.publisher.reliability:=reliable',
                       '-p', f'qos_overrides.{LIDAR_TOPIC}.publisher.durability:=transient_local'],
            parameters=[{'use_sim_time': True}],
        ),
        # 7. X2: our nodes, the same launch file as on the robot.
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(REPO, 'launch', 'x2_interface.launch.py')),
            launch_arguments={'use_sim_time': 'true'}.items(),
        ),
    ])
