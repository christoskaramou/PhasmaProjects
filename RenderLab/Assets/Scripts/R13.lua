
local elapsed = 0
local function update(dt)
    elapsed = (elapsed + dt) % 8
    local wave = math.sin(elapsed * math.pi / 4)
    local power = 18 * (1 + math.cos(elapsed * math.pi / 4))
    lights.set_point_light(0, vec3(0, 3, 4), vec3(1, .93, .8), power, 14)
end
hooks { init = function() elapsed = 0 end, update = update }
