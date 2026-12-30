"""Run the standard Scout CAN driver with the ROSE TwistStamped bridge."""

from pathlib import Path
from shlex import quote

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _check_can(context):
    """Keep the SDK's async reader from starting on a disabled CAN interface."""
    port = LaunchConfiguration('port_name').perform(context)
    if not port or '/' in port or port in ('.', '..'):
        raise RuntimeError(f'Invalid CAN interface name: {port!r}')

    interface = Path('/sys/class/net') / port
    try:
        link_type = int((interface / 'type').read_text())
        flags = int((interface / 'flags').read_text(), 0)
    except OSError as error:
        raise RuntimeError(
            f'Cannot read CAN interface {port!r}. Check the USB-CAN adapter and port_name.'
        ) from error

    if link_type != 280:  # Linux ARPHRD_CAN
        raise RuntimeError(f'{port!r} is not a SocketCAN interface. Check port_name.')
    if not flags & 1:  # Linux IFF_UP
        raise RuntimeError(
            f'{port} is DOWN. For a 500 kbit/s Scout, run '
            f'"sudo ip link set {quote(port)} up type can bitrate 500000" and relaunch.')


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port_name', default_value='can0'),
        DeclareLaunchArgument('max_speed', default_value='0.10', description='m/s'),
        DeclareLaunchArgument('max_yaw', default_value='0.20', description='rad/s'),
        DeclareLaunchArgument('timeout', default_value='0.25', description='seconds'),
        OpaqueFunction(function=_check_can),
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
