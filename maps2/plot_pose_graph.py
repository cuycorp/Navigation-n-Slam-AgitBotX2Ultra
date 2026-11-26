"""Draw slam_toolbox's pose graph over the saved map, and print checks for errors.

Usage (host or container, needs only numpy):
  python3 maps2/plot_pose_graph.py maps2/house.yaml maps2/house_graph.json maps2/house_pose_graph.svg [config/map_route.yaml]

Inputs: the map saved by map_saver (.yaml + .pgm) and the graph recorded by
record_pose_graph.py (/slam_toolbox/graph_visualization).
Optional: the route driven by auto_map. The robot follows it on odometry, so a node far from the
route (> DRIFT m) means slam_toolbox placed that scan in the wrong spot (bad scan match).
Output: an SVG (map in grey, nodes, edges coloured by kind) and a summary JSON next to it.
"""
import base64, json, math, sys, zlib, struct
from pathlib import Path
import numpy as np

DRIFT = 0.3     # m: node further than this from the planned route = suspicious pose
LONG_GAP = 25   # a cross-link between nodes more than 25 ids apart = a link to an earlier pass (loop closure)


def read_yaml(path):
    meta = {}
    for line in Path(path).read_text().splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    meta['resolution'] = float(meta['resolution'])
    meta['origin'] = [float(x) for x in meta['origin'].strip('[]').split(',')]
    return meta


def read_pgm(path):
    data = Path(path).read_bytes()
    parts, i = [], 0
    while len(parts) < 4:                      # magic, width, height, maxval (skip comments)
        while data[i:i+1].isspace():
            i += 1
        if data[i:i+1] == b'#':
            i = data.index(b'\n', i) + 1
            continue
        j = i
        while not data[j:j+1].isspace():
            j += 1
        parts.append(data[i:j]); i = j
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(data[i+1:i+1+w*h], dtype=np.uint8).reshape(h, w)


def png_base64(img):
    h, w = img.shape
    raw = b''.join(b'\x00' + img[r].tobytes() for r in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    return base64.b64encode(png).decode()


def seg_dist(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    L = ax * ax + ay * ay
    s = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L))
    return math.dist(p, (a[0] + s * ax, a[1] + s * ay))


def main(yaml_path, graph_path, svg_path, route_path=None):
    meta = read_yaml(yaml_path)
    img = read_pgm(Path(yaml_path).parent / meta['image'])
    res, (ox, oy, _) = meta['resolution'], meta['origin']
    h, w = img.shape

    markers = json.loads(Path(graph_path).read_text())['markers']
    verts = {m['id']: tuple(m['position']) for m in markers if m['ns'] == 'slam_toolbox'}
    lookup = {(round(x, 4), round(y, 4)): vid for vid, (x, y) in verts.items()}
    edges = []
    for m in markers:
        if m['ns'] != 'slam_toolbox_edges':
            continue
        pts = m['points']
        for a, b in zip(pts[0::2], pts[1::2]):
            ia = lookup.get((round(a[0], 4), round(a[1], 4)))
            ib = lookup.get((round(b[0], 4), round(b[1], 4)))
            gap = abs(ia - ib) if ia is not None and ib is not None else None
            edges.append((a, b, gap))

    ids = sorted(verts)
    steps = [math.dist(verts[a], verts[b]) for a, b in zip(ids, ids[1:])]
    seq = [e for e in edges if e[2] == 1]
    cross = [e for e in edges if e[2] is not None and e[2] > 1]
    longgap = [e for e in cross if e[2] > LONG_GAP]

    def cell(x, y):
        c, r = int((x - ox) / res), h - 1 - int((y - oy) / res)
        return img[r, c] if 0 <= r < h and 0 <= c < w else None
    off_free = [vid for vid, (x, y) in verts.items() if cell(x, y) != 254]

    route, drift = [], {}
    if route_path:
        import yaml
        r = yaml.safe_load(Path(route_path).read_text())
        sx, sy = r['spawn']
        route = [(w[0] - sx, w[1] - sy) for w in r['waypoints']]     # map frame = world - spawn
        route = [(0.0, 0.0)] + route
        drift = {vid: min(seg_dist(p, a, b) for a, b in zip(route, route[1:])) for vid, p in verts.items()}

    summary = {
        'nodes': len(verts), 'edges': len(edges), 'sequential_edges': len(seq),
        'cross_links': len(cross), f'cross_links_gap_gt_{LONG_GAP}': len(longgap),
        'unmatched_edges': sum(1 for e in edges if e[2] is None),
        'trajectory_length_m': round(sum(steps), 2),
        'mean_step_m': round(float(np.mean(steps)), 3) if steps else 0,
        'max_step_m': round(max(steps), 3) if steps else 0,
        'max_step_between_ids': list(max(zip(steps, zip(ids, ids[1:])))[1]) if steps else None,
        'longest_cross_link_m': round(max((math.dist(a, b) for a, b, _ in cross), default=0), 3),
        'nodes_not_on_free_cells': len(off_free),
        'map_size_cells': [w, h], 'map_size_m': [round(w * res, 2), round(h * res, 2)],
        'cells_free': int((img == 254).sum()), 'cells_occupied': int((img == 0).sum()),
        'cells_unknown': int((img == 205).sum()),
    }
    if drift:
        bad = sorted(v for v, d in drift.items() if d > DRIFT)
        summary.update({'route_deviation_mean_m': round(float(np.mean(list(drift.values()))), 3),
                        'route_deviation_max_m': round(max(drift.values()), 3),
                        f'nodes_off_route_gt_{DRIFT}m': len(bad),
                        'off_route_node_ids': [bad[0], bad[-1]] if bad else []})

    S = 120 / 1.0                                  # pixels per metre in the SVG
    W, H = w * res * S, h * res * S
    X = lambda x: (x - ox) * S
    Y = lambda y: H - (y - oy) * S
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H + 150:.0f}" '
           f'width="{W:.0f}" height="{H + 150:.0f}" font-family="DejaVu Sans, Arial" font-size="22">',
           f'<rect width="100%" height="100%" fill="white"/>',
           f'<image href="data:image/png;base64,{png_base64(img)}" x="0" y="0" width="{W:.0f}" height="{H:.0f}" '
           f'style="image-rendering:pixelated" opacity="0.55"/>']
    if route:
        pts = ' '.join(f'{X(x):.1f},{Y(y):.1f}' for x, y in route)
        out.append(f'<polyline points="{pts}" fill="none" stroke="#1a9e3a" stroke-width="3" stroke-dasharray="10 7" opacity="0.9"/>')
    for a, b, g in seq:
        out.append(f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(b[0]):.1f}" y2="{Y(b[1]):.1f}" stroke="#1f5bd8" stroke-width="3"/>')
    for a, b, g in cross:
        col = '#d62828' if g > LONG_GAP else '#e68c00'
        out.append(f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(b[0]):.1f}" y2="{Y(b[1]):.1f}" stroke="{col}" stroke-width="2" opacity="0.8"/>')
    for vid, (x, y) in verts.items():
        off = drift.get(vid, 0) > DRIFT
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{8 if off else 5}" fill="{"#c2185b" if off else "#111"}"/>')
    first = verts[ids[0]]
    out.append(f'<circle cx="{X(first[0]):.1f}" cy="{Y(first[1]):.1f}" r="13" fill="none" stroke="#1a9e3a" stroke-width="5"/>')
    out.append(f'<text x="{X(first[0]) + 16:.1f}" y="{Y(first[1]) - 14:.1f}" fill="#1a9e3a" font-weight="bold">start (node {ids[0]})</text>')
    legend = [('#111', 'node: one scan pose', 'dot'), ('#1f5bd8', 'sequential edge (odometry + scan match)', 'line'),
              ('#e68c00', f'cross-link, nearby pass (gap ≤ {LONG_GAP} nodes)', 'line'),
              ('#d62828', f'loop closure / earlier pass (gap > {LONG_GAP})', 'line')]
    if route:
        legend += [('#1a9e3a', 'planned route (what odometry followed)', 'dash'),
                   ('#c2185b', f'node > {DRIFT} m from the route (suspect pose)', 'dot')]
    for k, (col, text, kind) in enumerate(legend):
        lx, y0 = 20 + (k % 2) * W / 2, H + 40 + (k // 2) * 40
        if kind == 'dot':
            out.append(f'<circle cx="{lx + 12}" cy="{y0 - 7}" r="6" fill="{col}"/>')
        else:
            dash = ' stroke-dasharray="8 5"' if kind == 'dash' else ''
            out.append(f'<line x1="{lx}" y1="{y0 - 7}" x2="{lx + 30}" y2="{y0 - 7}" stroke="{col}" stroke-width="5"{dash}/>')
        out.append(f'<text x="{lx + 38}" y="{y0}">{text}</text>')
    out.append('</svg>')
    Path(svg_path).write_text('\n'.join(out))
    Path(svg_path).with_suffix('.summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main(*sys.argv[1:5])
