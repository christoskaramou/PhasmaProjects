
local shield, first, age, placed
local function init()
    shield = scene.find_model("Shield")
    first = rhi.get_frame_counter()
    age, placed = 0, false
end
local function update()
    if rhi.get_frame_counter() == first then
        return
    end
    if age == 0 then
        voxel.create({load_radius = 3, ground_y = 8, upload_budget = 16, save_dir = ""})
        voxel.set_anchor(8, 72, -25)
    end
    age = age + 1
    if not placed then
        if age % 30 ~= 0 then
            return
        end
        for x = 6, 9 do
            for y = 70, 73 do
                voxel.set_block(x, y, -25, 3)
            end
        end
        placed = voxel.get_block(6, 70, -25) == 3
        age = 1
        return
    end
    local x = age % 240 < 120 and 19 or 8
    shield:set_position(vec3(x, 72, -8))
end
local function destroy()
    if age > 0 then
        voxel.destroy()
    end
end
hooks { init = init, update = update, destroy = destroy }
