local owned = {}

local function add_emitter(options)
    local index = particles.add_emitter(options)
    if index >= 0 then
        owned[#owned + 1] = index
    end
end

local function destroy()
    for i = #owned, 1, -1 do
        particles.remove_emitter(owned[i])
        owned[i] = nil
    end
end

local function init()
    if #owned > 0 then
        return
    end

    add_emitter({
        position = vec3(-4, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(0.045, 0.78, 0.93, .85), color_end = vec4(0.045, 0.78, 0.93, 0),
        size_min = 0.32, size_max = 0.1344, life_min = 1.1, life_max = 1.9,
        count = 144, spawn_rate = 2, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(0, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(5, 1.2, 0.19, .85), color_end = vec4(5, 1.2, 0.19, 0),
        size_min = 0.32, size_max = 0.1344, life_min = 1.1, life_max = 1.9,
        count = 144, spawn_rate = 2, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(4, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(16, 3.84, 0.608, .85), color_end = vec4(16, 3.84, 0.608, 0),
        size_min = 0.32, size_max = 0.1344, life_min = 1.1, life_max = 1.9,
        count = 144, spawn_rate = 2, spawn_radius = .35, noise_strength = .85, drag = .09
    })
end

hooks { init = init, destroy = destroy }
