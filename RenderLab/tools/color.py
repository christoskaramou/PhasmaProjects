"""Meridian Observatory: photometry gallery and distant transit array."""
from math import cos, sin, tau

from lab import Scene

STONE = (.009, .017, .024)
BRASS = (.62, .29, .085)
IVORY = (.82, .78, .68)
BLACK = (0, 0, 0)
WHITE = (1, 1, 1)
ICE = (.025, .67, 1)
FIRE = (1, .32, .03)


def _gallery(code, title, levels=0):
    # At z=0 the frame spans about 20 x 11.25 m.
    s = Scene(code, title, eye=(0, 0, 14), target=(0, 0, 0), fov=1.24)
    s.settings.update(auto_exposure=False, color_grading=False)
    if levels:
        s.settings.update(bloom=True, bloom_quality=levels - 2, bloom_levels=levels,
                          bloom_strength=.85, bloom_range=1.6)

    s.box("Slate", (0, 0, -1), (32, 18, .5), STONE)
    s.box("Reflecting sill", (0, -4.8, 1), (26, .4, 6), STONE, metal=.55, rough=.23)
    for sign in (-1, 1):
        s.box(f"Rail {sign}", (0, sign * 4.5, -.4), (18, .07, .16), BRASS, metal=.8)
        s.box(f"Jamb {sign}", (sign * 9, 0, -.4), (.12, 9.1, .2), BRASS, metal=.8)

    s.sun((.45, -.7, -1), power=1.4)
    return s


def _lamp(s, name, x, y, w, h, color, power, angle=0):
    s.box(name, (x, y, 0), (w, h, .02), BLACK, emission=tuple(c * power for c in color),
          rotation=(0, 0, angle), rough=1)


def _motion(name, expression, y, z):
    return f"""local t, lamp
local function init()
    t = 0
    lamp = assert(scene.find_model("{name}"))
end

local function update(dt)
    t = (t + dt) % 8
    local x = {expression}
    lamp:set_position(vec3(x, {y}, {z}))
end
hooks {{ init = init, update = update }}
"""


def _meter():
    s = _gallery("R28", "Solar shutter")
    for i in range(17):
        x = i - 8
        _lamp(s, f"Stop {i - 8}", x, 1.4, .94, 4.6, WHITE, .18 * 2 ** (i - 8))
        _lamp(s, f"Chroma {i}", x, -1.42, .94, .72, ICE if i % 2 else FIRE, 2 ** (i - 8))

    for i, color in enumerate((STONE, BRASS, (.18,) * 3, IVORY, WHITE)):
        s.sphere(f"Witness {i}", (3 * i - 6, -3.2, .7), .85, color, metal=float(i == 1), rough=.24)

    s.box("Shutter", (30, 1.4, .5), (18, 5, .1), BLACK, emission=(24, 24, 24))
    s.settings.update(auto_exposure=True, auto_exposure_quality=2, auto_exposure_low_percent=5.,
                      auto_exposure_high_percent=95., auto_exposure_brighten=1., auto_exposure_darken=3.)
    s.script = _motion("Shutter", "t < 4 and 30 or 0", 1.4, .5)
    s.guide = ("Static: disable auto exposure and sweep manual EV across the 17 doubling patches "
               "(center emission 0.18); inspect toe, shoulder and hue. Play with auto on: every 4 s a bright "
               "field cuts in/out (8 s loop). Darkening is limited to 3 EV/s and brightening to 1 EV/s. "
               "When the field disappears at 8 s the spheres can be dark. Compare the gray steps at 8.1, "
               "9.1, 10.1 and 11.6 s of Play against 1 s. Look for steady recovery toward the reference "
               "without stalls or pumping. Scene HDR, not HDR display certification.")
    return s


def _grade():
    s = _gallery("R29", "Chromatic sextant")
    colors = [(1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (1, 0, 1)]
    for i, color in enumerate(colors):
        a = tau * i / 6
        for j, power in enumerate((.05, .18, .6, 2)):
            r = 1.25 + .77 * j
            _lamp(s, f"Sector {i}-{j}", r * cos(a), r * sin(a), .68, 1, color, power, i * 60)

    for sign in (-1, 1):
        for i in range(9):
            y = (i - 4) * .86
            _lamp(s, f"Neutral {sign}-{i}", 7.6 * sign, y, 1.7, .8, WHITE, (i / 8) ** 2)
        s.sphere(f"Porcelain {sign}", (5.55 * sign, 0, .7), .91, IVORY, rough=.28)

    s.sphere("Pivot", (0, 0, .7), .71, BRASS, metal=.8, rough=.21)
    s.settings.update(color_grading=True, color_grading_intensity=.85, color_grading_gain_r=1.13,
                      color_grading_lift_b=.035, color_grading_saturation=1.22, color_grading_contrast=1.09)
    s.guide = ("Static analytic grade, not a LUT. Compare intensity zero with off, then sweep to full: "
               "check six hues at four energies for clipping and both neutral ladders for matching casts. "
               "For mask coverage supply a project black/white split texture, resize and clear it; "
               "inspect opposite edges for wrap and lingering grade.")
    return s


def _filter():
    s = _gallery("R30", "Knee comparator", 2)
    for i, power in enumerate((.3, .59, .61, .8, 1, 1.2, 1.4, 2, 8)):
        for j, color in enumerate((WHITE, ICE, FIRE)):
            _lamp(s, f"Peak {i}-{j}", (i - 4) * 1.95, 3 - j * 2, .82, .82, color, power)

    _lamp(s, "Filament", 0, -3, .006, 1.2, WHITE, 32, 11)
    for sign in (-1, 1):
        _lamp(s, f"Edge {sign}", sign * 9.96, 0, .12, 1, ICE, 16)

    s.script = _motion("Filament", "7.8 * math.sin(t * math.pi / 4)", -3, 0)
    s.guide = ("Compare bloom off/Low across equal peak RGB rows (0.3?8, HDR knee near 0.6?1.4). "
               "Inspect BloomBF before Down2 for color shifts or sudden onset. Play 8 s at 1920 wide "
               "then odd width 1919: distinguish raster dropout of the subpixel needle from glow flicker; "
               "check clipped side lights for edge streaks.")
    return s


def _second():
    s = _gallery("R47", "Diffraction comb", 2)
    for row, pitch in enumerate((.025, .05, .1, .2)):
        for col, angle in enumerate((0, 45, 90)):
            for i in range(19):
                d = pitch * (i - 9)
                a = angle * tau / 360
                x = (col - 1) * 5.7 + d * cos(a)
                y = 3 - row * 2 + d * sin(a)
                _lamp(s, f"Tooth {row}-{col}-{i}", x, y, pitch / 2, 1, ICE, 5, angle)

    s.guide = ("Static Low. Compare off then inspect BloomBF and BloomDown2 in a GPU capture: "
               "horizontal, diagonal and vertical frequency sweeps should soften without false bands. "
               "Resize through odd widths. Down2 is mandatory with bloom; Medium adds Down3, not a Down2 bypass.")
    return s


def _third():
    s = _gallery("R48", "Binary meridian", 3)
    for i, gap in enumerate((.08, .16, .32, .64, 1.28)):
        x = (i - 2) * 3.55
        for sign, color in ((-1, ICE), (1, FIRE)):
            _lamp(s, f"Twin {i}-{sign}", x + sign * gap / 2, 1.7, .06, 3.6, color, 12)
            _lamp(s, f"Transit {i}-{sign}", x, -2 + sign * gap / 2, 2.4, .06, color, 12)

    s.guide = ("Static: compare Low and Medium at fixed range; confirm BloomDown3 appears in the profiler. "
               "Check where cyan and amber skirts merge as spacing doubles left to right, comparing both "
               "axes for asymmetric bleed or a shifted center. High adds a fourth scale.")
    return s


def _fourth():
    s = _gallery("R49", "Eclipse basin", 4)
    s.sphere("Corona", (-3, 0, 0), 2.62, BLACK, emission=(10, 3, .3))
    s.sphere("Occulter", (-2.32, 0, 3), 1.92, STONE, rough=1)
    for i in range(4):
        _lamp(s, f"Beacon {i}", 3 + i * 1.6, (-1) ** i * 2, .16, .16, ICE, 32)
    _lamp(s, "Upper limb", 0, 5.58, 2, .14, WHITE, 12)

    s.guide = ("Static: compare Medium to High, confirming BloomDown4 in profiler. Inspect the long amber "
               "tail into the dark disc against isolated cyan points. Shrink to a tiny odd viewport; check "
               "the upper strip for wrap, block seams or missing output. Ultra also uses four levels.")
    return s


def _resolve():
    s = _gallery("R31", "Spectral orrery", 4)
    for i, color in enumerate((ICE, WHITE, FIRE)):
        x = (i - 1) * 5.65
        for j, side in enumerate((.05, .16, .5, 1.4)):
            _lamp(s, f"Orbit {i}-{j}", x, 3 - j * 2, side, side, color, 6, 45)
        for k in range(9):
            _lamp(s, f"Gauge {i}-{k}", x + (k - 4) * .55, -1.85, .035, .12, WHITE, .18)

    s.guide = ("Static BloomH is a resolve. Cycle Custom 2/3/4 levels and back at fixed strength, then "
               "sweep range. Check active downsamples in profiler and compare halo falloff against ticks "
               "under each color. Look for discontinuities, missing scales or stale colors after switching.")
    return s


def _composite():
    s = _gallery("R32", "Null bridge", 4)
    for i in range(41):
        x = (i - 20) * .4
        _lamp(s, f"Graticule {i}", x, 0, .19, 6, WHITE, .04 if i % 2 else .32)
    for i, color in enumerate((ICE, WHITE, FIRE)):
        _lamp(s, f"Bridge {i}", (i - 1) * 5.4, 3.5, 4, .28, color, 9)
        _lamp(s, f"Control {i}", (i - 1) * 5.4, -3.5, 4, .28, color, .25)

    s.settings.update(bloom_strength=0.)
    s.guide = ("Static zero-strength reference. Capture bloom off and enabled at zero without moving; "
               "pixel-diff for identity including alpha in a GPU capture. Raise strength to 0.85: inspect "
               "BloomV additive composite for lost stripe detail or darkening under the upper emitters; "
               "lower bars are below threshold. Check profiler for any zero bypass.")
    return s


def _sky():
    s = Scene("Sky", "Transit at dawn", eye=(0, 4, 10), target=(0, 4, -40),
              settings=dict(fog=True, fog_start=12., fog_density=.016, auto_exposure=False))
    s.sun((-.28, -.18, 1), (1, .69, .4), 6)
    s.point("Cabin", (-4, 4, 7), ICE, 22, 8)
    s.box("Vault", (0, 7.2, 6), (14, .6, 9), STONE)
    s.box("Balcony", (0, 0, 5), (16, .5, 14), STONE)
    for sign in (-1, 1):
        s.box(f"Pier {sign}", (sign * 5.1, 3.5, 2), (1, 7, 1), STONE)
        s.box(f"Inlay {sign}", (sign * 4.64, 3.5, 2.52), (.07, 7, .04), BRASS, metal=.7)

    s.box("Tidal plain", (0, -5, -180), (600, 1, 400), (.018, .085, .093), rough=.36)
    for i, distance in enumerate((16, 32, 64, 128, 256)):
        z = 10 - distance
        x = distance * (i - 2) * .2
        h = 4 + distance * (.12 + .04 * (i % 2))
        w = distance * .075
        s.box(f"Spire {distance}", (x, (h - 5) / 2, z), (w, h + 5, w), STONE)
        s.box(f"Crown {distance}", (x, h, z), (w * 1.2, w * .3, w * 1.2), IVORY)
        s.sphere(f"Signal {distance}", (x, h + w * .5, z), w * .35, BRASS, emission=(3, .85, .12))

    s.guide = ("Static backlit lookout. Toggle fog off/on, then move start from 12 to 64 m. Compare "
               "matched angular crowns at 16/32/64/128/256 m left to right; inspect fading silhouettes, "
               "horizon and sheltered jambs for halos or haze before start. Raster distance fog uses the "
               "skybox, not volumetric occlusion, physical scattering or clouds.")
    return s


def scenes():
    for build in (_meter, _grade, _filter, _second, _third, _fourth, _resolve, _composite, _sky):
        yield build()

