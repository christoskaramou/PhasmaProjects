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

local cam, ocean, copper, frame

local function init()
    if #owned > 0 then
        return
    end

    cam = scene.get_active_camera()
    ocean = scene.find_model("Ocean")
    copper = scene.find_model("Copper")
    frame = nil

    for _, x in ipairs({-3.65, 3.65}) do
        add_emitter({
            position = vec3(x, .86, 1), velocity = vec3(0, 1.65, 0), gravity = vec3(0, -.2, 0),
            color_start = vec4(7, 2.45, .48, .9), color_end = vec4(1, .22, .04, 0),
            size_min = .055, size_max = .012, life_min = 1.5, life_max = 3,
            count = 128, spawn_rate = 22, spawn_radius = .33, noise_strength = .38, drag = .08
        })
    end
end

local function leg(start)
    local u = math.max(0, math.min(1, (frame - start) / 300))
    return u * u * (3 - 2 * u)
end

local function update(dt)
    if frame == 0 and material.openpbr_building and material.openpbr_building() then
        return
    end

    frame = frame and (frame + dt * 60) % 1080 or 0
    local left = leg(60) - leg(420)
    local right = leg(420) - leg(780)
    local a = math.pi * (1.45 * leg(60) + 1.2 * leg(420) + 1.35 * leg(780))
    local x = 2.35 * math.cos(a)
    local z = 2.35 * math.sin(a)
    local y = z * math.sin(math.rad(18))
    local tilt = math.rad(22)
    local orbit = vec3(x * math.cos(tilt) - y * math.sin(tilt),
                       x * math.sin(tilt) + y * math.cos(tilt), z * math.cos(math.rad(18)))
    local center = vec3(0, 4.25, 0)
    ocean:set_position(center + orbit)
    copper:set_position(center - orbit)

    cam:set_position(vec3(4 * (right - left), 3.55 - left + 2 * right, 16 - 4 * left - 3 * right))
    cam:look_at(vec3(0, 1.96 + 1.94 * (left + right), 0))
end
hooks { init = init, update = update, destroy = destroy }
