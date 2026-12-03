# Problems and solutions

Every problem met during the project, and how it was handled. Open problems stay listed: a documented failure counts more than a hidden one.

| ID | Date | Slice | Problem | Status |
|---|---|---|---|---|
| P-001 | 2026-11-07 | Setup | No ROS 2 packages for the host OS (Ubuntu 25.10) | Solved |
| P-002 | 2026-11-08 | Setup | Wrong assumptions in `plan.md`: TurtleBot3 LiDAR range, Gazebo Classic API | Workaround |
| P-003 | 2026-11-08 | T1 | `compose.yaml` invalid when both GPU group IDs fall back to 44 | Solved |
| P-004 | 2026-11-08 | T1 | Gazebo GUI warnings: SVG icons and two textures not loaded | Accepted (cosmetic) |
| P-005 | 2026-11-08 | Q1.1 | `/scan` at 2 Hz instead of 10: four Gazebo servers running at once | Solved |
| P-006 | 2026-11-08 | Q1.1 | `groups: cannot find name for group ID 991` when opening a shell | Accepted (cosmetic) |
| P-007 | 2026-11-08 | Q1.1 | Simulation at 0.10–0.15× real time: `/scan` at 0.85 Hz on the wall clock | Solved |
| P-008 | 2026-11-09 | Q1.1 | README claimed "Any Linux distribution works": not true for NVIDIA-only GPUs or SELinux hosts | Documented (not supported) |
| P-009 | 2026-11-09 | Q1.2 | The simulated robot keeps driving after commands stop (no timeout in Gazebo's DiffDrive) | Handled in code |
| P-010 | 2026-11-09 | Q2.1 | Docker image grew 2.52 → 3.1 GB with slam_toolbox | Accepted |
| P-011 | 2026-11-09 | Q2.1 | Test map distorted (diagonal walls) after the robot hit an obstacle while mapping | Understood: avoid collisions |
| P-012 | 2026-11-11 | Q2.1 | Saved map incomplete: grey areas inside rooms, dotted walls, compared with the reference TurtleBot3 House map | Solved: denser scans + longer route |
| P-013 | 2026-11-11 | Q2.1 | Route options B and C give distorted maps (walls drawn several times in the north and east rooms), in both of 2 runs each | Understood: avoid many abrupt in-place turns; smooth driving fixes it |
| P-014 | 2026-11-12 | Q2.1 | Map-check script draws furniture panels at the world origin and counts marble-table legs as misplaced walls | Open: fix before the report figures |
| P-015 | 2026-11-12 | Q2.1 | Route D.1 is not repeatable: the north and north-east rooms smeared in 3 of 4 runs (4 of 5 after the 2026-11-17 run) | Workaround: run 1 kept as the final map; cause open |
| P-016 | 2026-11-12 | Q3.1 | Nav2 goal aborted at the entrance door: "RegulatedPurePursuitController detected collision ahead!" | Solved: shorter look-ahead, slow down near walls |
| P-017 | 2026-11-12 | Q3.2 | First `make go` returned FAILED: the goal was preempted by a second, identical goal | Understood: one navigation session at a time; 3/3 on rerun |
| P-018 | 2026-11-12 | Q4.1 | The pose bridge drops entity names: every transform from `/world/default/dynamic_pose/info` has empty frame IDs | Workaround: take the first entry (the Burger model), checked against Gazebo |
| P-019 | 2026-11-12 | Q4.2 | Baseline arrival yaw error 35–37° in all 5 runs, although the goal checker allows 14° | Solved: slower final turn (Q4.3 step 3) |
| P-020 | 2026-11-12 | Q4.3 | Position error stays 10–15 cm after tuning, always to the south (−y), while the robot believes it is within 1–5 cm | Understood: the map is 10 cm off in that room; not fixable by Nav2 tuning |
| P-021 | 2026-11-12 | Q4.3 | With AMCL updating every 5 cm (step 4), 1 of 3 runs failed again at the entrance door (collision ahead) | Open: step 4 not kept |
| P-022 | 2026-11-12 | Q4.2 | The 5-run baseline in `results/arrival_baseline.csv` was overwritten by a later 1-run test | Solved: baseline re-run (5 runs); use `OUT=` for tests |
| P-023 | 2026-11-12 | Q3.1 | `make nav GUI=0,` failed: `invalid condition expression, expected one of [true, 1, false, 0] but got '0,'` | Solved: a comma copied from the instructions; commands now always in their own code box |
| P-024 | 2026-11-12 | Q3.1 | In RViz, dragging for "2D Goal Pose" moved or zoomed the camera instead of setting a goal | Solved: select the tool first (`g` or the button), left button only |
| P-025 | 2026-11-12 | Q3 report | Nav2 documentation links returned 404 | Solved: docs.nav2.org moved to versioned paths (`/jazzy/...`); links updated |
| P-026 | 2026-11-12 | Q3.2 | No RViz screenshot possible from the session: Wayland desktop, no screenshot tool, X grab fails (`X get_image failed: error 8`) | Workaround: navigation figure drawn from Nav2's own data (costmap, plan, AMCL pose) |
| P-027 | 2026-11-12 | Q3–Q4 report | Marp PDF export failed, first sometimes, then every time (no PDF, no error); a direct Chrome print gave 1 page | Solved: `--no-stdin` for Marp; Marp → HTML, then headless Chrome prints it |
| P-028 | 2026-11-12 | Q5.1 | First box test inconclusive: when the box appeared, the robot was stuck at the entrance door (`collision ahead`) with the tuned settings | Workaround: box triggered by the robot's position; door stop still open |
| P-029 | 2026-11-12 | Q5.1 | Spawning a second entity with an existing name prints `Entity creation successful` but creates nothing | Understood: run `make clear-obstacle` first |
| P-030 | 2026-11-17 | Q2.1 | The pose graph of the final map was never saved: `maps/` has only `house.pgm` and `house.yaml` | Understood: run 1 came from the route test, which saved only the map; new run in `maps2/` has its pose graph |

---

## P-001: No ROS 2 packages for the host OS (Ubuntu 25.10)

- **Date / slice:** 2026-11-07 / setup, before T1
- **Problem:** the laptop runs Ubuntu 25.10. ROS 2 Jazzy publishes apt packages only for Ubuntu 24.04, so `apt install ros-jazzy-*` isn't possible on the host.
- **Cause:** each ROS 2 distribution targets one specific Ubuntu LTS release.
- **Tried:** checked whether Docker could run an Ubuntu 24.04 userland with GPU rendering and GUI windows on this machine.
- **Solution:** run ROS 2 in Docker, passing in `/dev/dri` and the X11 socket. Verified inside `ubuntu:24.04`: `direct rendering: Yes`, `Mesa Intel(R) UHD Graphics 620`, OpenGL 4.6. This is enough for Gazebo's renderer, which needs OpenGL 3.3 or newer.
- **Status:** solved. Still to decide: ROS 2 distribution and simulator (see `docs/README.md`).
- **Time spent:** ~0h20

---

## P-002: Wrong assumptions in `plan.md` (TurtleBot3 LiDAR range, Gazebo Classic API)

- **Date / slice:** 2026-11-08 / setup, before T1 (stack research)
- **Problem:** two assumptions in `plan.md` don't match the real packages:
  1. `plan.md` gives the TurtleBot3 LiDAR as "360° LDS, 5 Hz, 0.12–20 m". The real `model.sdf` says `<min>0.120000</min>` and `<max>3.5</max>` on the `jazzy`, `humble` and `main` branches. The rate is 10 Hz on Jazzy (`gpu_lidar`) and 5 Hz on Humble (`ray`).
  2. The ground-truth tool `gz_sim_tools` calls `/gazebo/get_entity_state`, a Gazebo Classic service that doesn't exist in Gazebo Harmonic, which Jazzy uses.
- **Cause:** the plan was written for Humble + Gazebo Classic 11 (end of life since January 2025), and the LiDAR range was never checked against the model file.
- **Tried:** read the `model.sdf` files of the TurtleBot3 Burger, Waffle and Waffle Pi, plus the Nav2 Jazzy defaults (see `docs/part2-simulation/stack_decisions.md`).
- **Solution:** none applied yet. If Jazzy + Harmonic is confirmed:
  - use the Gazebo pose publisher + `ros_gz_bridge` for ground truth;
  - mention the 3.5 m range in the map-quality comment;
  - update `plan.md`.
- **Status:** workaround. The stack was confirmed on 2026-11-08 (Jazzy + Harmonic + Burger + House), and `plan.md` now has a note at the top. Each ticket's commands are updated when that ticket starts, and ground truth is redone in T7.
- **Time spent:** ~0h10

---

## P-003: `compose.yaml` invalid when both GPU group IDs fall back to 44

- **Date / slice:** 2026-11-08 / T1 (static check before the first build)
- **Problem:** `docker compose config --quiet` failed with `services.dev.group_add items at 0 and 1 are equal`.
- **Cause:** the fallback values for `VIDEO_GID` and `RENDER_GID` were both 44. That happens when compose runs without `make`, or on a host with no `render` group.
- **Tried:** dry runs with `make -n` and `docker compose config`.
- **Solution:** when there's no `render` group, fall back to the user's own GID (`$(USER_GID)` in the Makefile, `1000` in `compose.yaml`). It never equals the `video` GID and gives no extra rights. Checked: `docker compose config --quiet` passes both with and without `make`'s variables.
- **Status:** solved
- **Time spent:** ~0h05

---

## P-004: Gazebo GUI warnings (SVG icons and two textures not loaded)

- **Date / slice:** 2026-11-08 / T1 (first `make sim`)
- **Problem:** the Gazebo window opens, but the log repeats:
  - `[GUI] [Wrn] ... QML Image: Error decoding: qrc:/Gazebo/images/chevron-right.svg: Unsupported image format`
  - `[GUI] [Err] [SystemPaths.cc:526] Could not resolve file [Wood_Floor_Dark.jpg]` (same for `Maple.jpg`)
- **Cause:**
  1. The Qt 5 SVG image plugin isn't installed: `qt5/plugins/imageformats/` has only `libqgif`, `libqico` and `libqjpeg`. It comes with `libqt5svg5`, which `--no-install-recommends` skipped.
  2. The textures exist (`turtlebot3_house/cafe_table/materials/textures/`), but `cafe_table.dae` refers to them by bare file name, so the GUI renderer can't find them.
- **Tried:** checked the plugin folder and searched for the texture files inside the container.
- **Solution:** none needed. Both are `[GUI]` messages only: some arrow icons in the entity-tree panel are missing and the cafe tables have no wood texture. The server, physics and LiDAR don't use textures or icons, so `/scan`, the map and navigation aren't affected. If the log noise gets in the way: add `libqt5svg5` (small) to the Dockerfile.
- **Status:** accepted (cosmetic)
- **Time spent:** ~0h10
- **More harmless warnings seen in Q1.2 (2026-11-09):**
  - `XML Element[gz_frame_id], child of element[sensor], not defined in SDF. Copying[gz_frame_id] as children of [sensor]`: the TurtleBot3 model uses a tag newer than this SDF schema; Gazebo copies it, and the scan frame works (the scan shows in RViz).
  - `QML RowLayout: Binding loop detected for property "x"`: a layout warning in the GUI's world-statistics panel.
  - `QStandardPaths: XDG_RUNTIME_DIR not set` (RViz): Qt falls back to `/tmp/runtime-ubuntu`.

---

## P-005: `/scan` at 2 Hz instead of 10 (four Gazebo servers running at once)

- **Date / slice:** 2026-11-08 / Q1.1 manual test
- **Problem:** `ros2 topic hz /scan` gave `average rate: 2.010` with `min: 0.001s max: 1.246s std dev: 0.49870s`. The expected rate is 10 Hz (`model.sdf`).
- **Cause:** four `gz sim -r -s` server processes were running in the container (pids 32, 473, 624, 857). Three were left over from earlier `make sim` runs whose terminals had been closed: the launch process ended, but its Gazebo server kept running. Consequences:
  - The real-time factor was 0.33 (`gz topic -e -t /world/default/stats`).
  - The container used 485 % CPU and 2.95 GiB RAM (`make log`), against 390 % and 1.8 GiB with a single simulation.
  - All servers publish the same Gazebo topics, so the bridge was forwarding scans and clocks from several simulations. That explains the 1 ms minimum gap.
- **Tried:** ruled out the GPU, since every server has `/dev/dri/renderD128` open (hardware rendering). `/scan` has only one ROS publisher (the bridge), so the mixing happens on the Gazebo side.
- **Solution:** a new `make stop` target sends SIGINT, then SIGKILL, to `ros2 launch`, `gz sim`, `parameter_bridge` and `robot_state_publisher` inside the container. `make sim` now runs `make stop` first. The pattern was checked with `pgrep`: it matches exactly the 4 servers, the GUI, the launch, the bridge and `robot_state_publisher`, and not itself.
- **Status:** solved. Re-test: only one server is running and the gaps are regular (min 0.948 s, std dev 0.06 s), so no more mixing. The rate is still low, but that's a separate cause (P-007).
- **Side effect found:** the killed servers stay as zombies (`Z` in `top`), because the container's PID 1 is `sleep`, which never reaps children. Fixed with `init: true` in `compose.yaml` (tini as PID 1); takes effect at the next `make up`.
- **Time spent:** ~0h20

---

## P-006: `groups: cannot find name for group ID 991` when opening a shell

- **Date / slice:** 2026-11-08 / Q1.1
- **Problem:** `make shell` prints `groups: cannot find name for group ID 991`.
- **Cause:** `compose.yaml` adds the host's `render` group (GID 991) to the container user, so it can open `/dev/dri/renderD128`. The container's `/etc/group` has no name for 991, so `groups` can't print one.
- **Tried:** checked with `id` in the container: the user does have GID 991, and Gazebo opens `renderD128`.
- **Solution:** none needed. The GPU access works; only the name is missing. A `groupadd -g <GID> render` in the Dockerfile would hide the message, at the cost of one more build argument.
- **Status:** accepted (cosmetic)
- **Time spent:** ~0h05

---

## P-007: Simulation at 0.10–0.15× real time (`/scan` at 0.85 Hz on the wall clock)

- **Date / slice:** 2026-11-08 / Q1.1 manual test (after P-005)
- **Problem:** with a single simulation, `ros2 topic hz /scan` gave `average rate: 0.831` (regular gaps of about 1 s). `gz topic -e -t /world/default/stats` gave `real_time_factor` 0.10–0.15.
- **Cause:**
  1. **Physics step:** `turtlebot3_house.world` asks for `max_step_size` 0.001 and `real_time_update_rate` 1000, so 1000 physics steps per simulated second. Measured: 16 iterations in about 0.2 s, roughly 12 ms per step, so a real-time factor near 0.1 at most.
  2. **The LiDAR is 5 Hz, not 10:** the installed `turtlebot3_burger/model.sdf` (apt 2.3.7) has `<update_rate>5</update_rate>`. The 10 Hz in the plan came from the newer GitHub branch. So the expected wall-clock rate is 5 × the real-time factor ≈ 0.75 Hz, which matches.
  3. **Competing load:** the Gazebo GUI process used 136 % CPU and the server 118 %. On the host, VS Code used about 280 % in total. Load average 6–7 on 8 threads; a 15 W CPU.
- **Tried:** increased the physics step at runtime, on the running simulation (`gz service -s /world/default/set_physics ... --req "max_step_size: 0.004, real_time_factor: 1.0"`). Mean real-time factor over 15 samples: **0.153 → 0.624**; `/scan` **0.83 → 2.87 Hz** (wall clock). The cost scales with the number of steps, which confirms cause 1.
- **Solution (option A, implemented on 2026-11-08):**
  - `worlds/house.world`: a copy of the stock world with `max_step_size` 0.004 and `real_time_update_rate` 250. Nothing else changed.
  - `launch/sim.launch.py`: the stock launch file's recipe with our world, and a `gui` argument. It reuses turtlebot3_gazebo's `robot_state_publisher` and `spawn_turtlebot3` launch files.
  - `make sim GUI=0` runs without the Gazebo window.
  - **Measured without the window:**
    - real-time factor **0.983** (mean of 20 samples);
    - `/scan` **4.866 Hz** on the wall clock (expected 5), std dev 0.0076 s;
    - container 117 % CPU and 808 MiB RAM.
  - **Measured by the user with the window:** Gazebo panel `RTF 38.96 %` (instantaneous). Since start: sim time 62.680 s ÷ real time 97.863 s = 0.64 on average. `/scan` 2.18–2.22 Hz, std dev 0.05 s. Without the window (user's run): `/scan` 4.82–4.84 Hz, std dev 0.012 s.
  - **Conclusion:** the window costs about half the speed, and it varies with the camera view and the host load. Mapping and the measured runs use `make sim GUI=0`.
- **Note:** SLAM and Nav2 run on simulation time (`use_sim_time`), so in simulated time the LiDAR still gives 5 Hz. A low real-time factor makes experiments slower on the wall clock, but it doesn't change what the algorithms see.
- **Status:** solved. Still to check in Q1.2: the robot drives smoothly with the 4 ms step.
- **Time spent:** ~0h50

---

## P-008: README claimed "Any Linux distribution works"

- **Date / slice:** 2026-11-09 / Q1.1 (README review)
- **Problem:** the Requirements section said "Any Linux distribution works". It was only tested on Ubuntu 25.10, and the setup makes host-specific assumptions.
- **Cause:** the setup assumes three things that don't hold everywhere:
  1. **GPU through `/dev/dri` and Mesa:** fine for Intel and AMD. NVIDIA's proprietary driver needs the NVIDIA Container Toolkit, `--gpus all` and `NVIDIA_DRIVER_CAPABILITIES=…graphics,display`, none of which `compose.yaml` sets.
  2. **SELinux** (Fedora, RHEL, CentOS) blocks the container's `connectto` on `/tmp/.X11-unix/X0`. The usual workaround is `security_opt: label:disable`, or `label=type:container_runtime_t`.
  3. `xhost` must be installed on the host.
- **Tried:** checked Docker's supported platforms, Red Hat bug 1259373, and the PX4 Gazebo container guide (see the sources below).
- **Solution:** the README now says "Tested on Ubuntu 25.10; other distributions supported by Docker should work", and names the two unsupported cases with their workaround. The GPU row says Intel or AMD; the display row adds `xhost`. NVIDIA and SELinux support aren't implemented (light-stack rule, and not needed for the homework).
- **Status:** documented (not supported)
- **Sources:**
  - [Docker Engine install, supported platforms](https://docs.docker.com/engine/install/)
  - [Red Hat bug 1259373](https://bugzilla.redhat.com/show_bug.cgi?id=1259373)
  - [PX4 Gazebo container GUI guide](https://docs.px4.io/main/en/simulation/gazebo_container_gui.html)
  - [ROS wiki: Docker hardware acceleration](https://wiki.ros.org/docker/Tutorials/Hardware%20Acceleration)
- **Time spent:** ~0h15

---

## P-009: the simulated robot keeps driving after commands stop

- **Date / slice:** 2026-11-09 / Q1.2 (checking that `TwistStamped` commands move the robot)
- **Problem:** 40 commands at 10 Hz and 0.1 m/s should move the robot about 0.4 m, but odometry showed 0.83 m. A second test (`/odom` x):
  - before: 0.000;
  - when the publisher stopped: 0.516;
  - **5 s later, with no publisher: 1.316**;
  - after one zero `TwistStamped`: 1.590, then 1.590 three seconds later.
- **Cause:** Gazebo's `DiffDrive` system (configured in `turtlebot3_burger/model.sdf`) has no command timeout. It keeps applying the last received velocity until a new one arrives. The real X2's locomotion interface behaves differently: per the Part 1 notes, it stops after 200 ms without commands.
- **Tried:** `ros2 topic pub` with `-t` (a fixed number of messages), then reading `/odom` at intervals.
- **Solution:** every node that drives the robot must end with a zero command, including when interrupted. `square_driver` publishes zero when it finishes, and in `finally` on `Ctrl+C` or a crash. In teleop, `k` (or any key that isn't a motion key) sends zero. Nav2 sends zero at the end of each goal.
- **Status:** handled in code. For the report and meeting: this is a sim-vs-real difference (no watchdog in simulation; a 200 ms watchdog on the X2).
- **Time spent:** ~0h10

---

## P-010: Docker image grew 2.52 → 3.1 GB with slam_toolbox

- **Date / slice:** 2026-11-09 / Q2.1
- **Problem:** adding `ros-jazzy-slam-toolbox` and `ros-jazzy-nav2-map-server` added about 580 MB, and the build took 281 s. It's the largest increase so far.
- **Cause:** `ros-jazzy-slam-toolbox` has hard apt dependencies on development libraries: `libboost-all-dev`, `libceres-dev`, `libsuitesparse-dev`, `liblapack-dev`, `libtbb-dev`, `libeigen3-dev` (`apt-cache depends --no-recommends`). `--no-install-recommends` can't skip hard dependencies.
- **Tried:** checked the package's dependency list.
- **Solution:** accepted. The alternatives would be building slam_toolbox from source (slower and against the light-stack rule) or removing files after install (fragile). The README's disk requirement was updated.
- **Status:** accepted
- **Time spent:** ~0h05

---

## P-011: Test map distorted after the robot hit an obstacle while mapping

- **Date / slice:** 2026-11-09 / Q2.1 (Claude's headless test)
- **Problem:** a scripted spin and forward drive from the default spawn (obstacle 0.23 m to the left) gave a map with diagonal walls, and `map → odom` showed a correction of 0.045 m / −0.243 m and 20.4° after a very short drive.
- **Cause:** most likely a collision. The scripted drive pushed the robot into the obstacle next to the spawn; the wheels kept turning, so odometry reported motion that didn't happen, and the scans no longer matched it. Not confirmed by watching the collision, but consistent with the second test.
- **Tried:** the same scripted motion from open floor (`x_pose:=2.0 y_pose:=-2.0`): walls axis-aligned, and `map → odom` only −0.001 m / −0.010 m and −0.2°.
- **Solution:** none needed in the code. When mapping, don't touch obstacles; if the robot hits something, restart the mapping. Noted in the README.
- **Status:** understood
- **Time spent:** ~0h15

---

## P-030: The pose graph of the final map was not saved

- **Date / slice:** 2026-11-17 / Q2.1 (found when asked to show the pose graph of the final map)
- **Problem:** `make save-map` should write the map (`maps/house.pgm`, `.yaml`) and then the slam_toolbox pose graph (`serialize_map` → `maps/house.posegraph`, `.data`). Only the map files exist (saved 2026-11-12 01:10). The route test of D.1 kept only the graph counts (`graph_D1.json`: 370 nodes, 524 edges, 155 cross-links), not the node positions.
- **Cause:** the final map is run 1 of the D.1 repeatability test (P-015). That test saved maps with `map_saver_cli` only, without `serialize_map`, so no pose graph exists for it (P-015 already notes it). `make save-map` itself works: on 2026-11-17 the same two calls wrote `maps2/house.posegraph` (10.4 MB) and `house.data` (4.8 MB), service response `result=0`.
- **Tried:** searched the repository and disk for `*.posegraph` / `*.data`: none.
- **Solution:** new mapping run on 2026-11-17 saved to `maps2/` with its pose graph; `maps2/record_pose_graph.py` stores `/slam_toolbox/graph_visualization` as JSON and `maps2/plot_pose_graph.py` draws it over the map with the planned route. The new run is a failed one (north-east rooms smeared, see P-015), so `maps/house.*` stays the final map.
- **Status:** understood
- **Time spent:** ~0h40

---

## P-029: Spawning with an existing name silently does nothing

- **Date / slice:** 2026-11-12 / Q5.1 (testing whether the LiDAR sees spawned boxes)
- **Problem:** `make obstacle OX=1.0 OY=0.0` printed `[ros_gz_sim]: Entity creation successful.` while a box named `obstacle` already existed, but no second box appeared (`/world/default/pose/info` listed one `obstacle`), so the LiDAR "didn't see" it.
- **Cause:** Gazebo refuses a duplicate entity name; `ros_gz_sim create` still reports success.
- **Tried:** checked the pose list; removed the first box, spawned again: the forward beams read 0.88 m for a box 1 m ahead.
- **Solution:** `make clear-obstacle` before placing a box elsewhere (said in the README).
- **Status:** understood
- **Time spent:** ~0h10

---

## P-028: First box test inconclusive: robot stuck at the entrance door

- **Date / slice:** 2026-11-12 / Q5.1
- **Problem:** the box was dropped 15 s after the goal. The global costmap never showed it (cost 0 at its centre) and the plan kept going through it. The robot was not near: it sat at the entrance door, map (2.1, −0.4) → (2.2, −0.1), for the whole 40 s recording, with `RegulatedPurePursuitController detected collision ahead!`. It later got through and reached the goal.
- **Cause:** two things. (1) The costmaps only mark obstacles within `obstacle_max_range` 2.5 m of the robot; the box was 3.6 m away. (2) The door stop of P-016 / P-021 also happens with the tuned settings of Q4.3 (the final runs took up to 125 s instead of about 80 s).
- **Tried:** checked that the box exists (Gazebo pose list) and that the LiDAR sees it (box 1 m ahead → 0.88 m ranges).
- **Solution:** for the test, the box is now dropped when the robot is past the door (AMCL x > 3.6 m), 1.85 m before it: the costmap marks it at once and the path avoids it 2.7 s after the drop. The door stop itself stays open: next try a wider margin at the mailbox (another waypoint) or a smaller `inflation_radius`.
- **Status:** workaround (door stop open)
- **Time spent:** ~0h20

---

## P-027: Marp PDF export fails

- **Date / slice:** 2026-11-12 / report (Q3 and Q4 sections)
- **Problem:** `marp-cli --pdf` (from the VS Code Marp extension) first failed now and then, later on every attempt: it ended without writing the PDF and without an error. A stuck run left 3 `node` processes. Printing Marp's HTML with headless Chrome right away produced a 1-page PDF.
- **Cause (found later):** Marp CLI reads the Markdown from **stdin** when stdin isn't a terminal, so when run from a script it waited forever and hit the timeout. The 1-page PDFs were Chrome printing its own "file couldn't be accessed" page, because the HTML had never been written. The 1-page PDF came from printing before the page had laid out its slides.
- **Tried:** retries with a 240 s timeout; stopping the stuck processes (a `pkill -f` pattern matched its own shell and killed it, so processes are now stopped by PID).
- **Solution:** two steps: `marp-cli --html` → `_print.html`, then `google-chrome --headless --print-to-pdf --virtual-time-budget=15000 --run-all-compositor-stages-before-draw`. The PDF is still A4, 13 pages. The PDF is only copied over `report.pdf` when it has more than 5 pages. The print itself still returns a 1-page PDF now and then, so the export script retries it up to 4 times.
- **Solution (final):** `marp-cli --no-stdin`; the export now works on the first try. On 2026-11-13 the report moved from Marp slides (fixed pages, so every page break left blank space) to a flowing A4 document: `bash docs/report/tools/export.sh` renders it with markdown-it and prints it with headless Chrome (`tools/report-print.css`).
- **Status:** solved
- **Time spent:** ~0h45

---

## P-026: No RViz screenshot possible from the session

- **Date / slice:** 2026-11-12 / Q3.2 (navigation screenshot for the report)
- **Problem:** the host desktop is Wayland and has no screenshot tool (`gnome-screenshot`, `grim`, `import`, `xwd` all missing); grabbing the X display with Pillow fails with `X get_image failed: error 8 (73, 0, 1034)`.
- **Cause:** under Wayland, X clients cannot read the screen; RViz itself has no command-line screenshot.
- **Tried:** Pillow `ImageGrab` on `:0`; looking for a recent screenshot in `~/Pictures/Screenshots`.
- **Solution:** during a real run, the global costmap, the plan and AMCL's pose were saved from their topics and drawn in RViz's own costmap colours (`figures/q3_2_navigation.png`). The report says the figure is drawn, not a screenshot. A real screenshot can still be taken by hand (PrtSc).
- **Status:** workaround
- **Time spent:** ~0h20

---

## P-025: Nav2 documentation links return 404

- **Date / slice:** 2026-11-12 / report §2–§3 (checking the Resources links)
- **Problem:** `https://docs.nav2.org/configuration/packages/configuring-*.html` and `/concepts/index.html` returned 404, including two links already in the Q2 Resources.
- **Cause:** docs.nav2.org was reorganised into versioned, directory-style pages: `/jazzy/configuration_and_development/configuration_guide/...`.
- **Tried:** checked each link with `curl -w '%{http_code}'`; found the new paths in the site's own links.
- **Solution:** all Nav2 links in `report.md` and `resources.md` now point to the Jazzy pages, each checked (200).
- **Status:** solved
- **Time spent:** ~0h10

---

## P-024: RViz "2D Goal Pose" moved the camera

- **Date / slice:** 2026-11-12 / Q3.1 (your manual test)
- **Problem:** dragging in the map rotated or zoomed the view instead of drawing the goal arrow.
- **Cause:** the goal tool wasn't active; RViz was still in its camera tool. The goal tool also switches itself off after each goal.
- **Tried:** a picture showing where to click and drag (`part2-simulation/q3_1_how_to_send_goal.png`).
- **Solution:** select the tool first (press `g` or click "2D Goal Pose"), then use the left button only. Fallback: `ros2 action send_goal /navigate_to_pose ...`, later `make go`.
- **Status:** solved
- **Time spent:** ~0h10

---

## P-023: `make nav GUI=0,` failed

- **Date / slice:** 2026-11-12 / Q3.1 (your manual test)
- **Problem:** `Caught exception in launch: invalid condition expression, expected one of [true, 1, false, 0] but got '0,'`.
- **Cause:** the command was copied from a sentence in the instructions together with the comma that followed it, so `GUI` was `0,`.
- **Tried:** –
- **Solution:** run `make nav GUI=0`. Commands are now always given in their own code box, never inside a sentence.
- **Status:** solved
- **Time spent:** ~0h05

---

## P-022: Baseline CSV overwritten by a later test

- **Date / slice:** 2026-11-12 / Q4.2 (found while writing the Q4.3 report)
- **Problem:** `results/arrival_baseline.csv` held 1 run (written 16:51) instead of the 5 baseline runs from 15:3x, and that 1-run file was committed.
- **Cause:** `make runs` writes to `results/arrival_baseline.csv` by default and rewrites it after every run, so a test started later (and stopped after run 1) replaced it.
- **Tried:** the earlier 5 runs were printed in the session log, but not every CSV column.
- **Solution:** re-ran the 5-run baseline with the untuned `config/nav2.yaml` from git. For tests, use another name: `make runs OUT=test RUNS=1`.
- **Status:** solved
- **Time spent:** ~0h15 (run in the background)

---

## P-021: Door collision again with frequent AMCL updates

- **Date / slice:** 2026-11-12 / Q4.3 (step 4: AMCL `update_min_d` 0.25 → 0.05, `update_min_a` 0.2 → 0.05)
- **Problem:** run 1 of 3 ended `FAILED` after 43 s, 5.3 m from the goal, with `RegulatedPurePursuitController detected collision ahead!` (70×), `Controller patience exceeded` and `Failed to make progress`: the same door stop as P-016. Runs 2 and 3 succeeded (arrival 9–12 cm, AMCL error 11–13 cm).
- **Cause:** not proven. More frequent AMCL updates make the pose estimate jump more often; near the 0.9 m door that may push the path follower into the door frame. With 3 runs it can also be chance.
- **Tried:** 3 runs.
- **Solution:** none; step 4 was not kept, since its gain (AMCL error about 3 cm smaller) is below the map error of P-020.
- **Status:** open
- **Time spent:** in Q4.3

---

## P-020: Arrival position error limited by the map (10 cm off in the meeting room)

- **Date / slice:** 2026-11-12 / Q4.3
- **Problem:** after every tuning step the position error stayed at 9–15 cm, always south of the goal (dy −9 to −15 cm), while the stopping error (AMCL − goal) was only 1–5 cm. The robot believes it has arrived; the ground truth says it is 10–15 cm short.
- **Cause:** the map. Comparing `maps/house.pgm` with the true walls of the world file: in the south-east room the horizontal walls are drawn a median 10 cm north of the true ones (5 cm in the hall; vertical walls 0 cm). AMCL aligns the scans to this map, so its pose is about 10 cm north of the truth, and Nav2 stops the robot about 10 cm south of the true goal. This is the SLAM error of §2 showing up in navigation.
- **Tried:** goal checker, slow approach, slower final turn, faster AMCL updates (Q4.3 steps 1–4): none changes it.
- **Solution:** none in Nav2. Options: a more accurate map (another mapping run checked against ground truth, P-015), or defining the goal on the map in the map's own frame (then the 1–5 cm stopping error is what counts).
- **Status:** understood
- **Time spent:** ~0h20

---

## P-019: Baseline yaw error 35–37° in all 5 runs

- **Date / slice:** 2026-11-12 / Q4.2 (`make runs`, baseline settings)
- **Problem:** all 5 runs `SUCCEEDED`, with arrival position error 6.5–12.7 cm but yaw error 34.7–36.7° (always positive), although `yaw_goal_tolerance` is 0.25 rad (14.3°). AMCL agrees with the true yaw to within 1–5°, so the robot really is turned 35° too far.
- **Cause:** not proven. The robot arrives heading south (−90°) and turns left to 0°. Likely: Regulated Pure Pursuit turns at up to 1.8 rad/s, the goal checker says "done" inside 14°, and the velocity smoother then brakes the turn at only 1.5 rad/s² (`max_decel`), so the robot keeps turning about 1 rad (≈ 60° at full speed) before it stops. The constant sign and size fit an overshoot.
- **Also:** AMCL is 10–18 cm off the true position at the goal, almost all of it in y. Position arrival is 6.5–12.7 cm, so localization, not the controller, limits position accuracy.
- **Tried:** nothing yet (Q4.2 measures the baseline only).
- **Solution (Q4.3):** confirmed by elimination. A tighter goal checker alone (step 1) halved the yaw error to 18.8°; a slower approach (step 2) left it erratic (−23° to 33°); turning to the final heading at 0.4 rad/s instead of 1.8 (step 3) brought it to 0.5° mean, 1.2° max (3 runs). Overshoot ≈ ω²/(2·decel): 1.8²/(2·1.5) ≈ 1.1 rad at full speed, 0.4²/(2·1.5) ≈ 0.05 rad (3°).
- **Status:** solved
- **Time spent:** ~0h10

---

## P-018: Pose bridge drops the entity names

- **Date / slice:** 2026-11-12 / Q4.1 (bridging Gazebo's true poses)
- **Problem:** bridging `/world/default/dynamic_pose/info` (`gz.msgs.Pose_V`) to `tf2_msgs/msg/TFMessage` gives transforms with empty `frame_id` and `child_frame_id`, so the Burger can't be found by name.
- **Cause:** Gazebo puts the entity name in the pose's `name` field; the bridge only copies names from header data, which this topic doesn't set.
- **Tried:** `gz topic -e … --json-output` shows the names and the order: `burger` first, then its links relative to it.
- **Solution:** `ground_truth.py` takes the first transform. Checked: at reception `/ground_truth` reads (−0.004, 0.000), exactly Gazebo's (−2.004, −0.500) minus the spawn. It would break if another moving model were added to the world.
- **Status:** workaround
- **Time spent:** ~0h10

---

## P-017: First `make go` failed: goal preempted by a second goal

- **Date / slice:** 2026-11-12 / Q3.2 (headless test of `go_to.py`, 3 trips in a row)
- **Problem:** trip 1 printed `Goal "meeting_room": FAILED` after 33 s. At the same instant, bt_navigator logged `Received goal preemption request` and restarted the same goal (7.70, -1.80) from the entrance door. Trips 2 and 3 succeeded. Also, `go_to` printed the distance left only twice per trip.
- **Cause:** the test sends one goal per trip, so the second goal most likely came from another session in the same container (an RViz "2D Goal Pose" or a second `make nav`); every ROS node in the container shares the same network. Not proven. The printing used simulation time, which reads 0 until /clock arrives.
- **Tried:** checked for leftover processes (none); printed progress on wall-clock time instead.
- **Solution:** rerun with nothing else running: 3 of 3 `SUCCEEDED` (75, 70, 74 s), no preemption, distance printed every 5 s. Arrival error vs Gazebo truth: 8.5 cm / 42.4°, 26.7 cm / 36.2° (reception), 13.9 cm / 23.5°: heading is the weak point, for Q4.
- **Status:** understood (run one navigation session at a time)
- **Time spent:** ~0h20

---

## P-016: Nav2 goal aborted at the entrance door

- **Date / slice:** 2026-11-12 / Q3.1 (first headless test, reception → meeting room)
- **Problem:** the goal ended `ABORTED` (error code 104) after 51 s. The log repeated `RegulatedPurePursuitController detected collision ahead!` (106 times) and `Controller patience exceeded` (14 times). The robot stopped in the entrance door, map (3.36, 0.46). The controller loop also ran at 6–8 Hz instead of 20 Hz.
- **Cause:** the mailbox stands just south-west of the 0.9 m entrance door, so the planned path enters the door on its east side. Regulated Pure Pursuit aims 0.6 m ahead along the path and cut that corner, which put the robot about 9 cm from the door frame. Its collision check then saw the footprint (radius 0.14 m) touching the inflated door frame and stopped. Found by saving the costmaps and the plan while the robot was stuck.
- **Tried:** in `config/nav2.yaml`: look-ahead 0.6 → 0.4 m (min 0.3 → 0.25, max 0.9 → 0.6); `use_cost_regulated_linear_velocity_scaling` false → true (slow near walls); `controller_frequency` 20 → 10 Hz (the laptop only reached 6–8 Hz).
- **Solution:** all three together. Next test: `SUCCEEDED` after 107 s, no collision warnings, no missed loop rates. Arrival error against Gazebo's true pose 13.4 cm and 23.4° (Q4 will work on precision); AMCL was 13.5 cm off the true pose at the goal.
- **Status:** solved
- **Time spent:** ~0h30

---

## P-015: Route D.1 not repeatable (north-east smeared in 2 of 3 runs)

- **Date / slice:** 2026-11-12 / Q2.1 (remapping `maps/house.*` after the user chose D.1)
- **Problem:** the same route and settings gave one clean map (test run, 11 Nov) and two smeared ones (12 Nov, through `make mapping` / `make auto-map` / `make save-map`). The north room and the north-east room are drawn several times at different angles; the marble-table legs become streaks.

  | D.1 run | Grey inside | Walls found | Within 10 cm | End error SLAM / odometry |
  |---|---|---|---|---|
  | 1 (test launch) | 2.0 % | 96.3 % | 95.8 % | 2.1 / 1.7 cm |
  | 2 (make targets) | 5.5 % | 75.8 % | 54.7 % | 2.0 / 1.7 cm |
  | 3 (make targets) | 5.5 % | 81.0 % | 58.4 % | 7.6 / 1.6 cm |
  | 4 (make targets, idle machine: load 0.7–1.9, browser closed) | 5.7 % | 81.1 % | 59.2 % | 2.7 / 1.6 cm |
- **Cause:** not proven. Odometry ended within 1.7 cm in every run, so the wheels are fine and the scan matcher failed. The only setting that differed is `debug_logging` (true in the test run), which should not change matching. Most likely: in the 5 m wide north-east room most beams return nothing within 3.5 m, so scans hold few features and slam_toolbox can accept a wrong match; the same area broke for routes B and C. Machine load is ruled out: run 4, on an idle machine (513 s, the fastest), smeared the same way. Still untested: the launch path (run 1 used the test launch, runs 2–4 `make mapping`).
- **Tried:** 4 runs of D.1 (the 4th with the browser closed, to test machine load). Failed maps kept in the scratchpad (`house_D1_run2/`, run 3 in `maps/` now).
- **Solution:** none yet. Options: keep the run 1 map (same route and settings, but no `.posegraph`/`.data` saved), go back to the 33-waypoint map (clean, older route), or try again with the machine idle; for the cause, slow down in the north-east room or tighten loop-closure checks in `config/slam.yaml`.
- **Decision (2026-11-12):** the user kept run 1 as the final map (`maps/house.pgm`, `.yaml`; no pose graph saved for it). The report shows only run 1's analysis.
- **Update (2026-11-17), run 5:** a new D.1 run (`maps2/`, same settings) smeared the north-east rooms again: 1 clean map in 5 runs. Its pose graph shows the cause area: nodes 200–263 (the north-east room loop) sit up to 0.71 m from the planned route (47 nodes > 0.3 m), the room's rectangle is squashed, and no loop closure links that room to earlier scans until the robot is back in the corridor. The scan matcher drifted inside the large room, where most walls are beyond the 3.5 m LiDAR range. Next try: slower driving or more pauses in that room, or a stricter `link_match_minimum_response_fine`.
- **Status:** workaround (cause still open)
- **Time spent:** ~0h40 (runs in the background)

---

## P-014: Map-check script misplaces furniture and miscounts table legs

- **Date / slice:** 2026-11-12 / Q2.1 (found while reviewing the D.1 map with the user)
- **Problem:** in the overlays, a small red bracket appears at the world origin (0, 0) where there is no wall. The "within 10 cm" accuracy metric also counts the 4 legs of the marble table as misplaced walls (45 of the 105 cells counted as more than 10 cm off in D.1, at 1.5–1.8 m).
- **Cause:** two bugs in the overlay script (scratchpad `overlay.py` / `analyze.py`).
  1. Furniture in `turtlebot3_house/model.sdf` is nested models whose link poses are relative to their own model. The script only applies the link pose, so cabinet and bookshelf panels are drawn at (0, 0) and the real furniture is not drawn at all.
  2. Furniture is excluded from the metric by a 1.0 m circle around its centre. The marble table's legs are about 1.1 m from its centre, outside the circle.
- **Effect:** small, and the same for every route (same furniture, same place), so the route ranking holds. For D.1: 10 of the 65 "missed" wall cells are the phantom panels (true wall coverage about 96.9 % instead of 96.3 %), and without the table legs only 60 cells are more than 10 cm off, all at most 20 cm, all in the southwest room.
- **Tried:** nothing yet.
- **Solution:** none yet. Next: compose nested model poses when parsing the SDF, and exclude furniture by its real footprint instead of a circle. Recompute all routes before the numbers go in the report.
- **Status:** open
- **Time spent:** ~0h15

---

## P-013: Route options B and C give distorted maps

- **Date / slice:** 2026-11-11 / Q2.1 (comparing route options for the user)
- **Problem:** maps from routes B (wall following) and C (loops around the tables) show the north room and the northeast of the east room drawn several times at slightly different angles. Only 61–72 % of the true wall cells are found (A, D: about 95 %). It happened in both runs of each.
- **Cause:** most likely the many abrupt in-place turns. B and C turn the most (3,763° and 3,842°, about 40 turns of 45° or more), and `auto_map` starts each turn at full rate (0.8 rad/s, no ramp; Gazebo limits linear but not angular acceleration). Supporting test: route D.2 drives exactly C's loop around the marble table, but with smooth arcs, ramped turns and 0.15 m/s, and its map is not distorted. Odometry error at the end was 1.7–1.8 cm with smooth driving, 4–13 cm without. Not proven for B, whose small loops inside the narrow north room may also contribute.
- **Tried:** 2 runs each of A, B, C; 1 run each of D, D.1, D.2. Same slam_toolbox settings for all.
- **Solution:** `auto_map` gained two options, off by default: `pass_through` (drive through gentle corners without stopping) and `angular_accel` (ramp the turn rate). Rounded routes D.1 and D.2 give the best maps.
- **Status:** understood (the main route is not changed until the user picks one)
- **Time spent:** ~2h00 (runs in the background)

---

## P-012: Saved map incomplete (grey areas inside rooms, dotted walls)

- **Date / slice:** 2026-11-11 / Q2.1 (found by the user, comparing with the reference House map)
- **Problem:** the map from the scripted route has grey (unknown) areas inside the building: a wedge in the northeast corner, most of the southeast room, the bottom of the southwest and north rooms, and striped fans around both tables. Several walls are dotted instead of continuous.
- **Cause:** two, found by overlaying the true walls on the map.
  1. slam_toolbox only adds a scan to the map after the robot moves 0.5 m or turns 0.5 rad (`minimum_travel_distance`, `minimum_travel_heading`), and a cell becomes free only after at least 2 beams cross it (`min_pass_through: 2`). Areas seen from a single kept scan stay grey.
  2. The route did not go deep enough: the northeast corner and the far ends of three rooms were more than 3.5 m (the LiDAR's range) from every waypoint.
- **Tried:** `minimum_travel_distance` and `minimum_travel_heading` 0.5 → 0.2 in `config/slam.yaml`; 9 waypoints added to `config/map_route.yaml` (southwest room bottom, north of the table, north room bottom, northeast corner, southeast room west side).
- **Solution:** both changes together, tested headless (33 waypoints, 538 s, no safety stop). Measured with the same script on both maps, inside the building and away from walls:
  - unknown (grey) area 21.1 % (17.3 m²) → 1.3 % (1.1 m²);
  - occupied cells within 10 cm of a true wall 73.3 % → 85.6 %, 95th percentile 176 cm → 15 cm;
  - the southeast room is now mapped to its south wall (the old map stopped about 1.3 m short of it).
  Final `map → odom` correction 12.4 cm and 1.5°. Old map kept as `docs/report/figures/q2_1_map_v1_sparse.png` for the report. The 9 Nov figures (91.6 % within 10 cm) came from a different method and should not be compared with these.
- **Still visible:** light speckle between the legs of both tables, and a shadow behind the north-room trash can.
- **Status:** solved
- **Time spent:** ~0h45

---

<!-- Entry template: copy below this line

## P-XXX: <short title>

- **Date / slice:** YYYY-MM-DD / Tn
- **Problem:** what happened (exact error message or observation)
- **Cause:** why (or `?` if unknown)
- **Tried:** what was attempted, in order
- **Solution:** what fixed it (or "none yet")
- **Status:** solved / workaround / open (next thing to try: …)
- **Time spent:** ~XhYY
-->
