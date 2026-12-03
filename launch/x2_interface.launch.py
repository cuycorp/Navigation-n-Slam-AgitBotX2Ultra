"""X2: our side of the AgiBot interface. The same file runs in simulation and on the robot.

Starts:
  1. velocity_adapter: /cmd_vel (Twist) -> /aima/mc/locomotion/velocity (McLocomotionVelocity).
Later slices add here what is also needed on the robot (X8: mc_startup).

Usage:  ros2 launch /ws/launch/x2_interface.launch.py [use_sim_time:=true]
sim.launch.py includes it with use_sim_time:=true; robot.launch.py (X8) will use false.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time')
    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false',
                              description='true in simulation (Gazebo clock), false on the robot'),
        Node(
            package='x2_nav', executable='velocity_adapter', output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
