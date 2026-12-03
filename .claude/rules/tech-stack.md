# Keep the technology stack light

Goal: the smallest install that does the job, to save build time, disk space and RAM on a 14 GiB laptop with integrated graphics.

- **Add a dependency only when the current slice needs it.** Nothing "just in case" or "for later".
- **Pick the smallest base that works.** Prefer `ros-<distro>-ros-base` plus the exact packages needed over `desktop-full`. Install apt binaries; avoid building from source.
- **Justify every package** with a one-line comment next to it in the Dockerfile, `package.xml` or requirements file, saying which slice needs it.
- **No duplicate tools.** One simulator, one SLAM package, one visualizer, one task runner.
- **Avoid heavy extras** unless a slice proves they're needed: Isaac Sim, TurtleBot4, a second simulator, Python ML packages.
- **Measure.** After changing the image, report its size (`docker images`) and record notable increases in `docs/report/solution.md`.
- Use `--no-install-recommends` and clean apt lists in the same `RUN` layer.
