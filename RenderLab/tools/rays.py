"""Meridian Observatory: indirect light, reflections and primary visibility."""

from lab import Scene


STONE = (.038, .054, .068)
IVORY = (.81, .75, .61)
BRASS = (.82, .43, .14)
CYAN = (.035, .78, .92)
AMBER = (1, .24, .035)


def traverse(s, distance, height, depth, aim):
    s.script = f"""local elapsed = 0

hooks {{
    init = function() elapsed = 0 end,
    update = function(dt)
        elapsed = (elapsed + dt) % 12
        local x = {distance} * math.sin(elapsed * math.pi / 6)
        local camera = get_camera()
        camera:set_position(vec3(x, {height}, {depth}))
        camera:look_at(vec3(x, {aim}, 0))
    end
}}
"""


def tide():
    s = Scene("R22", "Tidal Gauge", eye=(0, 4, 12), target=(0, 0, 0),
              settings=dict(ssr=True, ssr_quality=2, rt_reflections=False))
    s.sun()
    s.box("Still basin", (0, -.2, -1), (28, .4, 16), (.47, .61, .67), metal=.94, rough=.065)
    s.box("Dry crossing", (0, .01, 0), (1.3, .04, 13), STONE, rough=.95)
    for i, x in enumerate((-10.6, -6, -3, 3, 6, 10.6)):
        color = CYAN if x < 0 else AMBER
        width = (.65, .1, 1.15)[min(i, 5 - i)]
        s.box(f"Pylon {i}", (x, 1.7, -4), (width, 3.4, .45), STONE)
        s.box(f"Scale {i}", (x, 1.85, -3.76), (width * .76, 2.9, .04), color, emission=color)
        s.sphere(f"Float {i}", (x, 3.64, -4), .24, BRASS, metal=.87, rough=.21)
    s.torus("Transit", (0, 2, -5), 1.75, .105, IVORY, rotation=(90, 0, 0), emission=IVORY)
    traverse(s, 2.6, 4, 12, 0)
    s.guide = (
        "Raster, High SSR. Compare Off and Low/Ultra on the thin gauges versus broad pylons and matte path. "
        "Play (12 s): outer lamps leave the frame before their mirror positions do. Screen-edge loss is "
        "expected; check for streaks, false hits across the path or detached bases while sources remain visible."
    )
    return s


def chamber(code, title):
    s = Scene(code, title, eye=(0, 2.6, 11), target=(0, 2, 0),
              settings=dict(global_illumination=True, rt_reflections=False, screen_probes_quality=2,
                            gi_probe_spacing=1., gi_hysteresis=.88, gi_traced_visibility=True, IBL=False))
    s.box("Porcelain deck", (0, -.15, 0), (18, .3, 12), IVORY)
    s.box("Reflector", (0, 2.6, -4), (18, 5.2, .3), IVORY)
    s.box("Canopy", (0, 5.35, 0), (18, .3, 8), STONE)
    for side, color in ((-1, CYAN), (1, AMBER)):
        x = side * 6
        s.box(f"Enamel {side}", (x, 2.6, -1), (.25, 5.2, 5.7), color)
        s.box(f"Radiator {side}", (x * .97, 2.6, -1), (.08, 3.8, 3), color,
              emission=tuple(6 * c for c in color))
        s.point(f"Wash {side}", (x * .7, 4, -1), color, 18, 6)
        s.box(f"Cornice {side}", (x * .5, 4.9, 2), (5.9, .14, .3), BRASS, metal=.8)
    return s


def vault():
    s = chamber("R14", "Split Furnace")
    s.box("Light barrier", (0, 2.6, -.95), (.22, 5.2, 5.9), STONE)
    for side in (-1, 1):
        s.box(f"Return {side}", (side * 3, 1.55, -1.6), (.32, 3.1, 4.5), IVORY)
        for i in range(3):
            radius = .43 + .19 * i
            s.sphere(f"Witness {side} {i}", (side * (1 + i * 1.58), radius, 1.2), radius, IVORY, rough=.86)
    # Force camera-following probes instead of a single fitted volume.
    s.box("Remote datum", (120, 0, 0), (.1, .1, .1), STONE)
    traverse(s, 2.5, 2.6, 11, 2)
    s.guide = (
        "Live GI requires RT hardware; no PEGI bake. Compare GI Off/On behind the short returns, then "
        "toggle traced visibility. Look for indirect fill without cyan/amber crossing the full divider. "
        "Play (12 s) crosses 1-unit cells: watch for whole-room resets or radiance sliding with the camera. "
        "Distant datum forces scrolling; screen probes also contribute."
    )
    return s


def comb():
    s = chamber("R37", "Parallax Loom")
    for i in range(9):
        x = (i - 4) * 1.1
        height = 1 + .68 * (i % 4)
        s.box(f"Key {i}", (x, height / 2, -2), (.99, height, 1), IVORY, rough=.9)
        s.sphere(f"Pearl {i}", (x, height + .38, -2), .38, IVORY)
    for i, width in enumerate((.05, .13, .32, .62, .32, .13, .05)):
        s.box(f"Reed {i}", ((i - 3) * 1.13, 2.2, 3), (width, 4.4, .32), STONE)
    traverse(s, 1.9, 2.6, 11, 2)
    s.guide = (
        "RT hardware, raster + live GI. Play (12 s) uncovers the ivory keys through narrow and wide reeds. "
        "Compare Screen Probes Low/Medium/High/Ultra (32/24/16/8 render px) at fixed resolution. "
        "Look for lingering dark stripes, wrong-side tint and grid shimmer on newly exposed curves; "
        "GI Off removes both probe paths, not just screen probes."
    )
    return s


def spectrum():
    s = Scene("R38", "Mercury Spectrum", eye=(0, 2.5, 11), target=(0, 2.5, 0),
              settings=dict(global_illumination=True, rt_reflections=True, rt_reflections_quality=2, ssr=True))
    s.sun(direction=(.3, -1, -.65))
    s.box("Sill", (0, -.15, 1), (21, .3, 14), STONE)
    for i, rough in enumerate((.04, .2, .29, .30, .32, .35, .38, .40, .41, .5, .76)):
        x = (i - 5) * 1.16
        s.box(f"Silver {i} r{rough:.2f}", (x, 2.5, -.12), (1.14, 5, .24), IVORY, metal=1, rough=rough)
        s.box(f"Cap {i}", (x, 5.08, 0), (1.14, .16, .3), BRASS, metal=.88)
    # Virtual image at z=-5; the lintel is above the direct frustum.
    s.box("Ribbon", (0, 5.45, 5), (18, .42, .24), CYAN, emission=CYAN)
    for side in (-1, 1):
        s.box(f"Beacon {side}", (side * 4.8, 2.65, 5), (.36, 5.3, .36), AMBER, emission=AMBER)
    traverse(s, 1.6, 2.5, 11, 2.5)
    s.guide = (
        "RT hardware, raster + GI. Left to right roughness .04/.20/.29/.30/.32/.35/.38/.40/.41/.50/.76. "
        "Check the overhead cyan reflection fading through .30?.40 without seams beyond panel gaps. "
        "Play (12 s): amber posts enter direct view; check ghosting. Disable RT Reflections for SSR "
        "(offscreen losses expected); compare Custom distances 3 vs 20 units and reconstruction tiers."
    )
    return s


def prism():
    s = Scene("R18", "Prism Exchange", eye=(0, 3, 10), target=(0, 1.8, 0), settings=dict(render_mode=1))
    s.sun()
    s.box("Obsidian", (0, -.2, 0), (19, .4, 13), STONE, metal=.7, rough=.14)
    for i in range(-9, 10):
        color = CYAN if i % 2 else AMBER
        s.box(f"Grating {i}", (.72 * i, 2, -3), (.26, 4, .18), color, emission=color)
    for i, x in enumerate((-3.25, 0, 3.25)):
        s.box(f"Mount {i}", (x, .31, 0), (2.65, .62, 2.65), BRASS, metal=.88, rough=.26)
        s.torus(f"Seat {i}", (x, .64, 0), .54, .09, STONE)
    s.sphere("Metal control", (-3.25, 1.82, 0), 1.2, IVORY, metal=1, rough=.08)
    lens = s.sphere("Crown glass", (0, 1.82, 0), 1.2, (.87, .98, 1), render_type=4, rough=.035)
    factors = s.meshes[lens["mesh_refs"][0]]["material_factors"]
    factors[0][7] = .96  # Legacy transmission weight, independent of alpha.
    factors[1][:3] = [2.4, 8, 1.52]
    for i in range(2):
        s.box(f"Veil {i}", (3.05 + .4 * i, 1.82, i * .65), (1.85, 2.4, .06),
              CYAN if i else AMBER, alpha=.34, render_type=3, double_sided=True)
    traverse(s, 1.35, 3, 10, 1.8)
    s.guide = (
        "RT hardware. Starts Hybrid (raster opaque, RT transparent); switch to Full RT then Raster. "
        "Compare the metal reference, transmitted grating and overlapping alpha veils against sky gaps. "
        "Play (12 s) exposes changing silhouettes; enable TAA for jitter. Check missing layers, "
        "black fringes or popping, not pixel parity between modes."
    )
    return s


def focus():
    s = Scene("R19", "Focal Railway", eye=(0, 2, 9), target=(0, 2, 0),
              settings=dict(render_mode=2, dof=True, dof_blur_range=24))
    s.camera.update(focus_distance=9., f_stop=1., sensor_height=70.)
    s.sun()
    s.box("Track bed", (0, -.2, -12), (18, .4, 42), STONE)
    for side in (-1, 1):
        s.box(f"Track {side}", (side * 1.8, .05, -12), (.09, .1, 42), BRASS, metal=.84)
    for i, (x, z, radius) in enumerate(((-1.22, 6, .61), (0, 0, 1.67), (8, -15, 4.5))):
        y = max(2, 1.14 * radius)
        color = (CYAN, IVORY, AMBER)[i]
        s.torus(f"Dial {i}", (x, y, z), radius, radius * .12, color, rotation=(90, 0, 0), emission=color)
        for j in range(-3, 4):
            s.box(f"Vernier {i} {j}", (x + j * radius * .23, y, z), (radius * .05, radius * 1.35, .08),
                  color, emission=color)
    s.guide = (
        "Static, Full RT hardware required. Near cyan (3), sharp ivory (9), far amber (24 world units); "
        "compare DOF Off and Raster. In Editor turn on depth-aware AABBs or grid and check occlusion "
        "through the slits and against sky. Repeat with TAA at 75% scale and near plane 4 (cyan removed). "
        "Look for inverted focus, overlay bleed and jitter offsets; inspect RTDepthResolve in Full RT only."
    )
    return s


def atlas():
    s = chamber("R44", "Irradiance Stair")
    for i in range(7):
        height = .45 * (i + 1)
        z = 3 - i * .91
        s.box(f"Step {i}", (0, height / 2, z), (5, height, .91), IVORY)
        s.box(f"Nosing {i}", (0, height, z + .42), (5, .04, .07), BRASS, metal=.83)
    for side in (-1, 1):
        s.box(f"Occluder {side}", (side * 3.4, 1.9, 1), (.48, 3.8, .52), STONE)
    s.guide = (
        "Static Editor, RT hardware + live GI. Manually toggle Gizmos > GI Probes and Screen Probes "
        "separately, then together (editor flags, not scene settings). Check world lattice versus "
        "surface samples, colored ends, occlusion at piers and step edges. Move sideways, then repeat "
        "in orthographic with a negative near plane; watch for detached or incorrectly hidden spheres. "
        "Turn both overlays off afterward."
    )
    return s


def scenes():
    yield tide()
    yield vault()
    yield comb()
    yield spectrum()
    yield prism()
    yield focus()
    yield atlas()
