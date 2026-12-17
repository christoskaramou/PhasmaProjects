"""Meridian survey instruments: editor overlays and native line strips."""
from lab import Scene


BASALT = (.024, .044, .059)
IVORY = (.86, .79, .65)
BRASS = (.76, .35, .095)
TEAL = (.018, .27, .29)
CYAN = (.05, 2, 2.4)
AMBER = (3, .95, .15)


def _lines():
    s = Scene("R17", "Transit recorder", eye=(0, 3, 12), target=(0, 3, 0),
              settings=dict(draw_grid=False, draw_aabbs=False, selection_outline=False))
    s.sun()
    s.box("Chart recess", (0, 3, -2), (15, 7, .4), BASALT)
    for side in (-1, 1):
        s.box(f"Bezel {side}", (0, 3 + side * 3, -1.7), (14, .16, .35), BRASS, metal=.8)
        for i in range(9):
            s.box(f"Division {side} {i}", (side * 6.35, 1 + .5 * i, -1.7),
                  (.45 if i % 2 == 0 else .2, .035, .15), IVORY)

    s.box("Meridian shutter", (0, 3, .5), (1.3, 5, .3), TEAL, rough=.32)
    s.torus("Transit collar", (0, 3, .8), .54, .08, BRASS, rotation=(90, 0, 0), metal=.75)
    s.sphere("Pivot", (0, 3, .84), .18, IVORY)
    s.script = """
local function trace(name, points, closed, color)
    local node = scene.add_empty_node(name)
    scene.attach_lines(node, points, closed)
    material.set(node, "emissive", color)
    return node
end

local cursor, frame
local function init()
    for row = -1, 1 do
        local points = {}
        for i = 0, 144 do
            local x = i / 12 - 6
            points[i + 1] = vec3(x, 3 + row * 1.45 + .48 * math.sin(x * (3 + row)), -1)
        end
        trace("Signal " .. row, points, false, vec3(.1, 3, 4))
    end

    local ring = {}
    for i = 0, 63 do
        local a = i * math.pi / 32
        ring[i + 1] = vec3(.42 * math.cos(a), .42 * math.sin(a), 0)
    end
    cursor = trace("Cursor", ring, true, vec3(5, 2, .2))
    frame = 0
end

local function update()
    local x = 4.8 * math.sin(frame * math.pi / 120)
    cursor:set_position(vec3(x, 3, 1.2))
    frame = (frame + 1) % 240
end
hooks { init = init, update = update }
"""
    s.guide = (
        "Editor Play adds three open cyan strips behind the shutter and a closed amber cursor in front "
        "(240 updates per sweep cycle). Check the cursor stays continuous over the pivot, waves disappear "
        "under the shutter and no chord joins their ends. Compare native and 75% render scale at high DPI: "
        "inspect one-render-pixel strokes for dropouts, not constant physical width. Stop removes the traces; "
        "change the script frequency 3 to 5 and replay to check rebuilt strips without stale draws."
    )
    return s


def _bounds():
    s = Scene("R24", "Packing gauges", eye=(3, 5, 13), target=(0, 1.65, 0),
              settings=dict(draw_grid=False, draw_aabbs=True, aabbs_depth_aware=True, selection_outline=False))
    s.sun()
    s.box("Bench", (0, -.25, 0), (14, .5, 5), BASALT)
    for i, x in enumerate((-4, 0, 4)):
        s.box(f"Gauge bed {i}", (x, .1, 0), (3.45, .2, 3.45), BRASS, metal=.72)
        s.box(f"Datum {i}", (x, .21, 1.5), (.08, .02, .44), IVORY, emission=CYAN)

    s.box("Standard", (-4, 1.7, 0), (2, 3, 1), IVORY)
    s.box("Yaw gauge", (0, 1.7, 0), (2, 3, 1), TEAL, rotation=(0, 45, 0))
    s.box("Skew blade", (4, 2, 0), (.17, 3.6, 1.4), IVORY, rotation=(23, -32, 29))
    s.sphere("Radius standard", (-4, 3.95, 0), .75, BRASS, metal=.67)
    s.box("Sight shield", (.55, .9, 2), (2.5, 1.8, .16), BASALT)
    s.box("Shield lip", (.55, 1.8, 2), (2.5, .06, .2), BRASS, emission=AMBER)
    s.guide = (
        "Static Editor, Scene Settings > Debug & Overlays: toggle Draw AABBs and Depth Aware. Behind the "
        "amber lip only the latter off should reveal hidden edges. Standard spans 2 x 3 x 1; the ball spans "
        "1.5 on each axis. Yaw gauge at 45 degrees needs a world envelope of 2.121 x 3 x 2.121. "
        "Rotate it to 90 degrees (1 x 3 x 2), then stretch Skew blade locally and orbit to check all "
        "corners for clipping or stale bounds. Resize at 75% scale and check registration."
    )
    return s


def _grid():
    x = 10000
    z = -10000
    s = Scene("R35", "Remote survey pier", eye=(x + 3, 4, z + 10), target=(x, 0, z - 2),
              settings=dict(draw_grid=True, draw_aabbs=False, selection_outline=False))
    s.sun()
    s.box("Lower terrace", (x, -.42, z - 13), (52, .4, 56), BASALT)
    for i in range(-4, 5):
        s.box(f"East station {i}", (x + i, .025, z), (.16, .05, .16), IVORY,
              emission=AMBER if i > 0 else CYAN)

    for i in range(6):
        for side in (-1, 1):
            pos = (x + side * 3, .5, z - 4 * i)
            s.box(f"Post {side} {i}", pos, (.32, 1, .32), TEAL)
            s.box(f"Cap {side} {i}", (pos[0], 1.05, pos[2]), (.4, .1, .4), BRASS, emission=AMBER)

    s.box("Raised crossing", (x, .09, z - 5), (5, .18, 1), IVORY, rotation=(0, 17, 0))
    s.torus("Survey zero", (x, .04, z), .48, .035, BRASS, metal=.7)
    s.guide = (
        "Static Editor, Gizmos > Grid off/on. The brass ring marks (10000, 0, -10000); studs run at "
        "one-unit intervals toward amber +X, post pairs every four units along -Z. Strafe slowly through "
        "integer boundaries and lower the camera: check intersections stay pinned, the raised ivory crossing "
        "hides lines and the lower terrace does not. Compare native and 75% scale after resizing for shimmer "
        "or snapping near the far posts; finite grid edges are not missing geometry."
    )
    return s


def _outline():
    s = Scene("R36", "Split aperture", eye=(0, 3, 11), target=(0, 3, 0),
              settings=dict(draw_grid=False, draw_aabbs=False, selection_outline=True,
                            selection_outline_thickness=2.5, selection_outline_color_r=.1,
                            selection_outline_color_g=.95, selection_outline_color_b=1.,
                            selection_outline_color_a=1.))
    s.sun()
    s.box("Vault", (0, 3, -2), (18, 10, .45), BASALT)
    s.torus("Outer iris", (-2.4, 3, 0), 2.2, .25, IVORY, rotation=(90, 0, 0))
    s.torus("Inner iris", (-2.4, 3, 0), 1.75, .17, BRASS, rotation=(90, 0, 0), metal=.67)
    s.sphere("Lens", (-2.4, 3, -.7), 1.18, TEAL, rough=.16, metal=.4)
    s.box("Eclipse bar", (-2.4, 1.52, 1), (.6, 2.8, .4), BRASS, rotation=(0, 0, -24))
    x = 1.5
    for i, gap in enumerate((0, .01, .025, .05, .1, .2)):
        x += .55 + gap
        s.box(f"Leaf {i}", (x, 3, 0), (.55, 4.8 - .42 * i, .3), IVORY if i % 2 else TEAL)

    s.box("Index rail", (3.5, .4, .1), (4.4, .06, .1), BRASS, emission=AMBER)
    s.guide = (
        "Static Editor: select Outer iris in Hierarchy, then Inner iris and Leaf 1 separately. In Scene "
        "Settings > Debug & Overlays toggle Selection Outline and compare Thickness 1, 2.5 and 5 px. "
        "Check both rims, the Eclipse bar overlap and gaps of .01/.025/.05/.1/.2 units between leaves; "
        "a halo may bridge a tiny gap but must not trace a neighbor's far edge. Deselect to clear. "
        "At high DPI compare native and 75% render scale at fixed viewport size, then resize: count "
        "display pixels along a straight edge and check the outline tracks the selected ID. Switch present mode if supported and check alignment again."
    )
    return s


def scenes():
    yield _lines()
    yield _bounds()
    yield _grid()
    yield _outline()
