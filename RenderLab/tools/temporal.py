"""Meridian Observatory: six resolve, lens and shutter stations."""

from math import cos, radians, sin

from lab import Scene


BASALT = (.022, .035, .047)
TEAL = (.026, .16, .17)
BRASS = (.79, .37, .095)
IVORY = (.92, .85, .68)
CYAN = (.06, 2.4, 3.1)
AMBER = (4, 1.25, .17)


def station(code, title, *, scale=1., wall=True, **settings):
    s = Scene(code, title, eye=(0, 3, 12), target=(0, 3, 0),
              settings=dict(render_scale=scale, **settings))
    s.sun((.32, -.65, -1), power=4)
    s.point("Patina wash", (-5, 5, 3), (.12, .78, 1), 32, 9)
    s.box("Basalt terrace", (0, -.25, 0), (32, .5, 22), BASALT, rough=.32)
    for i in range(-5, 6):
        s.box(f"Floor inlay {i}", (i * 2, .008, 0), (.027, .015, 20), BRASS, metal=.7)

    if wall:
        s.box("Instrument case", (0, 3, -1), (23, 12, .5), BASALT)
        for y in (.22, 6.43):
            s.box(f"Light seam {y}", (0, y, -.68), (22, .024, .05), TEAL, emission=CYAN)

    return s


def dial(s, label, x, y, z, radius, count, width):
    for i in range(count):
        a = i * 360 / count
        p = (x - radius * sin(radians(a)), y + radius * cos(radians(a)), z)
        major = i % 4 == 0
        length = radius * (.26 if major else .13)
        s.box(f"{label} {i}", p, (width * (2 if major else 1), length, width),
              BRASS if major else IVORY, rotation=(0, 0, a), metal=.45 if major else 0)


def temporal():
    s = station("R25", "Transit clock", taa=True)
    dial(s, "Sidereal", 0, 3, 0, 2.38, 96, .013)
    s.sphere("Fixed hub", (0, 3, 0), .46, BRASS, metal=.83, rough=.19)
    for i in range(31):
        x = (i - 15) * .49
        s.box(f"Vernier {i}", (x, 3, -.35), (.011, 1.1 + (i % 3) * .19, .035), TEAL, emission=CYAN)

    s.box("Transit", (-4, 3, 1), (.58, 5.2, .21), IVORY, rotation=(0, 0, -8))
    s.box("Tracer", (-4, 3, 1.14), (.028, 4.9, .03), BRASS, emission=AMBER, rotation=(0, 0, -8))
    s.box("Cut panel", (10, 3, 0), (3.4, 6, .3), TEAL)
    dial(s, "Companion", 10, 3, .25, 1.45, 48, .021)
    s.script = """
local frame, cam, strip, line
local function init()
    frame = 0
    cam = scene.get_active_camera()
    strip = scene.find_model("Transit")
    line = scene.find_model("Tracer")
end

local function update()
    local t = math.min(frame, 120) - math.min(math.max(frame - 180, 0), 120)
    local x = -4 + t / 15
    strip:set_position(vec3(x, 3, 1))
    line:set_position(vec3(x, 3, 1.14))

    local shift = math.min(frame, 120) / 120
    if frame >= 180 then
        shift = 0
    end

    cam:set_position(vec3(shift, 3, 12))
    cam:look_at(vec3(frame >= 300 and 10 or shift, 3, 0))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Play 360 updates (6 s at 60 Hz), counting from zero. Compare brass ticks, cyan reveals and "
        "the moving amber line at 120 vs 164 (+44 held); check translation snap at 180, >30 degree "
        "history cuts at 300 and wrap, and first frame after resize for trails or black borders. "
        "Repeat TAA off/Low/Ultra at 100% and 75%, including odd output sizes. Keep CAS, FXAA, "
        "bloom and blur off until the final stack check."
    )
    return s


def spatial():
    s = station("R27", "Diffraction stair", scale=.667, upsample_quality=3)
    for j, width in enumerate((.012, .023, .048)):
        x = (j - 1) * 4.85
        s.box(f"Slate {j}", (x, 3, -.2), (4.55, 5.4, .22), TEAL)
        for i in range(28):
            u = (i - 13.5) * .135
            s.box(f"Slit {j} {i}", (x + u, 4, .04), (width, 2.5, .04),
                  IVORY, rotation=(0, 0, 9 * j))

        dial(s, f"Arc {j}", x, 1.63, .18, .83, 40, width)
        s.sphere(f"Bead {j}", (x, 1.63, .18), .28, BRASS, rough=.18, metal=.75)

    s.guide = (
        "Static, TAA off. Verify internal vs display dimensions (66.7% render scale); compare Low "
        "bilinear, Medium Catmull-Rom, High Lanczos2 and Ultra edge-adaptive at 50%, 75% and odd "
        "output sizes. Look for lost slits, false bands, ringing around beads and broken diagonals. "
        "100% is the equal-size control, not a filter test. TAA replaces this spatial path; vendor "
        "reconstruction is a future comparison only."
    )
    return s


def sharpen():
    s = station("R26", "Copper engraving", cas_sharpening=True, cas_sharpness=.5)
    for j, base in enumerate((BASALT, TEAL, IVORY)):
        x = (j - 1) * 4.7
        s.box(f"Tablet {j}", (x, 3, 0), (4.67, 5.3, .3), base)
        dial(s, f"Etching {j}", x, 3.65, .21, 1.55, 60, .027)
        s.sphere(f"Cabochon {j}", (x, 3.65, .23), .95, BRASS, metal=.7, rough=.27)
        for i in range(14):
            tint = tuple(c * (.84 if i % 2 else .96) for c in base)
            s.box(f"Relief {j} {i}", (x - 1.625 + i * .25, 1.36, .16), (.25, .66, .018), tint)

    s.guide = (
        "Static. Compare CAS off, 0.25, 0.5 and 1 at native resolution. Inspect faint lower bars "
        "for lost contrast, flat tablet faces for amplified noise and engraved rims for light/dark "
        "halos. Repeat at 75% spatial, then 75% TAA after settling; check for one Sharpen pass "
        "after either resolve, then add FXAA to assess softness."
    )
    return s


def edges():
    s = station("R23", "Inclination bridge", fxaa=True)
    for i, angle in enumerate((0, 2, 6, 14, 28, 45)):
        x = (i - 2.5) * 2.48
        for j, width in enumerate((.017, .06, .23)):
            s.box(f"Fin {i} {j}", (x + (j - 1) * .4, 3.45, .2), (width, 3.4, .08),
                  IVORY, rotation=(0, 0, angle))

        s.sphere(f"Bearing {i}", (x, 1.26, .2), .36, TEAL, metal=.25)

    for i, y in enumerate((.68, 5.91)):
        s.box(f"Wire {i}", (0, y, .83), (15, .034, .04), BRASS,
              rotation=(0, 0, 2), emission=AMBER if i else (0, 0, 0))

    s.guide = (
        "Static at native scale. Compare FXAA off/Low/Ultra with TAA off. Follow shallow wires "
        "end to end and compare thin vs broad fins from vertical through 45 degrees. Check stair "
        "steps, missing lines and softened bearing contours. Repeat at 75% spatial, then compare "
        "TAA alone against TAA plus FXAA for excess softening."
    )
    return s


def focus():
    s = Scene("R33", "Three focal planes", eye=(0, 2, 6), target=(0, 2, 0), fov=.85,
              settings=dict(render_scale=1., dof=True))
    s.camera.update(focus_distance=6., sensor_height=36., f_stop=1.2)
    s.sun((.45, -.7, -1))
    s.box("Night curtain", (0, 2, -13), (22, 14, .3), BASALT)
    s.box("Bench", (0, -.2, -3), (18, .4, 20), TEAL)
    for i, depth in enumerate((2., 6., 16.)):
        x = (i - 1) * .26 * depth
        z = 6 - depth
        r = .108 * depth
        s.box(f"Stem {i}", (x, 1, z - .3 * r), (.32 * r, 2, .3 * r), BRASS)
        s.box(f"Face {i}", (x, 2, z - .1 * r), (2.24 * r, 2.34 * r, .16 * r), TEAL)
        dial(s, f"Loupe {i}", x, 2, z, r, 40, .024 * r)
        s.sphere(f"Lens {i}", (x, 2, z), .53 * r, IVORY, rough=.18)

    for i in range(17):
        s.sphere(f"Star {i}", (i * .84 - 6.72, 4.65 + .22 * (i % 2), -11), .053,
                 IVORY, emission=CYAN if i % 2 else AMBER)

    s.box("Near filament", (-.24, 2, 4.5), (.012, .8, .012), BRASS, rotation=(0, 0, 19))
    s.script = """
local frame, cam
local distances = {6, 2, 16, 6}
local function init()
    frame = 0
    cam = scene.get_active_camera()
end

local function update()
    local i = math.floor(frame / 120) + 1
    local t = math.min((frame % 120) / 60, 1)
    cam:set_focus_distance(distances[i] + (distances[i + 1] - distances[i]) * t)
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Static centre focus at 6 m. Play racks centre to left (2 m), right (16 m), centre, "
        "60 updates moving and 60 held per stop. Compare DOF off/Low/Ultra and f/1.2 vs f/8. "
        "Inspect dial ticks at each stop, distant star discs and the near filament crossing "
        "the left face for background leakage, cutouts or flicker."
    )
    return s


def shutter():
    s = station("R34", "Shutter viaduct", wall=False, motion_blur=True, motion_blur_strength=1.)
    for i in range(15):
        x = (i - 7) * 1.45
        h = 3.4 + (i % 3) * .78
        s.box(f"Pylon {i}", (x, h / 2, -3), (.56, h, .8), TEAL)
        s.box(f"Crown {i}", (x, h, -3), (.63, .09, .88), IVORY, emission=CYAN)

    s.box("Guideway", (0, 1.78, 0), (20, .14, .8), BRASS, metal=.7)
    s.sphere("Datum", (0, 1.12, 0), .52, IVORY)
    s.sphere("Runner", (-5, 2.53, 0), .64, IVORY)
    s.box("Beacon", (5, 4.74, -.4), (.16, .68, .15), BRASS, emission=AMBER)
    for x in (-2, 2):
        s.box(f"Gate {x}", (x, 2, 3), (.12, 4, .18), BASALT)

    s.script = """
local cam, runner, beacon, frame
local function init()
    cam = scene.get_active_camera()
    runner = scene.find_model("Runner")
    beacon = scene.find_model("Beacon")
    frame = 0
end

local function update()
    local a = math.min(frame, 180) * math.pi / 90
    runner:set_position(vec3(-5 * math.cos(a), 2.53, 0))
    beacon:set_position(vec3(5 * math.cos(2 * a), 4.74, -0.4))

    local pan = math.max(0, math.min(frame - 180, 120))
    cam:look_at(vec3(3 * math.sin(pan * math.pi / 60), 3, 0))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Play 360 updates: 180 fixed-camera with white runner and double-speed amber beacon, "
        "120 pan with subjects held, 60 still. Compare blur off/Low/Ultra at matched frame rate. "
        "Check the white datum stays crisp during object motion, gate edges reject streaks, "
        "reversals clear and sky follows the pan without smearing crowns. Use a textured sky "
        "to judge sky interiors; a flat sky only shows boundaries. Repeat with TAA at 75%."
    )
    return s


def scenes():
    yield temporal()
    yield spatial()
    yield sharpen()
    yield edges()
    yield focus()
    yield shutter()
