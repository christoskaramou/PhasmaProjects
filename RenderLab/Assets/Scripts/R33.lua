
local frame, cam
local distances = {6, 2, 16, 6}
local function init()
    frame = 0
    cam = scene.get_active_camera()
end

local function update()
    local i = math.floor(frame / 120) + 1
    local t = math.min((frame % 120) / 60, 1)
    cam:set_focus_distance(distances[i] + (distances[i + 1] - distances[i]) * t)
    frame = (frame + 1) % 360
end
hooks { init = init, update = update }
