#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash

if [[ ${1:-} == compile ]]; then
    shift
    exec colcon build --base-paths scout_msgs scout_base scout_description \
        --parallel-workers 2 --cmake-args -DBUILD_TESTING=OFF "$@"
fi
if [[ -r install/local_setup.bash ]]; then
    source install/local_setup.bash
fi
case "${1:-}" in
    test)
        ros2 pkg prefix scout_base
        ros2 launch scout_base scout_rose.launch.py --show-args
        PYTHONPATH="$PWD/scout_base/scripts:$PYTHONPATH" \
            exec python3 -m pytest -q -p no:cacheprovider scout_base/test/test_scout_bridge.py ;;
    check)
        echo "ROS=$ROS_DISTRO domain=$ROS_DOMAIN_ID RMW=$RMW_IMPLEMENTATION"
        ros2 pkg prefix scout_base
        ip -details -statistics link show "${2:-can0}"
        timeout 5s candump -n 5 "${2:-can0}" ;;
    launch)
        shift
        ros2 pkg prefix scout_base >/dev/null
        exec ros2 launch scout_base scout_rose.launch.py "$@" ;;
    *) exec "$@" ;;
esac
