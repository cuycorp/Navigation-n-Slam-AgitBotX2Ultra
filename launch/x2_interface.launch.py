"""X2: our side of the AgiBot interface. The same file runs in simulation and on the robot.

Starts:
  1. velocity_adapter: /cmd_vel (Twist) -> /aima/mc/locomotion/velocity (McLocomotionVelocity);
  2. X3: pointcloud_to_laserscan: the chest LiDAR's 3D cloud -> a 2D /scan for slam_toolbox and Nav2.
Later slices add here what is also needed on the robot (X8: mc_startup).

Usage:  ros2 launch /ws/launch/x2_interface.launch.py [use_sim_time:=true]
sim.launch.py includes it with use_sim_time:=true; robot.launch.py (X8) will use false.
"""
import math

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

LIDAR_TOPIC = '/aima/hal/sensor/lidar_chest_front/lidar_pointcloud'  # X3: the robot's HAL topic (SDK 5.4.1)


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time')
    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false',
                              description='true in simulation (Gazebo clock), false on the robot'),
        Node(
            package='x2_nav', executable='velocity_adapter', output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
        # 2. X3: flatten the chest cloud into /scan. Every point between 0.05 m (above the floor) and 1.80 m
        #    (above the head) is projected on the floor plane of base_footprint; the nearest per angle wins.
        #    Horizontal span = the LiDAR's horizontal field of view on the robot, ±45° (P-X20), in 0.625° steps.
        Node(
            package='pointcloud_to_laserscan', executable='pointcloud_to_laserscan_node', output='screen',
            remappings=[('cloud_in', LIDAR_TOPIC), ('scan', '/scan')],
            parameters=[{
                'use_sim_time': use_sim_time,
                'target_frame': 'base_footprint',
                'transform_tolerance': 0.05,
                'min_height': 0.05, 'max_height': 1.80,
                'angle_min': -math.radians(45), 'angle_max': math.radians(45),
                'angle_increment': math.radians(0.625),
                'scan_time': 0.1,
                'range_min': 0.1, 'range_max': 30.0,
                'use_inf': True,
            }],
        ),
    ])
