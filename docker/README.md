# Scout on ROS 2 Jazzy with Docker

Run these commands on the Scout host from the repository root. Use Linux with
Docker Engine and Docker Compose v2 or later. The image includes ROS 2 Jazzy,
Cyclone DDS and a pinned build of `ugv_sdk`. Host ROS setup scripts are unnecessary.

## Build and test

Run as the user who owns the checkout. The build script matches the container
user's UID and GID to this account. The first image build needs internet access.

```bash
cd ~/scout_ros2
./docker/build.sh
./docker/run.sh test
./docker/run.sh shell
```

The test runs with networking disabled. It checks the launch arguments and
runs the bridge test. The shell starts in `~/scout_ros2` with Jazzy and the
built packages sourced. Type `exit` to close this shell before starting the driver.

## Mounts and rebuilds

| Host or Docker volume | Container path | Access |
| --- | --- | --- |
| Repository root (parent of `docker/`) | `/home/scout/scout_ros2` | Read/write bind mount |
| `jazzy-build` | `~/scout_ros2/build` | Read/write volume |
| `jazzy-install` | `~/scout_ros2/install` | Read/write volume |
| `jazzy-log` | `~/scout_ros2/log` | Read/write volume |

The container user is `scout` and its home is `/home/scout`. Source edits are
shared in both directions. The nested volumes keep the host's existing build
outputs hidden and persist across container restarts. After changing package
sources, stop the driver, run `./docker/run.sh compile` and open a fresh shell
or restart the driver. Re-run `./docker/build.sh` after changing the image or entrypoint.

## Run the standard Scout with ROSE

The runtime container shares the host network for ROS discovery and SocketCAN.
It uses `rmw_cyclonedds_cpp` and inherits `ROS_DOMAIN_ID` with a default of `1`.
Use the same domain on COM and the sensor host. Stop any existing native Scout
driver and bridge first.

Configure CAN on the host using [the CAN instructions](../README.md#3-check-the-can-connection).
The following check prints the interface status and listens for five frames
for up to five seconds. It does not transmit CAN commands.

```bash
cd ~/scout_ros2
export ROS_DOMAIN_ID=1
./docker/run.sh check can0
./docker/run.sh shell -c 'ros2 topic info /cmd_vel --verbose; ros2 topic info /scout/cmd_vel --verbose'
```

Start the driver only after confirming that CAN frames arrive, the area is clear,
the emergency stop is accessible and there are no unexpected publishers.
The driver enables commanded mode on connection. Run in the foreground.

```bash
./docker/run.sh launch port_name:=can0
```

This starts `scout_rose.launch.py` with the standard Scout driver and the
`/cmd_vel` (TwistStamped) to `/scout/cmd_vel` (Twist) bridge.
Use Ctrl+C in the launch terminal to shut them down.

For the differential-drive **Scout Mini with AGX_V2** in the ROSE setup,
the bridge defaults to 0.20 rad/s. To pass planner turns up to the Mini's
[0x111 command limit, Table 3.4](https://new.agilex.ai/raw/upload/20230718/SCOUT%20MINI%E7%94%A8%E6%88%B7%E6%89%8B%E5%86%8C20230718_74957.pdf#page=12),
use the following launch line in place of the one above. The linear limit stays
at 0.10 m/s. Verify the model and protocol before using this higher limit.

```bash
./docker/run.sh launch max_yaw:=2.523
# From a second terminal on the Scout
./docker/run.sh shell -c 'ros2 param get /scout_cmd_vel_bridge max_yaw'
```

In a second terminal, `./docker/run.sh shell` opens another shell in the
running container. Check feedback before issuing any velocity commands.

```bash
cd ~/scout_ros2
./docker/run.sh shell
ros2 topic echo /scout_status --once
ros2 topic echo /odom --once
```
