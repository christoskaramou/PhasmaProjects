local t, lamp
local function init()
    t = 0
    lamp = assert(scene.find_model("Filament"))
end

local function update(dt)
    t = (t + dt) % 8
    local x = 7.8 * math.sin(t * math.pi / 4)
    lamp:set_position(vec3(x, -3, 0))
end
hooks { init = init, update = update }
