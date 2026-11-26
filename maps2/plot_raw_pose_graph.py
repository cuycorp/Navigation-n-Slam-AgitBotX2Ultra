"""Draw slam_toolbox's pose graph exactly as published, with nothing added.

Usage (host or container, standard library only):
  python3 maps2/plot_raw_pose_graph.py maps2/house_graph.json maps2/raw_pose_graph.svg

Input: the markers recorded by record_pose_graph.py from /slam_toolbox/graph_visualization.
Each marker is drawn with its own colour and true size (slam_toolbox loop_closure_assistant.cpp:
vertex spheres 0.1 m, edge lines 0.05 m wide). No map, no route, no edge classification:
the only addition is a 1 m scale bar and a caption below the drawing, outside the data.
"""
import json, sys
from pathlib import Path

SPHERE_M, LINE_M = 0.1, 0.05   # marker sizes set in slam_toolbox loop_closure_assistant.cpp
S, PAD = 120, 0.5              # pixels per metre, margin in metres


def rgba(c):
    return f'rgb({int(c[0] * 255)},{int(c[1] * 255)},{int(c[2] * 255)})', c[3]


def main(graph_path, svg_path):
    markers = [m for m in json.loads(Path(graph_path).read_text())['markers'] if m['action'] == 0]
    pts = [m['position'] for m in markers if m['type'] == 2] + \
          [p for m in markers if m['type'] == 5 for p in m['points']]
    x0, x1 = min(p[0] for p in pts) - PAD, max(p[0] for p in pts) + PAD
    y0, y1 = min(p[1] for p in pts) - PAD, max(p[1] for p in pts) + PAD
    W, H = (x1 - x0) * S, (y1 - y0) * S
    X = lambda x: (x - x0) * S
    Y = lambda y: H - (y - y0) * S
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H + 70:.0f}" '
           f'width="{W:.0f}" height="{H + 70:.0f}" font-family="DejaVu Sans, Arial" font-size="20">',
           '<rect width="100%" height="100%" fill="white"/>']
    for m in markers:                              # LINE_LIST first, spheres on top (as in RViz)
        if m['type'] == 5 and m['points']:
            col, a = rgba(m['color'])
            p = m['points']
            for (ax, ay), (bx, by) in zip(p[0::2], p[1::2]):
                out.append(f'<line x1="{X(ax):.1f}" y1="{Y(ay):.1f}" x2="{X(bx):.1f}" y2="{Y(by):.1f}" '
                           f'stroke="{col}" stroke-opacity="{a}" stroke-width="{LINE_M * S:.1f}"/>')
    for m in markers:
        if m['type'] == 2:
            col, a = rgba(m['color'])
            out.append(f'<circle cx="{X(m["position"][0]):.1f}" cy="{Y(m["position"][1]):.1f}" '
                       f'r="{SPHERE_M / 2 * S:.1f}" fill="{col}" fill-opacity="{a}"/>')
    n_v = sum(1 for m in markers if m['type'] == 2)
    n_e = sum(len(m['points']) // 2 for m in markers if m['type'] == 5)
    out.append(f'<line x1="20" y1="{H + 20}" x2="{20 + S}" y2="{H + 20}" stroke="#111" stroke-width="4"/>'
               f'<text x="{30 + S}" y="{H + 27}">1 m</text>')
    out.append(f'<text x="20" y="{H + 58}" fill="#555">Raw /slam_toolbox/graph_visualization, frame map: '
               f'{n_v} vertex spheres, {n_e} edges, colours as published. Nothing added.</text>')
    out.append('</svg>')
    Path(svg_path).write_text('\n'.join(out))
    print(f'{n_v} vertices, {n_e} edges -> {svg_path}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
