# Progress notes

Rows marked *(reconstructed)* were rebuilt on 2026-11-09 from git commits, file and screenshot times, and the "Time spent" fields in `solution.md`. Margin about ±30 min; breaks aren't visible. Adjust them if you remember better.

| Activity | Time | Blocker / problem | Solution / alternative |
|---|---|---|---|
| Part 1 research (Q1–Q6) | ? *(to fill in: not recorded)* | | |
| Check the laptop and Docker with GPU *(reconstructed)* | ~0h20 (Nov 7) | Ubuntu 25.10 has no ROS 2 packages (P-001) | ROS 2 in Docker; `/dev/dri` and X11 verified, OpenGL 4.6 |
| Part 2 stack research and decision document *(reconstructed)* | ? (PDF finished Nov 8, 16:06) | `plan.md` had wrong assumptions: LiDAR range, Gazebo Classic service (P-002) | Jazzy + Harmonic + Burger + House; plan rewritten by question |
| Q1.1 Docker, Makefile, simulator, manual test *(reconstructed)* | ~3h00 (Nov 8, 20:56 → 23:57) | `compose.yaml` invalid: duplicate GPU group fallback (P-003, ~0h05) | Fall back to the user's own GID |
| | | Gazebo GUI warnings, SVG icons and textures (P-004, ~0h10) | Accepted: cosmetic, `[GUI]` only |
| | | `/scan` at 2 Hz, irregular: 4 Gazebo servers left running (P-005, ~0h20) | `make stop`, run first by `make sim`; `init: true` |
| | | `groups: cannot find name for group ID 991` (P-006, ~0h05) | Accepted: cosmetic |
| | | Simulation at 0.10–0.15× real time (P-007, ~0h50) | 4 ms physics step in `worlds/house.world`, `make sim GUI=0`: 0.98× without the window, 0.39–0.64× with it |
| Q1.1 README *(reconstructed)* | ~0h55 (Nov 8, 23:57 → Nov 9, 00:50) | "Any Linux distribution works" was too strong (P-008, ~0h15) | Tested on Ubuntu 25.10; NVIDIA-only and SELinux hosts named as exceptions |
| Q1.2 teleop, RViz, square driver, manual test *(reconstructed)* | ~2h35 (Nov 9, 00:50 → 03:27) | Robot keeps its last command forever (P-009, ~0h10) | Every node ends with a zero command; `k` in teleop |
| | | Keys didn't reach teleop | Click into the teleop terminal first |
| | | Robot seemed not to move in RViz | The view follows the robot (Target Frame `base_footprint`); use `odom` to watch it move |
| | | Default spawn too tight for the square (obstacle 0.23 m to the left) | Spawn at (2.0, −2.0): `make sim X=2.0 Y=-2.0` |
| | Result | Square: true gap ≈ 1 cm / 1.1°; odometry gap 0.7 cm / 0.1°. 142 s wall clock for 53 s simulated, with the window | Figures: `figures/q1_2_rviz_square.png`, `figures/q1_2_gazebo_pose_end.png` |
| **Subtotal Q1 (setup)** | **~6h30** *(reconstructed, includes learning time)* | Plan estimate was 1.5 h | |
| Q2.1 slam_toolbox, mapping launch, `auto_map`, save-map | ? *(to fill in, Nov 9)* | Image 2.52 → 3.1 GB (P-010, ~0h05) | Accepted: slam_toolbox + map_server only |
| | | Map distorted after a collision while mapping (P-011, ~0h15) | Scripted route + LiDAR safety stop |
| Q2.1 map incomplete, remap | ~0h45 (Nov 11) | Grey areas and dotted walls (P-012) | Scans every 0.2 m / 0.2 rad, deeper route: grey 21.1 % → 1.3 % |
| Q2.1 route research and comparison (6 routes, 9 runs) | ~2h00 background runs + your review time *(to fill in)* (Nov 11–12) | B and C give distorted maps (P-013) | Smooth driving: `pass_through`, `angular_accel`; route D.1 chosen on Nov 12 |
| | | Map-check script misplaces furniture (P-014, ~0h15) | Open: fix before the report figures |
| | Result | D.1: 96.3 % of walls found, 95th percentile 10 cm, grey 2.0 %, end error 2.1 cm (SLAM) / 1.7 cm (odometry) | Figures: `part2-simulation/route_options/maps/overlay_D1*.png` |
| Q2.1 remap with D.1, repeatability check, report §2 draft, A4 report theme | ~1h00 (Nov 12) *(to confirm)* | D.1 smeared the north-east in 2 of 3 runs (P-015) | Run 1 map kept as the final map (Nov 12) |
| **Subtotal Q2 (mapping)** | ? *(to fill in)* | Plan estimate was 1.5 h | |
| Q3.1 Nav2 on the saved map: only the servers used, `navigation.launch.py`, `nav2.yaml`, goals, RViz view *(reconstructed)* | ~0h40 (Nov 12, 01:16 → 01:54) | Full `navigation2` + `nav2_bringup` = 629 MB | 9 servers only (48 MB), started by our own launch file; image 3.14 GB |
| | | Goal aborted at the entrance door: "collision ahead" (P-016, ~0h30) | Look-ahead 0.6 → 0.4 m, slow down near walls, controller 10 Hz |
| | | `make nav GUI=0,` failed (P-023); RViz goal tool moved the camera (P-024) | Commands in code boxes; select the tool with `g` |
| | Result | Reached the meeting room, 107 s; arrival 13.4 cm / 23.4° | |
| Q3.2 `go_to.py` and `make go` *(reconstructed)* | ~0h35 (Nov 12, 01:54 → 02:28) | `waitUntilNav2Active()` resets AMCL to (0, 0) | Wait with `localizer='robot_localization'` |
| | | First trip preempted by a second goal (P-017, ~0h20) | One navigation session at a time |
| | Result | 3/3 succeeded, 70–75 s; arrival 8.5–26.7 cm, 23–42° | |
| Report §3 Navigation: components, RViz colours, pipeline diagram, file table | ~1h30 (Nov 12) *(to confirm)* | No RViz screenshot on Wayland (P-026); Nav2 doc links moved (P-025) | Figure drawn from Nav2 data; links updated |
| **Subtotal Q3 (navigation)** | **~2h45** *(reconstructed)* | Plan estimate was 2 h | |
| Q4.1 ground truth: bridge + `ground_truth.py` *(reconstructed)* | ~0h30 (Nov 12) | Bridge drops entity names (P-018, ~0h10) | First entry = the Burger; checked: exactly Gazebo − spawn |
| Q4.2 `arrival_runs.py`, `make runs`, baseline *(reconstructed)* | ~0h45 incl. 12 min of runs (Nov 12) | Yaw error 35–37° in every run (P-019) | Found in Q4.3: braking overshoot |
| | | Baseline file overwritten by a 1-run test (P-022, ~0h15) | Re-ran 5 runs; use `OUT=` for tests |
| | Result | Baseline 5/5: 10.8 cm / 37.5° mean, AMCL error 18.1 cm | `results/arrival_baseline.csv` |
| Q4.3 tuning, 4 steps × 3 runs + 5 final runs | ~1h40 incl. ~55 min of runs (Nov 12, 16:55 → 18:36) | Position stuck at 10–15 cm (P-020); door failure with fast AMCL updates (P-021) | Map 10 cm off in the meeting room; step 4 not kept |
| | Result | Tuned 5/5: 14.3 cm / 1.2° mean (heading target met, position not) | `results/arrival_tuned.csv`; your test: 2/2, −1.9° and −0.7° |
| Report §4 Precise arrival | ~0h30 (Nov 12) *(to confirm)* | Marp PDF export failing (P-027, ~0h30) | Marp HTML → headless Chrome PDF |
| **Subtotal Q4 (precise arrival)** | **~3h25** *(reconstructed, incl. ~70 min of runs)* | Plan estimate was 2.5 h | |
| Q5.1 obstacle: box and door panel, `make obstacle` / `block-door` / `clear-obstacle`, tests, figures | ~1h30 incl. ~15 min of runs (Nov 12) *(to confirm)* | First test: box dropped while the robot was stuck at the door, out of costmap range (P-028, ~0h20) | Box dropped by robot position |
| | | Second box with the same name silently not created (P-029, ~0h10) | `make clear-obstacle` first |
| | Result | Box: new path 2.7 s after the drop, `SUCCEEDED` (91 s). Door blocked: recoveries for 23 s, then `FAILED`. Map unchanged | `figures/q5_1_box_before_after.png`, `figures/q5_1_door_blocked.png` |
| Report §5 Unexpected obstacle | ~0h20 (Nov 12) *(to confirm)* | | |
| **Subtotal Q5 (obstacle)** | **~1h50** *(to confirm)* | Plan estimate was 0.5 h | |
