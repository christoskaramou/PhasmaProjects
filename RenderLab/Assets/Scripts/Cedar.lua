local sheets = {}

local function init_fire()
    for i = 1, 7 do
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

local camera, spindle, fire, time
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
