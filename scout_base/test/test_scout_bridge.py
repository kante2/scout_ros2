"""Exercise the bridge on unique test topics without a CAN driver."""

import time
from uuid import uuid4

from geometry_msgs.msg import Twist, TwistStamped
import rclpy
from rclpy.time import Time
from scout_cmd_vel_bridge import ScoutBridge
from std_msgs.msg import Int8


def test_scout_bridge():
    prefix = '/bridge_test_' + uuid4().hex
    rclpy.init(args=['--ros-args', '-r', '/cmd_vel:=' + prefix + '/in',
                     '-r', '/scout/cmd_vel:=' + prefix + '/out',
                     '-r', '/stop:=' + prefix + '/stop'])
    node = ScoutBridge()
    assert node.output.topic_name == prefix + '/out'
    source = node.create_publisher(TwistStamped, prefix + '/in', 1)
    stop = node.create_publisher(Int8, prefix + '/stop', 1)
    output = []
    node.create_subscription(Twist, prefix + '/out', output.append, 10)

    def until(condition, seconds=2.0):
        end = time.monotonic() + seconds
        while not condition():
            assert time.monotonic() < end, (node.status, output[-1:])
            rclpy.spin_once(node, timeout_sec=0.01)

    def send(x=0.0, z=0.0, frame='vehicle', offset=0):
        msg = TwistStamped()
        stamp = node.get_clock().now().nanoseconds + offset
        msg.header.stamp = Time(nanoseconds=stamp).to_msg()
        msg.header.frame_id = frame
        msg.twist.linear.x, msg.twist.angular.z = x, z
        msg.twist.linear.y = 0.5
        source.publish(msg)
        return msg

    def enable():
        msg = send()
        until(lambda: node.command == Twist())
        return msg

    def moving():
        enable()
        send(-0.3, 0.8)
        until(lambda: output and output[-1].linear.x == -0.10)
        assert output[-1].angular.z == 0.20
        assert output[-1].linear.y == 0.0

    def stationary():
        until(lambda: node.command is None and output and output[-1] == Twist())

    try:
        until(lambda: output and source.get_subscription_count() == 1
              and stop.get_subscription_count() == 1)
        send(0.05)
        until(lambda: node.last_stamp > 0)
        stationary()
        moving()
        stationary()  # No further input. The source still exists.
        assert node.status == 'Command timeout'
        send(0.05)
        until(lambda: node.status == 'Waiting for a fresh zero command')
        stationary()

        moving()
        stop.publish(Int8(data=2))
        until(lambda: node.stopped)
        stationary()
        stop.publish(Int8(data=0))
        until(lambda: not node.stopped)
        assert node.command is None

        for invalid in ({'frame': 'map'}, {'x': float('nan')},
                        {'offset': -500_000_000}, {'offset': 500_000_000}):
            enable()
            send(**invalid)
            stationary()

        repeated = enable()
        source.publish(repeated)
        stationary()
        moving()
        other = node.create_publisher(TwistStamped, prefix + '/in', 1)
        stationary()
        assert node.status == 'Waiting for exactly one /cmd_vel publisher'
        node.destroy_publisher(other)
        until(lambda: node.count_publishers(prefix + '/in') == 1)
        moving()
        node.destroy_publisher(source)
        stationary()
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
