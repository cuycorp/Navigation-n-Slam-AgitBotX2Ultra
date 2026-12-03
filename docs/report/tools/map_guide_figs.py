"""Figures for docs/report/map_guide.md (all SVG, written to docs/report/figures/).

Usage (from the repository root): python3 docs/report/tools/map_guide_figs.py
Needs maps/, maps2/ (map, graph JSON, pose graph SVG from maps2/plot_pose_graph.py).
"""
import sys
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'maps2'))
from plot_pose_graph import read_pgm, read_yaml, png_base64  # noqa: E402

OUT = ROOT / 'docs/report/figures'
FONT = "font-family=\"DejaVu Sans, Arial, sans-serif\""
RED, ORANGE, GREEN, GREY, BLUE, INK = '#d62828', '#e68c00', '#1a9e3a', '#7a7a75', '#1f5bd8', '#1b1b1a'
SEV = {RED: 'error', ORANGE: 'cause / symptom', GREEN: 'healthy', GREY: 'not an error'}


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT}>'
            f'<rect width="100%" height="100%" fill="white"/>{body}</svg>')


def t(x, y, s, size=26, fill=INK, anchor='start', weight='normal', italic=False):
    st = ' font-style="italic"' if italic else ''
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}"{st}>{escape(s)}</text>'


def lines(x, y, rows, size=26, gap=1.3, **kw):
    return ''.join(t(x, y + i * size * gap, r, size, **kw) for i, r in enumerate(rows))


def box(x, y, w, h, fill='white', stroke=INK, sw=3, r=14, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'


def arrow(x1, y1, x2, y2, col=INK, sw=4):
    return (f'<defs><marker id="a{col[1:]}" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" refX="18" refY="11" orient="auto">'
            f'<path d="M0,0 L22,11 L0,22 z" fill="{col}"/></marker></defs>'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{sw}" marker-end="url(#a{col[1:]})"/>')


def badge(x, y, n, col, r=26):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" stroke="white" stroke-width="4"/>'
            + t(x, y + r * 0.38, str(n), int(r * 1.15), 'white', 'middle', 'bold'))


def label(x, y, s, size=24, col=INK, anchor='middle'):
    w = len(s) * size * 0.6 + 16
    x0 = x - w / 2 if anchor == 'middle' else x
    return (f'<rect x="{x0:.0f}" y="{y - size}" width="{w:.0f}" height="{size * 1.4:.0f}" rx="6" fill="white" '
            f'fill-opacity="0.88" stroke="{col}" stroke-width="2"/>' + t(x0 + w / 2, y, s, size, col, 'middle', 'bold'))


# ---------- Fig. A: what a run saves, what to keep ----------
def fig_files():
    W, H = 1700, 1010
    b = [t(30, 50, 'What a mapping run produces, and what to keep', 34, weight='bold')]
    b.append(box(30, 90, 430, 880, '#f4f6fa', '#9aa3b5'))
    b.append(t(245, 140, 'DURING THE RUN', 28, '#4a5468', 'middle', 'bold'))
    b.append(t(245, 175, '(live, in memory)', 24, '#4a5468', 'middle', italic=True))
    live = [('LiDAR scans', '/scan, 5 per second'), ('Wheel odometry', '/odom'), ('Pose graph', 'nodes + edges, growing'),
            ('Occupancy map', '/map, redrawn every 5 s')]
    for i, (a, c) in enumerate(live):
        y = 220 + i * 175
        b.append(box(60, y, 370, 140, 'white', '#9aa3b5', 2))
        b.append(t(245, y + 60, a, 28, INK, 'middle', 'bold'))
        b.append(t(245, y + 100, c, 23, '#4a5468', 'middle'))
    b.append(arrow(470, 520, 555, 520, INK, 5))
    b.append(t(512, 495, 'save', 24, INK, 'middle', italic=True))
    groups = [
        (GREEN, '#eef8f0', 'KEEP: needed to navigate', ['house.pgm: the floor picture', 'house.yaml: its scale and position in the world'],
         'used by Nav2: map_server → AMCL, planner, costmaps'),
        (ORANGE, '#fff4e3', 'KEEP ONLY IF you will extend the map or relocalize',
         ['house.posegraph: the graph and the mapper state', 'house.data: every raw scan'],
         'used by slam_toolbox; often deleted once the map is final'),
        (BLUE, '#eef4ff', 'ANALYSIS ONLY: not needed to run anything',
         ['house_graph.json: the graph as numbers', 'house_pose_graph.svg / .png / .summary.json: drawing + checks'], 'used by you, to check the map quality'),
        (GREY, '#f2f2ef', 'NOT SAVED: lost when the run ends',
         ['odometry history, timing, match scores', 'true robot path (Gazebo)'], 'record them with ros2 bag if you need them'),
    ]
    for i, (col, bg, head, files, use) in enumerate(groups):
        y = 90 + i * 225
        b.append(box(570, y, 1100, 205, bg, col, 4, dash='12 8' if col == GREY else None))
        b.append(t(595, y + 42, head, 28, col, weight='bold'))
        b.append(lines(615, y + 88, ['•  ' + f for f in files], 25))
        b.append(t(615, y + 182, '→ ' + use, 24, '#4a5468', italic=True))
    return svg(W, H, ''.join(b))


# ---------- Fig. B: how the yaml places the picture in the world ----------
def fig_yaml():
    meta = read_yaml(ROOT / 'maps2/house.yaml')
    img = read_pgm(ROOT / 'maps2' / meta['image'])
    h, w = img.shape
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    k = 3                                        # svg px per cell
    L, T = 60, 90
    IW, IH = w * k, h * k
    W, H = L + IW + 640, T + IH + 120
    b = [t(30, 50, 'How house.yaml places house.pgm in the world', 34, weight='bold')]
    b.append(f'<image href="data:image/png;base64,{png_base64(img)}" x="{L}" y="{T}" width="{IW}" height="{IH}" style="image-rendering:pixelated"/>')
    b.append(f'<rect x="{L}" y="{T}" width="{IW}" height="{IH}" fill="none" stroke="{INK}" stroke-width="2"/>')
    # origin = bottom-left pixel
    b.append(f'<circle cx="{L}" cy="{T + IH}" r="14" fill="{RED}"/>')
    b.append(label(L + 20, T + IH - 30, f'origin: [{ox}, {oy}, 0] = position of this corner pixel, in metres', 22, RED, 'start'))
    # map frame (0,0)
    mx, my = L + (0 - ox) / res * k, T + IH - (0 - oy) / res * k
    b.append(arrow(mx, my, mx + 110, my, RED, 6) + arrow(mx, my, mx, my - 110, GREEN, 6))
    b.append(t(mx + 118, my + 8, 'x', 26, RED, weight='bold') + t(mx - 8, my - 120, 'y', 26, GREEN, weight='bold'))
    b.append(f'<circle cx="{mx}" cy="{my}" r="10" fill="{INK}"/>')
    b.append(label(mx + 40, my + 70, '(0, 0) of the map frame = where mapping started', 22, INK, 'start'))
    # dimensions
    yb = T + IH + 45
    b.append(arrow(L + IW / 2, yb, L + IW, yb, INK, 3) + arrow(L + IW / 2, yb, L, yb, INK, 3))
    b.append(t(L + IW / 2, yb + 40, f'{w} pixels × resolution {res:.2f} m = {w * res:.2f} m', 25, INK, 'middle', 'bold'))
    xl = L + IW + 40
    b.append(arrow(xl, T + IH / 2, xl, T, INK, 3) + arrow(xl, T + IH / 2, xl, T + IH, INK, 3))
    b.append(lines(xl + 20, T + IH / 2 - 10, [f'{h} px × {res:.2f} m', f'= {h * res:.1f} m'], 25, weight='bold'))
    # one cell zoom
    zx, zy = L + IW + 270, T + 20
    b.append(box(zx, zy, 280, 250, '#fafafa', INK, 2, 8))
    for i in range(4):
        for j in range(4):
            c = ['#ffffff', '#000000', '#cdcdcd'][(i * 3 + j) % 3 if i == 1 else (0 if j < 3 else 1)]
            b.append(f'<rect x="{zx + 40 + j * 50}" y="{zy + 20 + i * 40}" width="50" height="40" fill="{c}" stroke="#999"/>')
    b.append(lines(zx + 140, zy + 205, ['1 pixel = 1 cell', '= 5 cm × 5 cm'], 22, anchor='middle', weight='bold'))
    # colour legend
    ly = T + 330
    for i, (c, s) in enumerate([('#fefefe', 'white 254 = free'), ('#000000', 'black 0 = occupied'), ('#cdcdcd', 'grey 205 = unknown')]):
        b.append(f'<rect x="{zx}" y="{ly + i * 48}" width="34" height="34" fill="{c}" stroke="{INK}"/>' + t(zx + 46, ly + 26 + i * 48, s, 23))
    return svg(W, H, ''.join(b))


# ---------- Fig. C: grey value -> free / unknown / occupied ----------
def fig_thresholds():
    W, H = 1600, 330
    x0, x1 = 120, 1480
    X = lambda p: x0 + p * (x1 - x0)
    b = [t(30, 46, 'How a grey pixel is read:  darkness p = (255 − pixel) / 255', 30, weight='bold')]
    y = 150
    b.append(f'<rect x="{X(0)}" y="{y}" width="{X(0.196) - X(0)}" height="60" fill="#ffffff" stroke="{GREEN}" stroke-width="4"/>')
    b.append(f'<rect x="{X(0.196)}" y="{y}" width="{X(0.65) - X(0.196)}" height="60" fill="#cdcdcd" stroke="{GREY}" stroke-width="2"/>')
    b.append(f'<rect x="{X(0.65)}" y="{y}" width="{X(1) - X(0.65)}" height="60" fill="#1b1b1a"/>')
    b.append(t((X(0) + X(0.196)) / 2, y + 40, 'FREE', 26, GREEN, 'middle', 'bold'))
    b.append(t((X(0.196) + X(0.65)) / 2, y + 40, 'UNKNOWN', 26, INK, 'middle', 'bold'))
    b.append(t((X(0.65) + X(1)) / 2, y + 40, 'OCCUPIED', 26, 'white', 'middle', 'bold'))
    for p, s in [(0.196, 'free_thresh 0.196'), (0.65, 'occupied_thresh 0.65')]:
        b.append(f'<line x1="{X(p)}" y1="{y - 10}" x2="{X(p)}" y2="{y + 95}" stroke="{RED}" stroke-width="4"/>')
        b.append(t(X(p), y + 125, s, 24, RED, 'middle', 'bold'))
    b.append(t(X(0), y + 125, 'p = 0', 22, GREY, 'middle') + t(X(1), y + 125, 'p = 1', 22, GREY, 'middle'))
    for p, s in [(0.004, 'white 254'), (0.196, 'grey 205'), (1.0, 'black 0')]:
        xx = X(p) + (14 if s.startswith('grey') else 0)
        b.append(f'<path d="M{xx - 13},{y - 48} L{xx + 13},{y - 48} L{xx},{y - 22} z" fill="{BLUE}"/>')
        b.append(t(xx, y - 58, s, 23, BLUE, 'middle', 'bold'))
    b.append(t(W / 2, H - 20, 'Grey 205 has p = 0.19608, just above 0.196: that is why free_thresh is 0.196 and not 0.2.', 23, '#4a5468', 'middle', italic=True))
    return svg(W, H, ''.join(b))


# ---------- Fig. D: from scans to map, and where errors enter ----------
def fig_pipeline():
    W, H = 1870, 720
    steps = [('1  New node', ['every 0.2 m or 0.2 rad:', 'store the scan + the', 'pose from odometry']),
             ('2  Scan match', ['align it with the last', 'scans, correct the pose', '→ sequential edge']),
             ('3  Loop closure', ['back in a known place?', 'match with old scans', '→ loop-closure edge']),
             ('4  Optimize', ['move all nodes so', 'every edge agrees', 'as well as possible']),
             ('5  Paint the map', ['draw each scan at its', "node's pose → free /", 'occupied / unknown'])]
    bw, gap, y = 320, 50, 160
    b = [t(30, 50, 'How the pose graph becomes the map, and where errors get in', 34, weight='bold')]
    for i, (head, body) in enumerate(steps):
        x = 30 + i * (bw + gap)
        b.append(box(x, y, bw, 220, '#eef4ff', BLUE, 4))
        b.append(t(x + 18, y + 48, head, 28, BLUE, weight='bold'))
        b.append(lines(x + 18, y + 100, body, 24))
        if i < 4:
            b.append(arrow(x + bw + 4, y + 110, x + bw + gap - 6, y + 110, INK, 5))
    # optimizer feeds back to node poses
    x4 = 30 + 3 * (bw + gap) + bw / 2
    x1 = 30 + bw / 2
    b.append(f'<path d="M{x4},{y} C{x4},{y - 72} {x1},{y - 72} {x1},{y - 4}" fill="none" stroke="{BLUE}" stroke-width="3" stroke-dasharray="10 7"/>')
    b.append(t((x1 + x4) / 2, y - 62, 'step 4 sends corrected poses back to every node', 22, BLUE, 'middle', italic=True))
    errs = [(1, ['Few walls within the', '3.5 m LiDAR range →', 'weak match → the node', 'slides off (drift)']),
            (2, ['No closure → drift is', 'never fixed.', 'Wrong closure → two', 'places pulled together']),
            (4, ['A misplaced node paints', 'its walls in the wrong', 'place → doubled,', 'smeared walls'])]
    ey = y + 290
    for i, rows in errs:
        x = 30 + i * (bw + gap)
        b.append(arrow(x + bw / 2, y + 224, x + bw / 2, ey - 6, RED, 4))
        b.append(box(x, ey, bw, 200, '#fdeeee', RED, 3))
        b.append(t(x + 18, ey + 40, 'what goes wrong' if i < 4 else 'what you see', 24, RED, weight='bold'))
        b.append(lines(x + 18, ey + 80, rows, 23))
    b.append(arrow(30 + 2 * (bw + gap) + bw + 4, ey + 100, 30 + 4 * (bw + gap) - 6, ey + 100, RED, 4))
    b.append(t(30 + 3 * (bw + gap) + bw / 2, ey + 85, 'shows up as', 22, RED, 'middle', italic=True))
    return svg(W, H, ''.join(b))


# ---------- Fig. E: final map vs new map, labelled ----------
ROOMS = [('west room', -4.3, -1.6), ('north-west room', -1.2, 4.6), ('corridor', 1.5, 1.05),
         ('courtyard (start)', 0.6, -0.55), ('north-east rooms', 6.6, 4.9), ('south-east room', 8.0, -2.0),
         ('outside: never seen', 2.5, -3.2)]
NE_BOX = (1.85, 1.6, 10.0, 5.85)


def map_panel(yaml_path, x0, y0, k, title, ne_col, ne_note):
    meta = read_yaml(yaml_path)
    img = read_pgm(Path(yaml_path).parent / meta['image'])
    h, w = img.shape
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    X = lambda x: x0 + (x - ox) / res * k
    Y = lambda y: y0 + h * k - (y - oy) / res * k
    b = [t(x0, y0 - 18, title, 30, weight='bold')]
    b.append(f'<image href="data:image/png;base64,{png_base64(img)}" x="{x0}" y="{y0}" width="{w * k}" height="{h * k}" style="image-rendering:pixelated"/>')
    b.append(f'<rect x="{x0}" y="{y0}" width="{w * k}" height="{h * k}" fill="none" stroke="{INK}" stroke-width="2"/>')
    ax, ay, bx, by = NE_BOX
    bx, by = min(bx, ox + w * res - 0.04), min(by, oy + h * res - 0.04)
    b.append(f'<rect x="{X(ax):.0f}" y="{Y(by):.0f}" width="{X(bx) - X(ax):.0f}" height="{Y(ay) - Y(by):.0f}" fill="none" stroke="{ne_col}" stroke-width="7" stroke-dasharray="16 9"/>')
    for name, x, y in ROOMS:
        if name == 'north-east rooms':
            continue
        b.append(label(X(x), Y(y), name, 22, '#4a5468'))
    b.append(label(X(5.7), Y(3.3), ne_note, 24, ne_col))
    b.append(label(X(5.7), Y(4.6), 'north-east rooms', 22, ne_col))
    return ''.join(b), w * k, h * k


def fig_maps():
    k = 3
    p1, w1, h1 = map_panel(ROOT / 'maps/house.yaml', 20, 70, k, 'Final map (maps/, run 1)', GREEN, 'clean single walls')
    p2, w2, h2 = map_panel(ROOT / 'maps2/house.yaml', 20 + w1 + 50, 70, k, 'New map (maps2/, run 5)', RED, 'smeared, inner room missing')
    W, H = 20 + w1 + 50 + w2 + 20, 70 + max(h1, h2) + 90
    y = H - 35
    leg = ''
    for i, (c, s) in enumerate([('#fefefe', 'free'), ('#000000', 'occupied (wall)'), ('#cdcdcd', 'unknown')]):
        leg += f'<rect x="{20 + i * 270}" y="{y - 26}" width="32" height="32" fill="{c}" stroke="{INK}"/>' + t(64 + i * 270, y, s, 24)
    leg += f'<line x1="{850}" y1="{y - 10}" x2="{850 + 20 * k}" y2="{y - 10}" stroke="{INK}" stroke-width="8"/>' + t(850 + 20 * k + 14, y, '1 m', 24)
    leg += (f'<rect x="1000" y="{y - 26}" width="46" height="32" fill="none" stroke="{GREEN}" stroke-width="5" stroke-dasharray="10 6"/>' + t(1056, y, 'good', 24)
            + f'<rect x="1150" y="{y - 26}" width="46" height="32" fill="none" stroke="{RED}" stroke-width="5" stroke-dasharray="10 6"/>' + t(1206, y, 'error', 24)
            + t(W - 20, y, 'north is up', 24, GREY, 'end', italic=True))
    return svg(W, H, p1 + p2 + leg)


# ---------- Fig. F: pose graph with numbered observations ----------
CALLOUTS = [  # n, colour, badge (map x, y), targets [(kind, params)], key text
    (1, RED, [(5.6, 3.3)], [('ellipse', (5.6, 3.35, 1.05, 1.25))],
     'North-east room: nodes 200–263 sit up to 1.6 m inside the planned route (dashed green). The room is drawn too small.'),
    (2, RED, [(2.4, 4.4)], [('rect', (3.0, 2.4, 4.35, 5.7)), ('rect', (4.35, 5.12, 9.95, 5.72))],
     'Walls painted from those misplaced scans: doubled and speckled. The small inner room is missing.'),
    (3, ORANGE, [(7.3, 3.4)], [],
     'No loop closure (red line) inside this room, so nothing pulled the drifting nodes back.'),
    (4, ORANGE, [(6.9, 2.15)], [('ring', (5.97, 1.52))],
     'Nodes 267 → 268: a 0.49 m jump (a normal step is 0.2 m), where the matcher snapped back in the corridor.'),
    (5, GREEN, [(3.7, -1.0)], [('ring', (3.1, 0.15)), ('ring', (2.3, 0.3))],
     'Loop closures where the robot passed twice: short lines between the same places. Good.'),
    (6, GREEN, [(-3.4, -2.6), (7.1, -3.5)], [('ring', (-4.35, -1.5)), ('ring', (8.0, -2.4))],
     'West room and south-east room: nodes on the route, thin single walls. Good.'),
    (7, GREY, [(1.3, -1.45)], [('ring', (1.68, -0.48))],
     'Nodes 361–362 on grey cells: floor never confirmed free (no wall within 3.5 m). Not a pose error.'),
    (8, GREY, [(0.3, -3.3)], [],
     'Grey area: outside the house, never seen by the LiDAR. Normal.'),
]


def fig_pose_graph():
    base = (ROOT / 'maps2/house_pose_graph.svg').read_text()
    meta = read_yaml(ROOT / 'maps2/house.yaml')
    img = read_pgm(ROOT / 'maps2' / meta['image'])
    h = img.shape[0]
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    S = 120
    HH = h * res * S
    X = lambda x: (x - ox) * S
    Y = lambda y: HH - (y - oy) * S
    head = base[:base.index('>') + 1]
    W = float(head.split('width="')[1].split('"')[0])
    old_h = float(head.split('height="')[1].split('"')[0])
    key_h = 110 + 52 * len(CALLOUTS)
    new_h = old_h + key_h
    body = base[base.index('>') + 1:base.rindex('</svg>')]
    a = []
    for n, col, badges, targets, _ in CALLOUTS:
        for ti, (kind, p) in enumerate(targets):
            bx, by = badges[min(ti, len(badges) - 1)]
            if kind == 'ellipse':
                cx, cy, rx, ry = p
                a.append(f'<ellipse cx="{X(cx):.0f}" cy="{Y(cy):.0f}" rx="{rx * S:.0f}" ry="{ry * S:.0f}" fill="none" stroke="{col}" stroke-width="6" stroke-dasharray="14 8"/>')
                tx, ty = X(cx) - rx * S * 0.7, Y(cy) - ry * S * 0.7
            elif kind == 'rect':
                x0, y0, x1, y1 = p
                a.append(f'<rect x="{X(x0):.0f}" y="{Y(y1):.0f}" width="{(x1 - x0) * S:.0f}" height="{(y1 - y0) * S:.0f}" fill="none" stroke="{col}" stroke-width="6" stroke-dasharray="14 8"/>')
                tx, ty = X(x0), Y((y0 + y1) / 2)
            else:
                cx, cy = p
                a.append(f'<circle cx="{X(cx):.0f}" cy="{Y(cy):.0f}" r="42" fill="none" stroke="{col}" stroke-width="6"/>')
                tx, ty = X(cx), Y(cy)
            if kind != 'ellipse':
                a.append(f'<line x1="{X(bx):.0f}" y1="{Y(by):.0f}" x2="{tx:.0f}" y2="{ty:.0f}" stroke="{col}" stroke-width="4"/>')
    for n, col, badges, _, _ in CALLOUTS:
        for bx, by in badges:
            a.append(badge(X(bx), Y(by), n, col, 30))
    ky = old_h + 20
    a.append(f'<line x1="20" y1="{ky}" x2="{W - 20}" y2="{ky}" stroke="#d0d0cc" stroke-width="3"/>')
    sev = ''.join(f'<circle cx="{40 + i * 330}" cy="{ky + 40}" r="13" fill="{c}"/>' + t(62 + i * 330, ky + 49, s, 26, c, weight='bold')
                  for i, (c, s) in enumerate(SEV.items()))
    a.append(sev)
    for i, (n, col, _, _, text) in enumerate(CALLOUTS):
        yy = ky + 100 + i * 52
        a.append(badge(42, yy - 9, n, col, 21) + t(80, yy, text, 27))
    head = head.replace(f'height="{old_h:.0f}"', f'height="{new_h:.0f}"').replace(f' {old_h:.0f}"', f' {new_h:.0f}"')
    return head + body + ''.join(a) + '</svg>'


if __name__ == '__main__':
    for name, fn in [('map_guide_files', fig_files), ('map_guide_yaml', fig_yaml), ('map_guide_thresholds', fig_thresholds),
                     ('map_guide_pipeline', fig_pipeline), ('map_guide_maps', fig_maps), ('map_guide_pose_graph', fig_pose_graph)]:
        (OUT / f'{name}.svg').write_text(fn())
        print('wrote', name)
