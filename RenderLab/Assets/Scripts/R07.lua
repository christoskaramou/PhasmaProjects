
local gate, frame
local function init()
    for _, name in ipairs({"Filigree", "Reverse", "Porcelain"}) do
        material.set_cutaway(scene.find_model(name), true)
    end
    gate, frame = scene.find_model("Shutter"), 0
end
local function update()
    local a = frame < 180 and .3 or 1.45
    local b = 1.75 - a
    render_graph.set_cutaway(-2, 3, 5, a, 2, 3, -1, b, .02)
    if gate and gate:is_valid() then
        local x = frame % 180 < 90 and 0 or 10
        gate:set_position(vec3(x, 3, 4))
    end
    frame = (frame + 1) % 360
end
local function destroy()
    render_graph.set_cutaway(0, 0, 0, 0, 0, 0, 0, 0, 0)
end
hooks { init = init, update = update, destroy = destroy }
