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
        position = vec3(-5.3, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(0.045, 0.78, 0.93, .85), color_end = vec4(0.045, 0.78, 0.93, 0),
        size_min = 0.055, size_max = 0.0231, life_min = 1.1, life_max = 1.9,
        count = 524288, spawn_rate = 0.0014, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(-2.65, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(1, 0.24, 0.038, .85), color_end = vec4(1, 0.24, 0.038, 0),
        size_min = 0.055, size_max = 0.0231, life_min = 1.1, life_max = 1.9,
        count = 257, spawn_rate = 0, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(0, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(1, 0.24, 0.038, .85), color_end = vec4(1, 0.24, 0.038, 0),
        size_min = 0.055, size_max = 0.0231, life_min = 1.1, life_max = 1.9,
        count = 1025, spawn_rate = 0.8, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(2.65, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(1, 0.24, 0.038, .85), color_end = vec4(1, 0.24, 0.038, 0),
        size_min = 0.055, size_max = 0.0231, life_min = 1.1, life_max = 1.9,
        count = 511, spawn_rate = 0, spawn_radius = .35, noise_strength = .85, drag = .09
    })
    add_emitter({
        position = vec3(5.3, .58, 0), velocity = vec3(0, 3.6, 0), gravity = vec3(0, -1.4, 0),
        color_start = vec4(1, 0.24, 0.038, .85), color_end = vec4(1, 0.24, 0.038, 0),
        size_min = 0.055, size_max = 0.0231, life_min = 1.1, life_max = 1.9,
        count = 96, spawn_rate = 7, spawn_radius = .35, noise_strength = .85, drag = .09
    })
end

hooks { init = init, destroy = destroy }
