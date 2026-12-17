
local frame, cam, strip, line
local function init()
    frame = 0
    cam = scene.get_active_camera()
    strip = scene.find_model("Transit")
    line = scene.find_model("Tracer")
end

local function update()
    local t = math.min(frame, 120) - math.min(math.max(frame - 180, 0), 120)
    local x = -4 + t / 15
    strip:set_position(vec3(x, 3, 1))
    line:set_position(vec3(x, 3, 1.14))

    local shift = math.min(frame, 120) / 120
    if frame >= 180 then
        shift = 0
    end

    cam:set_position(vec3(shift, 3, 12))
    cam:look_at(vec3(frame >= 300 and 10 or shift, 3, 0))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
