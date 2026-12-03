"""Figures for docs/X2Ultra/x2_decisions.md (SVG). Usage: python3 docs/X2Ultra/figs.py
Reuses the drawing helpers of docs/code-guide/figs.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'code-guide'))
import figs as g  # noqa: E402
from figs import t, lines, box, node, arrow, ENV, SIM, MAP, NAV, MEAS, OBS, EXT, TINT, INK, MUTED  # noqa: E402

OUT = Path(__file__).resolve().parent / 'figs'


def save(name, w, h, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(g.svg(w, h, body))


def legend(x, y, items, size=18, title='Legend:'):
    """One row of colour keys: a small box drawn like the figure's boxes, then its meaning.
    items: (colour, label), (colour, label, fill, dash), or (None, plain text)."""
    out = [t(x, y, title, size, INK, weight='bold')]
    x += size * 5.4
    for it in items:
        col, label = it[0], it[1]
        if col is None:
            out.append(t(x, y, label, size, INK))
            x += len(label) * size * 0.52 + 34
            continue
        fill = it[2] if len(it) > 2 and it[2] else TINT.get(col, 'white')
        dash = it[3] if len(it) > 3 else None
        out.append(box(x, y - size * 1.05, 40, size * 1.45, fill, col, 3, 6, dash))
        out.append(t(x + 52, y, label, size, INK))
        x += 52 + len(label) * size * 0.52 + 34
    return ''.join(out)


def fig_paths():
    """Option A, option B and the real robot: the same Nav2 on top, three ways to move and sense."""
    W, H = 1700, 1200
    cols = [('A · Gazebo, floating base', SIM, [
                ('velocity adapter', ['/cmd_vel → McLocomotionVelocity', 'clamped to the MC speed bounds'], NAV, True),
                ('mc_sim + VelocityControl', ['stands in for the MC module:', 'slides the rigid X2, no legs move'], SIM, True),
                ('Gazebo gpu_lidar (3D)', ['same topic + frame as the real one', '90° H × 120° V, 10 Hz, 0.978 m high'], SIM, False),
                ('LiDAR odometry (KISS-ICP)', ['same node as on the robot;', 'Gazebo pose = ground truth only'], NAV, False),
                ('world: TurtleBot3 House', ['reused as is'], SIM, False)],
             'apt + 2 source builds. Plan: 23.5 h.'),
            ('B · MuJoCo + AgiBot walking policy', MAP, [
                ('velocity adapter', ['/cmd_vel → policy command, clamped', 'to its tested range (wz ±0.2 rad/s)'], NAV, True),
                ('walking policy (ONNX, 50 Hz)', ['mc-rl, validated on the robot', 'sends /aima/hal/joint/*/command'], MAP, False),
                ('aima-sim-app (MuJoCo, 1 kHz)', ['AgiBot binary: joints, IMU, odom', 'on the real /aima/hal topics'], MAP, False),
                ('ray-cast LiDAR + office', ['plugin ships, topic not configured;', 'office scene must be built in MJCF'], OBS, True)],
             'Real gait, real topics. Not estimated.'),
            ('Real X2 Ultra (stage 2, on PC2)', ENV, [
                ('velocity adapter', ['/cmd_vel → McLocomotionVelocity'], NAV, True),
                ('MC module (built-in walking)', ['/aima/mc/locomotion/velocity'], ENV, False),
                ('RoboSense E1R LiDAR', ['/aima/hal/sensor/lidar_chest_front/', 'lidar_pointcloud (PointCloud2)'], ENV, False),
                ('LiDAR odometry (KISS-ICP)', ['no odometry topic on the robot;', 'ground truth: floor marks + tape'], NAV, False)],
             'What the code must finally talk to.')]
    b = [box(30, 20, W - 60, 120, TINT[NAV], NAV, 3)]
    b.append(t(W / 2, 62, 'Same on top in all three: slam_toolbox (map) · AMCL · Nav2 planner + controller · our nodes', 23, NAV, 'middle', 'bold'))
    b.append(t(W / 2, 100, 'LiDAR PointCloud2 → pointcloud_to_laserscan → /scan (2D, 90°)   ·   Nav2 → /cmd_vel', 21, INK, 'middle', mono=True))
    cw, gap = 520, 30
    for i, (title, col, steps, foot) in enumerate(cols):
        x = 30 + i * (cw + gap)
        b.append(arrow(x + cw / 2, 142, x + cw / 2, 186, NAV, 4))
        b.append(box(x, 190, cw, 860, '#fafafa', col, 3, 14, None if i < 2 else '10 6'))
        b.append(t(x + cw / 2, 232, title, 23, col, 'middle', 'bold'))
        y = 260
        for k, (name, sub, c, todo) in enumerate(steps):
            hh = 60 + 28 * len(sub)
            b.append(node(x + 20, y, cw - 40, hh, name + ('  (to build)' if todo else ''), sub, c, 21))
            if k:
                b.append(arrow(x + cw / 2, y - 38, x + cw / 2, y - 3, INK, 3))
            y += hh + 42
        b.append(t(x + cw / 2, 1020, foot, 19, col, 'middle', 'bold'))
    b.append(legend(30, 1088, [(NAV, 'our nodes, same in all three'), (SIM, 'Gazebo (option A)'),
                               (MAP, 'MuJoCo + AgiBot policy (option B)'), (ENV, 'real robot')]))
    b.append(legend(30, 1132, [(OBS, 'largest unknown'), (ENV, 'dashed frame: stage 2, on the real robot', '#fafafa', '10 6'),
                               (None, '(to build) = we must write it')], title=''))
    b.append(t(30, 1180, 'MC speed limits: SDK 5.1.2 (LOW mode: forward −1.0 to 0.8 m/s, turn ±1.0 rad/s).', 18, MUTED))
    return save('x2_paths.svg', W, H, ''.join(b))


def fig_policy():
    """What a walking policy is: the 50 Hz loop on the robot, and the offline training that produced it."""
    W, H = 1700, 1120
    b = [t(30, 40, 'On the robot (or in MuJoCo): the loop runs 50 times a second', 24, MAP, weight='bold')]
    steps = [('speed command', ['vx, vy, wz', 'from keyboard,', 'gamepad or Nav2'], NAV),
             ('observation', ['500 numbers =', '100 per frame ×', 'last 5 frames'], MEAS),
             ('policy', ['a neural network', '(MLP) in', 'policy.onnx'], MAP),
             ('action', ['29 numbers →', 'target angle per', 'joint (×0.25 + pose)'], MAP),
             ('PD controllers', ['~1000 /s per joint:', 'torque = Kp·error', '− Kd·speed'], ENV)]
    bw, gap, y0 = 290, 47, 70
    for i, (n, sub, c) in enumerate(steps):
        x = 30 + i * (bw + gap)
        b.append(node(x, y0, bw, 160, n, sub, c, 23))
        if i:
            b.append(arrow(x - gap + 3, y0 + 80, x - 4, y0 + 80, INK, 3))
    # robot and feedback
    b.append(node(30 + 4 * (bw + gap), 300, bw, 120, 'joints + motors', ['the robot moves', '(or MuJoCo does)'], ENV, 23))
    b.append(arrow(30 + 4 * (bw + gap) + bw / 2, y0 + 162, 30 + 4 * (bw + gap) + bw / 2, 296, INK, 3))
    b.append(arrow(0, 0, 0, 0, MEAS, 3, path=f'M{30 + 4 * (bw + gap) - 2},{360} H{30 + 1 * (bw + gap) + bw / 2} V{y0 + 164}'))
    b.append(t(560, 350, 'sensors back: IMU (tilt, rotation) + joint encoders (angle, speed)', 20, MEAS, weight='bold'))
    b.append(box(30, 450, 1640, 110, '#fafafa', MEAS, 2, 10, '8 5'))
    b.append(t(50, 485, 'The 100 numbers of one frame', 21, MEAS, weight='bold'))
    b.append(lines(50, 520, ['body rotation speed 3 · gravity direction 3 (= tilt) · speed command 3 ·',
                             'joint angles 31 · joint speeds 31 · its own last action 29        (mc-rl README, "Observations")'], 20, fill=INK))
    b.append(t(30, 620, 'Around the policy, ordinary code: a state machine (damping → stand up → walk) and safety limits (action clip, tilt e-stop).', 20, INK, weight='bold'))
    # training
    b.append(t(30, 720, 'Made once, offline: training by trial and error (reinforcement learning)', 24, OBS, weight='bold'))
    tr = [('X2 URDF', ['the body model'], ENV), ('Isaac Lab', ['4096 simulated', 'X2s at once'], OBS),
          ('PPO + rewards', ['follow the command,', 'little sway, smooth'], OBS), ('15–19 h', ['on an RTX 5090,', '40–50k iterations'], OBS),
          ('export ONNX', ['policy.onnx'], MAP), ('MuJoCo, robot', ['sim2sim check,', 'then real robot'], ENV)]
    tw, tg = 245, 34
    for i, (n, sub, c) in enumerate(tr):
        x = 30 + i * (tw + tg)
        b.append(node(x, 750, tw, 130, n, sub, c, 21))
        if i:
            b.append(arrow(x - tg + 3, 815, x - 4, 815, INK, 3))
    b.append(t(30, 940, 'Reward = points the training gives or takes at every step: + for matching the commanded speed, − for torso sway,', 20, INK))
    b.append(t(30, 972, 'jerky joints or a pelvis below 0.68 m; a fall (pelvis < 0.3 m) ends the try. After millions of tries, the network walks.', 20, INK))
    b.append(legend(30, 1040, [(NAV, 'speed command'), (MEAS, 'what the robot feels'), (MAP, 'the learned network'),
                               (ENV, 'robot body and motors'), (OBS, 'training, done once')]))
    b.append(t(30, 1095, 'Facts from the SDK: extra/mc-rl/README_en.md (observation, action, gains, rates, training recipe).', 18, MUTED))
    return save('x2_policy.svg', W, H, ''.join(b))


def fig_measure():
    """The measuring nodes: where the true pose comes from, and how the three errors are computed."""
    W, H = 1700, 1070
    b = []
    b.append(node(30, 40, 360, 140, 'Gazebo', ['knows every model\'s', 'true pose (world frame)'], SIM, 24))
    b.append(node(30, 330, 360, 140, 'AMCL (Nav2)', ['estimated pose', 'on /amcl_pose'], NAV, 24))
    b.append(node(30, 560, 360, 140, 'bt_navigator (Nav2)', ['action server', 'NavigateToPose'], NAV, 24))
    b.append(node(470, 40, 500, 140, 'ground_truth_bridge', ['ros_gz_bridge: dynamic_pose/info', '(Pose_V) → /gz_poses (TFMessage)'], SIM, 22, mono_sub=False))
    b.append(arrow(392, 110, 466, 110, SIM, 3))
    b.append(node(470, 240, 500, 160, 'ground_truth.py  (ours)', ['takes the robot\'s entry (the first);', 'map pose = world pose − spawn', '→ /ground_truth (PoseStamped)'], MEAS, 22))
    b.append(arrow(720, 182, 720, 236, MEAS, 3, label='/gz_poses', lx=800, ly=215, lsize=16))
    # arrival_runs
    x = 1060
    b.append(box(x, 40, 610, 700, TINT[MEAS], MEAS, 3))
    b.append(t(x + 305, 80, 'arrival_runs.py  (ours, make runs)', 23, MEAS, 'middle', 'bold'))
    b.append(lines(x + 25, 125, ['For each of 5 runs:', '1. drive to reception (BasicNavigator)', '2. drive to the meeting room, timed',
                                '3. wait 2 s for the robot to settle', '4. read goal, /ground_truth, /amcl_pose'], 20))
    b.append(t(x + 25, 300, 'Three errors (distance and heading):', 21, MEAS, weight='bold'))
    errs = [('arrival', 'truth − goal', 'what the brief grades: 5 cm / 5°'),
            ('localization', 'AMCL − truth', 'how wrong the robot\'s belief is'),
            ('stopping', 'AMCL − goal', 'how well Nav2 stops where it thinks')]
    for i, (n, f, why) in enumerate(errs):
        yy = 330 + i * 95
        b.append(box(x + 25, yy, 560, 80, 'white', MEAS, 2, 8))
        b.append(t(x + 45, yy + 33, n, 21, MEAS, weight='bold'))
        b.append(t(x + 230, yy + 33, f, 20, INK, mono=True))
        b.append(t(x + 45, yy + 63, why, 18, MUTED))
    b.append(t(x + 25, 650, '→ results/<name>.csv + a printed table', 21, INK, weight='bold'))
    b.append(t(x + 25, 690, 'arrival = stopping − localization (as vectors)', 19, MUTED, italic=True))
    b.append(arrow(972, 320, 1056, 320, MEAS, 3, label='/ground_truth', lx=1012, ly=352, lsize=15))
    b.append(arrow(392, 440, 1056, 440, NAV, 3, label='/amcl_pose', lx=700, ly=430, lsize=16))
    b.append(arrow(1056, 630, 394, 630, NAV, 3, label='NavigateToPose goals', lx=725, ly=620, lsize=16))
    b.append(node(470, 720, 500, 110, 'go_to.py  (ours, make go)', ['one goal with BasicNavigator;', 'exit code 0 = reached'], MEAS, 22))
    b.append(arrow(0, 0, 0, 0, NAV, 3, path='M468,775 H210 V704'))
    b.append(box(30, 860, 1640, 130, '#fffbe6', '#c9a227', 2, 10))
    b.append(t(50, 895, 'For the X2', 21, '#8a6d00', weight='bold'))
    b.append(lines(50, 928, ['Option A: same nodes; the robot entry is the X2 model, timeouts longer. Option B: the pelvis sways with each step, so average',
                             'the true pose over a stride. Real robot: no Gazebo, so the "truth" must come from a tape measure, floor marks or motion capture.'], 19, fill=INK))
    b.append(legend(30, 1045, [(SIM, 'Gazebo and its bridge'), (NAV, 'Nav2'), (MEAS, 'our measuring nodes'),
                               ('#c9a227', 'what changes for the X2', '#fffbe6')]))
    return save('x2_measure.svg', W, H, ''.join(b))


# Status colours for the two "what is reused" figures
REUSED, CHANGED, NEW, AGI, DROP = SIM, MAP, NAV, ENV, EXT
STATUS_LEGEND = [(REUSED, 'reused as is'), (CHANGED, 'reused, with changes'), (NEW, 'new: we write or add it'),
                 (AGI, "AgiBot's (robot or SDK)"), (DROP, 'dropped (stays on main)', None, '8 5')]


def row_of_nodes(x, y, w, h, items, size=20, gap=18):
    """Equal-width nodes in a row. items: (title, sub-lines, colour)."""
    n = len(items)
    nw = (w - gap * (n - 1)) / n
    out = []
    for i, (title, sub, col) in enumerate(items):
        out.append(node(x + i * (nw + gap), y, nw, h, title, sub, col, size, '8 5' if col == DROP else None))
    return ''.join(out)


def fig_overview():
    """The whole X2 project: every layer, coloured by what is reused, changed or new."""
    W, H = 1700, 1330
    LX, NX, NW, RH = 30, 290, 1380, 118
    b = []

    def layer(y, label, items):
        b.append(box(LX - 10, y - 10, W - 40, RH + 20, '#fafafa', '#d0d0cc', 1.5, 10))
        b.append(lines(LX + 4, y + 44, label, 20, fill=INK, weight='bold'))
        b.append(row_of_nodes(NX, y, NW, RH, items, 20 if len(items) < 5 else 18))

    def between(y, text):
        b.append(t(NX + NW / 2, y, text, 18, MUTED, 'middle', italic=True))

    layer(20, ['Build and run'], [
        ('Docker image', ['Humble; robot + sim', 'targets, arm64 (X0)'], CHANGED),
        ('Makefile + compose', ['same targets, plus sdk,', 'odom-check, robot-*'], CHANGED),
        ('RViz views', ['same views,', 'X2 frames (X1)'], CHANGED)])
    layer(178, ['Measure', 'and test'], [
        ('arrival_runs.py', ['Twist, X2 timeouts,', '--truth manual (X7–X8)'], CHANGED),
        ('ground_truth.py', ['X2 entry in Gazebo;', 'simulation only (X7)'], CHANGED),
        ('go_to · auto_map', ['Twist instead of', 'TwistStamped (X5–X6)'], CHANGED),
        ('robot_check.py', ['topics, rates, frames;', 'sim and robot (X8)'], NEW)])
    layer(336, ['Map and', 'navigate'], [
        ('slam_toolbox', ['same program', '(Humble build)'], REUSED),
        ('Nav2', ['AMCL, planner, RPP,', 'costmaps: same'], REUSED),
        ('slam.yaml · nav2.yaml', ['X2 size, LiDAR range,', 'speeds (X5–X6)'], CHANGED),
        ('nav2_robot.yaml', ['slower, never', 'backwards (X8)'], NEW),
        ('the map', ['rebuilt with the', 'X2 LiDAR (X5)'], NEW)])
    between(498, '▼ /cmd_vel   ·   ROS standard topics between these two layers   ·   ▲ /scan, /odom, TF')
    layer(522, ['X2 layer,', 'shared by', 'sim and robot'], [
        ('velocity_adapter', ['/cmd_vel → MC', 'velocity (X2)'], NEW),
        ('pointcloud_to_laserscan', ['3D cloud → /scan', 'apt package (X3)'], NEW),
        ('KISS-ICP', ['LiDAR odometry,', 'source build (X4)'], NEW),
        ('X2 URDF + RSP', ['the X2 frame tree', '(X1)'], NEW),
        ('mc_startup.py', ['input source and', 'stand mode (X8)'], NEW)])
    between(684, "▼ /aima/mc/locomotion/velocity   ·   AgiBot's names and messages below this line   ·   ▲ /aima/hal/.../lidar_pointcloud")
    # the swapped bottom layer: simulation | real robot
    y0, bw = 708, (W - 60 - 20) / 2
    for i, (title, col, items) in enumerate([
            ('Simulation  (sim.launch.py, changed)', SIM, [
                ('Gazebo Fortress', ['was Harmonic (X0)'], CHANGED),
                ('House world', ['same rooms, ported', 'to Fortress (X1)'], CHANGED),
                ('X2 model + gpu_lidar', ['real shape and', 'LiDAR pose (X1, X3)'], NEW),
                ('mc_sim.py', ['stands in for MC;', 'fake services (X8)'], NEW)]),
            ('Real robot  (robot.launch.py, new)', ENV, [
                ('MC module', ['walking, input sources,', 'mode, status'], AGI),
                ('HAL', ['chest LiDAR,', 'joint states'], AGI),
                ('aimdk_msgs', ['from the SDK,', 'compiled by us (X2)'], AGI),
                ('our image on PC2', ['arm64, podman,', 'Fast DDS (R2)'], NEW)])]):
        x = 30 + i * (bw + 20)
        b.append(box(x, y0, bw, 330, '#fafafa', col, 3, 12, None if i == 0 else '10 6'))
        b.append(t(x + bw / 2, y0 + 36, title, 21, col, 'middle', 'bold'))
        b.append(row_of_nodes(x + 18, y0 + 56, bw - 36, RH, items[:2]))
        b.append(row_of_nodes(x + 18, y0 + 56 + RH + 18, bw - 36, RH, items[2:]))
    b.append(t(W / 2, y0 + 356, 'Only this bottom layer is swapped between simulation and the robot; everything above is the same code.', 19, INK, 'middle', 'bold'))
    layer(1110, ['Dropped from', 'the TurtleBot'], [
        ('TurtleBot3 Burger', ['model and', 'turtlebot3_gazebo'], DROP),
        ('360° 2D LiDAR', ['the Burger LDS,', '3.5 m range'], DROP),
        ('wheel odometry', ["Gazebo's diff-drive", 'plugin'], DROP),
        ('TurtleBot map', ['kept only to', 'compare (X5)'], DROP)])
    b.append(legend(30, 1300, STATUS_LEGEND))
    return save('x2_overview.svg', W, H, ''.join(b))


def fig_reuse():
    """Section 3: what exactly is reused around slam_toolbox and Nav2, what feeds them and what takes their output."""
    W, H = 1700, 940
    b = []
    heads = [(30, 560, 'What feeds them', 'TurtleBot  →  X2'), (650, 450, 'Reused: the programs', 'and our tuned settings'),
             (1160, 510, 'What they produce', 'and who uses it')]
    for x, w, h1, h2 in heads:
        b.append(t(x + w / 2, 40, h1, 23, INK, 'middle', 'bold'))
        b.append(t(x + w / 2, 70, h2, 19, MUTED, 'middle'))
    # inputs: old (dropped) → new
    ins = [('2D LiDAR, 360°', ['Burger LDS,', '3.5 m'], 'scan from the cloud', ['pointcloud_to_laserscan:', '3D cloud → 2D /scan, 90°']),
           ('wheel odometry', ["Gazebo's diff-", 'drive plugin'], 'KISS-ICP', ['odometry from the', 'LiDAR → odom → base']),
           ('Burger URDF', ['frame tree of', 'the TurtleBot'], 'X2 URDF + RSP', ['frame tree of the X2,', 'LiDAR at 0.978 m'])]
    for i, (on, osub, nn, nsub) in enumerate(ins):
        y = 110 + i * 190
        b.append(node(30, y, 220, 150, on, osub, DROP, 20, '8 5'))
        b.append(arrow(252, y + 75, 298, y + 75, MUTED, 3))
        b.append(node(300, y, 290, 150, nn, nsub, NEW, 20))
        b.append(arrow(592, y + 75, 646, y + 75, NAV, 3))
    # reused core
    b.append(box(650, 100, 450, 700, TINT[REUSED], REUSED, 3))
    b.append(node(670, 120, 410, 130, 'slam_toolbox', ['mapping: same program,', 'Humble package'], REUSED, 21))
    b.append(node(670, 268, 410, 214, 'Nav2', ['map_server + AMCL (where am I)', 'NavFn planner (path)', 'RPP controller (follow it)',
                                          'costmaps, behaviour tree', 'same programs, Humble'], REUSED, 21))
    b.append(node(670, 500, 410, 186, 'slam.yaml · nav2.yaml', ['robot_radius 0.14 m → X2 size', 'laser range 3.5 m → X2 LiDAR',
                                                             'TwistStamped → Twist', 'speeds: X2 limits'], CHANGED, 21))
    b.append(node(670, 704, 410, 80, 'launch files', ['start the X2 layer, not the Burger'], CHANGED, 20))
    # outputs
    outs = [(110, 'the map', ['rebuilt in X5 with the X2 LiDAR;', 'the TurtleBot map is only', 'compared with it'], NEW),
            (320, 'velocity_adapter', ['/cmd_vel (Twist) →', 'McLocomotionVelocity → MC'], NEW),
            (500, 'go_to · arrival_runs', ['same goals, same', 'NavigateToPose action;', 'Twist, X2 timeouts'], CHANGED)]
    for y, n, sub, c in outs:
        hh = 60 + 28 * len(sub)
        b.append(node(1160, y, 510, hh, n, sub, c, 21))
        b.append(arrow(1102, y + hh / 2, 1156, y + hh / 2, NAV, 3))
    b.append(box(1160, 690, 510, 110, '#fffbe6', '#c9a227', 2, 10))
    b.append(lines(1180, 728, ['Why the map is not reused: the Burger saw', 'a 360° slice under 0.2 m; the X2 sees 90°', 'from 0.978 m, so tables and shelves appear.'], 18, fill=INK))
    b.append(t(30, 850, 'Sub-lines name what changes, from config/slam.yaml and config/nav2.yaml on main.', 18, MUTED))
    b.append(legend(30, 910, STATUS_LEGEND))
    return save('x2_reuse.svg', W, H, ''.join(b))


if __name__ == '__main__':
    fig_paths()
    fig_policy()
    fig_measure()
    fig_overview()
    fig_reuse()
    print('written to', OUT)
