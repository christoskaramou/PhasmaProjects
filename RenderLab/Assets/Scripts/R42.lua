
local function meshNode(node)
    if node:get_mesh_count() > 0 then
        return node
    end

    for _, child in ipairs(node:get_children()) do
        local found = meshNode(child)
        if found then
            return found
        end
    end
end

local ribbons, frame
local function init()
    ribbons, frame = {}, 0
    for i = 1, 3 do
        local root = primitives.skinned_strip_2d(10, .72, 96, 24)
        root:set_position(vec3(0, 1.35 + (i - 1) * 1.65, 0))
        ribbons[i] = {root = root, angles = {}}
    end
end

local function update()
    for i, strip in ipairs(ribbons) do
        if not strip.mesh then
            strip.mesh = meshNode(strip.root)
            if strip.mesh and i > 1 then
                material.use_openpbr(strip.mesh, true)
                material.set_openpbr(strip.mesh, "base_color", vec3(.035, .62, .68))
                material.set_openpbr(strip.mesh, "specular_roughness", .25)
            end
        end

        if strip.mesh then
            local phase = 2 * math.pi * frame / 240
            local bend = i == 2 and 0 or .068 * math.sin(phase)
            for j = 1, 24 do
                strip.angles[j] = bend * math.cos((j - .5) * math.pi / 6)
            end
            animation.set_joint_rotations_z(strip.mesh, strip.angles)
        end
    end
    frame = (frame + 1) % 240
end
hooks { init = init, update = update }
