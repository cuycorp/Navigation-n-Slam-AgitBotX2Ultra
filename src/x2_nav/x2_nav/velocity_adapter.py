"""X2: velocity_adapter, the bridge from ROS's standard /cmd_vel to AgiBot's motion controller (MC).

The same node runs in simulation (where mc_sim.py stands in for the MC) and on the robot.
  in:  /cmd_vel                       geometry_msgs/Twist (teleop now, Nav2 from X6)
  out: /aima/mc/locomotion/velocity   aimdk_msgs/McLocomotionVelocity, 50 Hz, BEST_EFFORT (SDK 5.1.2)

Each output message carries AgiBot's own MessageHeader (not std_msgs/Header) and source "sdk_x2_nav"
(the "sdk_" prefix marks a developer input source, SDK 5.1.3).
Safety: no /cmd_vel for 0.5 s -> it publishes zeros, so the robot stops even if the sender dies.
Left for X8: publish only while sdk_x2_nav is the MC's active input source.
"""
import rclpy
from aimdk_msgs.msg import McLocomotionVelocity
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

MC_TOPIC = '/aima/mc/locomotion/velocity'


def shape(value, low, high, start):
    """Turn one axis of /cmd_vel into a speed the MC accepts.

    value: the requested speed on this axis (m/s or rad/s), any sign.
    low, high: the MC's bounds for this axis (low < 0 < high), e.g. forward -1.0 and 0.8 m/s.
    start: the MC's start threshold for this axis (> 0), e.g. 0.2 m/s; the robot does not walk below it.
    Returns the speed to send.
    """
    # Practically zero: stop (the SDK example treats |value| < 0.005 as 0).
    if abs(value) < 0.005:
        return 0.0
    # Too slow to walk: raise it to the start threshold, keeping the direction, so the robot always moves
    # when asked. Cost: it never moves slower than `start`, so it may overshoot a goal (P-X19, check in X6).
    if abs(value) < start:
        return start if value > 0 else -start
    # Too fast: slow it down to the MC's limit instead of refusing the command.
    return max(low, min(high, value))


class VelocityAdapter(Node):
    def __init__(self):
        super().__init__('velocity_adapter')

        def param(name, default):
            return self.declare_parameter(name, default).value

        # (lowest, highest, start threshold) per axis. Defaults: the MC's LOW speed mode (SDK 5.1.2) and the
        # start thresholds of the SDK example mc_locomotion_velocity.py. Lower them on the robot (R2).
        self.forward = (param('forward_min', -1.0), param('forward_max', 0.8), param('forward_start', 0.2))
        lateral_max, angular_max = param('lateral_max', 1.0), param('angular_max', 1.0)
        self.lateral = (-lateral_max, lateral_max, param('lateral_start', 0.2))
        self.angular = (-angular_max, angular_max, param('angular_start', 0.1))
        self.timeout = param('timeout', 0.5)
        self.source = param('source', 'sdk_x2_nav')

        self.last_cmd = Twist()
        self.last_time = None
        self.sequence = 0
        self.create_subscription(Twist, '/cmd_vel', self.on_cmd_vel, 10)
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.pub = self.create_publisher(McLocomotionVelocity, MC_TOPIC, qos)
        self.create_timer(0.02, self.publish)  # 50 Hz, as the SDK example
        self.get_logger().info(f'velocity_adapter: /cmd_vel -> {MC_TOPIC}, source "{self.source}"')

    def on_cmd_vel(self, msg):
        self.last_cmd = msg
        self.last_time = self.get_clock().now()

    def publish(self):
        now = self.get_clock().now()
        fresh = self.last_time is not None and (now - self.last_time).nanoseconds < self.timeout * 1e9
        cmd = self.last_cmd if fresh else Twist()

        msg = McLocomotionVelocity()
        msg.header.stamp = now.to_msg()
        msg.header.sequence = self.sequence
        msg.source = self.source
        msg.forward_velocity = float(shape(cmd.linear.x, *self.forward))
        msg.lateral_velocity = float(shape(cmd.linear.y, *self.lateral))
        msg.angular_velocity = float(shape(cmd.angular.z, *self.angular))
        self.pub.publish(msg)
        self.sequence += 1


def main():
    rclpy.init()
    node = VelocityAdapter()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
