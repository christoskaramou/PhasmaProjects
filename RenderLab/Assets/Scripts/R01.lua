
local cam, frame
local function init()
    cam, frame = scene.get_active_camera(), 0
end
local function update()
    cam:set_position(vec3(9 * math.sin(frame * math.pi / 180), 3, 12))
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
