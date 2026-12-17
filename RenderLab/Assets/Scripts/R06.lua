
local left, right, frame
local function init()
    left = scene.find_model("Leaf -1")
    right = scene.find_model("Leaf 1")
    frame = 0
end
local function update()
    local d = math.min(100, math.max(0, math.min(frame - 40, 280 - frame))) * .08
    left:set_position(vec3(-1.86 - d, 3, 3))
    right:set_position(vec3(1.86 + d, 3, 3))
    frame = (frame + 1) % 320
end
hooks { init = init, update = update }
