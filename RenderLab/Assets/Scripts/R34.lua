
local cam, runner, beacon, frame
local function init()
    cam = scene.get_active_camera()
    runner = scene.find_model("Runner")
    beacon = scene.find_model("Beacon")
    frame = 0
end

local function update()
    local a = math.min(frame, 180) * math.pi / 90
    runner:set_position(vec3(-5 * math.cos(a), 2.53, 0))
    beacon:set_position(vec3(5 * math.cos(2 * a), 4.74, -0.4))

    local pan = math.max(0, math.min(frame - 180, 120))
    cam:look_at(vec3(3 * math.sin(pan * math.pi / 60), 3, 0))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
