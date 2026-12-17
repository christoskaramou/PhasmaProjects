
local elapsed = 0
local function update(dt)
    elapsed = (elapsed + dt) % 8
    local wave = math.sin(elapsed * math.pi / 4)
    local moving = scene.find_model("Transit")
    if moving then
        moving:set_position(vec3(wave * 4.8, 0.55, 0.7))
    end
end
hooks { init = function() elapsed = 0 end, update = update }
