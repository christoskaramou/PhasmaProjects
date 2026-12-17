local camera, frame
local function init()
    camera = scene.get_active_camera()
    frame = 0
end

local function update()
    if frame == 1 and material.openpbr_building and material.openpbr_building() then
        return
    end

    local a = frame * math.pi / 240
    camera:set_position(vec3(12 * math.sin(a), 3.6, 12 * math.cos(a)))
    camera:look_at(vec3(0, 2.3, 0))
    frame = (frame + 1) % 480
end
hooks { init = init, update = update }
