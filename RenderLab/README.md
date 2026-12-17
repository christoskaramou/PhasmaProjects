# RenderLab — Meridian Observatory

Open the **RenderLab** folder in PhasmaLauncher. Choose a **Startup scene**:

- **Cedar.pescene** is a furnished forest house. Choose Player for the 24-second camera tour, spinning ceiling fan and flickering hearth.
- **All.pescene** is the integrated observatory. Choose Player for the animated view.
- **R01.pescene** through **R49.pescene** isolate a question about each numbered render pass. The numbers are identifiers, not execution order.
- **Sky.pescene** tests atmospheric depth and backlighting separately.

Use **Editor** for inspection, selection and debug views. Set the viewport to **16:9** for the authored framing. Press **Play** for scene scripts and **Esc** to restore the starting state. No generation step is needed to open the scenes.

See the [scene guide](SCENES.md) for what to change, what to watch and which cases depend on hardware or editor controls.

## Comparing results

1. Start with the authored camera and settings. Note backend, viewport dimensions, render scale and active passes in the profiler. A requested pass may have fallen back.
2. Change one control at a time. Compare the same camera pose and point in the animation. Check the first frame after a cut or reveal separately from settled history.
3. For edge cases, repeat at a fractional render scale and an odd viewport size. Look for lost silhouettes, edge wrapping and abrupt changes in apparent thickness as well as color differences.

**All** is not a switch that forces every pass on. For example, compare SSAO and GTAO in R10 and R11, and screen-space and ray-traced reflections in R22 and R38. Use the individual tests for passes that replace each other, need a different render path or require editing tools. A reference chart is a stimulus, not proof of correct output.

## Authoring

The scene definitions live in `tools/`. Edit those sources if you want changes to survive regeneration. From this folder, run `python -B tools/build.py` to refresh the scenes, Play scripts and guide, or `python -B tools/build.py R25` for one scene. Regeneration replaces generated files, so keep editor experiments under a different name.
