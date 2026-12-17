"""Meridian Observatory: light transport and visibility studies."""

from math import cos, sin, tau

from lab import Scene


BASALT = (.035, .052, .075)
IVORY = (.76, .68, .54)
BRASS = (.82, .39, .115)
TEAL = (.025, .24, .26)
CYAN = (.06, .76, 1)
AMBER = (1, .34, .06)


def _loop(s, action):
    s.script = f"""
local elapsed = 0
local function update(dt)
    elapsed = (elapsed + dt) % 8
    local wave = math.sin(elapsed * math.pi / 4)
    {action}
end
hooks {{ init = function() elapsed = 0 end, update = update }}
"""


def _slide(s, span, y, z):
    _loop(s, f"""local moving = scene.find_model("Transit")
    if moving then
        moving:set_position(vec3(wave * {span}, {y}, {z}))
    end""")


def _causeway():
    s = Scene("R02", "Solstice Causeway", eye=(0, 3.6, 10), target=(0, 1.4, -5),
              settings=dict(shadows=True, virtual_shadow_maps=False, num_cascades=4,
                            shadow_distance=40, shadow_cascade_lambda=0, shadow_filter_radius=1))
    s.sun((.95, -1, -.4), power=5)
    s.box("Promenade", (0, -.2, -17), (14, .4, 56), IVORY)
    for side in (-1, 1):
        s.box(f"Inlay {side}", (side * 1.8, .012, -17), (.08, .024, 56), BRASS, metal=.7)
        for i in range(16):
            z = 2 - 3 * i
            x = side * 3.6
            s.box(f"Blade {side} {i}", (x, 1.65, z), (.34, 3.3, .56), TEAL, rotation=(0, 25, 0))
            s.box(f"Crown {side} {i}", (x, 3.4, z), (.49, .2, .7), BRASS, metal=.75)

    for i in range(4):
        s.box(f"Chainage {i}", (0, .009, -10 * i), (11, .018, .12), BASALT)
    s.box("Transit", (0, 1.35, 0), (.19, 2.7, 2.6), BRASS, metal=.65)
    s.point("Near lantern", (-2.4, 2.4, 2.2), CYAN, 9, 6)
    _slide(s, 1.5, 1.35, 0)
    s.guide = ("Desktop raster, fixed bounds off. Sight down the paired fins: dark crossbars approximate "
               "10/20/30 m linear splits and the 40 m cutoff. Dolly forward; compare one vs four cascades "
               "and radius 0 vs 1 for seams, acne and detached feet (far fade expected). Play 8 s for the "
               "brass vane crossing the first split and cyan pool; local shadows require desktop reverse-Z.")
    return s


def _orrery():
    s = Scene("R46", "Eclipse Court", eye=(0, 5, 14), target=(0, 1, -1),
              settings=dict(shadows=True, virtual_shadow_maps=True))
    s.sun((.65, -1, -.65), power=2)
    s.box("Dial", (0, -.2, -3), (24, .4, 21), IVORY)
    s.box("Arcade", (0, 2.5, -7), (22, 5, .4), TEAL)
    for i, x in enumerate((-6, -2, 2, 6)):
        z = -3 if i in (0, 3) else 1
        color = CYAN if i % 2 else AMBER
        s.point(f"Beacon {i}", (x, 2.6, z), color, 12, 6)
        s.sphere(f"Kernel {i}", (x, .13, z), .13, BASALT, emission=color)
        for j in range(8):
            angle = tau * j / 8
            px = x + 1.48 * cos(angle)
            pz = z + 1.48 * sin(angle)
            height = 1.3 if j % 2 else 2.25
            s.box(f"Tooth {i} {j}", (px, height / 2, pz), (.16, height, .16), BASALT)
            s.sphere(f"Pearl {i} {j}", (px, height, pz), .15, BRASS, metal=.85)

    s.box("Transit", (0, 1.8, 3.25), (2.1, 3.6, .22), BRASS, metal=.65, rotation=(0, 22, 0))
    _slide(s, 5.7, 1.8, 3.25)
    s.guide = ("Use desktop reverse-Z raster, fixed bounds off; confirm VirtualShadowMap rather than Shadow "
               "in the pass list (Web/forward depth fall back without local coverage). Play 8 s: the shutter "
               "uncovers four point-lit dials under the sun. Strafe past the teeth to request new pages; "
               "compare VSM off for stale silhouettes, missing spokes, cube seams or flashing blocks.")
    return s


def _tiles():
    s = Scene("R12", "Chromatic Transit", eye=(0, 2.5, 12), target=(0, 2.5, 0),
              settings=dict(forward_plus=True, shadows=False))
    s.box("Screen", (0, 2.5, -.25), (19, 10, .5), IVORY)
    s.box("Shelf", (0, -.2, 1), (18, .4, 3), BASALT)
    for i in range(-6, 7):
        s.box(f"Flute {i}", (i, 2.5, .14), (.13, 5, .28), TEAL)
        s.sphere(f"Lens {i}", (i, .45, .8), .45, BRASS, metal=.7, rough=.23)
    for i in range(128):
        angle = tau * i / 128
        s.point(f"Corona {i}", (.3 * cos(angle), 2.5 + .3 * sin(angle), 1.5), CYAN, 3 / 128, 3.6)

    s.point("Transit", (0, 2.5, 1.5), AMBER, 4, 3.6)
    s.point("West", (-5, 3, 1), AMBER, 2, 2.2)
    s.point("East", (5, 2, 1), CYAN, 2, 2.2)
    _slide(s, 5, 2.5, 1.5)
    s.guide = ("Raster, Forward+ enabled. Compare static on/off at a non-16-aligned viewport: the middle "
               "overlaps 128 weak cyan points plus a strong amber 129th, flanked by sparse pools. Amber must "
               "survive overflow. Play 8 s to sweep it across the flutes; check for 16 px steps, clipped "
               "highlights and color jumps as tiles leave overflow. Point class only.")
    return s


def _emission():
    s = Scene("R13", "Nocturne Assay", eye=(0, 3.1, 11), target=(0, 1.8, 0),
              settings=dict(shadows=False, IBL_intensity=.08))
    s.box("Velvet", (0, 2, -1.2), (17, 10, .4), BASALT)
    s.box("Counter", (0, -.15, 0), (16, .3, 6), TEAL)
    s.point("Key", (0, 3, 4), (1, .93, .8), 36, 14)
    for i, x in enumerate((-4, 0, 4)):
        s.box(f"Frame {i}", (x, 3, -.65), (3.5, 1.8, .3), BRASS, metal=.85)
        plate = s.box(f"Tablet {i}", (x, 3, -.42), (3.28, 1.58, .2), IVORY,
                      emission=(.85, .18, .02), alpha=1 if i == 0 else .05, render_type=1)
        if i == 2:
            # Material::UnpackLegacyFactors: attenuationColor.w is the night marker.
            s.meshes[plate["mesh_refs"][0]]["material_factors"][1][7] = 1.
        for j, metal in enumerate((0, 1)):
            s.sphere(f"Standard {i} {j}", (x + (j - .5) * 1.56, .74, .4), .74,
                     BRASS, metal=metal, rough=(.09, .38, .84)[i])

    _loop(s, """local power = 18 * (1 + math.cos(elapsed * math.pi / 4))
    lights.set_point_light(0, vec3(0, 3, 4), vec3(1, .93, .8), power, 14)""")
    s.guide = ("Raster LightOpaque, bloom off. Play 8 s (bright at 0, dim at 4). Left to right: opaque "
               "alpha 1, opaque .05, night .05. Only the right tablet should suppress orange emission under "
               "bright light; none should reveal the brass backing. Compare dielectric/metal pairs below "
               "from polished to satin to matte for highlight breakup. Full ray tracing is not this pass.")
    return s


def _contact(gtao):
    code, title = ("R11", "Horizon Steps") if gtao else ("R10", "Porcelain Gauge")
    s = Scene(code, title, eye=(0, 4.6, 10), target=(0, 1, 0),
              settings=dict(ssao=not gtao, gtao=gtao, shadows=False, IBL_intensity=1.2))
    s.sun((.4, -1, -.4), power=1)
    s.box("Plinth", (0, -.3, 0), (16, .6, 10), IVORY)
    s.box("Cyclorama", (0, 2.4, -3.4), (16, 5, .4), IVORY)
    for i in range(7):
        x = (i - 3) * 1.65
        if gtao:
            height = .35 + .4 * i
            s.box(f"Riser {i}", (x, height / 2, -1.8), (1.65, height, 2.8), IVORY)
            s.sphere(f"Finial {i}", (x, height + .33, -1), .33, TEAL)
        else:
            gap = (0, .02, .06, .12, .24, .48, .96)[i]
            s.sphere(f"Clearance {i}", (x, .76 + gap, -.85), .76, IVORY)
            s.box(f"Recess {i}", (x, 1.5, -2.95), (.17, 3, .5), TEAL)

    for side in (-1, 1):
        for i in range(6):
            width = .035 * (i + 1)
            x = side * (2.6 + i * .42)
            s.box(f"Baluster {side} {i}", (x, .72, 1.55), (width, 1.44, width), BRASS, metal=.7)
        s.box(f"Rail {side}", (side * 3.65, 1.44, 1.55), (2.45, .08, .16), TEAL)

    if gtao:
        s.box("Transit", (0, 1.2, .5), (.25, 2.4, .44), BASALT, rotation=(0, 30, 0))
        _slide(s, 4.8, 1.2, .5)
        test = ("Compare GTAO off/on along rising steps and finials. Change slices then steps in custom "
                "quality; watch for horizon banding and bleeding across the moving blade.")
    else:
        s.sphere("Transit", (0, .55, .7), .55, TEAL)
        _slide(s, 4.8, .55, .7)
        test = ("Compare SSAO off/on below the ivory row (contact to 96 cm gap, left to right). Increase "
                "radius then bias separately; look for floating halos and lost contact under the rolling silhouette.")

    s.guide = (f"Raster, Android gated; keep the other AO off (GTAO takes priority). {test} "
               "Play 8 s behind the tapered-width rail array; inspect thin edges for flicker or trails. "
               "Shadows are off to isolate occlusion.")
    return s


def scenes():
    yield _causeway()
    yield _orrery()
    yield _tiles()
    yield _emission()
    yield _contact(False)
    yield _contact(True)
