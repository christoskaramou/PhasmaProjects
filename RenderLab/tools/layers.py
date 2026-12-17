"""Meridian Observatory: optical benches and ion fountains."""
from lab import Scene

STONE = (.026, .046, .058)
IVORY = (.84, .75, .58)
BRASS = (.76, .35, .095)
ICE = (.045, .78, .93)
FIRE = (1, .24, .038)


def _hall(code, title, **settings):
    s = Scene(code, title, eye=(0, 3.6, 12), target=(0, 2.3, 0), settings=settings)
    s.sun((.43, -1, -.55), power=3.5)
    s.box("Obsidian", (0, -.25, 0), (19, .5, 15), STONE, rough=.14, metal=.48)
    for side in (-1, 1):
        tint = ICE if side < 0 else FIRE
        s.point(f"Rim {side}", (side * 4, 4, 2), tint, 42, 9)
        for i in range(3):
            s.box(f"Inlay {side} {i}", (0, .005, side * (3 + i * .24)), (16, .01, .045), BRASS, metal=.8)
    return s


def glass(s, node, transmission=0, forward=False):
    mesh = s.meshes[node["mesh_refs"][0]]
    factors = mesh["material_factors"][0]
    mesh["render_type"] = 4 if transmission else 3
    factors[7] = transmission
    if forward:
        mesh["openpbr"] = dict(enabled=True, inputs={
            "pe_openpbr.base_color": factors[:3],
            "pe_openpbr.geometry_opacity": factors[3],
            "pe_openpbr.specular_roughness": factors[9],
            "pe_openpbr.transmission_weight": transmission,
        })


def _orbit(forward):
    code = "R43" if forward else "R15"
    s = _hall(code, "Chromatic orrery" if forward else "Reversing sextant", openpbr=forward, taa=forward)
    for side in (-1, 1):
        s.box(f"Colonnade {side}", (0, -.25, side * 15), (32, .5, 2), STONE)
        for i in range(-6, 7):
            x = i * 2.45
            height = 8 - .55 * abs(i)
            s.box(f"Fin {side} {i}", (x, height / 2, side * 15), (.85, height, .26), IVORY)
            s.box(f"Cap {side} {i}", (x, height, side * 15), (.95, .18, .32), BRASS, metal=.75)

    if forward:
        for i, (x, z, color, a) in enumerate([(-1.6, 1, ICE, .52), (0, 0, FIRE, .38), (1.6, -1, IVORY, .14)]):
            lens = s.sphere(f"Opacity {i}", (x, 2.4, z), 1.72, color, rough=.19, alpha=a)
            glass(s, lens, forward=True)

        glass(s, s.sphere("Crystal", (4.4, 2.4, 0), 1.22, ICE, rough=.08), .93, True)
        glass(s, s.sphere("Legacy", (-4.4, 2.4, 0), 1.22, ICE, rough=.08), .93)
        s.guide = (
            "Static: three overlapping MaterialX opacity shells (52/38/14%), legacy transmission left and "
            "OpenPBR transmission right. Requires PE's generated PeOpenPBRDefault module; verify OpenPBRForward "
            "draws in a GPU capture. Count the 480-frame orbit after the material build panel clears. "
            "At frame 222 compare the cyan floor highlight with shadows on/off, then with Opacity 0 casting "
            "disabled, before attributing steps to reflections. Compare "
            "TAA off/on for trails at the faint rim and OpenPBR off for legacy shading. Inspect center order "
            "after half a turn, also in orthographic. Sorting is per mesh, not per intersecting surface; "
            "legacy and forward are separate passes, not one globally sorted list."
        )
    else:
        panes = [(-3.3, .95, ICE, .52, 0), (-1.1, -.95, FIRE, .82, .68),
                 (1.1, .45, ICE, .34, 0), (3.3, 1.45, IVORY, .88, .91)]
        for i, (x, z, color, alpha, weight) in enumerate(panes):
            pane = s.box(f"Filter {i}", (x, 2.38, z), (3.62, 4, .078), color, alpha=alpha, rough=.12)
            glass(s, pane, weight)
            s.box(f"Shoe {i}", (x, .19, z), (3.65, .38, .32), BRASS, metal=.84)

        s.guide = (
            "Static: read the fins through four staggered alpha/transmission filters. The outer overlaps have "
            "opposite near buckets; center is a second alpha-near pair. Play circles in 480 frames; compare "
            "frame 0 with 240 for reversed tint dominance, missing back faces or bucket-wide pops. Repeat "
            "in orthographic with width covering the bench; freeze culling facing the bench then unfreeze "
            "on return to check recovery. Legacy mesh sorting, not OIT or voxel water."
        )

    # Present pose zero once so the renderer can discover the required modules before polling.
    wait = """    if frame == 1 and material.openpbr_building and material.openpbr_building() then
        return
    end

""" if forward else ""
    s.script = """local camera, frame
local function init()
    camera = scene.get_active_camera()
    frame = 0
end

local function update()
""" + wait + """    local a = frame * math.pi / 240
    camera:set_position(vec3(12 * math.sin(a), 3.6, 12 * math.cos(a)))
    camera:look_at(vec3(0, 2.3, 0))
    frame = (frame + 1) % 480
end
hooks { init = init, update = update }
"""
    return s


def _reflector():
    s = _hall("R16", "Tidal mirrors", ssao=True, ssr=True)
    s.box("Gallery", (0, 3, -4), (19, 6, .4), STONE)
    for i, x in enumerate((-4, 0, 4)):
        s.box(f"Recess {i}", (x, 2.6, -3.72), (3.85, 5, .15), IVORY)
        for j in range(5):
            h = 1.3 + .68 * j
            s.box(f"Rib {i} {j}", (x + (j - 2) * .67, h / 2, -3.25), (.26, h, .8), BRASS, metal=.64)

        s.sphere(f"Contact {i}", (x, .83, -1.87), .83, IVORY)
        s.box(f"Beacon {i}", (x, 4.65, -3.42), (3.45, .12, .13), ICE, emission=(.3, 4, 6))
        if i != 1:
            pane = s.box(f"Receiver {i}", (x, 2, .4), (3.7, 3.9, .12), ICE, rough=.09, alpha=.62)
            glass(s, pane, .79 if i else 0)

    s.guide = (
        "Static: blended cyan left, exposed center, transmission right. Compare SSAO on/off around rib seams "
        "and ivory contact balls, then SSR off/on at each panel and polished floor. Background AO may show "
        "through but must not stamp a second dark silhouette on lit glass. Lower the camera to sweep beacon "
        "reflections across the floor; watch for black replacement edges. Screen-space, no off-screen guarantee."
    )
    return s


PARTICLE_HOOKS = """local owned = {}

local function add_emitter(options)
    local index = particles.add_emitter(options)
    if index >= 0 then
        owned[#owned + 1] = index
    end
end

local function destroy()
    for i = #owned, 1, -1 do
        particles.remove_emitter(owned[i])
        owned[i] = nil
    end
end

"""


def _fountains(compute):
    s = _hall("R20" if compute else "R21", "Ion census" if compute else "Solar sluice",
              bloom=not compute)
    # PE reads the emitters array only from editor snapshots, not from scene files.
    plumes = []
    s.box("Night vault", (0, 3, -4), (22, 9, .4), STONE)
    for i in range(-6, 7):
        s.box(f"Graduation {i}", (i * 1.27, 3, -3.75), (.055, 6, .12), BRASS, metal=.72)

    pools = [(524288, .0014), (257, 0), (1025, .8), (511, 0), (96, 7)] if compute else [(144, 2)] * 3
    for i, (count, rate) in enumerate(pools):
        x = (i - len(pools) // 2) * (2.65 if compute else 4)
        s.box(f"Vent {i}", (x, .2, 0), (2, .4, 2), BRASS, metal=.75)
        s.box(f"Mouth {i}", (x, .42, 0), (1.84, .08, 1.84), STONE)
        tint = ICE if i == 0 else FIRE
        gain = 1 if compute else (1, 5, 16)[i]
        if not compute:
            s.box(f"Baffle {i}", (x, 2.36, 0), (3, .45, .16), IVORY, rotation=(0, 23, 12))

        size = .055 if compute else .32
        rgb = ", ".join(f"{v * gain:g}" for v in tint)
        plumes.append(f"""    add_emitter({{
        position = vec3({x:g}, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4({rgb}, .85), color_end = vec4({rgb}, 0),
        size_min = {size:g}, size_max = {size * .42:g}, life_min = 1.1, life_max = 1.9,
        count = {count}, spawn_rate = {rate:g}, spawn_radius = .35, noise_strength = .85, drag = .09
    }})""")

    s.script = PARTICLE_HOOKS + """local function init()
    if #owned > 0 then
        return
    end

""" + "\n".join(plumes) + """
end

hooks { init = init, destroy = destroy }
"""

    if compute:
        s.guide = (
            "Run simulation (Play), allow two seconds to fill. Left to right: sparse cyan 524288 slots, "
            "257 dormant, 1025 active, 511 dormant, 96 rapid amber. Watch for ghosts in empty vents, "
            "stalls or lost tails across repeated lifetimes. With GPU capture check sparse schedule and "
            "indirect dispatch where supported; reduce first count to 8192 for direct comparison, then reload. "
            "Large pool needs GPU memory; density is statistical, not frame-identical."
        )
    else:
        s.guide = (
            "Run simulation (Play) for several lifetimes. Follow soft sprites across tilted ivory baffles: "
            "behind should vanish, front should fade within 0.10 world units rather than cut hard. Cyan 1x, "
            "amber 5x and 16x: disable bloom to isolate cores, then compare HDR off for LDR fallback. "
            "Inspect Particle before bloom and compact draw in GPU capture where supported; don't expect sorted smoke."
        )
    return s


def scenes():
    yield _orbit(False)
    yield _reflector()
    yield _orbit(True)
    yield _fountains(True)
    yield _fountains(False)
