-- NeonMetropolis Render Pipeline
-- Extends default_pipeline.lua with crisp TAA + RCAS anti-aliasing, GTAO multi-bounce AO,
-- Forward+ lighting, occlusion & cluster culling, subtle dusk bloom, and SSR.

local p = exposed(pipeline.base())

-- Anti-aliasing & crisp silhouettes (power lines, spires, window mullions)
p.taa = true
p.cas_sharpening = true
p.cas_sharpness = 0.55
p.fxaa = false

-- High dynamic range, ACES/filmic tonemapping, and soft halo bloom for lit interiors & lamps
p.hdr = true
p.tonemapping = true
p.bloom = true
p.bloom_strength = 0.45
p.bloom_range = 1.0

-- Ground-Truth Ambient Occlusion (replaces SSAO for richer street-canyon contact shadows)
p.ssao = false
p.gtao = true
p.gtao_radius = 0.85
p.gtao_falloff = 0.62
p.gtao_intensity = 1.15
p.gtao_power = 1.4
p.gtao_slices = 3
p.gtao_steps = 3
p.gtao_multi_bounce = true
p.gtao_bent_normals = true

-- Culling, LODs, Forward+, Shadows, Reflections
p.frustum_culling = true
p.occlusion_culling = true
p.occlusion_culling_bias = 0.002
p.cluster_geometry = true
p.cluster_error_pixels = 1.0
p.lod_enabled = true
p.lod_count = 4
p.lod_bias = 1.0

p.forward_plus = true
p.shadows = true
p.shadow_map_size = 2048
p.num_cascades = 4
p.shadow_distance = 380.0
p.shadow_cascade_lambda = 0.85
p.shadow_normal_bias = 1.5
p.shadow_fade_fraction = 0.15
p.shadow_filter_radius = 0.75

p.ssr = true
p.IBL = true
p.IBL_intensity = 1.05
p.motion_blur = false

-- Subtle blue-hour / golden-dusk linear grading
p.color_grading = true
p.color_grading_lift_r = 0.0
p.color_grading_lift_g = 0.002
p.color_grading_lift_b = 0.010
p.color_grading_gamma_r = 1.0
p.color_grading_gamma_g = 1.0
p.color_grading_gamma_b = 1.01
p.color_grading_gain_r = 1.04
p.color_grading_gain_g = 1.00
p.color_grading_gain_b = 1.02
p.color_grading_saturation = 1.08
p.color_grading_contrast = 1.05
p.color_grading_intensity = 0.75

function init()
    -- Ensure core linear HDR + full-resolution render scale + atmospheric dusk distance haze
    if settings and settings.set then
        pcall(settings.set, "hdr", true)
        pcall(settings.set, "linear_color", true)
        pcall(settings.set, "render_scale", 1.0)
        pcall(settings.set, "taa", true)
        pcall(settings.set, "cas_sharpening", true)
        pcall(settings.set, "fxaa", false)
        pcall(settings.set, "tonemapping", true)
        pcall(settings.set, "bloom", true)
        pcall(settings.set, "gtao", true)
        pcall(settings.set, "ssao", false)
        pcall(settings.set, "forward_plus", true)
        pcall(settings.set, "occlusion_culling", true)
        pcall(settings.set, "cluster_geometry", true)
        pcall(settings.set, "shadows", true)
        pcall(settings.set, "ssr", true)
        pcall(settings.set, "fog", true)
        pcall(settings.set, "fog_start", 450.0)
        pcall(settings.set, "fog_density", 0.00042)
    end
end

hooks {
    init = init,
}
