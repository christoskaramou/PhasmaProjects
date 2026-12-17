"""The Cedar House: native scene assembly and play choreography."""
from math import cos, radians, sin
from pathlib import Path
from struct import unpack

from cedar_fire import FIRE_LUA, add_fire
from lab import Scene, _matrix


def _import(s, part):
    path = Path(__file__).resolve().parents[1] / "Assets" / "Objects" / "Cedar" / f"{part}.pemesh"
    with path.open("rb") as file:
        # ModelAssetCooked::Header: version 11, mesh count at byte 28.
        magic, version, count = unpack("<4sI20xI", file.read(32))
    if magic != b"PEMS" or version != 11 or not count:
        raise ValueError(f"Invalid cooked model: {path}")

    source = len(s.sources)
    s.sources.append(dict(path=f"../Objects/Cedar/{path.name}"))
    for index in range(count):
        s.node(f"{part} {index}", mesh_refs=[len(s.meshes)])
        s.meshes.append(dict(source=source, source_mesh=index))


def _fan(s):
    brass = (.52, .28, .089)
    iron = (.034, .028, .023)
    walnut = (.193, .069, .026)
    for name, y, radius, height, finish in [
        ("Canopy", 3.623, .107, .054, iron),
        ("Canopy trim", 3.593, .096, .007, brass),
        ("Drop tube", 3.386, .015, .408, iron),
        ("Ferrule", 3.194, .039, .048, brass),
        ("Motor", 3.122, .119, .103, iron),
        ("Motor band", 3.073, .127, .011, brass),
        ("Rotor", 3.04, .135, .056, iron),
        ("Lower bezel", 3.008, .119, .009, brass),
        ("End cap", 2.993, .091, .022, iron),
        ("Finial", 2.978, .028, .012, brass),
    ]:
        s._shape("cylinder", (1, 1), name, (0, y, -.2), (radius, height, radius), finish, metal=.79, rough=.32)

    rotor = len(s.nodes)
    s.node("Cedar spindle", (0, 3.05, -.2))
    for angle in (18, 138, 258):
        x = cos(radians(angle))
        z = -sin(radians(angle))
        arm = s.box(f"Blade shoe {angle}", (.169*x, -.007, .169*z), (.14, .016, .052),
                    brass, rotation=(9, angle, 0), metal=.78, rough=.36)
        arm["parent"] = rotor
        blade = s._shape("uv_sphere", (1, 48, 32), f"Walnut foil {angle}", (.615*x, 0, .615*z),
                         (.465, .012, .111), walnut, rotation=(9, angle, 0), rough=.39)
        blade["parent"] = rotor


_TOUR = FIRE_LUA + """local camera, spindle, fire, time
local sin = math.sin

local function init()
    camera = scene.get_active_camera()
    spindle = scene.find_model("Cedar spindle")
    fire = lights.find("Cedar firelight")[1]
    time = 0
    init_fire()
end

local function update(dt)
    time = time + dt
    local u = .5 - .5 * math.cos(time * math.pi / 12)
    camera:set_position(vec3(2.1 - 2.78*u, 1.17 + .2*u, 4.85 - .86*u + .32*math.sin(time * math.pi / 12)))
    camera:look_at(vec3(-.51 + .14*u, 1.12 - .03*u, -1.05 - .25*u))
    spindle:set_rotation(vec3(0, (time * 84) % 360, 0))

    local pulse = .07*sin(8*time) + .043*sin(14.7*time) + .02*sin(29*time)
    if fire then
        lights.set_property("point", fire.index, "intensity", 3.1 * (1 + pulse))
    end

    update_fire(time)
end

local function destroy()
    destroy_fire()
    camera, spindle, fire = nil, nil, nil
end

hooks { init = init, update = update, destroy = destroy }
"""


def scenes():
    s = Scene("Cedar", "The Cedar House", eye=(2.1, 1.17, 4.85), target=(-.51, 1.12, -1.05), fov=1.32,
              settings=dict(shadow_distance=24., shadow_map_size=4096, shadow_cascade_lambda=.63,
                            virtual_shadow_maps=False, cluster_geometry=False, rt_reflections=False,
                            atmosphere=True, fog=True, fog_start=9., fog_density=.026,
                            gtao=True, taa=True, taa_quality=3, IBL=True, IBL_intensity=.365,
                            auto_exposure=False, exposure_ev=0.,
                            bloom=True, bloom_strength=.055, color_grading=False, lod_enabled=False))
    for part in ("Shell", "Hearth", "Lounge"):
        _import(s, part)

    _fan(s)
    add_fire(s)
    s.sun((1, -.32, -.47), (.21, .42, 1), 2.55)
    s.point("Window bounce", (-3.15, 2.45, .2), (.25, .48, 1), 4.6, 8)
    s.point("Ceiling bounce", (.55, 2.29, 2.4), (1, .66, .39), 4.15, 8)

    # The atlas shadows only the four nearest point lights. Give the fixed washes their own spot tiles.
    garden = dict(type="spot", color=[.13, .33, 1, 3.8], range=9, params=[60, 20, 0, 0])
    down = _matrix((-7, 4.5, -4.5), (radians(-90), 0, 0))
    s.node("Garden sky", flags=2, light=garden, local_matrix=down)
    for x in (-2.96, 2.43):
        wash = dict(type="spot", color=[1, .48, .16, 3.5], range=2.5, params=[65, 16, 0, 0])
        s.node(f"Shelf {x}", (x, 2, -2.62), flags=2, light=wash)

    s.point("Reading lamp", (3.28, 1.82, -1.62), (1, .49, .18), 7.4, 4.1)
    s.point("Cedar firelight", (-.55, .62, -3.20), (1, .31, .075), 3.1, 2.7)
    s.script = _TOUR
    s.guide = ("Play for a 24-second return dolly across the living room. "
               "Watch the walnut fan, the fire and the moving light on the hearth.")
    yield s
