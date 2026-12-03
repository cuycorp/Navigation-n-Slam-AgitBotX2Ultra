"""X2: mc_sim, the simulation's stand-in for AgiBot's motion controller (MC). Simulation only.

On the robot, the MC reads /aima/mc/locomotion/velocity and makes the X2 walk. Here, mc_sim reads the same
topic, with the same message type and QoS, and moves the rigid X2 model through Gazebo's VelocityControl
plugin (/model/x2_ultra/cmd_vel, bridged to Gazebo by sim.launch.py).

What it copies from the real MC, so the adapter meets the same rules in simulation as on the robot:
  - start thresholds: the MC does not start walking below 0.2 m/s forward or sideways, or 0.1 rad/s turning
    (SDK example mc_locomotion_velocity.py, "mc has thresholds to start movement"). Below them: no motion.
    What the real robot does below them is not measured yet (check in R2);
  - speed bounds of the LOW speed mode (SDK 5.1.2): forward -1.0 to 0.8 m/s, sideways and turning +-1.0;
  - a timeout: no message for 1 s -> stop (the input-source timeout, 1000 ms, SDK 5.1.3).
Left for X8: input-source registration, ignoring unregistered sources, McCommonState.
"""
import rclpy
from aimdk_msgs.msg import McLocomotionVelocity
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy

MC_TOPIC = '/aima/mc/locomotion/velocity'
GZ_TOPIC = '/model/x2_ultra/cmd_vel'


def mc_response(value, low, high, start):
    """Speed the simulated robot actually moves at for one commanded axis."""
    if abs(value) < start:
        return 0.0
    return max(low, min(high, value))


class McSim(Node):
    def __init__(self):
        super().__init__('mc_sim')
        def param(name, default):
            return self.declare_parameter(name, default).value

        # (lowest, highest, start threshold) per axis: the real MC's values (module docstring).
        self.forward = (param('forward_min', -1.0), param('forward_max', 0.8), param('forward_start', 0.2))
        lateral_max, angular_max = param('lateral_max', 1.0), param('angular_max', 1.0)
        self.lateral = (-lateral_max, lateral_max, param('lateral_start', 0.2))
        self.angular = (-angular_max, angular_max, param('angular_start', 0.1))
        self.timeout = param('timeout', 1.0)

        self.last_msg = None
        self.last_time = None
        self.sources = set()
        # BEST_EFFORT, as the SDK documents for this topic: a lost command is replaced 20 ms later.
        qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(McLocomotionVelocity, MC_TOPIC, self.on_velocity, qos)
        self.gz_pub = self.create_publisher(Twist, GZ_TOPIC, 10)
        self.create_timer(0.02, self.step)  # 50 Hz, the rate the SDK recommends for the command
        self.get_logger().info(f'mc_sim: {MC_TOPIC} -> {GZ_TOPIC}; start thresholds '
                               f'{self.forward[2]} m/s, {self.lateral[2]} m/s, {self.angular[2]} rad/s')

    def on_velocity(self, msg):
        if msg.source not in self.sources:
            self.sources.add(msg.source)
            self.get_logger().info(f'first command from source "{msg.source}"')
        self.last_msg = msg
        self.last_time = self.get_clock().now()

    def step(self):
        cmd = Twist()
        now = self.get_clock().now()
        fresh = self.last_time is not None and (now - self.last_time).nanoseconds < self.timeout * 1e9
        if fresh:
            m = self.last_msg
            cmd.linear.x = mc_response(m.forward_velocity, *self.forward)
            cmd.linear.y = mc_response(m.lateral_velocity, *self.lateral)
            cmd.angular.z = mc_response(m.angular_velocity, *self.angular)
        self.gz_pub.publish(cmd)


def main():
    rclpy.init()
    node = McSim()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
