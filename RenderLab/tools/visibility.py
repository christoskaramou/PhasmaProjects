"""Meridian's transit galleries: raster visibility and depth history."""
from math import tan

from lab import Scene

STONE = (.024, .044, .058)
TEAL = (.024, .19, .21)
GOLD = (.76, .35, .095)
IVORY = (.86, .8, .65)
ICE = (.04, 1.8, 2.4)
FIRE = (3, .7, .07)


def gallery(code, title, *, hiz=True):
    s = Scene(code, title, eye=(0, 3, 12), target=(0, 3, 0),
              settings=dict(frustum_culling=True, freeze_frustum_culling=False, occlusion_culling=hiz))
    s.sun((-.45, -1, -.65))
    s.point("Lagoon", (-5, 4, 3), (.15, .84, 1), 85, 10)
    s.point("Lantern", (5, 3, 2), (1, .53, .2), 80, 10)
    s.box("Promenade", (0, -.2, -3), (42, .4, 26), STONE, rough=.25)
    s.box("Vault", (0, 4, -11), (46, 10, .6), STONE)
    for i in range(-4, 5):
        s.box(f"Inlay {i}", (i * 2, .008, -2), (.038, .016, 16), GOLD, metal=.7)
    return s


def screen(s, name, x, z, width, two=False):
    node = s.box(name, (x, 3, z), (width, 5, .04), IVORY, render_type=2, double_sided=two)
    mesh = s.meshes[node["mesh_refs"][0]]
    mesh["texture_mask"] = 1
    mesh["textures"] = {"base_color": "../Textures/Visibility/lattice.png"}


def beacons(s, count, spacing, z):
    for i in range(-count, count + 1):
        x = i * spacing
        height = 1.25 + .34 * (abs(i) % 4)
        s.box(f"Pier {i}", (x, height / 2, z), (.76, height, .76), TEAL)
        s.box(f"Capital {i}", (x, height, z), (.84, .1, .84), GOLD, metal=.75)
        s.sphere(f"Signal {i}", (x, height + .54, z), .39, IVORY, emission=ICE if i % 2 else FIRE)
        s.box(f"Needle {i}", (x, 4.35, z), (.052, 1.6, .052), GOLD, emission=FIRE if i % 2 else ICE)


def culling():
    s = gallery("R01", "Processional colonnade", hiz=False)
    for row in range(4):
        z = 2 - row * 3
        pillar = s.box(f"Shaft {row}", (row * .54, 2, z), (.42, 4, .44), IVORY if row % 2 else TEAL,
                       double_sided=bool(row % 2))
        for i in range(-8, 9):
            x = i * 2.25 + row * .54
            if i:
                matrix = pillar["local_matrix"][:]
                matrix[12] = x
                s.node(f"Instance {row}:{i}", local_matrix=matrix, mesh_refs=pillar["mesh_refs"][:])
            s.box(f"Crown {row}:{i}", (x, 4.13, z), (.65, .26, .68), GOLD, emission=ICE if row % 2 else FIRE)
    for side in (-1, 1):
        screen(s, f"Banner {side}", side * 4.5, 3, 1.6, side > 0)

    s.script = """
local cam, frame
local function init()
    cam, frame = scene.get_active_camera(), 0
end
local function update()
    cam:set_position(vec3(9 * math.sin(frame * math.pi / 180), 3, 12))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Play 360 updates across four staggered rows. Watch the two patterned banners and alternating crown "
        "colors at both frustum edges. Compare frustum off/on with Hi-Z off, then enable occlusion and repeat "
        "with instance batching off/on where exposed. No shaft should lose its crown or inherit a neighbor's "
        "finish. Shared rigid references only; use a skinned model separately for bone remapping."
    )
    return s


def history():
    s = gallery("R03", "Twin meridians")
    beacons(s, 12, 1.5, -4)
    for i in range(-3, 4):
        s.box(f"Fin {i}", (i * 4, 3, 4), (2.1, 6, .48), TEAL, rotation=(0, 18, 0))
        s.box(f"Edge {i}", (i * 4 - .95, 3, 4.58), (.055, 6, .06), GOLD, emission=FIRE)
    s.script = """
local cam, frame
local function init()
    cam, frame = scene.get_active_camera(), 0
end
local function update()
    local x = 0
    if frame >= 180 then
        x = -6
    elseif frame >= 90 then
        x = 6
    end
    cam:set_position(vec3(x, 3, 12))
    frame = (frame + 1) % 270
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Play: center, right, left, 90 updates each. Compare first vs settled slit contents after each cut "
        "and after resizing. Toggle occlusion off for the single-phase reference; no previous bay should "
        "survive or flash empty. Inspect CullPhase1 in a GPU capture to distinguish partitioning from recovery."
    )
    return s


def depth(late):
    s = gallery("R07" if late else "R04", "Eclipse shutter" if late else "Diamond aperture", hiz=late)
    beacons(s, 5, 1.55, -2)
    screen(s, "Filigree", -3.4, 1, 3.2)
    screen(s, "Reverse", 3.4, 1, 3.2, True)
    s.box("Porcelain", (0, 3, 1), (3.15, 5, .1), TEAL)
    for i in (-1, 1):
        s.box(f"Lintel {i}", (0, 3 + i * 2.59, 1), (10.4, .18, .24), GOLD, metal=.8)
    if late:
        s.box("Shutter", (0, 3, 4), (8.4, 4.4, .3), STONE)
    s.script = """
local gate, frame
local function init()
    for _, name in ipairs({"Filigree", "Reverse", "Porcelain"}) do
        material.set_cutaway(scene.find_model(name), true)
    end
    gate, frame = scene.find_model("Shutter"), 0
end
local function update()
    local a = frame < 180 and .3 or 1.45
    local b = 1.75 - a
    render_graph.set_cutaway(-2, 3, 5, a, 2, 3, -1, b, .02)
    if gate and gate:is_valid() then
        local x = frame % 180 < 90 and 0 or 10
        gate:set_position(vec3(x, 3, 4))
    end
    frame = (frame + 1) % 360
end
local function destroy()
    render_graph.set_cutaway(0, 0, 0, 0, 0, 0, 0, 0, 0)
end
hooks { init = init, update = update, destroy = destroy }
"""
    s.guide = (
        "Play 360 updates. The dark shutter uncovers both diamond masks and the center panel at 90 and 270. "
        "Compare first exposed vs held depth with occlusion enabled and disabled; check DepthLate loads the "
        "existing lintels without filling holes. Repeat with visibility buffer on/off if available. Rigid only."
        if late else
        "Static: compare single- and double-sided diamond masks against the solid center. Play toggles a "
        "tapered camera cutaway's wide end every 180 updates. Compare depth and color boundaries for phantom "
        "coverage; repeat in orthographic projection and with TAA. Occlusion starts off to isolate early depth."
    )
    return s


def pyramid():
    s = gallery("R05", "Horizon comb")
    beacons(s, 7, 1.6, -6)
    for i in range(-5, 6):
        gap = .012 * 2 ** (abs(i) % 5)
        s.box(f"Comb {i}", (i * 1.2, 3, 3), (1.2 - gap, 5.2, .12), TEAL if i % 2 else STONE)
    # Plane through z=5; span the last samples at 16:9 without relying on exact viewport rounding.
    half = 7 * tan(.625)
    for i in (-1, 1):
        s.box(f"Side {i}", (i * (half - .035), 3, 5), (.1, 6, .01), GOLD, emission=FIRE)
        s.box(f"Rim {i}", (0, 3 + i * (half * 9 / 16 - .035), 5), (10, .1, .01), TEAL, emission=ICE)
    s.guide = (
        "Static 16:9. Resize to odd render extents (e.g. 1279 by 719), vary render scale and verify actual "
        "depth dimensions in capture. Compare edge rails and graded slots to occlusion off at identical size. "
        "Inspect each DepthPyramid mip for lost last-row/column reverse-Z minima; subpixel slots may undersample."
    )
    return s


def recovery():
    s = gallery("R06", "Sliding transit")
    beacons(s, 8, 1.55, -3)
    for side in (-1, 1):
        s.box(f"Leaf {side}", (side * 1.86, 3, 3), (3.65, 5.8, .65), TEAL)
        s.box(f"Datum {side}", (side * 5, 3, 4), (.06, 6, .06), GOLD, emission=FIRE)
    s.script = """
local left, right, frame
local function init()
    left = scene.find_model("Leaf -1")
    right = scene.find_model("Leaf 1")
    frame = 0
end
local function update()
    local d = math.min(100, math.max(0, math.min(frame - 40, 280 - frame))) * .08
    left:set_position(vec3(-1.86 - d, 3, 3))
    right:set_position(vec3(1.86 + d, 3, 3))
    frame = (frame + 1) % 320
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Play 320 updates: hold the central slit, open beyond both amber marks, hold, then reenter. "
        "Compare the first exposed sphere, needle and base independently against occlusion off at the same "
        "update. No one-frame gaps. Inspect OcclusionCulling and late draws in capture; BVH traversal depends "
        "on backend and scene thresholds."
    )
    return s


def voxel():
    s = Scene("R09", "Section eclipse", eye=(8, 72, 0), target=(8, 72, -24),
              settings=dict(frustum_culling=True, occlusion_culling=True, freeze_frustum_culling=False))
    s.sun((.4, -1, -.8))
    s.box("Shield", (19, 72, -8), (6, 6, .6), TEAL)
    s.box("Shelf", (8, 69, -25), (30, .5, 4), STONE)
    for i in (-1, 1):
        s.box(f"Gauge {i}", (8 + 5 * i, 72, -24), (.24, 6, .24), GOLD, emission=ICE)
        s.sphere(f"Index {i}", (8 + 8 * i, 72, -24), .72, GOLD, emission=FIRE)
    s.script = """
local shield, first, age, placed
local function init()
    shield = scene.find_model("Shield")
    first = rhi.get_frame_counter()
    age, placed = 0, false
end
local function update()
    if rhi.get_frame_counter() == first then
        return
    end
    if age == 0 then
        voxel.create({load_radius = 3, ground_y = 8, upload_budget = 16, save_dir = ""})
        voxel.set_anchor(8, 72, -25)
    end
    age = age + 1
    if not placed then
        if age % 30 ~= 0 then
            return
        end
        for x = 6, 9 do
            for y = 70, 73 do
                voxel.set_block(x, y, -25, 3)
            end
        end
        placed = voxel.get_block(6, 70, -25) == 3
        age = 1
        return
    end
    local x = age % 240 < 120 and 19 or 8
    shield:set_position(vec3(x, 72, -8))
end
local function destroy()
    if age > 0 then
        voxel.destroy()
    end
end
hooks { init = init, update = update, destroy = destroy }
"""
    s.guide = (
        "Desktop raster Play with voxel bindings. Wait for streaming and a real 4 by 4 block patch between "
        "cyan gauges. The shield alternates open/closed every 120 updates. Compare first exposed vs held "
        "frames with occlusion on/off after warmup. Verify VoxelHiZ after G-buffer in capture; an absent patch "
        "even with occlusion off means setup/streaming failed, not a culling result. No world save."
    )
    return s


def scenes():
    yield culling()
    yield history()
    yield depth(False)
    yield pyramid()
    yield recovery()
    yield depth(True)
    yield voxel()
