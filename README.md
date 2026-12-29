# scout_ros2

Run a Scout, Scout Mini, or Scout Mini Omni from ROS 2 Jazzy over SocketCAN.
The driver detects AGX V1 or V2 automatically. Choose the launch file that matches the chassis.
For the ROSE COM keyboard or waypoint navigation on a standard Scout, build the
updated checkout, complete steps 2–3, then use [ROSE control](#rose-control).

For a Scout host running Humble, follow the [Jazzy Docker guide](docker/README.md).
It includes the SDK and keeps the container's build outputs separate from the host workspace.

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

## ROSE control

The dedicated launch starts **one** standard Scout driver and a velocity bridge.
Stop the previous driver first. Keep the emergency stop accessible, clear the
area and verify the chassis stops independently if the bridge or driver fails.
Synchronize both computers' clocks. Use the same ROS domain in every terminal.
The examples use the ROSE default of 1.

On Scout, after building this checkout as in step 1, check for unexpected
publishers on both command topics before launching.

```bash
source ~/scout_ros2/install/setup.bash
export ROS_DOMAIN_ID=1
ros2 topic info /cmd_vel --verbose
ros2 topic info /scout/cmd_vel --verbose
ros2 launch scout_base scout_rose.launch.py
```

The bridge accepts `geometry_msgs/msg/TwistStamped` on `/cmd_vel` with
`frame_id=vehicle` and increasing timestamps. It forwards only `linear.x` and
`angular.z` at 50 Hz as `geometry_msgs/msg/Twist` on `/scout/cmd_vel`.
Only the CAN driver's subscription is remapped. The launch defaults are
`port_name:=can0 max_speed:=0.10 max_yaw:=0.20 timeout:=0.25` (m/s, rad/s, s).

On COM, check that the bridge appears as a subscriber before starting the keyboard.
Use the Scout's current IP.

```bash
cd ~/ROSE-System/rose_navigation/autonomy_stack
export ROS_DOMAIN_ID=1 SCOUT_IP=192.168.0.79
./jetson/docker.sh scout-keyboard --check
# After checking the subscriber, exit the monitor with Ctrl+C.
./jetson/docker.sh scout-keyboard --drive
```

Confirm the Scout logs `Receiving /cmd_vel -> /scout/cmd_vel` while the keyboard
is idle. Verify zero speed in `/odom` and check `/scout_status` as in step 5.
Press **F** to arm, hold **W/S** to drive or **A/D** to turn.
**Space** stops and disarms. Confirm the stop before quitting with **Q**.
For waypoint control, quit the keyboard first and use
`robot:=scout mode:=cmd_vel receiver:=false` on COM. Only the bridge should
publish to `/scout/cmd_vel`. Direct publishers bypass its checks.

The bridge sends zero if it detects missing or multiple input publishers,
an invalid command, a timestamp over 0.10 s ahead, or a command age or
reception gap reaching the timeout. A nonzero `std_msgs/msg/Int8` on `/stop`
locks the bridge until it receives 0. At startup and after an interruption,
the bridge requires a fresh zero command before it accepts motion.
This software timeout only operates while the bridge is running.

## ROS 2 topics (original launch files)

| Topic | Message type | Purpose |
| --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | Velocity input. Use `linear.x` in m/s and `angular.z` in rad/s. |
| `/scout_status` | `scout_msgs/msg/ScoutStatus` | Battery, motor feedback, control mode and errors |
| `/odom` | `nav_msgs/msg/Odometry` | Estimated pose and velocity |
