# scout_ros2

Run a Scout, Scout Mini, or Scout Mini Omni from ROS 2 Jazzy over SocketCAN.
The driver detects AGX V1 or V2 automatically. Choose the launch file that matches the chassis.

## 1. Build the driver

This guide assumes ROS 2 Jazzy is installed and [ugv_sdk](https://github.com/agilexrobotics/ugv_sdk) is built for Jazzy in `~/ros2_ws`.
If this checkout is already built for Jazzy, skip to step 2.

```bash
sudo apt update
sudo apt install can-utils ros-jazzy-teleop-twist-keyboard
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
cd ~/scout_ros2
colcon build --cmake-args -DBUILD_TESTING=OFF
```

## 2. Select this workspace

Run these commands in **each new terminal** before using ROS 2.

```bash
source ~/scout_ros2/install/setup.bash
ros2 pkg prefix scout_base
```

The path should end in `/scout_ros2/install/scout_base`. If it points to another workspace, source this checkout last.

## 3. Check the CAN connection

Power on the robot and connect the USB-CAN adapter. Check the interface first.

```bash
ip -details -statistics link show can0
```

If `can0` is down and the robot uses 500 kbit/s, bring it up.

```bash
sudo ip link set can0 up type can bitrate 500000
```

Check for incoming frames. The command exits after five frames or five seconds.

```bash
timeout 5s candump -n 5 can0
```

If no frames appear, check the robot power, cable, interface name and bitrate before continuing.

## 4. Start the base driver in terminal 1

The driver enables commanded mode when it connects. Clear the area, keep the emergency stop within reach and check for other velocity publishers before starting.

```bash
ros2 topic info /cmd_vel --verbose
```

An unknown topic is expected if no nodes use it yet. Stop any unexpected publishers before continuing.

Run **one** command for your model. Leave the driver running.

| Model | Command |
| --- | --- |
| Scout / Scout 2.0 | `ros2 launch scout_base scout_base.launch.py` |
| Scout Mini | `ros2 launch scout_base scout_mini_base.launch.py` |
| Scout Mini Omni | `ros2 launch scout_base scout_mini_omni_base.launch.py` |

The default interface is `can0`. Append `port_name:=can1` if your adapter uses `can1` and use that name throughout step 3.

## 5. Verify feedback in terminal 2

```bash
ros2 topic echo /scout_status --once
ros2 topic echo /odom --once
```

Check the battery voltage, control mode and error code in `/scout_status`. Confirm that odometry arrives and the robot is stationary before sending velocity commands.

## 6. Drive with the keyboard in terminal 2

Start at 0.1 m/s and 0.2 rad/s. Keep the keyboard terminal focused.

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.1 -p turn:=0.2
```

| Key | Action |
| --- | --- |
| `i` | Move forward |
| `,` | Reverse |
| `j` / `l` | Turn left / right |
| `k` | Stop |

**Press `k` to stop.** Releasing a key does not send a stop command. Confirm the robot has stopped, then press Ctrl+C in the keyboard terminal followed by Ctrl+C in the driver terminal.

## ROS 2 topics

| Topic | Message type | Purpose |
| --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Velocity input. Use `linear.x` in m/s and `angular.z` in rad/s. |
| `/scout_status` | `scout_msgs/msg/ScoutStatus` | Battery, motor feedback, control mode and errors |
| `/odom` | `nav_msgs/msg/Odometry` | Estimated pose and velocity |
