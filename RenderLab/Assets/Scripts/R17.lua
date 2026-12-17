
local function trace(name, points, closed, color)
    local node = scene.add_empty_node(name)
    scene.attach_lines(node, points, closed)
    material.set(node, "emissive", color)
    return node
end

local cursor, frame
local function init()
    for row = -1, 1 do
        local points = {}
        for i = 0, 144 do
            local x = i / 12 - 6
            points[i + 1] = vec3(x, 3 + row * 1.45 + .48 * math.sin(x * (3 + row)), -1)
        end
        trace("Signal " .. row, points, false, vec3(.1, 3, 4))
    end

    local ring = {}
    for i = 0, 63 do
        local a = i * math.pi / 32
        ring[i + 1] = vec3(.42 * math.cos(a), .42 * math.sin(a), 0)
    end
    cursor = trace("Cursor", ring, true, vec3(5, 2, .2))
    frame = 0
end

local function update()
    local x = 4.8 * math.sin(frame * math.pi / 120)
    cursor:set_position(vec3(x, 3, 1.2))
    frame = (frame + 1) % 240
end
hooks { init = init, update = update }
