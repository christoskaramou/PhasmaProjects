
local cam, frame
local function init()
    cam, frame = scene.get_active_camera(), 0
end
local function update()
    local x = 0
    if frame >= 180 then
        x = -6
    elseif frame >= 90 then
        x = 6
    end
    cam:set_position(vec3(x, 3, 12))
    frame = (frame + 1) % 270
end
hooks { init = init, update = update }
