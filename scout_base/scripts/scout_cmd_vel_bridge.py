#!/usr/bin/env python3
"""Convert ROSE velocity commands for a differential-drive Scout."""

import math
import signal
import time

from geometry_msgs.msg import Twist, TwistStamped
import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Int8


class ScoutBridge(Node):
    """Require a fresh zero command before accepting motion after an interruption."""

    def __init__(self):
        super().__init__('scout_cmd_vel_bridge')
        self.max_speed = self.limit('max_speed', 0.10)
        self.max_yaw = self.limit('max_yaw', 0.20)
        self.timeout = self.limit('timeout', 0.25)
        self.stopped = False
        self.last_stamp = 0
        self.command = None
        self.status = None
        self.output = self.create_publisher(Twist, '/scout/cmd_vel', 1)
        self.input_sub = self.create_subscription(TwistStamped, '/cmd_vel', self.receive, 1)
        self.create_subscription(Int8, '/stop', self.stop, 10)
        self.create_timer(0.02, self.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def limit(self, name, default):
        value = self.declare_parameter(name, default).value
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f'{name} must be finite and positive')
        return value

    def report(self, status):
        if self.status != status:
            self.get_logger().info(status)
            self.status = status

    def block(self, reason):
        self.command = None
        self.report(reason)

    def stop(self, msg):
        self.stopped = msg.data != 0
        if self.stopped:
            self.block('Stopped by /stop')
            self.output.publish(Twist())

    def fresh(self, stamp):
        age = (self.get_clock().now().nanoseconds - stamp) * 1e-9
        return -0.10 <= age < self.timeout

    def expired(self):
        return (time.monotonic() - self.received >= self.timeout
                or not self.fresh(self.last_stamp))

    def receive(self, msg):
        if self.stopped or self.count_publishers(self.input_sub.topic_name) != 1:
            self.command = None
            return
        stamp = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
        if stamp <= self.last_stamp or not self.fresh(stamp):
            self.block('Rejected command timestamp. Check clock synchronization.')
            return
        if self.command is not None and self.expired():
            self.block('Command timeout')
        self.last_stamp = stamp
        x, z = msg.twist.linear.x, msg.twist.angular.z
        if msg.header.frame_id != 'vehicle' or not (math.isfinite(x) and math.isfinite(z)):
            self.block('Expected finite velocities in frame vehicle')
            return
        if self.command is None and (x != 0.0 or z != 0.0):
            self.report('Waiting for a fresh zero command')
            return
        cmd = Twist()
        cmd.linear.x = max(-self.max_speed, min(self.max_speed, x))
        cmd.angular.z = max(-self.max_yaw, min(self.max_yaw, z))
        self.command = cmd
        self.received = time.monotonic()
        self.report('Receiving /cmd_vel -> /scout/cmd_vel')

    def tick(self):
        if self.stopped:
            self.block('Stopped by /stop')
        elif self.count_publishers(self.input_sub.topic_name) != 1:
            self.block('Waiting for exactly one /cmd_vel publisher')
        elif self.command is not None and self.expired():
            self.block('Command timeout')
        self.output.publish(self.command if self.command is not None else Twist())


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    bridge = ScoutBridge()

    def interrupt(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    try:
        rclpy.spin(bridge)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            bridge.output.publish(Twist())
        bridge.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
