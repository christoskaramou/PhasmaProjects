local t, lamp
local function init()
    t = 0
    lamp = assert(scene.find_model("Shutter"))
end

local function update(dt)
    t = (t + dt) % 8
    local x = t < 4 and 30 or 0
    lamp:set_position(vec3(x, 1.4, 0.5))
end
hooks { init = init, update = update }
