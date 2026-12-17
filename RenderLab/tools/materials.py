"""Meridian surface and visibility instruments."""
from math import cos, radians, sin

from lab import Scene

INK = (.025, .049, .066)
GOLD = (.85, .38, .12)
BONE = (.83, .76, .59)
SEA = (.025, .36, .38)
GATE = "Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. "


def gallery(code, title, **settings):
    s = Scene(code, title, eye=(0, 3.2, 12), target=(0, 3, 0), settings=settings)
    s.box("Slate", (0, -.2, 0), (26, .4, 17), INK, rough=.26)
    s.box("Vault", (0, 4, -3), (24, 10, .45), INK)
    for side in (-1, 1):
        x = 7.2 * side
        s.box(f"Pier {side}", (x, 3, -1), (.48, 7, .85), GOLD, metal=.86)
        s.box(f"Slit {side}", (x, 3, -.56), (.055, 7, .05), SEA, emission=(.2, 3, 4))

    s.sun((.45, -.7, -.85))
    s.point("Turquoise rim", (-5, 5, 1.8), (.1, .84, 1), 65, 9)
    s.point("Lamp", (5, 2, 2.8), (1, .48, .17), 55, 8)
    return s


def finish(s, node, name):
    mesh = s.meshes[node["mesh_refs"][0]]
    mesh["openpbr"] = dict(enabled=True, material=name, mtlx_base="relative",
                           mtlx=f"../Materials/Surface/{name}.mtlx")


def furnace():
    s = gallery("R08", "Assay furnace")
    for row, metal in enumerate((0, .5, 1)):
        y = 1.25 + 1.75 * row
        s.box(f"Rack {row}", (0, y - .78, 0), (12.8, .14, 1.8), INK, metal=.5)
        for col, rough in enumerate((.04, .16, .32, .5, .76, 1)):
            x = (col - 2.5) * 2.08
            s.sphere(f"Cast {row}-{col}", (x, y, 0), .71, GOLD, rough=rough, metal=metal)
            s.box(f"Indicator {row}-{col}", (x, y - .78, .92), (.74, .055, .04), SEA,
                  emission=(0, rough * 2, metal * 2))

    s.guide = (
        "Static opaque MRT chart. Inspect albedo, normals, SRM and emission before lighting: identical copper "
        "base, roughness .04 to 1 left to right, metal 0/.5/1 bottom to top. Rack lamps encode roughness "
        "in green and metal in blue. Orbit for smooth highlights and check for duplicated instance factors "
        "or leaking emission. Legacy mesh path only, not terrain or voxels."
    )
    return s


def orrery():
    s = gallery("R45", "Transit orrery", cluster_geometry=True, cluster_direct_shading=False,
                cluster_mesh_shaders=False, cluster_error_pixels=.1, openpbr=True)
    for i in range(5):
        z = 1.3 - i * .72
        x = (i - 2) * 2.36
        ring = s.torus(f"Epicycle {i}", (x, 3, z), 1.81, .22, GOLD,
                       rotation=(90, 12 * (i - 2), 0), metal=.72)
        if i % 2:
            finish(s, ring, "Weave")

        s.sphere(f"Planet {i}", (x, 3, z), .83, SEA, rough=.2)
        s.box(f"Axis {i}", (x, 1.3, z), (.09, 2.6, .09), GOLD, metal=.9)

    s.guide = GATE + (
        "Static desktop native profile. ClusterVisResolve itself needs barycentrics and seven attachments. "
        "Inspect visibility IDs on the plain rings and planets versus the two MaterialX rings routed to "
        "MaterialThin. Direct shading and mesh shaders start off. Toggle clusters off for reference, then "
        "raise cluster_error_pixels from .1 to 8 and dolly past the crossings. Check depth ownership, missing "
        "arcs and UV jumps; inspect cluster debug colors separately. No streamed-page fixture."
    )
    return s


def louvers():
    s = gallery("R40", "Diffraction fan", openpbr=True)
    for i in range(-6, 7):
        a = radians(i * 11)
        pos = (4.4 * sin(a), .38 + 4.4 * cos(a), -.12 * abs(i))
        blade = s.box(f"Vane {i}", pos, (.76, 3.6, .12), SEA, rotation=(0, i * 12, -i * 11))
        finish(s, blade, "Weave")

    s.sphere("Pivot", (0, .38, .2), 1.38, GOLD, metal=.8)
    s.guide = GATE + (
        "Static. Inspect MaterialThin albedo, normals and SRM at the center vane, grazing outer pair and "
        "overlapping tips. Compare render scale 1 and .5; watch the diagonal threads for mip seams, "
        "wrong normals or pivot bleed. Disable OpenPBR for legacy control, not exact texture parity."
    )
    return s


def cabinet():
    s = gallery("R41", "Enamel triptych", openpbr=True)
    for i, name in enumerate(("Pearl", "Weave", "Bronze")):
        x = (i - 1) * 4.25
        s.box(f"Dais {i}", (x, .47, 0), (3.55, .94, 2.5), INK, metal=.4)
        finish(s, s.sphere(f"Orb {i}", (x, 2.36, 0), 1.42, BONE), name)
        crown = s.torus(f"Crown {i}", (x, 4.54, 0), 1.32, .24, BONE, rotation=(28, 0, 0))
        finish(s, crown, name)

    s.guide = GATE + (
        "Static. Compare pearl dielectric, image-driven weave and rough bronze on matching convex and concave "
        "surfaces. Orbit the crowns with MaterialShade active, then disable OpenPBR for legacy comparison. "
        "Look for stale textures, exchanged material IDs or discontinuous reflections. Two constant finishes "
        "may share a shader; three columns do not imply three compiled variants."
    )
    return s


def ribbons():
    s = gallery("R42", "Tidal loom", openpbr=True)
    for i in range(3):
        y = 1.35 + i * 1.65
        s.box(f"Gauge {i}", (0, y, -1), (12, .045, .05), GOLD, emission=(1, .28, .04))
        s.sphere(f"Pin {i}", (-5, y, .3), .32, BONE)

    s.script = """
local function meshNode(node)
    if node:get_mesh_count() > 0 then
        return node
    end

    for _, child in ipairs(node:get_children()) do
        local found = meshNode(child)
        if found then
            return found
        end
    end
end

local ribbons, frame
local function init()
    ribbons, frame = {}, 0
    for i = 1, 3 do
        local root = primitives.skinned_strip_2d(10, .72, 96, 24)
        root:set_position(vec3(0, 1.35 + (i - 1) * 1.65, 0))
        ribbons[i] = {root = root, angles = {}}
    end
end

local function update()
    for i, strip in ipairs(ribbons) do
        if not strip.mesh then
            strip.mesh = meshNode(strip.root)
            if strip.mesh and i > 1 then
                material.use_openpbr(strip.mesh, true)
                material.set_openpbr(strip.mesh, "base_color", vec3(.035, .62, .68))
                material.set_openpbr(strip.mesh, "specular_roughness", .25)
            end
        end

        if strip.mesh then
            local phase = 2 * math.pi * frame / 240
            local bend = i == 2 and 0 or .068 * math.sin(phase)
            for j = 1, 24 do
                strip.angles[j] = bend * math.cos((j - .5) * math.pi / 6)
            end
            animation.set_joint_rotations_z(strip.mesh, strip.angles)
        end
    end
    frame = (frame + 1) % 240
end
hooks { init = init, update = update }
"""
    s.guide = GATE + (
        "Play to spawn three 24-joint strips; 240 updates per cycle. Top OpenPBR and bottom legacy should "
        "bend together against the amber gauges; center OpenPBR stays at rest. Inspect motion vectors at "
        "reversals and rest crossings, then pan offscreen and back. Watch for frozen poses, detached shadows "
        "or motion on the center strip. Disable OpenPBR for the fallback comparison."
    )
    return s


def reticle():
    s = gallery("R39", "Vernier eclipse", openpbr=True, openpbr_debug=True)
    for i in range(-2, 3):
        x = 2.5 * i
        globe = s.sphere(f"Lens {i}", (x, 3, -.45), 1.52, BONE)
        finish(s, globe, "Weave")
        for j in range(4):
            s.box(f"Wire {i}-{j}", (x + .24 * (j - 1.5), 3, 1.28), (.014 * (j + 1), 4.8, .04),
                  GOLD, rotation=(0, 0, i * 13))

    s.guide = GATE + (
        "Static, debug on. Capture rt:visibility_debug at native resolution, not the lit viewport. "
        "On blue=255 pixels check alpha=255, red >=100 and count green >1 (target <=0.1%, max 16) "
        "using 8-bit channels. Inspect wire crossings and lens silhouettes at half scale too; disable "
        "openpbr_debug and verify VisibilityDebug leaves the profiler."
    )
    return s


def scenes():
    yield furnace()
    yield orrery()
    yield louvers()
    yield cabinet()
    yield ribbons()
    yield reticle()
