"""Run the standard Scout CAN driver with the ROSE TwistStamped bridge."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port_name', default_value='can0'),
        DeclareLaunchArgument('max_speed', default_value='0.10', description='m/s'),
        DeclareLaunchArgument('max_yaw', default_value='0.20', description='rad/s'),
        DeclareLaunchArgument('timeout', default_value='0.25', description='seconds'),
        Node(
            package='scout_base',
            executable='scout_cmd_vel_bridge',
            parameters=[{key: LaunchConfiguration(key)
                         for key in ('max_speed', 'max_yaw', 'timeout')}],
            output='screen',
            on_exit=Shutdown(reason='Scout bridge exited'),
        ),
        Node(
            package='scout_base',
            executable='scout_base_node',
            parameters=[{'port_name': LaunchConfiguration('port_name')}],
            remappings=[('/cmd_vel', '/scout/cmd_vel')],
            output='screen',
            on_exit=Shutdown(reason='Scout driver exited'),
        ),
    ])
