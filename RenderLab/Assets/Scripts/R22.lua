local elapsed = 0

hooks {
    init = function() elapsed = 0 end,
    update = function(dt)
        elapsed = (elapsed + dt) % 12
        local x = 2.6 * math.sin(elapsed * math.pi / 6)
        local camera = get_camera()
        camera:set_position(vec3(x, 4, 12))
        camera:look_at(vec3(x, 0, 0))
    end
}
