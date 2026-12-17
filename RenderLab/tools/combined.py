"""Meridian Observatory: the heliostat court."""
from math import cos, sin, tau

from lab import Scene
from layers import PARTICLE_HOOKS, glass
from materials import finish


STONE = (.026, .045, .066)
GOLD = (.89, .48, .135)
IVORY = (.81, .73, .58)
JADE = (.022, .27, .29)
FIRE = (7., 2.45, .48)
ICE = (.06, 2.4, 3.2)


def _court(s):
    s.box("Mirror canal", (0, -.12, 3), (30, .24, 30), (.12, .23, .26), metal=.82, rough=.075)
    for i in range(4):
        width = 8.6 - i * .65
        s.box(f"Altar {i}", (0, .09 + .18*i, 0), (width, .18, 5 - .56*i), STONE, rough=.28)
        s.box(f"Nosing {i}", (0, .15 + .18*i, 2.5 - .28*i), (width, .032, .04), GOLD, metal=.75)

    for x in (-3.65, 3.65):
        s.torus(f"Censer {x}", (x, .77, 1), .26, .08, GOLD, metal=.76)
        s.torus(f"Coals {x}", (x, .78, 1), .14, .055, GOLD, emission=FIRE)

    for side in (-1, 1):
        for i in range(3):
            x = side * (3.45 + i * 1.35)
            y = .2 + i * .21
            s.box(f"Bank {x}", (x, y/2, 8), (1.35, y, 11), STONE, rough=.21 + .21*i)
            s.box(f"Rail {x}", (x - side*.64, y, 8), (.054, .05, 11), GOLD, metal=.8)
        for i in range(7):
            z = 3 + i * 1.4
            s.box(f"Path {side} {i}", (3.6*side, .21, z), (.64, .02, .055), JADE, emission=ICE)


def _gallery(s, side):
    for i in range(5):
        z = 6 - 4.5*i
        x = side * (6.6 + .34*i)
        key = f"{side} {i}"
        s.box("Pier " + key, (x, 5, z), (1.5, 10, 1.3), STONE)
        for j in (-1, 0, 1):
            s.box(f"Flute {j} " + key, (x + .42*j, 5, z + .7), (.21, 8, .19), IVORY)
        for y in (.9, 8.9):
            s.box(f"Collar {y} " + key, (x, y, z), (1.82, .26, 1.8), GOLD, metal=.83)
        s.box("Sconce " + key, (x - side*.8, 4, z), (.13, 5, .15), GOLD, emission=FIRE)
        s.point("Wash " + key, (x - side*1.45, 3, z + .9), (1, .39, .13), 12, 6)

    for i in range(2):
        x = side * (4.65 + .44*i)
        z = 3.4 + i * 1.15
        h = 3.55 - i
        s.box(f"Plinth {x}", (x, .66, z), (1, .5, .97), GOLD, metal=.72)
        pane = s.box(f"Lens {x}", (x, .91 + h/2, z), (.73, h, .55), (.14, .83, .91),
                     rotation=(0, side*33, 0), alpha=.43 if i else 1, render_type=3 if i else 4, rough=.065)
        glass(s, pane, .83 if not i else 0, forward=side > 0)
        s.box(f"Finial {x}", (x, .96 + h, z), (.91, .1, .91), IVORY, emission=ICE)

    s.point(f"Azure {side}", (side*4, 2, 2), (.045, .68, 1), 18, 8)


def _dial(s):
    center = (0, 4.25, 0)
    s.box("Night wall", (0, 6, -14), (39, 14, .6), STONE)
    for i in range(-6, 7):
        x = i * 2.46
        s.box(f"Recess {i}", (x, 5, -13.6), (2.31, 12, .18), (.012, .078, .094))
        if abs(i) >= 3:
            s.box(f"Star slit {i}", (x, 5, -13.4), (.086, 10 - abs(i), .1), JADE, emission=ICE)

    s.torus("Apse", (0, 4.25, -12), 7.35, .15, GOLD, metal=.7, rotation=(90, 0, 0))
    s.torus("Halo", (0, 4.25, -12), 7, .05, JADE, emission=ICE, rotation=(90, 0, 0))
    s.torus("Meridian", center, 3.35, .165, GOLD, metal=.81, rough=.24, rotation=(90, 0, 0))
    s.torus("Inlay", (0, 4.25, .16), 3.35, .024, GOLD, emission=FIRE, rotation=(90, 0, 0))
    for i in range(60):
        a = i * tau / 60
        major = i % 5 == 0
        pos = (3.1*cos(a), 4.25 + 3.1*sin(a), 0)
        s.box(f"Minute {i}", pos, (.5 if major else .25, .09 if major else .033, .12),
              IVORY if major else GOLD, rotation=(0, 0, i*6), metal=.45)

    s.torus("Solstice", center, 2.7, .092, GOLD, rotation=(54, 0, -49), metal=.84, rough=.19)
    s.torus("Ecliptic", center, 2.35, .055, IVORY, rotation=(-18, 0, 22), metal=.51)
    s.torus("Equinox", center, 1.57, .08, JADE, rotation=(80, 52, 31), metal=.61, emission=(.01, .35, .5))
    s.sphere("Helios", center, .82, IVORY, emission=(10, 4.9, 1.18))
    s.torus("Chromosphere", center, 1.03, .028, GOLD, emission=FIRE, rotation=(90, 0, 0))
    s.point("Solar bounce", (0, 4.25, 1.27), (1, .5, .18), 24, 9)
    s.sphere("Ocean", (2.179, 5.13, 0), .51, JADE, metal=.63, rough=.14)
    copper = s.sphere("Copper", (-2.179, 3.37, 0), .34, (.91, .28, .09), metal=.89, rough=.23)
    finish(s, copper, "Bronze")


_TOUR = PARTICLE_HOOKS + """local cam, ocean, copper, frame

local function init()
    if #owned > 0 then
        return
    end

    cam = scene.get_active_camera()
    ocean = scene.find_model("Ocean")
    copper = scene.find_model("Copper")
    frame = nil

    for _, x in ipairs({-3.65, 3.65}) do
        add_emitter({
            position = vec3(x, .86, 1), velocity = vec3(0, 1.65, 0), gravity = vec3(0, -.2, 0),
            color_start = vec4(7, 2.45, .48, .9), color_end = vec4(1, .22, .04, 0),
            size_min = .055, size_max = .012, life_min = 1.5, life_max = 3,
            count = 128, spawn_rate = 22, spawn_radius = .33, noise_strength = .38, drag = .08
        })
    end
end

local function leg(start)
    local u = math.max(0, math.min(1, (frame - start) / 300))
    return u * u * (3 - 2 * u)
end

local function update(dt)
    if frame == 0 and material.openpbr_building and material.openpbr_building() then
        return
    end

    frame = frame and (frame + dt * 60) % 1080 or 0
    local left = leg(60) - leg(420)
    local right = leg(420) - leg(780)
    local a = math.pi * (1.45 * leg(60) + 1.2 * leg(420) + 1.35 * leg(780))
    local x = 2.35 * math.cos(a)
    local z = 2.35 * math.sin(a)
    local y = z * math.sin(math.rad(18))
    local tilt = math.rad(22)
    local orbit = vec3(x * math.cos(tilt) - y * math.sin(tilt),
                       x * math.sin(tilt) + y * math.cos(tilt), z * math.cos(math.rad(18)))
    local center = vec3(0, 4.25, 0)
    ocean:set_position(center + orbit)
    copper:set_position(center - orbit)

    cam:set_position(vec3(4 * (right - left), 3.55 - left + 2 * right, 16 - 4 * left - 3 * right))
    cam:look_at(vec3(0, 1.96 + 1.94 * (left + right), 0))
end
hooks { init = init, update = update, destroy = destroy }
"""


def scenes():
    s = Scene("All", "The Heliostat Court", eye=(0, 3.55, 16), target=(0, 1.96, 0), fov=1.32,
              settings=dict(occlusion_culling=True, shadow_distance=52., virtual_shadow_maps=False,
                            openpbr=True, cluster_geometry=True, cluster_direct_shading=False,
                            gtao=True, global_illumination=True, rt_reflections=False, ssr=True,
                            IBL=True, IBL_intensity=.45, fog=True, fog_start=15., fog_density=.021,
                            taa=True, cas_sharpening=True, cas_sharpness=.22,
                            auto_exposure=True, auto_exposure_min_ev=-.65, auto_exposure_max_ev=.45,
                            color_grading=True, color_grading_intensity=.55, color_grading_gain_b=1.04,
                            bloom=True, bloom_quality=2, bloom_levels=4, bloom_strength=.44, bloom_range=1.6,
                            dof=True, dof_blur_range=10., motion_blur=True, motion_blur_strength=.18))
    s.camera.update(focus_distance=15., sensor_height=36., f_stop=3.5)
    s.sun(direction=(.56, -1, -.62), power=4.5)
    _court(s)
    for side in (-1, 1):
        _gallery(s, side)
    _dial(s)
    s.script = _TOUR
    s.guide = (
        "On a cold start, time the tour from when the material build panel clears, not from load. "
        "Play loops every 18 seconds, holding front, low left and high right "
        "for one second each. Compare the left legacy lenses with the right OpenPBR pair and the bronze "
        "planet with OpenPBR off/on. Toggle clusters for a raster reference. Check planets crossing the "
        "brass wires for trails, missing reveals and shadow jumps; "
        "compare last moving vs held ticks with blur, DOF, bloom and CAS off. Swap TAA for FXAA at 75% scale "
        "for spatial resolve; swap GTAO for SSAO at the stair lips. Watch lens overlap, drifting sparks "
        "(statistical), halo exposure and SSR edge losses on the polished canal. Live GI needs RT geometry "
        "(no bake); on capable desktops enable GI reflections instead of SSR, then compare hybrid/full RT "
        "separately. Transmission lenses require conventional shadows; remove both Lens nodes with type 4 "
        "and enable virtual shadows on reverse-Z desktop for VSM. Check effective passes after each switch."
    )
    yield s
