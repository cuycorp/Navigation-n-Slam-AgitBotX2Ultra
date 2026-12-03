# Route options: measured results (2026-11-11)

All runs headless, same slam_toolbox settings (`config/slam.yaml`), same machine. Maps compared with the true walls of `turtlebot3_house/model.sdf`; true final pose from Gazebo.

| Route | Length / time | Turning in place | Grey inside | Walls found | Within 10 cm | 95th pct | Graph cross-links | End error SLAM / odom |
|---|---|---|---|---|---|---|---|---|
| A run 1 | 90 m / 579 s | 2,882° (28 turns ≥ 45°) | 3.3 % | 94.5 % | 91.0 % | 15 cm | – | 2.6 / 4.0 cm |
| A run 2 | 90 m / 601 s | same | 3.5 % | 99.9 % | 80.0 % | 160 cm | 148 | 3.4 / 5.9 cm |
| B run 1 | 93 m / 651 s | 3,763° (41) | 10.0 % | 61.8 % | 42.8 % | 165 cm | 140 | 18.2 / 12.8 cm |
| B run 2 | 93 m / 631 s | same | 11.9 % | 60.8 % | 41.0 % | 160 cm | 142 | 6.9 / 11.9 cm |
| C run 1 | 110 m / 765 s | 3,842° (39) | 2.0 % | 65.4 % | 58.9 % | 100 cm | 232 | 1.9 / 7.9 cm |
| C run 2 | 110 m / 743 s | same | 2.8 % | 72.1 % | 58.5 % | 110 cm | 217 | 5.0 / 10.1 cm |
| D | 84 m / 590 s | 2,474° (25) | 1.9 % | 94.9 % | 82.7 % | 100 cm | 165 | 1.1 / 6.8 cm |
| D.1 | 84 m / 516 s | 1,035° (10), ramped | 2.0 % | 96.3 % | **95.8 %** | **10 cm** | 155 | 2.1 / **1.7 cm** |
| D.2 | 107 m / 878 s | 2,046° (19), slow + ramped | **1.0 %** | 95.9 % | 92.2 % | 15 cm | 90 | 16.9 / 1.8 cm |

Cross-links: pose-graph constraints between poses that are not consecutive (loop closures and links to earlier passes), from `/slam_toolbox/graph_visualization`.

## Decision (2026-11-12)

The user chose **D.1** as the main route: copied to `config/map_route.yaml`, and `make auto-map` now passes `pass_through:=true angular_accel:=1.5`.

Ranking against the five route criteria (1 = best):

| Criterion | A | B | C | D | D.1 | D.2 |
|---|---|---|---|---|---|---|
| Drive slowly and smoothly | 4 | 6 | 5 | 3 | 2 | 1 |
| Scan every corner | 4 | 6 | 5 | 3 | 2 | 1 |
| Overlap your paths | 3 | 6 | 5 | 2 | 1 | 4 |
| Coverage vs revisits | 3 | 5 | 6 | 2 | 1 | 4 |
| Corridors are risky for loops | 4 | 6 | 5 | 1 | 1 | 3 |
| **Overall** | 4 | 6 | 5 | 3 | **1** | 2 |

## D.1 map: quality observations

Figures: `maps/overlay_D1.png` (whole map), `maps/overlay_D1_zoom.png` (southwest room, southeast room, origin).

How to read the overlays: red = outline of the true walls at the scan height (0.17 m), from `turtlebot3_house/model.sdf`; black = the map; blue = world axes x = 0 and y = 0; pale grid = 1 m. Black inside or under a red outline = correct. The red bracket at the origin is a script artefact (P-014).

**Good**
- Walls in place: 95th percentile 10 cm (2 cells). Without the marble-table legs (miscounted, P-014), 60 occupied cells are more than 10 cm off, all at most 20 cm, all in the southwest room: about 97.6 % within 10 cm.
- 96.3 % of the true wall surface found (about 96.9 % without the phantom panels of P-014).
- Grey inside the house only 2.0 % (1.7 m²). The southeast room is mapped down to its south wall.
- Small objects visible: each 4 cm cafe-table column as a dot, the 4 marble-table legs as squares.
- No doubled or bent rooms (unlike B and C).
- End pose error 2.1 cm (SLAM) and 1.7 cm (odometry).

**Wrong, and why**
- Southwest room, 10–20 cm off: south wall drawn about 15 cm too far south, the dividing wall at y ≈ 1 up to 20 cm off, west wall 2–3 cells thick. The room is 2.2 m wide and about 5 m long, so it behaves like a corridor: scans taken a bit further along it look almost the same, and the scan matcher can't fix the position along its length. The error is indeed along the length (north–south). The route drives straight in and out, so no loop pins the far end; the way in and the way out were matched with a small angle, which thickens the west wall.
- Grey under and around the dining table (about 1.2 m²): the scan passes under the tabletop, but table and chair legs block beams from every side, and a cell needs 2 beams through it to become free (`min_pass_through: 2`).
- Grey wedge behind the north-room trash can (about 0.2 m²): no point of the route sees that corner.
- 65 of 1,766 wall-surface cells missed: mostly the southwest room's south wall (the offset above), the far southeast corner of the southeast room, and 10 phantom-panel cells (P-014).
- Not an error: the grey courtyard south of the long wall is open ground outside the house; beams that hit nothing within 3.5 m don't clear cells.

**Limits**
- One run only. Route A changed between two runs (91 % vs 80 % within 10 cm), so repeatability is not shown.
- SLAM did not beat odometry here (2.1 vs 1.7 cm): smooth driving kept odometry so good that loop closure had little left to correct.

## Repeatability of D.1 (2026-11-12)

After the decision, `maps/house.*` was rebuilt twice with the real make targets. Both runs smeared the north and north-east rooms (P-015):

| D.1 run | Grey inside | Walls found | Within 10 cm | End error SLAM / odometry | Time |
|---|---|---|---|---|---|
| 1 (11 Nov, test launch) | 2.0 % | 96.3 % | 95.8 % | 2.1 / 1.7 cm | 516 s |
| 2 (make targets) | 5.5 % | 75.8 % | 54.7 % | 2.0 / 1.7 cm | 548 s |
| 3 (make targets, PDF export running at the same time) | 5.5 % | 81.0 % | 58.4 % | 7.6 / 1.6 cm | 620 s |

So the D.1 ranking rests on its single good run. Odometry stayed under 2 cm in all three, which points at scan matching in the north-east, the area that also broke for B and C.
