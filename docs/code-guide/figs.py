"""Figures for docs/code-guide/code_guide.md (SVG, written to docs/code-guide/figs/).

Usage (from the repository root): python3 docs/code-guide/figs.py
Only the standard library. Content reflects the files pushed to origin/main.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'figs'
FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'
INK, MUTED = '#1b1b1a', '#55606e'
# one colour per module, used in every figure
ENV, SIM, MAP, NAV, MEAS, OBS, EXT = '#4a5468', '#1a9e3a', '#e68c00', '#1f5bd8', '#8e44ad', '#d62828', '#8a8a85'
TINT = {ENV: '#eef0f4', SIM: '#eaf6ec', MAP: '#fff3e0', NAV: '#eaf0fd', MEAS: '#f4ecf8', OBS: '#fdecec', EXT: '#f3f3f1'}


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT}>'
            f'<rect width="100%" height="100%" fill="white"/>{body}</svg>')


def t(x, y, s, size=24, fill=INK, anchor='start', weight='normal', italic=False, mono=False):
    st = ' font-style="italic"' if italic else ''
    ff = ' font-family="DejaVu Sans Mono, monospace"' if mono else ''
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{st}{ff}>{escape(s)}</text>')


def lines(x, y, rows, size=22, gap=1.32, **kw):
    return ''.join(t(x, y + i * size * gap, r, size, **kw) for i, r in enumerate(rows))


def box(x, y, w, h, fill='white', stroke=INK, sw=3, r=12, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


def node(x, y, w, h, title, sub=(), col=NAV, size=24, dash=None, mono_sub=False):
    """A component box: coloured border and title, grey sub-lines."""
    out = [box(x, y, w, h, TINT.get(col, 'white'), col, 3, dash=dash),
           t(x + w / 2, y + size + 12, title, size, col, 'middle', 'bold')]
    out += [t(x + w / 2, y + size + 14 + (i + 1) * 27, s, 20, MUTED, 'middle', mono=mono_sub) for i, s in enumerate(sub)]
    return ''.join(out)


def arrow(x1, y1, x2, y2, col=INK, sw=3, dash=None, label=None, lx=None, ly=None, lsize=19, path=None):
    mid = f'm{col[1:]}'
    d = f' stroke-dasharray="{dash}"' if dash else ''
    geom = (f'<path d="{path}" fill="none" stroke="{col}" stroke-width="{sw}"{d} marker-end="url(#{mid})"/>' if path else
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{sw}"{d} marker-end="url(#{mid})"/>')
    out = (f'<defs><marker id="{mid}" markerUnits="userSpaceOnUse" markerWidth="18" markerHeight="18" refX="15" refY="9" '
           f'orient="auto"><path d="M0,0 L18,9 L0,18 z" fill="{col}"/></marker></defs>{geom}')
    if label:
        lx = (x1 + x2) / 2 if lx is None else lx
        ly = (y1 + y2) / 2 - 8 if ly is None else ly
        out += pill(lx, ly, label, col, lsize)
    return out


def pill(x, y, s, col=INK, size=19, anchor='middle'):
    w = len(s) * size * 0.6 + 14
    x0 = x - w / 2 if anchor == 'middle' else x
    return (f'<rect x="{x0:.0f}" y="{y - size}" width="{w:.0f}" height="{size * 1.4:.0f}" rx="5" fill="white" '
            f'stroke="{col}" stroke-width="1.5"/>' + t(x0 + w / 2, y, s, size, col, 'middle', mono=True))


def chip(x, y, s, col, size=20):
    w = len(s) * size * 0.68 + 16
    return (f'<rect x="{x}" y="{y - size}" width="{w:.0f}" height="{size * 1.4:.0f}" rx="5" fill="{col}"/>'
            + t(x + w / 2, y, s, size, 'white', 'middle', 'bold')), w


def save(name, w, h, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(svg(w, h, body))


# ---------- 1. Bird's-eye view ----------
def fig_birdseye():
    W, H = 1700, 1240
    b = []
    chain = [('You', ['a terminal on the host'], ENV),
             ('make <target>', ['Makefile', '1 target = 1 README step'], ENV),
             ('docker compose exec dev', ['compose.yaml', 'image built from docker/Dockerfile'], ENV),
             ('ros2 launch / ros2 run', ['launch/*.launch.py', 'src/x2_nav nodes'], ENV)]
    bw, gap = 370, 40
    for i, (title, sub, col) in enumerate(chain):
        x = 20 + i * (bw + gap)
        b.append(node(x, 20, bw, 130, title, sub, col, 25))
        if i:
            b.append(arrow(x - gap + 2, 85, x - 2, 85, ENV, 4))
    b.append(arrow(1435, 152, 1435, 228, ENV, 4))
    # container
    b.append(box(10, 235, W - 20, H - 245, '#fafafa', ENV, 3, 16, '14 8'))
    b.append(t(30, 275, 'Inside the container "dev": Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic. The repo is mounted at /ws,', 23, ENV, weight='bold'))
    b.append(t(30, 305, 'so maps/ and results/ written inside land in your repo. GPU via /dev/dri, windows via X11.', 23, ENV, weight='bold'))
    cols = [(30, 'Module (brief question)'), (330, 'make targets'), (640, 'Files that configure / implement it'), (1290, 'Produces')]
    for x, s in cols:
        b.append(t(x, 352, s, 22, MUTED, weight='bold'))
    rows = [
        (SIM, 'Simulation', 'Q1.1 – Q1.2', ['sim', 'teleop', 'rviz', 'ws', 'square'],
         ['launch/sim.launch.py', 'worlds/house.world  (4 ms physics)', 'config/view.rviz', 'src/x2_nav/x2_nav/square_driver.py'],
         ['robot in the House world', '/scan /odom /tf /clock']),
        (MAP, 'Mapping', 'Q2.1', ['mapping', 'auto-map', 'save-map'],
         ['launch/mapping.launch.py', 'config/slam.yaml', 'config/map_route.yaml', 'src/x2_nav/x2_nav/auto_map.py'],
         ['maps/house.pgm', 'maps/house.yaml']),
        (NAV, 'Navigation', 'Q3.1 – Q3.2', ['nav', 'go'],
         ['launch/navigation.launch.py', 'config/nav2.yaml', 'config/goals.yaml', 'src/x2_nav/x2_nav/go_to.py'],
         ['robot drives to a named goal', 'SUCCEEDED / FAILED']),
        (MEAS, 'Precise arrival', 'Q4.1 – Q4.3', ['runs'],
         ['src/x2_nav/x2_nav/ground_truth.py', 'src/x2_nav/x2_nav/arrival_runs.py', 'config/nav2.yaml  (Q4.3 tuning)'],
         ['results/arrival_baseline.csv', 'results/arrival_tuned.csv', 'results/tuning_E1..E4.csv']),
        (OBS, 'Obstacles', 'Q5.1', ['obstacle', 'block-door', 'clear-obstacle'],
         ['config/obstacle_box.sdf', 'config/obstacle_door.sdf', '(Nav2 reacts with config/nav2.yaml)'],
         ['replanned path, or', 'recoveries then FAILED']),
    ]
    y = 375
    rh = 160
    for col, name, q, targets, files, prod in rows:
        b.append(box(25, y, W - 50, rh - 14, TINT[col], col, 3))
        b.append(f'<rect x="25" y="{y}" width="14" height="{rh - 14}" rx="4" fill="{col}"/>')
        b.append(t(55, y + 52, name, 30, col, weight='bold'))
        b.append(t(55, y + 88, q, 22, MUTED))
        tx, ty = 330, y + 42
        for tg in targets:
            c, w = chip(0, 0, 'make ' + tg, col, 19)
            if tx + w > 625:
                tx, ty = 330, ty + 34
            c, w = chip(tx, ty, 'make ' + tg, col, 19)
            b.append(c)
            tx += w + 8
        b.append(lines(640, y + 40, files, 21, mono=True))
        b.append(lines(1290, y + 40, prod, 21, mono=prod[0].startswith(('maps', 'results', '/'))))
        y += rh
    # data hand-off arrows on the right margin
    b.append(arrow(0, 0, 0, 0, MAP, 4, path='M1600,640 C1700,660 1700,760 1640,790'))
    b.append(t(1570, 645, 'loaded by Nav2', 20, MAP, 'end', italic=True, weight='bold'))
    return save('birdseye.svg', W, H, ''.join(b))


# ---------- 2. Repository map ----------
REPO = [
    ('', '.gitignore', ENV, 'keeps build/, install/, log/, docs/ out of git'),
    ('', 'COMMITS.md', ENV, 'commit message convention'),
    ('', 'Makefile', ENV, 'every command; wraps docker compose + ros2'),
    ('', 'README.md', ENV, 'install + run steps, one per make target'),
    ('', 'compose.yaml', ENV, 'the "dev" container: GPU, X11, host network, /ws mount'),
    ('', 'report.pdf', ENV, 'the written report (Parts 1–4)'),
    ('docker/', 'Dockerfile', ENV, 'ros:jazzy-ros-base + only the packages each slice needs'),
    ('worlds/', 'house.world', SIM, 'TurtleBot3 House world, physics step 1 → 4 ms'),
    ('launch/', 'sim.launch.py', SIM, 'Gazebo + robot + bridge (included by the 2 below)'),
    ('launch/', 'mapping.launch.py', MAP, 'sim + slam_toolbox + RViz'),
    ('launch/', 'navigation.launch.py', NAV, 'sim + 7 Nav2 servers + ground truth + RViz'),
    ('config/', 'view.rviz', SIM, 'RViz: robot, TF, scan, odometry'),
    ('config/', 'slam.yaml', MAP, 'slam_toolbox parameters'),
    ('config/', 'map_route.yaml', MAP, '153 waypoints driven by auto_map'),
    ('config/', 'mapping.rviz', MAP, 'RViz: growing map + scan'),
    ('config/', 'nav2.yaml', NAV, 'AMCL, planner, controller, costmaps, smoother'),
    ('config/', 'goals.yaml', NAV, 'named goals: reception, meeting_room'),
    ('config/', 'navigation.rviz', NAV, 'RViz: map, costmaps, plan, AMCL pose'),
    ('config/', 'obstacle_box.sdf', OBS, '0.3 m box dropped on the path'),
    ('config/', 'obstacle_door.sdf', OBS, '1.4 m panel that blocks the door'),
    ('maps/', 'house.pgm  house.yaml', MAP, 'the final map that Nav2 loads'),
    ('src/x2_nav/', 'package.xml  setup.py  setup.cfg', ENV, 'ROS 2 Python package: deps + 5 entry points'),
    ('src/x2_nav/x2_nav/', 'square_driver.py', SIM, 'Q1.2: 1 m square, open loop'),
    ('src/x2_nav/x2_nav/', 'auto_map.py', MAP, 'Q2.1: drives the mapping route on odometry'),
    ('src/x2_nav/x2_nav/', 'go_to.py', NAV, 'Q3.2: sends a named goal to Nav2'),
    ('src/x2_nav/x2_nav/', 'ground_truth.py', MEAS, 'Q4.1: Gazebo true pose → /ground_truth'),
    ('src/x2_nav/x2_nav/', 'arrival_runs.py', MEAS, 'Q4.2: N trips, errors → CSV'),
    ('results/', 'arrival_*.csv  tuning_E1..E4.csv', MEAS, 'measured arrival errors'),
]


def fig_repo():
    W = 1700
    rh = 40
    H = 120 + rh * len(REPO) + 20
    b = []
    legend = [(ENV, 'environment / package'), (SIM, 'simulation'), (MAP, 'mapping'), (NAV, 'navigation'),
              (MEAS, 'measurement'), (OBS, 'obstacles')]
    x = 20
    for col, s in legend:
        c, w = chip(x, 45, s, col, 21)
        b.append(c)
        x += w + 14
    b.append(t(20, 100, 'folder', 21, MUTED, weight='bold'))
    b.append(t(330, 100, 'file', 21, MUTED, weight='bold'))
    b.append(t(900, 100, 'what it is for', 21, MUTED, weight='bold'))
    last = None
    for i, (folder, f, col, what) in enumerate(REPO):
        y = 140 + i * rh
        if i % 2 == 0:
            b.append(f'<rect x="10" y="{y - 28}" width="{W - 20}" height="{rh}" fill="#f7f7f5"/>')
        if folder != last:
            b.append(t(20, y, folder or '(root)', 21, MUTED, mono=True))
            last = folder
        b.append(f'<rect x="300" y="{y - 22}" width="16" height="22" rx="3" fill="{col}"/>')
        b.append(t(330, y, f, 21, col, weight='bold', mono=True))
        b.append(t(900, y, what, 21))
    return save('repo.svg', W, H, ''.join(b))


# ---------- 3. Launch files: what is ours, what is reused ----------
def fig_launch():
    W, H = 1700, 910
    b = []
    # ours
    b.append(node(560, 360, 520, 150, 'launch/sim.launch.py', ['reads worlds/house.world', 'args: gui, x_pose, y_pose'], SIM, 26))
    b.append(node(40, 40, 620, 200, 'launch/mapping.launch.py', ['+ slam_toolbox (config/slam.yaml)', '+ RViz (config/mapping.rviz)', 'args: gui, rviz, x_pose, y_pose'], MAP, 26))
    b.append(node(1000, 40, 660, 200, 'launch/navigation.launch.py', ['+ 7 Nav2 servers (config/nav2.yaml)', '+ map (maps/house.yaml), lifecycle manager',
                                                                    '+ ground truth bridge + node, RViz'], NAV, 26))
    b.append(arrow(400, 242, 640, 356, MAP, 4, label='includes', lx=480, ly=310))
    b.append(arrow(1300, 242, 1000, 356, NAV, 4, label='includes', lx=1190, ly=310))
    # reused
    ext = [(40, 'slam_toolbox', 'online_async_launch.py', ['async_slam_toolbox_node', '(only for mapping)']),
           (460, 'ros_gz_sim', 'gz_sim.launch.py', ['Gazebo server (-s)', 'Gazebo window (-g) if gui']),
           (880, 'turtlebot3_gazebo', 'robot_state_publisher.launch.py', ['URDF → /robot_description', 'fixed frames on /tf_static']),
           (1300, 'turtlebot3_gazebo', 'spawn_turtlebot3.launch.py', ['create: puts the Burger in', 'parameter_bridge: ROS ↔ Gazebo'])]
    for x, pkg, f, sub in ext:
        b.append(box(x, 660, 380, 200, TINT[EXT], EXT, 3, dash='10 6'))
        b.append(t(x + 190, 700, pkg, 22, EXT, 'middle', 'bold'))
        b.append(t(x + 190, 732, f, 19, INK, 'middle', mono=True))
        b.append(lines(x + 190, 775, sub, 19, fill=MUTED, anchor='middle'))
    for x in (650, 1070, 1490):
        b.append(arrow(820, 512, x, 655, SIM, 3, dash='8 5'))
    b.append(arrow(200, 242, 220, 655, MAP, 3, dash='8 5'))
    b.append(t(850, 895, 'ours = solid border        reused from installed packages = dashed grey', 21, MUTED, 'middle', italic=True))
    return save('launch.svg', W, H, ''.join(b))


# ---------- 4. Simulation: Gazebo <-> ROS ----------
def fig_sim():
    W, H = 1700, 760
    b = []
    b.append(box(20, 60, 470, 440, TINT[SIM], SIM, 3))
    b.append(t(255, 105, 'Gazebo Harmonic', 28, SIM, 'middle', 'bold'))
    b.append(lines(45, 160, ['worlds/house.world', '• physics step 4 ms (250 Hz)', '• House model (Fuel + turtlebot3)', '',
                             'TurtleBot3 Burger model', '• DiffDrive: wheels ← cmd_vel', '   → odometry + odom→base_footprint',
                             '• LiDAR 360°, 0.12–3.5 m, 5 Hz', '• IMU', '• clock (simulation time)'], 22))
    b.append(node(610, 250, 360, 200, 'parameter_bridge', ['ros_gz_bridge', 'turtlebot3_burger_bridge.yaml', '(reused, not ours)'], EXT, 25, dash='10 6'))
    b.append(arrow(492, 330, 606, 330, SIM, 4))
    b.append(arrow(606, 390, 494, 390, NAV, 4))
    topics_out = ['/clock', '/scan', '/odom', '/tf  (odom → base_footprint)', '/joint_states', '/imu']
    for i, s in enumerate(topics_out):
        y = 90 + i * 62
        b.append(arrow(972, 300, 1150, y, SIM, 2))
        b.append(pill(1160, y + 7, s, SIM, 20, anchor='start'))
    b.append(arrow(1150, 520, 972, 410, NAV, 3))
    b.append(pill(1160, 527, '/cmd_vel  (TwistStamped!)', NAV, 20, anchor='start'))
    b.append(node(1160, 590, 520, 140, 'robot_state_publisher', ['/joint_states + URDF', '→ /tf (wheels), /tf_static, /robot_description'], EXT, 23, dash='10 6'))
    b.append(t(20, 40, 'Gazebo → ROS (green): sensors and clock.   ROS → Gazebo (blue): velocity commands.', 22, MUTED, italic=True))
    return save('sim.svg', W, H, ''.join(b))


# ---------- 5. TF tree ----------
def fig_tf():
    W, H = 1700, 640
    b = []
    frames = [('map', 60), ('odom', 200), ('base_footprint', 340), ('base_link', 460), ('base_scan', 580)]
    x0 = 120
    for name, y in frames:
        b.append(box(x0, y - 45, 300, 70, 'white', INK, 3, 35))
        b.append(t(x0 + 150, y + 2, name, 26, INK, 'middle', 'bold', mono=True))
    pubs = [
        (60, 200, MAP, NAV, 'slam_toolbox (mapping)  or  AMCL (navigation)',
         'jumps when a scan is matched to the map: removes drift'),
        (200, 340, SIM, SIM, 'Gazebo DiffDrive, via the bridge (/tf)',
         'smooth and continuous, but drifts over time'),
        (340, 460, EXT, EXT, 'robot_state_publisher (/tf_static)', 'fixed: from the URDF'),
        (460, 580, EXT, EXT, 'robot_state_publisher (/tf_static)', 'fixed: where the LiDAR is mounted'),
    ]
    for y1, y2, c1, _, who, why in pubs:
        b.append(arrow(x0 + 150, y1 + 27, x0 + 150, y2 - 48, INK, 4))
        ym = (y1 + y2) / 2
        b.append(t(500, ym - 4, who, 24, c1, weight='bold'))
        b.append(t(500, ym + 26, why, 21, MUTED, italic=True))
    b.append(box(1180, 40, 500, 560, '#fafafa', '#cccccc', 2))
    b.append(t(1200, 85, 'Rules worth knowing', 24, INK, weight='bold'))
    b.append(lines(1200, 130, ['• each frame has ONE parent and', '  ONE publisher', '', '• map → odom is the only correction,',
                               '  so slam_toolbox and AMCL never', '  run together (mapping.launch.py', '  vs navigation.launch.py)', '',
                               '• Nav2 global costmap: map frame', '• Nav2 local costmap: odom frame', '  (smooth, no jumps)', '',
                               '• sim time: every node uses /clock', '  (use_sim_time: true)'], 21))
    return save('tf.svg', W, H, ''.join(b))


# ---------- 6. Mapping graph ----------
def fig_mapping():
    W, H = 1700, 760
    b = []
    b.append(node(30, 60, 330, 150, 'Gazebo + bridge', ['(sim.launch.py)'], SIM, 25))
    b.append(node(30, 520, 330, 220, 'auto_map.py', ['config/map_route.yaml', '153 waypoints', 'or: make teleop'], MAP, 26))
    b.append(node(620, 240, 470, 230, 'slam_toolbox', ['async_slam_toolbox_node', 'config/slam.yaml', 'scan matching + loop closure', 'Ceres optimizer'], MAP, 28))
    b.append(arrow(362, 120, 616, 290, SIM, 3, label='/scan', lx=470, ly=180))
    b.append(arrow(362, 175, 616, 360, SIM, 3, label='/tf odom→base', lx=480, ly=270))
    b.append(arrow(130, 212, 130, 515, SIM, 3, label='/odom  /scan', lx=130, ly=370))
    b.append(arrow(280, 517, 280, 214, NAV, 3, label='/cmd_vel', lx=290, ly=440))
    outs = [('/map  (every 5 s)', 260, 'RViz: config/mapping.rviz'), ('/tf  map → odom', 360, 'corrects odometry drift'),
            ('/slam_toolbox/graph_visualization', 460, 'pose graph markers')]
    for s, y, note in outs:
        b.append(arrow(1092, 355, 1180, y, MAP, 3))
        b.append(pill(1190, y + 7, s, MAP, 19, anchor='start'))
        b.append(t(1190, y + 40, note, 18, MUTED, italic=True))
    b.append(box(620, 560, 1050, 150, 'white', MAP, 3, dash='10 6'))
    b.append(t(645, 600, 'make save-map  (while mapping runs)', 24, MAP, weight='bold'))
    b.append(lines(645, 640, ['map_saver_cli: /map → maps/house.pgm + maps/house.yaml',
                              'service /slam_toolbox/serialize_map → .posegraph + .data (only to continue mapping)'], 21, mono=False))
    b.append(arrow(855, 472, 855, 556, MAP, 3))
    return save('mapping.svg', W, H, ''.join(b))


# ---------- 7. auto_map state machine ----------
def fig_automap():
    W, H = 1700, 760
    b = []
    states = [(60, 300, 'TURN', ['rotate in place', 'ω = 1.5·err, |ω| ≤ 0.8 rad/s', 'min 0.15 rad/s']),
              (600, 300, 'DRIVE', ['v = 0.2 m/s', 'ω = 1.5·err, |ω| ≤ 0.5', 'slows near a stop']),
              (1140, 300, 'AT WAYPOINT', ['< 0.10 m from it', 'next index']),
              (1140, 560, 'PAUSE', ['[x, y, s]: stand', 'still s seconds'])]
    for x, y, name, sub in states:
        b.append(node(x, y, 440, 170, name, sub, MAP, 28))
    b.append(arrow(502, 360, 596, 360, MAP, 4, label='|err| < 0.06 rad', lx=549, ly=340))
    b.append(arrow(596, 440, 502, 440, OBS, 3, label='|err| > 0.5 rad', lx=549, ly=490))
    b.append(arrow(1042, 385, 1136, 385, MAP, 4))
    b.append(arrow(1360, 472, 1360, 556, MAP, 3, label='pause > 0', lx=1440, ly=520))
    b.append(arrow(0, 0, 0, 0, MAP, 3, path='M1138,640 C760,660 520,560 440,474'))
    b.append(pill(800, 650, 'pause over → TURN', MAP, 19))
    b.append(arrow(0, 0, 0, 0, SIM, 3, path='M1180,298 C1050,215 980,215 870,296'))
    b.append(pill(1025, 222, 'gentle corner (pass_through) → keep DRIVING', SIM, 19))
    b.append(arrow(0, 0, 0, 0, MAP, 3, path='M1300,298 C1000,110 500,110 280,296'))
    b.append(pill(780, 158, 'sharp corner, pause or last → stop, TURN', MAP, 19))
    b.append(box(20, 560, 440, 180, TINT[OBS], OBS, 3))
    b.append(t(40, 600, 'ABORT (exit code 1)', 26, OBS, weight='bold'))
    b.append(lines(40, 640, ['• LiDAR: object < 0.20 m in the', '   ±20° front sector while driving', '• 120 s on one waypoint (timeout)'], 21))
    b.append(t(20, 40, 'Every 50 ms (20 Hz): read odometry pose, compute heading error to the waypoint, publish /cmd_vel.', 22, MUTED, italic=True))
    b.append(t(20, 70, 'Turn rate change limited to angular_accel = 1.5 rad/s² (make auto-map), so turns ramp up.', 22, MUTED, italic=True))
    return save('automap.svg', W, H, ''.join(b))


# ---------- 8. Nav2 graph ----------
def fig_nav():
    W, H = 1700, 1180
    b = []
    # goal senders
    b.append(node(20, 20, 400, 150, 'Goal senders', ['go_to.py  (make go)', 'arrival_runs.py  (make runs)', 'RViz "2D Goal Pose"'], NAV, 25))
    b.append(node(560, 20, 560, 150, 'bt_navigator', ['behaviour tree: replan every 1 s,', 'recoveries if planning / following fails'], NAV, 26))
    b.append(arrow(422, 95, 556, 95, NAV, 4, label='NavigateToPose', lx=489, ly=72))
    b.append(node(1250, 20, 430, 150, 'lifecycle_manager', ['configures + activates', 'the 7 servers in order'], EXT, 24))
    # localization
    b.append(node(20, 300, 400, 160, 'map_server', ['maps/house.yaml', '+ house.pgm'], NAV, 26))
    b.append(node(20, 560, 400, 200, 'amcl', ['particle filter, scan vs map', 'starts at reception (0, 0, 0)', 'out: /tf map→odom, /amcl_pose'], NAV, 26))
    b.append(arrow(220, 462, 220, 556, NAV, 3, label='/map', lx=270, ly=515))
    # planner/controller
    b.append(node(560, 300, 560, 170, 'planner_server', ['NavFn (Dijkstra) on the', 'global costmap: static + obstacle + inflation'], NAV, 26))
    b.append(node(560, 590, 560, 170, 'controller_server', ['Regulated Pure Pursuit, 10 Hz', 'local costmap 3×3 m: voxel + inflation'], NAV, 26))
    b.append(arrow(840, 172, 840, 296, NAV, 3, label='ComputePathToPose', lx=960, ly=240))
    b.append(arrow(840, 472, 840, 586, NAV, 3, label='/plan → FollowPath', lx=965, ly=535))
    b.append(node(1250, 300, 430, 170, 'behavior_server', ['spin, backup, wait', '(recoveries)'], NAV, 25))
    b.append(arrow(1122, 110, 1300, 296, NAV, 3, dash='8 5'))
    b.append(arrow(422, 400, 556, 400, NAV, 3, label='/map', lx=489, ly=380))
    # velocity chain
    b.append(node(560, 860, 560, 140, 'velocity_smoother', ['≤ 0.22 m/s, 2.84 rad/s', 'accel ≤ 1.0 m/s², 1.5 rad/s²'], NAV, 25))
    b.append(arrow(840, 762, 840, 856, NAV, 4, label='cmd_vel_nav', lx=950, ly=815))
    b.append(arrow(1465, 472, 1122, 900, NAV, 3, label='cmd_vel_nav', lx=1330, ly=700))
    b.append(node(1250, 1010, 430, 150, 'Gazebo (bridge)', ['robot moves; /scan /odom /tf', 'feed AMCL, costmaps, RPP'], SIM, 25))
    b.append(arrow(1122, 960, 1246, 1060, NAV, 4, label='/cmd_vel', lx=1150, ly=1050))
    # ground truth
    b.append(box(20, 860, 500, 180, TINT[MEAS], MEAS, 3))
    b.append(t(40, 898, 'Measurement only (Q4.1)', 23, MEAS, weight='bold'))
    b.append(lines(40, 935, ['Gazebo /world/default/dynamic_pose/info', '→ bridge → /gz_poses → ground_truth.py', '→ /ground_truth (map frame). Nav2 ignores it.'], 19))
    return save('nav.svg', W, H, ''.join(b))


# ---------- 9. Arrival errors ----------
def fig_errors():
    W, H = 1700, 640
    b = []
    G, T, A = (330, 200), (400, 480), (170, 300)
    b.append(box(20, 30, 640, 590, '#fafafa', '#cccccc', 2))
    b.append(t(40, 70, 'Three poses at the end of a trip (map frame)', 23, INK, weight='bold'))
    pts = [(G, 'goal (goals.yaml)', INK), (T, 'truth (/ground_truth)', SIM), (A, 'AMCL (/amcl_pose)', NAV)]
    b.append(arrow(G[0], G[1], T[0] - 2, T[1] - 12, OBS, 4))
    b.append(arrow(T[0], T[1], A[0] + 3, A[1] + 14, MEAS, 4))
    b.append(arrow(G[0] - 4, G[1] + 2, A[0] + 12, A[1] - 6, MAP, 4))
    for (x, y), _, col in pts:
        b.append(f'<circle cx="{x}" cy="{y}" r="11" fill="{col}"/>')
    b.append(t(350, 195, 'goal', 22, INK, weight='bold'))
    b.append(t(420, 505, 'truth', 22, SIM, weight='bold'))
    b.append(t(100, 340, 'AMCL', 22, NAV, weight='bold'))
    b.append(t(385, 330, 'arrival =', 21, OBS, weight='bold'))
    b.append(t(385, 356, 'truth − goal', 21, OBS, weight='bold'))
    b.append(t(60, 440, 'localization =', 21, MEAS, weight='bold'))
    b.append(t(60, 466, 'AMCL − truth', 21, MEAS, weight='bold'))
    b.append(t(60, 210, 'stopping =', 21, MAP, weight='bold'))
    b.append(t(60, 236, 'AMCL − goal', 21, MAP, weight='bold'))
    b.append(lines(40, 580, ['each: distance (cm) and heading (°)'], 20, fill=MUTED))
    # results table
    x0, y0 = 720, 70
    b.append(t(x0, y0, 'Mean over 5 runs (results/*.csv)', 24, INK, weight='bold'))
    head = ['', 'before tuning', 'after tuning', 'target']
    cx = [x0, x0 + 360, x0 + 610, x0 + 830]
    for x, h in zip(cx, head):
        b.append(t(x, y0 + 50, h, 21, MUTED, weight='bold'))
    rows = [('arrival position', '10.8 cm', '14.3 cm', '5 cm', OBS, False),
            ('arrival heading', '37.5°', '1.2°', '5°', OBS, True),
            ('localization (AMCL)', '18.1 cm', '14.9 cm', '', MEAS, None),
            ('stopping', '28.9 cm', '2.7 cm', '', MAP, None),
            ('trip time', '68.6 s', '96.1 s', '', INK, None)]
    for i, (name, a, c, tg, col, ok) in enumerate(rows):
        y = y0 + 100 + i * 52
        if i % 2 == 0:
            b.append(f'<rect x="{x0 - 10}" y="{y - 32}" width="960" height="52" fill="#f5f5f3"/>')
        b.append(t(cx[0], y, name, 22, col, weight='bold'))
        b.append(t(cx[1], y, a, 22))
        b.append(t(cx[2], y, c, 22, SIM if ok else (OBS if ok is False else INK), weight='bold' if ok is not None else 'normal'))
        b.append(t(cx[3], y, tg, 22, MUTED))
    b.append(lines(x0, y0 + 400, ['Tuning (config/nav2.yaml, Q4.3): goal tolerance 25 cm/14° → 3 cm/3°,',
                                  'slower approach, final turn 1.8 → 0.4 rad/s. The robot now stops within',
                                  '~3 cm of where it THINKS the goal is, but AMCL is ~15 cm off because',
                                  'the map is ~10 cm off in that room: the error is in the map.'], 21))
    return save('errors.svg', W, H, ''.join(b))


# ---------- 10. Obstacle handling ----------
def fig_obstacles():
    W, H = 1700, 600
    b = []
    layers = [('static layer', 'maps/house.yaml (never edited)', NAV),
              ('obstacle / voxel layer', '/scan, marks ≤ 2.5 m, clears ≤ 3 m', OBS),
              ('inflation layer', 'radius 0.7 m, robot radius 0.14 m', MAP)]
    for i, (n, s, col) in enumerate(layers):
        y = 80 + i * 120
        b.append(f'<polygon points="{60 + 30},{y} {520 + 30},{y} {520},{y + 90} {60},{y + 90}" fill="{TINT[col]}" stroke="{col}" stroke-width="3"/>')
        b.append(t(300, y + 40, n, 24, col, 'middle', 'bold'))
        b.append(t(300, y + 72, s, 19, MUTED, 'middle'))
    b.append(t(300, 50, 'costmap = layers combined', 23, INK, 'middle', 'bold'))
    b.append(arrow(570, 260, 680, 260, INK, 4))
    b.append(node(690, 170, 400, 180, 'planner, every 1 s', ['(bt_navigator replans)', 'new path around the box'], NAV, 25))
    b.append(arrow(1092, 230, 1196, 150, SIM, 4, label='path found', lx=1140, ly=170))
    b.append(node(1200, 60, 480, 150, 'make obstacle: drives around', ['replanned 2.7 s after the drop', 'trip 91 s instead of ~75 s'], SIM, 23))
    b.append(arrow(1092, 300, 1196, 380, OBS, 4, label='no path', lx=1140, ly=370))
    b.append(node(1200, 330, 480, 240, 'make block-door: recoveries', ['clear costmaps → spin 90°', '→ back up 0.3 m → wait 5 s', 'repeat (6 retries, 23 s)',
                                                                      '→ FAILED, no collision'], OBS, 23))
    return save('obstacles.svg', W, H, ''.join(b))


# ---------- 3. File types: who reads each one, and what comes out ----------
def fig_filetypes():
    W = 1700
    groups = [
        ('BUILD TIME: once, or after a change', ENV, [
            (['Makefile'], 'make  (on the host)', 'runs one command inside the container'),
            (['Dockerfile'], 'docker build  (make build)', 'the image x2nav:jazzy'),
            (['compose.yaml'], 'docker compose  (make up)', 'the running container "dev"'),
            (['package.xml', 'setup.py', 'setup.cfg'], 'colcon  (make ws)', 'install/: our nodes, runnable'),
        ]),
        ('LAUNCH TIME: read at every start', NAV, [
            (['.launch.py'], 'ros2 launch', 'starts nodes, hands them the files below'),
            (['.world', '.sdf'], 'Gazebo  (gz sim, ros_gz_sim create)', 'the world, obstacles'),
            (['.yaml', 'parameters'], 'each node at start-up  (parameters=)', 'node settings: slam.yaml, nav2.yaml'),
            (['.yaml', 'data'], 'our Python nodes  (yaml.safe_load)', 'waypoints, named goals'),
            (['.yaml', '.pgm', 'map'], 'Nav2 map_server', '/map occupancy grid'),
            (['.rviz'], 'RViz  (rviz2 -d)', 'which displays and topics to show'),
            (['.py', 'node'], 'ros2 run  (via setup.py entry points)', 'a running ROS node'),
        ]),
        ('OUTPUT: written by a run', MEAS, [
            (['.pgm', '.yaml'], 'written by map_saver_cli  (make save-map)', 'maps/house.*'),
            (['.csv'], 'written by arrival_runs.py  (make runs)', 'results/*.csv'),
        ]),
    ]
    rh, gh = 58, 80
    H = 70 + sum(gh + rh * len(r) for _, _, r in groups) + 10
    b = [t(30, 40, 'file type', 22, MUTED, weight='bold'), t(560, 40, 'read by (when)', 22, MUTED, weight='bold'),
         t(1150, 40, 'gives', 22, MUTED, weight='bold')]
    y = 70
    for title, col, rows in groups:
        b.append(box(10, y, W - 20, gh + rh * len(rows) - 8, TINT[col], col, 2))
        b.append(t(30, y + 38, title, 22, col, weight='bold'))
        y += gh
        for chips, reader, out in rows:
            x = 30
            for c in chips:
                kind = c in ('parameters', 'data', 'map', 'node')
                ch, w = chip(x, y + 8, c, MUTED if kind else col, 20)
                b.append(ch)
                x += w + 8
            b.append(arrow(x + 6, y, 548, y, col, 3))
            b.append(t(560, y + 8, reader, 21))
            b.append(arrow(1060, y, 1140, y, col, 3))
            b.append(t(1150, y + 8, out, 21, col, weight='bold'))
            y += rh
        y += 8
    return save('filetypes.svg', W, H, ''.join(b))


# ---------- 0a. An ordinary program vs this ROS system ----------
def fig_callvsros():
    W, H = 1700, 1340
    PH = 980   # height of the two panels; the legend goes below
    b = []
    # left: ordinary program
    b.append(box(10, 10, 520, PH, '#fafafa', '#bbbbbb', 2))
    b.append(t(270, 55, 'An ordinary program', 27, INK, 'middle', 'bold'))
    b.append(node(150, 100, 240, 90, 'main.py', ['python3 main.py'], INK, 24))
    for i, f in enumerate(['read_input()', 'compute()', 'save()']):
        y = 300 + i * 150
        b.append(box(150, y, 240, 80, 'white', INK, 2))
        b.append(t(270, y + 50, f, 23, INK, 'middle', mono=True))
        b.append(arrow(270, y - 66 if i else 192, 270, y - 4, INK, 3, label='calls' if i == 0 else None, lx=320, ly=250))
    b.append(lines(40, 790, ['One program, one main().', 'main calls a function, waits,', 'gets the answer back, goes on.', 'Stop main and everything stops.'], 22, fill=MUTED))
    # right: ROS
    x0 = 560
    b.append(box(x0, 10, W - x0 - 10, PH, '#fafafa', '#bbbbbb', 2))
    b.append(t(x0 + 570, 55, 'This ROS system (make nav)', 27, INK, 'middle', 'bold'))
    b.append(node(x0 + 30, 85, 300, 100, 'make nav', ['Makefile: the front desk'], ENV, 24))
    b.append(node(x0 + 420, 85, 520, 100, 'navigation.launch.py', ['the roster: who starts, with which settings'], NAV, 24))
    b.append(arrow(x0 + 332, 135, x0 + 416, 135, ENV, 4))
    procs = [('Gazebo', SIM), ('bridge', EXT), ('state_publisher', EXT), ('map_server', NAV), ('amcl', NAV),
             ('planner', NAV), ('controller', NAV), ('bt_navigator', NAV), ('smoother', NAV), ('ground_truth', MEAS)]
    pw, gap = 190, 14
    for i, (n, col) in enumerate(procs):
        r, c = divmod(i, 5)
        x, y = x0 + 30 + c * (pw + gap), 260 + r * 120
        b.append(box(x, y, pw, 80, TINT.get(col, 'white'), col, 3))
        b.append(t(x + pw / 2, y + 48, n, 21, col, 'middle', 'bold'))
        if n == 'ground_truth':
            b.append(t(x + pw - 6, y + 22, '★', 22, '#c9a227', 'end'))
    b.append(arrow(x0 + 680, 187, x0 + 680, 252, NAV, 3, dash='8 5', label='starts 10 programs (+ RViz)', lx=x0 + 870, ly=230))
    # topic board
    by = 540
    b.append(box(x0 + 20, by, 1080, 150, '#fffbe6', '#c9a227', 3))
    b.append(t(x0 + 40, by + 38, 'Topics: shared message boards. Anyone posts, anyone subscribed reads.', 22, '#8a6d00', weight='bold'))
    xs = x0 + 40
    for tp in ['/scan', '/odom', '/tf', '/map', '/plan', '/cmd_vel', '/amcl_pose', '/ground_truth']:
        b.append(pill(xs, by + 95, tp, '#8a6d00', 21, anchor='start'))
        xs += len(tp) * 21 * 0.6 + 30
    for i in range(10):
        r, c = divmod(i, 5)
        x = x0 + 30 + c * (pw + gap) + pw / 2
        y = 260 + r * 120 + 80
        b.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{by}" stroke="#c9a227" stroke-width="2" stroke-dasharray="3 4"/>') if r == 1 else None
    b.append(node(x0 + 30, 760, 330, 110, 'go_to.py', ['make go, in a 2nd terminal:', 'joins the running team'], NAV, 24))
    b.append(arrow(x0 + 195, 758, x0 + 195, by + 152, NAV, 3, label='action → bt_navigator', lx=x0 + 360, ly=735))
    b.append(lines(x0 + 390, 775, ['Many programs, each with its own main(), all running at once.',
                                  'After start-up nobody calls anybody: each program reads',
                                  'the topics it needs and posts its results. Stop one and',
                                  'the others keep running. The launch file only starts them',
                                  '(and stops them all on Ctrl+C).'], 21, fill=MUTED))
    b.append(t(x0 + 345, 790, '★', 26, '#c9a227', 'end'))
    # legend
    ly = PH + 45
    b.append(t(20, ly, 'Legend', 24, INK, weight='bold'))
    b.append(t(130, ly, 'Every small coloured box on the right is a NODE: one separate program, running on its own.', 20, INK))
    b.append(t(130, ly + 30, 'The colour says which module it belongs to. make nav and navigation.launch.py are not nodes: they only start them.', 20, MUTED))
    items = [(SIM, 'Simulation', 'Gazebo: the fake world, robot, LiDAR'),
             (EXT, 'Plumbing (installed)', 'bridge, state_publisher: link Gazebo ↔ ROS'),
             (NAV, 'Navigation (Nav2)', 'the 6 Nav2 servers, go_to.py, the launch file'),
             (MEAS, 'Measurement', 'ground_truth: true pose, measuring only'),
             (ENV, 'Environment', 'make: the command you type (not a node)'),
             ('#c9a227', 'Topics', 'the message channels between nodes')]
    for k, (col, name, desc) in enumerate(items):
        r, c = divmod(k, 2)
        x, y = 20 + c * 840, ly + 80 + r * 56
        b.append(box(x, y - 26, 44, 34, TINT.get(col, '#fffbe6'), col, 3, 6))
        b.append(t(x + 58, y, name, 21, col, weight='bold'))
        b.append(t(x + 330, y, desc, 19, INK))
    yb = ly + 80 + 3 * 56
    b.append(t(20, yb, '★', 26, '#c9a227'))
    b.append(t(52, yb, 'written by us (src/x2_nav): ground_truth.py, go_to.py. All other nodes come from installed packages.', 20, INK, weight='bold'))
    b.append(box(20, yb + 22, 44, 34, 'white', INK, 2, 6))
    b.append(t(78, yb + 46, 'Left panel, black: an ordinary program, where main() calls functions (for comparison only).', 19, INK))
    return save('callvsros.svg', W, H, ''.join(b))


# ---------- 0b. The four layers of files ----------
def fig_layers():
    W, H = 1700, 800
    layers = [
        ('4  PROGRAMS', 'the workers', MEAS,
         ['ours: src/x2_nav/x2_nav/*.py  (5 nodes)', 'installed: Gazebo, slam_toolbox,', 'Nav2 servers, RViz']),
        ('3  SETTINGS & DATA', "each worker's instruction sheet", MAP,
         ['config/*.yaml, config/*.rviz, config/*.sdf', 'worlds/house.world, maps/house.pgm + .yaml']),
        ('2  STARTERS', 'the roster', NAV, ['launch/sim.launch.py', 'launch/mapping.launch.py', 'launch/navigation.launch.py']),
        ('1  FOUNDATION', 'the building and the front desk', ENV,
         ['docker/Dockerfile, compose.yaml  (the building)', 'Makefile  (the front desk)', 'package.xml, setup.py  (the staff register)']),
    ]
    b = []
    for i, (name, ana, col, files) in enumerate(layers):
        y = 30 + i * 190
        inset = 0
        b.append(box(20 + inset, y, 1150, 165, TINT[col], col, 3))
        b.append(t(45, y + 50, name, 28, col, weight='bold'))
        b.append(t(45, y + 92, ana, 23, INK, italic=True))
        b.append(lines(520, y + 50, files, 22, mono=False))
    steps = [(30 + 3 * 190 + 82, '① you type make'), (30 + 2 * 190 + 82, '② make runs a launch file'),
             (30 + 0 * 190 + 82, '③ launch starts the programs'), (30 + 1 * 190 + 82, '④ each program reads its sheet')]
    for y, s_ in steps:
        b.append(t(1195, y + 8, s_, 22, INK, weight='bold'))
    return save('layers.svg', W, H, ''.join(b))


# ---------- 3b. Architecture: host, image, one container ----------
def fig_arch():
    W, H = 1700, 1200
    b = [box(10, 10, W - 20, H - 20, '#fbfbfa', INK, 3, 18)]
    b.append(t(35, 52, 'Your laptop (the host): Ubuntu 25.10 + Docker Engine. ROS 2 is NOT installed here.', 26, INK, weight='bold'))
    # terminals
    terms = [('Terminal 1', 'make nav'), ('Terminal 2', 'make go'), ('Terminal 3', 'make shell')]
    for i, (n, c) in enumerate(terms):
        x = 500 + i * 230
        b.append(box(x, 80, 210, 90, '#1b1b1a', '#1b1b1a', 2, 8))
        b.append(t(x + 105, 113, n, 19, '#bbbbbb', 'middle'))
        b.append(t(x + 105, 150, '$ ' + c, 22, '#7CFC9A', 'middle', mono=True))
        b.append(arrow(x + 105, 172, x + 105, 262, ENV, 3))
    b.append(pill(845, 222, 'docker compose exec dev ...', ENV, 19))
    # host resources
    res = [('Your repo folder', ['code, config, maps, results', '→ seen inside as /ws']),
           ('GPU', ['Intel UHD 620, /dev/dri', '→ passed in as a device']),
           ('Screen', ['X11 socket /tmp/.X11-unix', '→ windows appear on it']),
           ('Network', ['the host network stack', '→ shared (network_mode: host)'])]
    for i, (n, sub) in enumerate(res):
        y = 270 + i * 175
        b.append(node(30, y, 400, 140, n, sub, ENV, 24))
        b.append(arrow(432, y + 70, 476, y + 70, ENV, 3))
    # container
    cx, cy, cw, ch = 480, 265, 680, 720
    b.append(box(cx, cy, cw, ch, TINT[NAV], NAV, 4, 16))
    b.append(t(cx + 25, cy + 42, 'ONE container: "dev"', 28, NAV, weight='bold'))
    b.append(t(cx + 25, cy + 76, 'Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic', 21, INK))
    b.append(t(cx + 25, cy + 104, 'its own command is just  sleep infinity : it waits for work', 20, MUTED, italic=True))
    groups = [('from Terminal 1: ros2 launch navigation.launch.py', ['Gazebo', 'bridge', 'map_server', 'amcl', 'planner', 'controller',
                                                                     'bt_navigator', 'smoother', 'ground_truth', 'RViz']),
              ('from Terminal 2: go_to.py', ['go_to']),
              ('from Terminal 3: a bash shell', ['bash'])]
    y = cy + 140
    for title, procs in groups:
        rows = (len(procs) + 4) // 5
        hh = 50 + rows * 56
        b.append(box(cx + 20, y, cw - 40, hh, 'white', NAV, 2, 10))
        b.append(t(cx + 38, y + 32, title, 20, NAV, weight='bold'))
        for k, pr in enumerate(procs):
            r, c = divmod(k, 5)
            px, py = cx + 36 + c * 124, y + 48 + r * 56
            b.append(box(px, py, 114, 42, TINT[NAV], '#9db4e8', 2, 6))
            b.append(t(px + 57, py + 28, pr, 16, INK, 'middle'))
        y += hh + 14
    b.append(box(cx + 20, y + 4, cw - 40, 92, '#fffbe6', '#c9a227', 2, 10))
    b.append(t(cx + 38, y + 38, 'All these processes share the same topics: ROS 2 sees', 20, '#8a6d00'))
    b.append(t(cx + 38, y + 66, 'them as one team, wherever they were started from.', 20, '#8a6d00'))
    b.append(t(cx + 38, cy + ch - 18, '/ws inside = your repo folder outside (same files, live)', 19, NAV, weight='bold'))
    # image
    ix = 1250
    b.append(node(ix, 80, 420, 110, 'docker/Dockerfile', ['the recipe for the image'], ENV, 24))
    b.append(arrow(ix + 210, 192, ix + 210, 262, ENV, 3))
    b.append(t(ix + 225, 236, 'make build', 20, ENV, mono=True))
    b.append(box(ix, 265, 420, 560, TINT[EXT], EXT, 3, 14))
    b.append(t(ix + 210, 305, 'Image  x2nav:jazzy  (3.15 GB)', 23, INK, 'middle', 'bold'))
    b.append(t(ix + 210, 335, 'read-only template, layer on layer', 19, MUTED, 'middle', italic=True))
    layers = ['user = your UID / GID', 'nav2_simple_commander', '9 Nav2 server packages', 'slam_toolbox, nav2_map_server',
              'teleop, rviz2', 'turtlebot3_gazebo + Gazebo', 'ros:jazzy-ros-base (Ubuntu 24.04)']
    for k, ly in enumerate(layers):
        yy = 360 + k * 64
        b.append(box(ix + 25, yy, 370, 52, 'white', EXT, 2, 6))
        b.append(t(ix + 210, yy + 33, ly, 18, INK, 'middle'))
    b.append(arrow(ix - 2, 600, cx + cw + 4, 600, EXT, 4))
    b.append(t(1205, 585, 'make up', 16, EXT, 'middle', mono=True))
    b.append(t(1205, 628, 'creates', 16, EXT, 'middle', italic=True))
    # compose
    b.append(box(30, 1010, W - 60, 160, TINT[MAP], MAP, 3, 12))
    b.append(t(55, 1050, 'compose.yaml: every setting above, written once', 24, MAP, weight='bold'))
    b.append(lines(55, 1088, ['build: Dockerfile + your UID/GID  ·  image: x2nav:jazzy  ·  init: true  ·  command: sleep infinity',
                              'network_mode: host  ·  ipc: host  ·  devices: /dev/dri  ·  group_add: video, render',
                              'volumes: ./ → /ws, X11 socket  ·  environment: DISPLAY, ROS_AUTOMATIC_DISCOVERY_RANGE'], 19, mono=True))
    b.append(arrow(830, 1008, 830, 988, MAP, 3))
    b.append(arrow(1460, 1008, 1460, 828, MAP, 3))
    return save('arch.svg', W, H, ''.join(b))


# ---------- 0c. What ROS 2 is: the stack ----------
def fig_rosstack():
    W, H = 1700, 940
    b = []
    layers = [  # top to bottom
        ('Nodes: the programs that do the work', 'ours: square_driver, auto_map, go_to, ground_truth, arrival_runs   ·   installed: slam_toolbox, amcl, planner, …', MEAS, False),
        ('Client libraries: rclpy (Python), rclcpp (C++)', 'what a node imports: create_publisher, create_subscription, create_timer, parameters, clock', NAV, True),
        ('Message types + conventions', 'LaserScan, Odometry, TwistStamped …  ·  TF frames  ·  /clock  ·  parameters  ·  lifecycle', NAV, True),
        ('Middleware: DDS', 'finds the other programs (discovery) and delivers every message between processes', NAV, True),
        ('Linux: Ubuntu 24.04 (the real operating system)', 'runs the processes, files, memory, network, GPU driver', ENV, False),
        ('Computer (here: the container on your laptop) + robot or simulator', 'CPU, GPU, LiDAR … here Gazebo plays the robot and its sensors', SIM, False),
    ]
    y = 30
    for title, sub, col, ros in layers:
        b.append(box(30, y, 1060, 120, TINT[col], col, 3))
        b.append(t(55, y + 48, title, 25, col, weight='bold'))
        b.append(t(55, y + 88, sub, 18, INK))
        y += 135
    # bracket for ROS 2
    y0, y1 = 30 + 135, 30 + 135 * 4 - 15
    b.append(f'<path d="M1105,{y0} h25 v{y1 - y0} h-25" fill="none" stroke="{NAV}" stroke-width="5"/>')
    b.append(t(1145, (y0 + y1) / 2 - 10, 'ROS 2', 34, NAV, weight='bold'))
    b.append(t(1145, (y0 + y1) / 2 + 24, 'the core', 22, NAV))
    # tools and packages
    b.append(node(1290, 30, 380, 400, 'Tools', [], NAV, 26))
    b.append(lines(1315, 120, ['ros2 run / ros2 launch', 'ros2 topic / node / param', 'colcon (build)', 'RViz (see the data)',
                               'rosbag2 (record, replay)'], 22))
    b.append(node(1290, 450, 380, 260, 'Packages (apt)', [], NAV, 26))
    b.append(lines(1315, 540, ['Nav2, slam_toolbox,', 'turtlebot3_gazebo,', 'ros_gz bridge …', '= ready-made nodes'], 22))
    b.append(t(30, 870, 'ROS 2 sits ON TOP of Linux, like a library plus tools. It is not an operating system:', 22, INK, weight='bold'))
    b.append(t(30, 902, 'it never manages processes or hardware itself. "Jazzy" is one release of it (May 2024, supported to 2029), built for Ubuntu 24.04.', 20, MUTED))
    return save('rosstack.svg', W, H, ''.join(b))


# ---------- 0d. How a node is started, and what it triggers ----------
def fig_nodestart():
    W, H = 1700, 1580
    L, R, LW = 20, 870, 810
    b = [t(L, 42, 'make mapping: a launch file starts MANY nodes', 25, INK, weight='bold'),
         t(R, 42, 'make auto-map: ros2 run starts ONE node', 25, INK, weight='bold')]
    b.append(node(L, 70, LW, 120, '① Makefile, target  mapping:',
                  ['$(call ROS, ros2 launch /ws/launch/mapping.launch.py', '            gui:=1 x_pose:=-2.0 y_pose:=-0.5)'], ENV, 23, mono_sub=True))
    b.append(node(R, 70, LW, 120, '① Makefile, target  auto-map:',
                  ['$(call ROS, ros2 run x2_nav auto_map --ros-args', '  -p route_file:=/ws/config/map_route.yaml ...)'], ENV, 23, mono_sub=True))
    b.append(node(L, 240, W - 40, 120, "② docker compose exec dev bash -c '...'   (same for every target: the ROS macro)",
                  ['source /opt/ros/jazzy/setup.bash  → the shell now knows every INSTALLED package (Nav2, slam_toolbox, ...)',
                   'source install/setup.bash        → ... and OUR package x2_nav (built by make ws)'], ENV, 23, mono_sub=True))
    b.append(node(L, 410, LW, 120, '③ ros2 launch runs generate_launch_description()',
                  ['in launch/mapping.launch.py. It only DESCRIBES what to', 'start; ros2 launch then starts everything at once'], NAV, 23))
    b.append(node(R, 410, LW, 120, '③ ros2 run looks the program up by name',
                  ['package x2_nav → ament index (known after source)', '→ /ws/install/x2_nav/lib/x2_nav/auto_map'], NAV, 23, mono_sub=True))
    # tree of included launch files
    b.append(box(L, 570, LW, 330, TINT[NAV], NAV, 3))
    b.append(t(L + LW / 2, 606, '④ It includes other launch files, each with its settings', 23, NAV, 'middle', 'bold'))
    tree = [('mapping.launch.py', ''), ('├─ sim.launch.py  (ours)', ''),
            ('│   ├─ gz_sim.launch.py', 'worlds/house.world'),
            ('│   ├─ robot_state_publisher.launch.py', ''),
            ('│   └─ spawn_turtlebot3.launch.py', 'turtlebot3_burger_bridge.yaml'),
            ('├─ online_async_launch.py', 'config/slam.yaml'),
            ('│   (installed with slam_toolbox)', ''),
            ('└─ Node rviz2', 'config/mapping.rviz')]
    for i, (s_, f_) in enumerate(tree):
        b.append(t(L + 30, 650 + i * 30, s_, 19, MUTED if '(' in s_ and 'ours' not in s_ else INK, mono=True))
        if f_:
            b.append(t(L + 30 + 35 * 11.45, 650 + i * 30, f_, 19, MAP, weight='bold', mono=True))
    b.append(t(L + 30, 890, 'orange = the settings file each one reads', 18, MAP, italic=True))
    b.append(node(R, 570, LW, 150, '④ auto_map is a small script colcon wrote',
                  ["from setup.py:  'auto_map = x2_nav.auto_map:main'", 'it imports src/x2_nav/x2_nav/auto_map.py', 'and calls its main()'], NAV, 23, mono_sub=True))
    b.append(node(L, 940, LW, 210, '⑤ Each entry becomes one Linux process',
                  ['found by package name, e.g. /opt/ros/jazzy/lib/', 'slam_toolbox/async_slam_toolbox_node --ros-args', '  --params-file config/slam.yaml'], MEAS, 23, mono_sub=True))
    b.append(node(R, 940, LW, 210, '⑤ One Linux process: auto_map',
                  ['the -p values on the command line', 'become its parameters'], MEAS, 23))
    x, y = L + 25, 1095
    for p in ['gz sim', 'parameter_bridge', 'robot_state_publisher', 'create', 'async_slam_toolbox_node', 'rviz2']:
        c, w = chip(x, y, p, MEAS, 16)
        if x + w > L + LW - 20:
            x, y = L + 25, y + 32
            c, w = chip(x, y, p, MEAS, 16)
        b.append(c)
        x += w + 8
    c, w = chip(R + 25, 1095, 'auto_map', MEAS, 16)
    b.append(c)
    for cx in (L + LW / 2, R + LW / 2):
        b.append(arrow(cx, 192, cx, 236, ENV, 4))
        b.append(arrow(cx, 362, cx, 406, ENV, 4))
        b.append(arrow(cx, 532, cx, 566, NAV, 4))
        b.append(arrow(cx, 1152, cx, 1196, MEAS, 4))
    b.append(arrow(L + LW / 2, 902, L + LW / 2, 936, NAV, 4))
    b.append(arrow(R + LW / 2, 722, R + LW / 2, 936, NAV, 4))
    # inside every node
    y0 = 1200
    b.append(box(L, y0, W - 40, 360, TINT[MEAS], MEAS, 3))
    b.append(t(L + 25, y0 + 40, 'Inside every node, the same five moves (auto_map.py shown)', 24, MEAS, weight='bold'))
    rows = [('a', 'main(): rclpy.init()', 'joins the ROS 2 network (DDS finds the other nodes)'),
            ('b', "AutoMap(): declare_parameter('route_file')", 'takes the value from -p or a --params-file .yaml'),
            ('c', 'open(route_file); yaml.safe_load(f)', 'reads config/map_route.yaml itself (its own data file)'),
            ('d', 'create_publisher / create_subscription / timer', '/cmd_vel out; /odom and /scan in; a clock every 50 ms'),
            ('e', 'spin_once(node) in a loop', 'on_odom() runs when /odom arrives; on_timer() publishes /cmd_vel')]
    for i, (k, code, eff) in enumerate(rows):
        yy = y0 + 92 + i * 46
        b.append(f'<circle cx="{L + 42}" cy="{yy - 7}" r="15" fill="{MEAS}"/>' + t(L + 42, yy, k, 19, 'white', 'middle', 'bold'))
        b.append(t(L + 70, yy, code, 19, INK, mono=True))
        b.append(t(L + 800, yy, '→ ' + eff, 20, INK))
    b.append(t(L + 25, y0 + 340, 'After (e) the node calls no other node and opens no other file: other nodes react only to what it publishes.', 21, MEAS, weight='bold'))
    return save('nodestart.svg', W, H, ''.join(b))


# ---------- 3a. Makefile -> compose.yaml -> Dockerfile ----------
def fig_dockerchain():
    W, H = 1700, 1250
    MK, CO, DF = ENV, MAP, EXT
    b = []
    cards = [(MK, 'Makefile', 'WHAT to do', ['one target per README step', 'every target calls docker compose']),
             (CO, 'compose.yaml', 'HOW to run it on this laptop', ['which image, and how it connects:', 'repo, GPU, screen, network, user']),
             (DF, 'docker/Dockerfile', 'WHAT is inside the image', ['the software: Ubuntu 24.04, ROS 2,', 'Gazebo, slam_toolbox, Nav2'])]
    for i, (c, name, q, sub) in enumerate(cards):
        x = 20 + i * 570
        b.append(box(x, 20, 520, 200, TINT[c], c, 4))
        b.append(t(x + 260, 64, name, 28, c, 'middle', 'bold'))
        b.append(t(x + 260, 104, q, 23, INK, 'middle', 'bold'))
        b.append(lines(x + 260, 146, sub, 20, fill=MUTED, anchor='middle'))
        if i:
            b.append(arrow(x - 48, 120, x - 4, 120, INK, 4))
    b.append(t(565, 250, 'make calls compose', 18, MUTED, 'middle', italic=True))
    b.append(t(1135, 250, 'build: points to the Dockerfile', 18, MUTED, 'middle', italic=True))
    cols = [(20, 'You type'), (300, 'Makefile runs'), (760, 'compose.yaml supplies'), (1240, 'Docker builds / does')]
    for x, s_ in cols:
        b.append(t(x, 305, s_, 22, MUTED, weight='bold'))
    rows = [('make build', ['docker compose build', 'docker images x2nav:jazzy'],
             ['build: context . ,', '  dockerfile: docker/Dockerfile', '  args: USER_UID, USER_GID', 'image: x2nav:jazzy'],
             DF, 'IMAGE  x2nav:jazzy', ['runs the Dockerfile top to bottom,', 'one layer per instruction (Fig. 11)', '3.15 GB, built once']),
            ('make up', ['xhost +local:docker', 'docker compose up -d'],
             ['image, init, network_mode, ipc,', 'devices, group_add, volumes,', 'environment,', 'command: sleep infinity'],
             NAV, 'CONTAINER  dev', ['created from the image, with the', 'repo, GPU, screen, network', 'plugged in; idle (Fig. 12)']),
            ('make nav, go,\nws, mapping …', ["docker compose exec dev", "  bash -c 'source ...;", "  ros2 launch ...'"],
             ['the service name: dev', '(nothing else: the container', ' already has its settings)'],
             MEAS, 'PROCESSES  in dev', ['Gazebo, slam_toolbox, Nav2,', 'RViz, our nodes (Fig. 6)']),
            ('make down\nmake clean', ['docker compose down', 'docker compose down --rmi local'],
             ['name: x2nav (the project)'],
             EXT, 'REMOVED', ['down: the container', 'clean: the image too'])]
    y = 325
    for you, mk, co, rc, rt, rsub in rows:
        hh = 175
        b.append(f'<line x1="20" y1="{y}" x2="{W - 20}" y2="{y}" stroke="#d0d4da" stroke-width="2"/>')
        for k, s_ in enumerate(you.split('\n')):
            b.append(t(30, y + 50 + k * 32, s_, 24, INK, weight='bold', mono=True))
        b.append(box(290, y + 18, 440, hh - 36, TINT[MK], MK, 2, 8))
        b.append(lines(305, y + 52, mk, 18, mono=True))
        b.append(box(750, y + 18, 460, hh - 36, TINT[CO], CO, 2, 8))
        b.append(lines(765, y + 50, co, 18, 1.4, mono=True))
        b.append(box(1230, y + 18, 450, hh - 36, TINT.get(rc, 'white'), rc, 3, 8))
        b.append(t(1455, y + 52, rt, 22, rc, 'middle', 'bold'))
        b.append(lines(1455, y + 84, rsub, 18, fill=INK, anchor='middle'))
        b.append(arrow(732, y + hh / 2, 748, y + hh / 2, INK, 3))
        b.append(arrow(1212, y + hh / 2, 1228, y + hh / 2, INK, 3))
        y += hh
    # one value passed down the chain
    y0 = y + 20
    b.append(box(20, y0, W - 40, 205, '#fafafa', INK, 2, 12, '10 6'))
    b.append(t(40, y0 + 38, 'One value travelling down the chain: your user ID', 23, INK, weight='bold'))
    steps = [(MK, 'Makefile', 'export USER_UID := $(shell id -u)'),
             (CO, 'compose.yaml', 'USER_UID: ${USER_UID:-1000}'),
             (DF, 'Dockerfile', 'ARG USER_UID → usermod -u'),
             (NAV, 'result', 'files in /ws are yours, not root\'s')]
    for i, (c, n, code) in enumerate(steps):
        x = 40 + i * 415
        b.append(box(x, y0 + 60, 380, 120, 'white', c, 3, 8))
        b.append(t(x + 190, y0 + 98, n, 22, c, 'middle', 'bold'))
        b.append(t(x + 190, y0 + 142, code, 17, INK, 'middle', mono=(i < 3)))
        if i:
            b.append(arrow(x - 33, y0 + 120, x - 3, y0 + 120, INK, 3))
    return save('dockerchain.svg', W, H, ''.join(b))


# ---------- 3b. How the Dockerfile builds the image, layer by layer (sizes from docker history) ----------
def fig_dockerlayers():
    W, H = 1700, 1010
    rows = [('FROM ros:jazzy-ros-base', '', 'Base image (downloaded)', 'Ubuntu 24.04 + ROS 2 core: rclpy, DDS, CLI, TF', 889, True),
            ('RUN apt-get install', '  ros-jazzy-turtlebot3-gazebo libgl1-mesa-dri', 'Q1.1: the simulator', 'Gazebo Harmonic, robot models, bridge, GPU driver', 1590, False),
            ('RUN apt-get install', '  ros-jazzy-teleop-twist-keyboard ros-jazzy-rviz2', 'Q1.2: drive and see', 'keyboard teleop, RViz', 45.6, False),
            ('RUN apt-get install', '  ros-jazzy-slam-toolbox ros-jazzy-nav2-map-server', 'Q2.1: mapping', 'slam_toolbox + map saver', 580, False),
            ('RUN apt-get install', '  ros-jazzy-nav2-amcl ...  (9 Nav2 servers)', 'Q3.1: navigation', 'only the servers used, not navigation2 (+629 MB)', 41.9, False),
            ('RUN apt-get install', '  ros-jazzy-nav2-simple-commander', 'Q3.2: goals from Python', 'BasicNavigator, used by go_to.py', 5.23, False),
            ('ARG USER_UID · RUN usermod', 'ENV · RUN echo >> .bashrc · USER · WORKDIR', 'Run as you, ROS ready', 'your UID/GID, .bashrc sources ROS, /ws', 0.004, False)]
    b = [t(20, 40, 'docker/Dockerfile, top to bottom', 22, MUTED, weight='bold'),
         t(690, 40, 'what the instruction adds', 22, MUTED, weight='bold'),
         t(1270, 40, 'layer size (docker history)', 22, MUTED, weight='bold')]
    y = 60
    for ins, pk, what, sub, mb, base in rows:
        hh = 110
        b.append(box(20, y, 650, hh - 14, '#1b1b1a', '#1b1b1a', 2, 6))
        b.append(t(40, y + (40 if pk else 56), ins, 21, '#7CFC9A', mono=True))
        b.append(t(40, y + 74, pk, 18, '#e8e8e8', mono=True))
        b.append(t(690, y + 38, what, 21, INK, weight='bold'))
        b.append(t(690, y + 70, sub, 19, MUTED))
        bw = max(4, mb / 1590 * 280)
        b.append(box(1270, y + 22, bw, 46, '#dadada' if base else TINT[ENV], EXT if base else ENV, 2, 4, '6 4' if base else None))
        lbl = f'{mb / 1000:.2f} GB' if mb >= 1000 else (f'{mb:.0f} MB' if mb >= 10 else ('4 kB' if mb < 1 else f'{mb:.1f} MB'))
        b.append(t(1270 + bw + 12, y + 54, lbl, 21, INK, weight='bold'))
        y += hh
    b.append(f'<line x1="20" y1="{y}" x2="{W - 20}" y2="{y}" stroke="{INK}" stroke-width="2"/>')
    b.append(t(690, y + 40, 'Image x2nav:jazzy', 23, INK, weight='bold'))
    b.append(t(1270, y + 40, '3.15 GB  (0.89 base + 2.26 ours)', 22, INK, weight='bold'))
    notes = ['Every instruction makes one read-only layer, stacked on the one before. Docker caches them: when a slice', 'appended a new RUN at the end, only that layer was built; editing an early RUN rebuilds every layer below it.',
             'Each RUN ends with  rm -rf /var/lib/apt/lists/*  in the same line, so the package lists never reach the image.']
    b.append(lines(20, y + 92, notes, 20, 1.45, fill=INK))
    return save('dockerlayers.svg', W, H, ''.join(b))


# ---------- 0e. Middleware: DDS, and the layers between your code and it ----------
def fig_dds():
    W, H = 1700, 860
    b = []
    procs = [('auto_map', 'Python, ours', "create_publisher('/cmd_vel')", 'rclpy'),
             ('parameter_bridge', 'C++, installed', 'ROS ⇄ Gazebo', 'rclcpp'),
             ('async_slam_toolbox_node', 'C++, installed', "create_subscription('/scan')", 'rclcpp')]
    cw, gap = 340, 30
    for i, (name, kind, code, lib) in enumerate(procs):
        x = 30 + i * (cw + gap)
        b.append(box(x, 20, cw, 520, '#fafafa', MEAS, 3, 12, '10 6'))
        b.append(t(x + cw / 2, 52, name, 21, MEAS, 'middle', 'bold'))
        b.append(t(x + cw / 2, 78, f'one process · {kind}', 17, MUTED, 'middle'))
        rows = [('your code', code, MEAS, True), (lib, 'client library (the API you call)', NAV, False),
                ('rcl', 'C core, shared by rclpy + rclcpp', NAV, False), ('rmw', 'middleware interface (plug-in)', NAV, False),
                ('Fast DDS', 'rmw_fastrtps_cpp, Jazzy default', NAV, False)]
        for k, (tt, sub, c, mono) in enumerate(rows):
            y = 95 + k * 87
            b.append(box(x + 15, y, cw - 30, 75, TINT[c], c, 2, 8))
            b.append(t(x + cw / 2, y + 30, tt, 20, c, 'middle', 'bold'))
            b.append(t(x + cw / 2, y + 58, sub, 15, INK, 'middle', mono=mono))
        b.append(arrow(x + cw / 2, 542, x + cw / 2, 588, ENV, 3))
    b.append(f'<path d="M1105,356 h18 v175 h-18" fill="none" stroke="{NAV}" stroke-width="4"/>')
    b.append(t(1132, 430, 'the', 18, NAV)); b.append(t(1132, 453, 'middle-', 18, NAV)); b.append(t(1132, 476, 'ware', 18, NAV))
    b.append(box(30, 592, 1080, 120, TINT[ENV], ENV, 3))
    b.append(t(50, 628, 'Linux transport: shared memory (same computer: our case) or UDP (network)', 20, ENV, weight='bold'))
    b.append(arrow(200, 680, 545, 680, MEAS, 3, label='/cmd_vel', lx=372, ly=672, lsize=16))
    b.append(arrow(575, 680, 925, 680, MEAS, 3, label='/scan', lx=750, ly=672, lsize=16))
    b.append(t(30, 755, 'Each message goes straight from the publishing process to every', 20, INK, weight='bold'))
    b.append(t(30, 783, 'subscribing process: there is no central server.', 20, INK, weight='bold'))
    b.append(t(30, 825, 'Swap the DDS with one variable (RMW_IMPLEMENTATION=rmw_cyclonedds_cpp): nothing above rmw changes.', 19, MUTED))
    # right panel
    x = 1210
    b.append(box(x, 20, 470, 830, '#fafafa', INK, 2, 12))
    b.append(t(x + 20, 58, 'DDS does two jobs', 23, INK, weight='bold'))
    b.append(t(x + 20, 100, '① Discovery', 21, NAV, weight='bold'))
    b.append(lines(x + 20, 130, ['Each node announces itself:', '"I am auto_map, I publish', '/cmd_vel of type TwistStamped".', 'Same topic + same type +', 'compatible QoS → connected.'], 18))
    b.append(t(x + 20, 278, '② Delivery', 21, NAV, weight='bold'))
    b.append(lines(x + 20, 308, ['Messages flow publisher →', 'subscriber, directly.'], 18))
    b.append(t(x + 20, 385, 'Who can talk to whom', 21, ENV, weight='bold'))
    b.append(lines(x + 20, 415, ['ROS_DOMAIN_ID (default 0):', '  a radio channel; same number', '  = same team', 'ROS_AUTOMATIC_DISCOVERY_RANGE', '  =LOCALHOST (compose.yaml):', '  only this computer'], 18))
    b.append(t(x + 20, 585, 'QoS: how each topic behaves', 21, ENV, weight='bold'))
    b.append(lines(x + 20, 615, ['reliable: lost messages resent', 'best effort: dropped, for fast', '  sensors (auto_map reads /scan', '  with qos_profile_sensor_data)', 'transient local: keeps the last', '  message for late joiners (/map,', '  so RViz opened later gets it)'], 18))
    return save('dds.svg', W, H, ''.join(b))


# ---------- 0f. The minimum ROS 2, and what this project adds on top ----------
def fig_minimum():
    W, H = 1700, 760
    b = []
    rows = [  # top to bottom
        ('This repo', 'src/x2_nav (5 nodes) · 3 launch files · config/*.yaml, *.rviz, *.sdf · worlds/ · maps/', MEAS, ['ours: written for', 'this project'], 1060),
        ('Our apt packages', 'turtlebot3_gazebo + Gazebo · teleop · rviz2 · slam_toolbox · map_server · 9 Nav2 servers · simple_commander', MAP, ['docker/Dockerfile:', 'one RUN per question'], 1060),
        ('ros-base', 'TF · robot_state_publisher · URDF · rosbag2', NAV, ['FROM ros:jazzy-ros-base', '(+ colcon, rosdep)'], 680),
        ('ros-core = the minimum', 'rclpy, rclcpp · rcl · rmw + Fast DDS · message types · launch · ros2 CLI · ament build tools', NAV, ['enough to write, start', 'and connect nodes'], 1060),
        ('Ubuntu 24.04', 'Linux: processes, files, network, GPU driver', ENV, ['the operating system'], 1060),
    ]
    y = 20
    for name, sub, col, why, w in rows:
        b.append(box(30, y, w, 125, TINT[col], col, 3))
        b.append(t(55, y + 48, name, 25, col, weight='bold'))
        b.append(t(55, y + 92, sub, 17, INK))
        b.append(lines(1120, y + 55, why, 20, fill=col, weight='bold'))
        y += 145
    y2 = 20 + 2 * 145
    b.append(box(730, y2, 360, 125, 'white', EXT, 2, 12, '10 6'))
    b.append(t(750, y2 + 45, 'desktop: skipped', 22, EXT, weight='bold'))
    b.append(lines(750, y2 + 80, ['= ros-base + RViz, demos,', 'tutorials. We add rviz2 alone'], 16, fill=MUTED))
    return save('minimum.svg', W, H, ''.join(b))


if __name__ == '__main__':
    for f in (fig_rosstack, fig_dds, fig_minimum, fig_nodestart, fig_dockerchain, fig_dockerlayers, fig_arch, fig_callvsros, fig_layers, fig_birdseye, fig_repo, fig_filetypes, fig_launch, fig_sim, fig_tf, fig_mapping, fig_automap, fig_nav, fig_errors, fig_obstacles):
        f()
    print('figures written to', OUT)
