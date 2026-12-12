# NeonMetropolis Scene / Lua / Pipeline Progress

Completed: 2026-12-03

## Files Created
- `phasma_project.json` — Project descriptor pointing `startup_scene` to `Assets/Scenes/metropolis.pescene`.
- `run.ps1` — Windows `PhasmaPlayer.exe` launcher supporting `-Api vulkan|dx12`, `-Display`, and optional `-McpPort` (writes `Assets/Agent/agent_config.json` when `-McpPort > 0`, rejects reserved port `8881`, copies player/DLLs/RuntimeAssets/MaterialX to `%LOCALAPPDATA%\PhasmaGames\NeonMetropolis`).
- `Assets/Scripts/Pipeline/city_pipeline.lua` — Extends `pipeline.base()` with `taa = true`, `cas_sharpening = true`, `fxaa = false`, `hdr = true`, `tonemapping = true`, `bloom = true` (`bloom_strength = 0.45`), `gtao = true` (`gtao_multi_bounce = true`, `gtao_bent_normals = true`, `ssao = false`), `forward_plus = true`, `occlusion_culling = true`, `cluster_geometry = true`, `shadows = true`, `ssr = true`, atmospheric dusk `fog` (`fog_start = 450.0`, `fog_density = 0.00042`), and subtle blue-hour/dusk color grading.
- `Assets/Skybox/dusk.hdr` — 512x256 equirectangular Radiance RGBE HDR dusk skybox (deep blue-hour zenith, warm sunset horizon + solar aureole aligned with `Sun`, subtle urban ground bounce) for IBL reflections and distance fog blending.
- `Assets/Scenes/metropolis.pescene` — Scene with `Camera_0` (`far_plane: 4500.0`, `near_plane: 0.5`, `fovx: 1.2`, positioned at `(0, 12, 220)` looking north down Grand Avenue), golden-dusk `Sun` directional light (`[1.0, 0.72, 0.44, 3.8]` at ~18 deg elevation), `Scene Settings` node (`component_flags: 16384`), `pipeline_script: "Scripts/Pipeline/city_pipeline.lua"`, and `scene_scripts.on_play: ["Assets/Scripts/city_controller.lua"]`.
- `Assets/Scripts/city_controller.lua` — 2x2 km (16x16 blocks x 128 m) deterministic city generator & runtime controller:
  - Parses `city_manifest.json` via `fs.read` + `json_decode` / `gamekit/json` and falls back to `Models/City/<key>.pemesh` and `Textures/City/{facade,glass,road,metal}_{albedo,normal,mr}.png`.
  - Registers all 18 `instance_field` archetypes (`tower_deco`, `tower_glass`, `tower_brutalist`, `midrise_block`, `podium_arcade`, `roof_spire`, `roof_hvac`, `skybridge`, `viaduct_span`, `road_block`, `streetlamp`, `street_tree`, `plaza_kiosk`, `city_car`, `hlod_downtown`, `hlod_midtown`, `hlod_residential`, `hlod_waterfront`).
  - Loads `Models/City/hero_prism_monument.pemesh` via `load_model_async` into Central Plaza `(0, 0, 0)`.
  - Builds Central Plaza, Downtown Core (4-quadrant high-rises 85-210 m, podiums, spires, skybridges), Midtown Ring + elevated `viaduct_span` ring, Waterfront South Edge (`row 14..15`), Residential perimeter, continuous `road_block` ground grid, and per-block HLOD cells (`20000 + row*16 + col`, `min_dist = 440, max_dist = 3600`).
  - Dynamically streams fine street props (`streetlamp`, `street_tree`, `plaza_kiosk`, `city_car`, `roof_hvac`) in `cellKey = 10000 + row*16 + col` (radius 2 load = 25 cells, radius > 3 unload via `remove_cell`) plus local `city_car` traffic animation.
  - Pools 48 Forward+ point lights assigned to the nearest active streetlamps / plaza accents.
  - Exposes 5 curated viewpoints (`1`-`5`), `F` flyover toggle, `RMB + WASD/Q/E/Shift` free-fly, `H` HLOD toggle, `G` RT-GI/SSR toggle, `S` shadows toggle, `U` HUD toggle, `runtime_ui` overlay HUD, and `_G.city_set_view(index)`, `_G.city_toggle_hlod(enabled)`, `_G.city_get_stats()`.

## Verification Results
- `phasma_project.json` and `Assets/Scenes/metropolis.pescene`: parsed cleanly via Python `json.load`.
- `run.ps1`: parsed cleanly via `[System.Management.Automation.Language.Parser]::ParseFile`.
- `Assets/city_manifest.json`: verified all 19 cooked `.pemesh` and 4×3 `.png` paths exist on disk (`MISSING ASSETS: []`); aligned `city_controller.lua` for `viaduct_span` 4×32 m tiling, `road_block` `sy=1` + `max_dist >= 3600`, `hlod_*` `max_dist >= 3600`, and `archetypes.hero_prism_monument`.
- `Assets/Scripts/Pipeline/city_pipeline.lua` and `Assets/Scripts/city_controller.lua`: compiled cleanly via `PhasmaEngine\build-ninja-physics\Release\luajit.exe` `loadfile`.
- LuaJIT stubbed dry-run of `city_controller.lua`: initialized 18 archetypes, 537 cells, 4,501 instances (`1,648` static + `256` HLOD + `2,597` streamed street props in `25` active cells, `48` pooled point lights), verified viewpoints `1..5` cell streaming and `city_toggle_hlod(false/true)`.

## Pending / Unverified
- Live `PhasmaPlayer.exe` launch and visual capture were not run because `instance_field` is still being implemented in `PhasmaEngine` by the Engine worker.

