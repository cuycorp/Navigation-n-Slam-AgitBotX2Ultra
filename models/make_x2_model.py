#!/usr/bin/env python3
"""X1: build the standing X2 Ultra model for the simulation, from AgiBot's URDF v1.3.0.

Input  (downloaded by `make model`, not in git):
  models/agibot_x2_urdf/X2_URDF-v1.3.0/x2_ultra.urdf                   links, joints, visuals, sensor frames
  models/agibot_x2_urdf/X2_URDF-v1.3.0/x2_ultra_simple_collision.urdf  AgiBot's simplified collision shapes
Output (generated, not in git):
  models/x2_ultra/x2_ultra_sim.urdf

What changes from AgiBot's model, and why:
  1. Collisions: each link takes the collision shapes of the simple-collision file
     (feet = 12 small spheres each), so contacts are cheap. Frames and visuals stay from the full file,
     because only it has the chest LiDAR frame `lidar_chest_front` (the SDK topic's frame_id).
  2. Standing pose: every revolute joint becomes fixed at AgiBot's walking stance
     (DEFAULT_JOINT_POS in extra/mc-rl/x2_config/shared/policy_defs.py); other joints at 0.
     Gazebo then merges the robot into one rigid body: a floating base, moved later by a velocity plugin (X2).
  3. base_footprint: a new root frame on the floor, under base_link (= pelvis), so the robot's
     position on the floor has a frame of its own for odometry and Nav2 (odom -> base_footprint).
  4. Mesh paths: './meshes/X.STL' -> file:///ws/models/... so Gazebo and RViz find them in the container.
  5. A <gazebo> VelocityControl plugin (X2), so mc_sim.py can move the robot.
  6. The chest LiDAR as a Gazebo gpu_lidar in the lidar_chest_front frame (X3).

Usage (inside the container, from /ws):  python3 models/make_x2_model.py
"""
import math
import os
import xml.etree.ElementTree as ET

REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(REPO, 'models', 'agibot_x2_urdf', 'X2_URDF-v1.3.0')
OUT = os.path.join(REPO, 'models', 'x2_ultra', 'x2_ultra_sim.urdf')
MESH_URI = 'file:///ws/models/agibot_x2_urdf/X2_URDF-v1.3.0/meshes/'

# AgiBot's walking stance (rad): the pose the walking policy starts from and returns to.
STANCE = {
    'left_hip_pitch_joint': -0.312, 'right_hip_pitch_joint': -0.312,
    'left_knee_joint': 0.669, 'right_knee_joint': 0.669,
    'left_ankle_pitch_joint': -0.363, 'right_ankle_pitch_joint': -0.363,
    'left_shoulder_pitch_joint': 0.0, 'right_shoulder_pitch_joint': 0.0,
    'left_shoulder_roll_joint': 0.2, 'right_shoulder_roll_joint': -0.2,
    'left_elbow_joint': -0.3, 'right_elbow_joint': -0.3,
}


# ---------- 3x3 rotations and 4x4 transforms, plain Python (no numpy in ros-base) ----------
def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def rpy_to_rot(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr]]


def rot_to_rpy(m):
    p = math.asin(max(-1.0, min(1.0, -m[2][0])))
    if abs(m[2][0]) < 0.999999:
        return math.atan2(m[2][1], m[2][2]), p, math.atan2(m[1][0], m[0][0])
    return 0.0, p, math.atan2(-m[0][1], m[1][1])  # gimbal lock: put all of the yaw in y


def axis_angle_to_rot(axis, q):
    n = math.sqrt(sum(a * a for a in axis))
    x, y, z = (a / n for a in axis)
    c, s, t = math.cos(q), math.sin(q), 1 - math.cos(q)
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]


def transform(xyz, rot):
    return [rot[0] + [xyz[0]], rot[1] + [xyz[1]], rot[2] + [xyz[2]], [0, 0, 0, 1]]


def origin_of(el):
    o = el.find('origin')
    xyz = [float(v) for v in (o.get('xyz', '0 0 0') if o is not None else '0 0 0').split()]
    rpy = [float(v) for v in (o.get('rpy', '0 0 0') if o is not None else '0 0 0').split()]
    return xyz, rpy


def set_origin(el, xyz, rpy):
    o = el.find('origin')
    if o is None:
        o = ET.SubElement(el, 'origin')
    o.set('xyz', ' '.join(f'{v:.9g}' for v in xyz))
    o.set('rpy', ' '.join(f'{v:.9g}' for v in rpy))


def main():
    full = ET.parse(os.path.join(SRC, 'x2_ultra.urdf')).getroot()
    simple = ET.parse(os.path.join(SRC, 'x2_ultra_simple_collision.urdf')).getroot()
    full.set('name', 'x2_ultra')

    # 1. Collisions from the simple-collision file, link by link.
    simple_cols = {l.get('name'): l.findall('collision') for l in simple.findall('link')}
    for link in full.findall('link'):
        for c in link.findall('collision'):
            link.remove(c)
        for c in simple_cols.get(link.get('name'), []):
            # Only primitive shapes (sphere, cylinder, box). AgiBot's simple file still has 9 mesh shapes
            # (torso 8.5 MB, knee 4.8 MB); with them the simulation ran at 0.01x real time (P-X13).
            if c.find('geometry')[0].tag != 'mesh':
                link.append(c)

    # 5. Joint names: AgiBot names 5 fixed joints like their child link (lidar_chest_front and 4 cameras).
    #    Gazebo turns both into frames of the merged body, finds the name twice and refuses the spawn
    #    (P-X12). TF frames come from link names, so renaming the joint changes no frame.
    for j in full.findall('joint'):
        if j.get('name') == j.find('child').get('link'):
            j.set('name', j.get('name') + '_joint')

    # 4. Mesh paths.
    for mesh in full.iter('mesh'):
        mesh.set('filename', MESH_URI + os.path.basename(mesh.get('filename')))

    # 2. Freeze every revolute joint at the stance: fixed origin = origin * rotation(axis, q).
    joints = {}
    for j in full.findall('joint'):
        if j.get('type') in ('revolute', 'continuous', 'prismatic'):
            q = STANCE.get(j.get('name'), 0.0)
            axis = [float(v) for v in j.find('axis').get('xyz').split()]
            xyz, rpy = origin_of(j)
            set_origin(j, xyz, rot_to_rpy(matmul(rpy_to_rot(*rpy), axis_angle_to_rot(axis, q))))
            j.set('type', 'fixed')
            for tag in ('axis', 'limit', 'dynamics', 'safety_controller', 'mimic'):
                for e in j.findall(tag):
                    j.remove(e)
        joints[j.find('child').get('link')] = j

    # Height of base_link above the floor: lowest collision sphere of the standing robot.
    def world_tf(link):
        if link not in joints:
            return transform([0, 0, 0], rpy_to_rot(0, 0, 0))
        j = joints[link]
        xyz, rpy = origin_of(j)
        return matmul(world_tf(j.find('parent').get('link')), transform(xyz, rpy_to_rot(*rpy)))

    lowest = 0.0
    for link in full.findall('link'):
        for c in link.findall('collision'):
            g = c.find('geometry')[0]
            if g.tag == 'sphere':
                xyz, _ = origin_of(c)
                z = matmul(world_tf(link.get('name')), [[xyz[0]], [xyz[1]], [xyz[2]], [1]])[2][0]
                lowest = min(lowest, z - float(g.get('radius')))
    height = -lowest

    # 6. Flat soles: on each foot, the spheres within 5 mm of the floor become one 1 cm box spanning them,
    #    horizontal in the standing pose. With the 12 spheres of 5 mm per foot the standing robot crept
    #    and turned by itself (0.34 rad in 30 s, P-X14); a box gives 4 stable corner contacts.
    for foot in ('left_ankle_roll_link', 'right_ankle_roll_link'):
        link = full.find(f"link[@name='{foot}']")
        T = world_tf(foot)
        sole = []
        for c in link.findall('collision'):
            g = c.find('geometry')[0]
            if g.tag != 'sphere':
                continue
            xyz, _ = origin_of(c)
            p = matmul(T, [[xyz[0]], [xyz[1]], [xyz[2]], [1]])
            r = float(g.get('radius'))
            if p[2][0] - r < lowest + 0.005:
                sole.append((p[0][0], p[1][0], r))
            link.remove(c)
        x0, x1 = min(s[0] - s[2] for s in sole), max(s[0] + s[2] for s in sole)
        y0, y1 = min(s[1] - s[2] for s in sole), max(s[1] + s[2] for s in sole)
        centre = [(x0 + x1) / 2, (y0 + y1) / 2, lowest + 0.005]          # in base_link's frame
        Rt = [[T[k][i] for k in range(3)] for i in range(3)]               # link rotation, transposed
        d = [centre[i] - T[i][3] for i in range(3)]
        local = [sum(Rt[i][k] * d[k] for k in range(3)) for i in range(3)]  # box centre in the link frame
        # Named like its link: Gazebo's URDF converter finds a merged collision's <gazebo reference> by that name.
        col = ET.SubElement(link, 'collision', {'name': foot})
        ET.SubElement(col, 'origin', {'xyz': ' '.join(f'{v:.6f}' for v in local),
                                      'rpy': ' '.join(f'{v:.6f}' for v in rot_to_rpy(Rt))})
        geom = ET.SubElement(col, 'geometry')
        ET.SubElement(geom, 'box', {'size': f'{x1 - x0:.4f} {y1 - y0:.4f} 0.0100'})
        print(f'{foot}: sole box {x1 - x0:.3f} x {y1 - y0:.3f} m from {len(sole)} spheres')

    # 3. base_footprint: new root, on the floor under base_link.
    root = ET.Element('link', {'name': 'base_footprint'})
    joint = ET.Element('joint', {'name': 'base_footprint_joint', 'type': 'fixed'})
    ET.SubElement(joint, 'parent', {'link': 'base_footprint'})
    ET.SubElement(joint, 'child', {'link': 'base_link'})
    ET.SubElement(joint, 'origin', {'xyz': f'0 0 {height:.6f}', 'rpy': '0 0 0'})
    full.insert(0, joint)
    full.insert(0, root)

    # 7. X2: Gazebo's VelocityControl moves the whole (rigid) robot at the speed received on
    #    /model/x2_ultra/cmd_vel (ignition.msgs.Twist, robot frame). mc_sim.py, standing in for AgiBot's
    #    motion controller, sends it. Only Gazebo reads <gazebo> tags; RViz and TF ignore them.
    gz = ET.SubElement(full, 'gazebo')
    ET.SubElement(gz, 'plugin', {'filename': 'ignition-gazebo-velocity-control-system',
                                 'name': 'ignition::gazebo::systems::VelocityControl'})
    #    Frictionless soles: with gripping feet, pushing the body made the frozen robot trip and fall
    #    (pitch 1.04 rad after 3 s at 0.3 m/s, P-X17). Without friction the plugin slides it, as a walking
    #    robot's body glides over its steps.
    for foot in ('left_ankle_roll_link', 'right_ankle_roll_link'):
        g = ET.SubElement(full, 'gazebo', {'reference': foot})
        ET.SubElement(g, 'mu1').text = '0'
        ET.SubElement(g, 'mu2').text = '0'

    # 8. X3: the chest LiDAR, a RoboSense E1R: 120° x 90° in its own frame (SDK 1.6.2), 10 Hz, 0.1-30 m.
    #    Placed in AgiBot's lidar_chest_front frame, which is the sensor's native frame (SDK 5.4.1: "no axis
    #    reordering") rolled -90° on the chest: the 120° sweep becomes vertical on the robot and the 90° one
    #    horizontal, as in AgiBot's FOV diagram (SDK 1.6.1). Gazebo's cloud is in the same frame (P-X20).
    #    192 x 144 rays (0.625° steps): about 27,600 points per scan, close to the SDK's ~10 MB/s at 10 Hz.
    g = ET.SubElement(full, 'gazebo', {'reference': 'lidar_chest_front'})
    s = ET.SubElement(g, 'sensor', {'name': 'lidar_chest_front', 'type': 'gpu_lidar'})
    for tag, text in (('topic', 'lidar_chest_front'), ('ignition_frame_id', 'lidar_chest_front'),
                      ('update_rate', '10'), ('always_on', '1'), ('visualize', '0')):
        ET.SubElement(s, tag).text = text
    scan = ET.SubElement(ET.SubElement(s, 'lidar'), 'scan')
    for axis, samples, half in (('horizontal', 192, math.radians(60)), ('vertical', 144, math.radians(45))):
        a = ET.SubElement(scan, axis)
        for tag, text in (('samples', str(samples)), ('resolution', '1'),
                          ('min_angle', f'{-half:.6f}'), ('max_angle', f'{half:.6f}')):
            ET.SubElement(a, tag).text = text
    rng = ET.SubElement(s.find('lidar'), 'range')
    for tag, text in (('min', '0.1'), ('max', '30.0'), ('resolution', '0.005')):
        ET.SubElement(rng, tag).text = text

    lidar_z = height + world_tf('lidar_chest_front')[2][3]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    ET.indent(full)
    ET.ElementTree(full).write(OUT, encoding='unicode', xml_declaration=True)
    n_fixed = sum(1 for j in full.findall('joint'))
    print(f'Wrote {os.path.relpath(OUT, REPO)}: {len(full.findall("link"))} links, {n_fixed} fixed joints')
    print(f'Standing pose: base_link (pelvis) {height:.3f} m above the floor; '
          f'lidar_chest_front {lidar_z:.3f} m above the floor')


if __name__ == '__main__':
    main()
