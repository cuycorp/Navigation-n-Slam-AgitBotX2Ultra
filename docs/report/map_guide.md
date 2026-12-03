# Reading a slam_toolbox map and its pose graph

What a saved map contains, what each line of its `.yaml` file means, and how to use the pose graph to find mapping errors. The examples come from a new run of route D.1, saved in `maps2/` on 2026-11-17.

<div class="answer"><b>In short.</b> A mapping run gives you two things. The <b>map</b> (<code>house.pgm</code> + <code>house.yaml</code>) is a picture of the floor plus the numbers that place it in the world; Nav2 drives on it. The <b>pose graph</b> (<code>house.posegraph</code> + <code>house.data</code>) is the record of how the picture was made: every LiDAR scan and the spot where the robot took it. If a scan is filed at the wrong spot, its walls are drawn in the wrong place. So to check a map, you draw its pose graph on top of it and look for scans in the wrong place.</div>

## 1. What a mapping run saves, and what to keep

During the run everything lives in memory. Saving turns part of it into files; the rest is lost when the run stops. Fig. 1 sorts the files by what they are needed for.

![1| What a mapping run saves. Green: keep, needed to navigate. Orange: keep only to extend the map later. Blue: only for checking quality. Grey: not saved at all](figures/map_guide_files.svg)

| Group | Files | Needed for | Size here | Usually |
|---|---|---|---|---|
| <span class="tag ess" style="background:#1a9e3a">Navigation</span> | `house.pgm`, `house.yaml` | Nav2 loads them to localize (AMCL), plan paths and build costmaps | 66 KB | **Kept**: this is "the map" |
| <span class="tag rec">Continue mapping</span> | `house.posegraph`, `house.data` | slam_toolbox reloads them to add rooms, fix the map, or localize with slam_toolbox | 15 MB | **Kept only if** you will extend the map; otherwise deleted. This project's final map (`maps/`) has none |
| <span class="tag" style="background:#1f5bd8">Analysis</span> | `house_graph.json`, `house_pose_graph.*`, `.summary.json` | You, to check quality (section 4) | 0.4 MB | Kept while you study the map; not needed to run anything |
| <span class="tag opt">Not saved</span> | odometry history, timing, scan-match scores, the true path from Gazebo | — | — | **Lost** when the run stops; record them with `ros2 bag` if you need them |

So, for the robot to work, two small files are enough. The 15 MB pose graph is a "working file" for slam_toolbox, and the analysis files are for you.

## 2. The map picture (`.pgm`) and its settings (`.yaml`)

The map is a grid of small squares (**cells**), each 5 cm wide, stored as a grey picture: one pixel per cell. Only three greys are used: **white** = free floor, **black** = wall or object, **grey** = unknown (never seen). In `maps2/house.pgm`: 55 % free, 8 % walls, 37 % unknown.

The picture alone has no size or position: it is just pixels. The `.yaml` file says how big a pixel is and where the picture sits in the world:

```
image: house.pgm
mode: trinary
resolution: 0.050
origin: [-5.644, -4.716, 0]
negate: 0
occupied_thresh: 0.65
free_thresh: 0.196
```

![2| What the .yaml numbers mean on the map. Red dot: the origin corner. Arrows: the map frame's (0, 0), where mapping started](figures/map_guide_yaml.svg)

| Line | Value | In simple words |
|---|---|---|
| `image` | `house.pgm` | Which picture to load. Read from the same folder as the `.yaml`, so keep the two together. |
| `resolution` | `0.050` | One pixel = 0.05 m = 5 cm. So 313 × 210 pixels = 15.65 m × 10.5 m (Fig. 2). |
| `origin` | `[-5.644, -4.716, 0]` | Where the **bottom-left pixel** is, in metres, measured from the point where mapping started (red dot in Fig. 2). The third number is a rotation; almost always 0. |
| `mode` | `trinary` | Every cell is one of three things: free, wall or unknown (what Nav2 expects). |
| `negate` | `0` | Black means wall. Set to 1 only if the picture's colours are swapped. |
| `occupied_thresh` | `0.65` | How dark a pixel must be to count as a **wall** (Fig. 3). |
| `free_thresh` | `0.196` | How light a pixel must be to count as **free** (Fig. 3). Anything in between is **unknown**. |

![3| How the loader turns a grey pixel into free, unknown or wall, using the two thresholds](figures/map_guide_thresholds.svg)

**What the `.yaml` does not tell you:** when the map was made, which route the robot drove, or whether the map is any good. For that you need the pose graph.

## 3. The pose graph: how the map is made

slam_toolbox does not draw the map directly. It keeps a list of **nodes**: each node is one LiDAR scan plus the spot (x, y, heading) where the robot took it. Nodes are joined by **edges**, which are measurements of "how far scan B is from scan A". At the end, every scan is drawn at its node's spot, and that drawing is the map. Fig. 4 shows the steps, and where things go wrong.

![4| From scans to map in five steps (blue), and the errors that can enter (red)](figures/map_guide_pipeline.svg)

The two kinds of edges matter most:

- **Sequential edge** (blue in Fig. 6): between one scan and the next. Small errors add up along these, like a walker counting steps with eyes closed: this is **drift**.
- **Loop-closure edge** (red in Fig. 6): made when the robot comes back to a place it already saw and recognizes it. This is the only thing that removes drift: step 4 then pulls all the nodes back into place.

This run has **370 nodes** (one about every 0.2 m), **369 sequential edges** and **154 cross-links**, 134 of them loop closures. In RViz you can watch the graph grow by adding a *MarkerArray* display on `/slam_toolbox/graph_visualization`.

## 4. How to check the pose graph for errors

Fig. 5 shows the final map next to the new one, with the rooms named. The new map has a problem in the north-east rooms (red box).

![5| Left: the final map (maps/, run 1). Right: the new map (maps2/, run 5). Green box: clean. Red box: smeared walls, inner room missing](figures/map_guide_maps.svg)

Fig. 6 shows why: it is the new map with its pose graph drawn on top, the route the robot was told to drive (dashed green), and each observation numbered and coloured by importance.

What to look for in Fig. 6, step by step (the numbers match the badges on the figure):

| # | Look for | How it looks when healthy | What we see here |
|---|---|---|---|
| <span class="tag" style="background:#d62828">1</span> | **Nodes off the route.** Each black dot should sit on the dashed green route the robot actually drove (in simulation, wheel odometry is accurate) | Dots on the line, at most ~0.2 m off at corners | 47 dots (pink) more than 0.3 m off; the north-east room is drawn up to 1.6 m too small |
| <span class="tag" style="background:#d62828">2</span> | **The walls painted by those nodes** | Thin, single walls | Doubled, speckled walls; the small inner room has disappeared |
| <span class="tag rec">3</span> | **Loop closures (red lines) in every area** | Red lines wherever the robot came back to a place | None inside the north-east room, so its drift was never corrected |
| <span class="tag rec">4</span> | **Big steps between two dots** | About 0.2 m each | One 0.49 m jump (nodes 267 → 268): the position snapped back once the robot reached the corridor |
| <span class="tag" style="background:#1a9e3a">5</span> | **Where the red lines join** | Both ends at the same real place | Yes: short lines across the corridor and the entrance door |
| <span class="tag" style="background:#1a9e3a">6</span> | **The rest of the house** | Dots on the route, single walls | West room and south-east room are fine |
| <span class="tag opt">7</span> | **Dots on grey cells** | Dots only on white floor | 2 dots on grey in the courtyard: no wall nearby to confirm the floor; not a position error |
| <span class="tag opt">8</span> | **Large grey areas** | Only outside the house or behind furniture | The grey area is outside the house: normal |

![6| Pose graph of the new map (maps2/) with numbered observations. Red: error. Orange: cause or symptom. Green: healthy. Grey: looks odd, but not an error](figures/map_guide_pose_graph.svg)

**The story in one paragraph.** In the big north-east room most walls are farther than the LiDAR can see (3.5 m), so each scan had little to match against (Fig. 4, step 2). The robot's estimated position slowly slid away from the real one (1), and because no loop closure was found inside the room (3), nothing pulled it back. The scans taken during that slide drew the room's walls in the wrong places (2). When the robot came back into the corridor, it recognized the corridor and its position jumped back in one go (4). The rest of the house is fine (5, 6). The same thing happened in 3 of the 4 earlier runs of this route; run 1 (Fig. 5, left) is the lucky one, so `maps/` stays the final map.

**How to fix it.** The quickest fix is to map again, since runs differ. Better: drive slower or stop more often in rooms with far walls, so each scan matches well; or make slam_toolbox stricter about accepting a match (`link_match_minimum_response_fine` in `config/slam.yaml`). For a one-off repair, slam_toolbox's interactive mode lets you drag wrong nodes into place and redo the loop closure.

<div class="answer"><b>Complete answer.</b> The map you navigate with is just two small files: a picture of free (white), wall (black) and unknown (grey) cells, and a <code>.yaml</code> that gives the cell size (<code>resolution</code>), the position of the picture's corner (<code>origin</code>) and the two thresholds that sort greys into free, unknown or wall. Keep those two. The pose graph (<code>.posegraph</code> + <code>.data</code>) is only needed to keep editing the map with slam_toolbox, and the analysis files only to check quality. To check a map, draw the pose graph over it and look for dots off the driven route, areas without red loop-closure lines, and big jumps. In <code>maps2/</code> all three point to the north-east room, which is exactly where the walls are smeared.</div>

## 5. Reproduce

Start the mapping simulation, then drive the route in a second terminal:

```
make mapping GUI=0
make auto-map
```

When it prints `Route finished`, save the map and the pose graph to `maps2/`, and record the graph as JSON (inside the container, `make shell`):

```
ros2 run nav2_map_server map_saver_cli -f /ws/maps2/house --ros-args -p use_sim_time:=true
ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph "{filename: /ws/maps2/house}"
python3 maps2/record_pose_graph.py maps2/house_graph.json
```

Draw the graph over the map, with the planned route:

```
python3 maps2/plot_pose_graph.py maps2/house.yaml maps2/house_graph.json maps2/house_pose_graph.svg config/map_route.yaml
```

## Sources

- Nav2 `map_io.cpp` (Jazzy): how the `.yaml` is read and how pixels are converted and written. <https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_map_server/src/map_io.cpp>
- Nav2 map server README (Jazzy). <https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_map_server/README.md>
- slam_toolbox README (Jazzy): `serialize_map`, `deserialize_map`, interactive mode, loop closure. <https://github.com/SteveMacenski/slam_toolbox/blob/jazzy/README.md>
- slam_toolbox `loop_closure_assistant.cpp`: how `/slam_toolbox/graph_visualization` is drawn. <https://github.com/SteveMacenski/slam_toolbox/blob/jazzy/src/loop_closure_assistant.cpp>
- slam_toolbox `serialization.hpp` and `karto_sdk/Mapper.h` (installed in the image): what `.posegraph` and `.data` hold.
- This project: `config/slam.yaml`, `config/map_route.yaml`, the problem log (P-015, P-030).
- Claude (Anthropic): analysis of the run, the scripts, the figures and this guide.
