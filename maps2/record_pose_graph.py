"""Save slam_toolbox's pose graph (/slam_toolbox/graph_visualization) to a JSON file.

Run inside the container while `make mapping` is running:
  python3 maps2/record_pose_graph.py maps2/house_graph.json
It keeps the latest MarkerArray for a few seconds and writes every marker:
nodes (spheres: one per scan pose) and edges (line lists: constraints between poses).
"""
import json, sys, time
import rclpy
from rclpy.node import Node
from visualization_msgs.msg import MarkerArray


class Recorder(Node):
    def __init__(self):
        super().__init__('pose_graph_recorder')
        self.latest = None
        self.create_subscription(MarkerArray, '/slam_toolbox/graph_visualization', self.cb, 10)

    def cb(self, msg):
        self.latest = msg


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'house_graph.json'
    rclpy.init()
    node = Recorder()
    end = time.time() + 15.0
    while time.time() < end:
        rclpy.spin_once(node, timeout_sec=0.5)
    if node.latest is None:
        print('No graph received on /slam_toolbox/graph_visualization')
        return 1
    markers = []
    for m in node.latest.markers:
        markers.append({
            'ns': m.ns, 'id': m.id, 'type': m.type, 'action': m.action, 'frame': m.header.frame_id,
            'position': [m.pose.position.x, m.pose.position.y],
            'color': [m.color.r, m.color.g, m.color.b, m.color.a],
            'points': [[p.x, p.y] for p in m.points],
        })
    with open(out, 'w') as f:
        json.dump({'topic': '/slam_toolbox/graph_visualization', 'markers': markers}, f)
    print(f'Saved {len(markers)} markers to {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
