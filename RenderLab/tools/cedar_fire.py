"""Cedar hearth: layered flame sheets rooted inside the charred wood."""

# x, z, width, height. Hearth.glb coal surfaces at these anchors are y=.43–.46.
_SHEETS = (
    (-.980, -2.955, .29, .33),
    (-.855, -2.930, .34, .41),
    (-.720, -3.155, .40, .54),
    (-.588, -3.042, .30, .32),
    (-.441, -3.132, .36, .60),
    (-.316, -2.980, .39, .43),
    (-.210, -3.080, .33, .36),
)


def add_fire(s):
    for i, (x, z, width, height) in enumerate(_SHEETS, 1):
        # CreatePlane maps v=0 to -Z; +90 degrees puts that edge at the top.
        s._shape("plane", (1, 1), f"Cedar flame {i}", (x, .335 + height / 2, z),
                 (width, 1, height), (.08, .03, .01), rotation=(90, 0, 0),
                 emission=(4.8, 2.15, .68), render_type=3, rough=1)
        mesh = s.meshes[-1]
        mesh["material_factors"][0][10] = 0  # Preserve the wisps below the default .5 alpha cutoff.
        path = f"../Textures/Cedar/Fire{i}.png"
        mesh["texture_mask"] = 17
        mesh["textures"] = dict(base_color=path, emissive=path)


FIRE_LUA = """local sheets = {}

local function init_fire()
    for i = 1, COUNT do
        local node = scene.find_model("Cedar flame " .. i)
        sheets[i] = {node = node, pos = node:get_position(), size = node:get_scale()}
    end
end

local function update_fire(time)
    for i, f in ipairs(sheets) do
        local phase = time * (6 + .63*i) + 4.2*i
        local stretch = .18*math.sin(phase) + .09*math.sin(2.37*phase)
        local lean = 7*math.sin(.66*phase) + 3*math.sin(1.71*phase)
        local angle = math.rad(lean)
        local h = f.size.z * (1 + stretch)
        local arm = .5*h - .07
        local x = f.pos.x - arm*math.sin(angle)
        local y = f.pos.y - .5*f.size.z + .07 + arm*math.cos(angle)
        local size = vec3(f.size.x * (1 - .38*stretch), 1, h)
        f.node:set_transform(vec3(x, y, f.pos.z), vec3(90, 0, lean), size)
    end
end

local function destroy_fire()
    for _, f in ipairs(sheets) do
        f.node:set_transform(f.pos, vec3(90, 0, 0), f.size)
    end
    sheets = {}
end

""".replace("COUNT", str(len(_SHEETS)))
