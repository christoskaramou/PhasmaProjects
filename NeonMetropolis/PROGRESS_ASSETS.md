# NeonMetropolis Asset Pipeline Progress

- **Status:** Complete
- **Target:** `C:\Users\Christos\repos\PhasmaProjects\NeonMetropolis`
- **Generator:** [build_city_kit.py](file:///C:/Users/Christos/repos/PhasmaProjects/NeonMetropolis/tools/build_city_kit.py)
- **Manifest:** [city_manifest.json](file:///C:/Users/Christos/repos/PhasmaProjects/NeonMetropolis/Assets/city_manifest.json)
- **PhasmaCook:** `C:\Users\Christos\repos\PhasmaEngine\build-ninja-physics\Release\PhasmaCook.exe` (0 errors, 0 warnings; `PhasmaEngine.log` clean)

## Checklist
- [x] `tools/build_city_kit.py` created and executed (`--cook` + `--verify`).
- [x] 12 seamless 1024×1024 RGB PBR trim-sheet PNGs generated in `Assets/Textures/City/`.
- [x] 19 `.obj` meshes generated in `Assets/Models/Source/` and validated (CCW outward winding, unit normals, non-degenerate world-meter UVs, pivot `y=0`, XZ centered `(0, 0)`).
- [x] 18 instanced meshes cooked in one invocation via `PhasmaCook --batch`.
- [x] `hero_prism_monument` cooked via `PhasmaCook --clusters` (`9` cluster groups, `130` clusters, `34209` cluster indices).
- [x] `Assets/city_manifest.json` written (`block_size: 128.0`, `grid_size: 16`, 19 archetypes including `"scene_hero": true` on `hero_prism_monument`).

## Cooked Meshes (`Assets/Models/City/*.pemesh`, format v9)

| Archetype | Tris | Cooked Verts | Size (m: X, Y, Z) | `.pemesh` Bytes | Source `.obj` Bytes |
|---|---:|---:|---|---:|---:|
| `tower_deco` | 696 | 1368 | 24.60 × 60.00 × 24.60 | 211,409 | 111,112 |
| `tower_glass` | 352 | 554 | 26.36 × 72.00 × 26.36 | 86,811 | 45,199 |
| `tower_brutalist` | 1020 | 2000 | 28.00 × 48.00 × 22.00 | 308,843 | 166,086 |
| `midrise_block` | 384 | 752 | 22.60 × 24.00 × 16.60 | 116,503 | 60,276 |
| `podium_arcade` | 936 | 1860 | 28.60 × 9.00 × 28.60 | 287,111 | 150,506 |
| `roof_spire` | 480 | 596 | 8.00 × 24.00 × 8.00 | 94,561 | 50,136 |
| `roof_hvac` | 272 | 380 | 6.00 × 3.50 × 4.00 | 60,095 | 31,511 |
| `skybridge` | 480 | 872 | 24.00 × 4.50 × 4.00 | 135,407 | 65,806 |
| `viaduct_span` | 260 | 426 | 32.00 × 11.00 × 10.00 | 66,765 | 34,384 |
| `road_block` | 412 | 528 | 128.00 × 0.22 × 128.00 | 83,681 | 65,532 |
| `streetlamp` | 384 | 338 | 2.14 × 8.51 × 0.38 | 55,225 | 34,868 |
| `street_tree` | 628 | 1522 | 4.60 × 7.03 × 4.20 | 233,387 | 147,136 |
| `plaza_kiosk` | 120 | 240 | 4.00 × 3.20 × 2.50 | 37,555 | 18,154 |
| `city_car` | 336 | 420 | 1.90 × 1.45 × 4.42 | 66,781 | 34,210 |
| `hero_prism_monument` | 6000 | 5544 | 17.65 × 34.00 × 17.65 | 1,034,299 | 747,622 |
| `hlod_downtown` | 204 | 388 | 128.00 × 145.00 × 128.00 | 60,471 | 30,786 |
| `hlod_midtown` | 204 | 408 | 128.00 × 80.00 × 128.00 | 63,429 | 32,102 |
| `hlod_residential` | 156 | 312 | 128.00 × 34.00 × 128.00 | 48,653 | 24,432 |
| `hlod_waterfront` | 84 | 168 | 128.00 × 26.00 × 128.00 | 26,475 | 12,906 |

## PBR Trim-Sheet Textures (`Assets/Textures/City/*.png`, 1024×1024 RGB)

| Texture | Bytes | Notes |
|---|---:|---|
| `facade_albedo.png` | 689,751 | Precast limestone/concrete 4×3 panel grid, spandrel bands, pilaster fluting |
| `facade_normal.png` | 900,913 | Tangent-space normal map (`nx=-dh/dx, ny=-dh/dy` matching `aiProcess_FlipUVs` + `GBufferPS`) |
| `facade_mr.png` | 253,729 | R=AO hint, G=roughness, B=metallic |
| `glass_albedo.png` | 158,466 | Blue-slate curtain wall panes with anodized aluminum mullions & transoms |
| `glass_normal.png` | 54,137 | Beveled mullion & gasket normal map |
| `glass_mr.png` | 52,510 | Low-roughness glass panes (G), high-metallic satin aluminum mullions (B) |
| `road_albedo.png` | 467,863 | Trim bands: wet-sheen asphalt (`v_png 0..0.5`), granite tiles (`0.5..0.85`), crosswalk (`0.85..1.0`) |
| `road_normal.png` | 920,179 | Aggregate & paving joint micro-normal |
| `road_mr.png` | 455,740 | Wet asphalt puddle roughness variation + matte granite tiles |
| `metal_albedo.png` | 359,472 | Brushed gunmetal & warm architectural brass trim paneling |
| `metal_normal.png` | 194,050 | Panel seams & directional brush normal |
| `metal_mr.png` | 201,566 | High metallic (B) and satin brushed roughness (G) |

## Notes
- `streetlamp` pole base sits at `x = -0.75 m` so the full lamp + overhanging arm bounding box is centered at `(0, 0)` in XZ (`2.14 × 8.51 × 0.38 m`).
- `PhasmaEngine` source files were not modified.
