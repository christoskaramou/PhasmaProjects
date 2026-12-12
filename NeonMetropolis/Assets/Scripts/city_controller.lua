-- NeonMetropolis City Controller
-- Generates and streams a 2x2 km (16x16 blocks x 128 m) procedural metropolis using
-- the engine's instance_field system, Forward+ point-light pooling, dynamic prop cell
-- streaming, HLOD distance switching, curated viewpoints, flyover/free-fly camera,
-- telemetry HUD, and MCP automation globals.

local abs, floor, ceil, sqrt, sin, cos, min, max, pi =
    math.abs, math.floor, math.ceil, math.sqrt, math.sin, math.cos, math.min, math.max, math.pi

local function clamp(v, lo, hi)
    if v < lo then return lo end
    if v > hi then return hi end
    return v
end

local function lerp(a, b, t)
    return a + (b - a) * t
end

-- Deterministic 32-bit LCG (pure arithmetic, Lua 5.4 / LuaJIT safe)
local rng_state = 2463534242
local function rng_seed(s)
    rng_state = (floor(abs(s)) % 4294967295) + 1
end

local function rng_next()
    rng_state = (rng_state * 1664525 + 1013904223) % 4294967296
    return rng_state
end

local function rng_f()
    return rng_next() / 4294967296.0
end

local function rng_range(lo, hi)
    return lo + (hi - lo) * rng_f()
end

local function rng_int(lo, hi)
    return lo + floor(rng_f() * (hi - lo + 1))
end

local function block_seed(col, row, salt)
    return ((row * 131 + col * 1973 + (salt or 0) * 7919) % 2147483647) + 17
end

local function rgba8(r, g, b, a)
    local cr = floor(clamp(r, 0, 255))
    local cg = floor(clamp(g, 0, 255))
    local cb = floor(clamp(b, 0, 255))
    local ca = floor(clamp(a or 255, 0, 255))
    return cr + cg * 256 + cb * 65536 + ca * 16777216
end

-- Grid constants: 16x16 blocks x 128 m = 2048 x 2048 m centered at (0, 0)
local GRID_N = 16
local BLOCK_SIZE = 128.0
local HALF_CITY = (GRID_N * BLOCK_SIZE) * 0.5 -- 1024.0 m
local STREAM_LOAD_RADIUS = 2                  -- 5x5 = 25 active detail cells
local STREAM_UNLOAD_RADIUS = 3                -- hysteresis before remove_cell
local LIGHT_POOL_SIZE = 48
local LIGHT_SYNC_DIST = 16.0
local LIGHT_SYNC_INTERVAL = 0.25

-- Archetype definitions & texture-set fallbacks
local ARCHETYPE_DEFS = {
    { key = "tower_deco",       tex = "facade", lod1 = 160, lod2 = 340, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.22, wy = 0.22, rough = 0.55, metal = 0.25 },
    { key = "tower_glass",      tex = "glass",  lod1 = 160, lod2 = 340, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.25, wy = 0.25, rough = 0.14, metal = 0.78 },
    { key = "tower_brutalist",  tex = "facade", lod1 = 150, lod2 = 320, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.20, wy = 0.20, rough = 0.78, metal = 0.10 },
    { key = "midrise_block",    tex = "facade", lod1 = 130, lod2 = 290, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.28, wy = 0.25, rough = 0.68, metal = 0.12 },
    { key = "podium_arcade",    tex = "facade", lod1 = 140, lod2 = 300, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.35, wy = 0.35, rough = 0.52, metal = 0.22 },
    { key = "roof_spire",       tex = "metal",  lod1 = 180, lod2 = 380, min_dist = 0, max_dist = 540, shadows = true,  win = 0, wx = 1.00, wy = 1.00, rough = 0.22, metal = 0.88 },
    { key = "roof_hvac",        tex = "metal",  lod1 = 100, lod2 = 220, min_dist = 0, max_dist = 380, shadows = false, win = 0, wx = 1.00, wy = 1.00, rough = 0.48, metal = 0.72 },
    { key = "skybridge",        tex = "glass",  lod1 = 160, lod2 = 340, min_dist = 0, max_dist = 480, shadows = true,  win = 1, wx = 0.40, wy = 0.50, rough = 0.20, metal = 0.75 },
    { key = "viaduct_span",     tex = "road",   lod1 = 180, lod2 = 420, min_dist = 0, max_dist = 950, shadows = true,  win = 0, wx = 1.00, wy = 1.00, rough = 0.75, metal = 0.15 },
    { key = "road_block",       tex = "road",   lod1 = 220, lod2 = 600, min_dist = 0, max_dist = 3600, shadows = false, win = 0, wx = 1.00, wy = 1.00, rough = 0.72, metal = 0.05 },
    { key = "streetlamp",       tex = "metal",  lod1 = 90,  lod2 = 200, min_dist = 0, max_dist = 360, shadows = false, win = 0, wx = 1.00, wy = 1.00, rough = 0.28, metal = 0.85 },
    { key = "street_tree",      tex = "facade", lod1 = 80,  lod2 = 180, min_dist = 0, max_dist = 320, shadows = true,  win = 0, wx = 1.00, wy = 1.00, rough = 0.82, metal = 0.00 },
    { key = "plaza_kiosk",      tex = "metal",  lod1 = 85,  lod2 = 190, min_dist = 0, max_dist = 320, shadows = true,  win = 1, wx = 0.50, wy = 0.50, rough = 0.45, metal = 0.40 },
    { key = "city_car",         tex = "metal",  lod1 = 80,  lod2 = 180, min_dist = 0, max_dist = 320, shadows = false, win = 0, wx = 1.00, wy = 1.00, rough = 0.22, metal = 0.82 },
    { key = "hlod_downtown",    tex = "facade", lod1 = 900, lod2 = 1800, min_dist = 440, max_dist = 3600, shadows = false, win = 1, wx = 0.22, wy = 0.22, rough = 0.42, metal = 0.48 },
    { key = "hlod_midtown",     tex = "facade", lod1 = 900, lod2 = 1800, min_dist = 440, max_dist = 3600, shadows = false, win = 1, wx = 0.24, wy = 0.24, rough = 0.62, metal = 0.22 },
    { key = "hlod_residential", tex = "facade", lod1 = 900, lod2 = 1800, min_dist = 440, max_dist = 3600, shadows = false, win = 1, wx = 0.28, wy = 0.25, rough = 0.70, metal = 0.12 },
    { key = "hlod_waterfront",  tex = "facade", lod1 = 900, lod2 = 1800, min_dist = 440, max_dist = 3600, shadows = false, win = 1, wx = 0.30, wy = 0.28, rough = 0.50, metal = 0.30 },
}

local HLOD_KEYS = { "hlod_downtown", "hlod_midtown", "hlod_residential", "hlod_waterfront" }
local DETAIL_BUILDING_KEYS = { "tower_deco", "tower_glass", "tower_brutalist", "midrise_block", "podium_arcade", "roof_spire", "skybridge" }

-- Curated viewpoints
local VIEWPOINTS = {
    {
        name = "1: Grand Avenue Street Canyon",
        pos = { 0.0, 12.0, 220.0 },
        target = { 0.0, 34.0, -40.0 },
    },
    {
        name = "2: Central Plaza & Hero Monument",
        pos = { -34.0, 22.0, 46.0 },
        target = { 0.0, 15.0, 0.0 },
    },
    {
        name = "3: Rooftop Dusk Overlook",
        pos = { -190.0, 115.0, 210.0 },
        target = { 35.0, 78.0, -30.0 },
    },
    {
        name = "4: Aerial 2x2 km Skyline",
        pos = { -560.0, 320.0, 620.0 },
        target = { 0.0, 30.0, 0.0 },
    },
    {
        name = "5: Window Detail & AA Close-Up",
        pos = { 108.0, 55.0, 138.0 },
        target = { 152.0, 68.0, 92.0 },
    },
}

-- Controller state
local S = {
    initialized = false,
    has_instance_field = false,
    archetypes = {},       -- key -> id
    archetype_meta = {},   -- key -> { base_w, base_h, base_d, ... }
    blocks = {},           -- [row][col] -> { district, buildings = {...}, hlod = {...} }
    hlod_cells = {},       -- cellKey -> { archKey = flat }
    loaded_prop_cells = {},-- cellKey -> true
    cell_lamps = {},       -- cellKey -> { {x,y,z,r,g,b,i,rad}, ... }
    cell_cars = {},        -- cellKey -> { {px,py,pz,yaw,sx,sy,sz,col,em,seed,dirx,dirz,minB,maxB,speed}, ... }
    light_pool_base = 0,
    light_pool_count = 0,
    active_lights = 0,
    last_light_pos = { 1e9, 1e9, 1e9 },
    light_timer = 999.0,
    active_view = 1,
    flyover = false,
    flyover_t = 0.0,
    hlod_enabled = true,
    shadows_enabled = true,
    gi_enabled = false,
    ssr_enabled = true,
    hud_visible = true,
    fps_smooth = 60.0,
    ms_smooth = 16.6,
    prev_keys = {},
    skip_next_look = false,
    hero_node = nil,
    cam_speed = 65.0,
    total_static_instances = 0,
    total_hlod_instances = 0,
    total_prop_instances = 0,
    hud_timer = 0.0,
}

-- Input edge detection (engine is_key_pressed is level-triggered)
local function key_down(k)
    return input and input.is_key_down and input.is_key_down(k) or false
end

local function key_just_pressed(k)
    local down = key_down(k)
    local prev = S.prev_keys[k] or false
    S.prev_keys[k] = down
    return down and not prev
end

-- Manifest parsing with clean fallback
local function strip_assets_prefix(p)
    if type(p) ~= "string" then return nil end
    local s = p:gsub("\\", "/")
    s = s:gsub("^Assets/", "")
    return s
end

local function load_city_manifest()
    local raw = nil
    if fs and fs.read then
        raw = fs.read("city_manifest.json") or fs.read("Assets/city_manifest.json")
    end
    if not raw or raw == "" then
        return nil
    end
    if json_decode then
        local decoded = json_decode(raw)
        if type(decoded) == "table" and not decoded.error then
            return decoded.value or decoded
        end
    end
    local ok, kit = pcall(function()
        local src = fs.read("Scripts/gamekit/json.lua")
        if src then return load(src, "@Scripts/gamekit/json.lua", "t", _ENV)() end
    end)
    if ok and kit and kit.decode then
        local val = kit.decode(raw)
        if type(val) == "table" then return val end
    end
    return nil
end

local function find_manifest_entry(manifest, key)
    if not manifest then return nil end
    if type(manifest.archetypes) == "table" and manifest.archetypes[key] then
        return manifest.archetypes[key]
    end
    if type(manifest.models) == "table" and manifest.models[key] then
        return manifest.models[key]
    end
    if type(manifest[key]) == "table" then
        return manifest[key]
    end
    return nil
end

local function extract_base_dims(entry)
    local bw, bh, bd = 1.0, 1.0, 1.0
    if not entry then return bw, bh, bd end
    local sz = entry.size or entry.dimensions or (entry.bounds and entry.bounds.size)
    if type(sz) == "table" then
        bw = tonumber(sz.x or sz[1]) or bw
        bh = tonumber(sz.y or sz[2]) or bh
        bd = tonumber(sz.z or sz[3]) or bd
    elseif type(entry.bounds) == "table" and type(entry.bounds.min) == "table" and type(entry.bounds.max) == "table" then
        local bmin, bmax = entry.bounds.min, entry.bounds.max
        bw = abs((tonumber(bmax.x or bmax[1]) or 1) - (tonumber(bmin.x or bmin[1]) or 0))
        bh = abs((tonumber(bmax.y or bmax[2]) or 1) - (tonumber(bmin.y or bmin[2]) or 0))
        bd = abs((tonumber(bmax.z or bmax[3]) or 1) - (tonumber(bmin.z or bmin[3]) or 0))
    else
        bw = tonumber(entry.base_width or entry.width) or bw
        bh = tonumber(entry.base_height or entry.height) or bh
        bd = tonumber(entry.base_depth or entry.depth) or bd
    end
    if bw < 0.05 then bw = 1.0 end
    if bh < 0.05 then bh = 1.0 end
    if bd < 0.05 then bd = 1.0 end
    return bw, bh, bd
end

local function tex_paths_for(group, manifest, entry)
    local texRoot = "Textures/City/"
    local fallback = {
        albedo = texRoot .. group .. "_albedo.png",
        normal = texRoot .. group .. "_normal.png",
        mr     = texRoot .. group .. "_mr.png",
    }
    if manifest and type(manifest.textures) == "table" and type(manifest.textures[group]) == "table" then
        local t = manifest.textures[group]
        fallback.albedo = strip_assets_prefix(t.albedo or t.albedo_tex) or fallback.albedo
        fallback.normal = strip_assets_prefix(t.normal or t.normal_tex) or fallback.normal
        fallback.mr     = strip_assets_prefix(t.mr or t.mr_tex) or fallback.mr
        fallback.emissive = strip_assets_prefix(t.emissive or t.emissive_tex)
    end
    if entry and type(entry.textures) == "table" then
        local t = entry.textures
        fallback.albedo = strip_assets_prefix(t.albedo or t.albedo_tex) or fallback.albedo
        fallback.normal = strip_assets_prefix(t.normal or t.normal_tex) or fallback.normal
        fallback.mr     = strip_assets_prefix(t.mr or t.mr_tex) or fallback.mr
        fallback.emissive = strip_assets_prefix(t.emissive or t.emissive_tex) or fallback.emissive
    elseif entry then
        fallback.albedo = strip_assets_prefix(entry.albedo_tex) or fallback.albedo
        fallback.normal = strip_assets_prefix(entry.normal_tex) or fallback.normal
        fallback.mr     = strip_assets_prefix(entry.mr_tex) or fallback.mr
        fallback.emissive = strip_assets_prefix(entry.emissive_tex) or fallback.emissive
    end
    return fallback
end

local function register_archetypes(manifest)
    if not instance_field then
        S.has_instance_field = false
        pe_warn("[NeonMetropolis] instance_field Lua API is not available in this engine build; city instances skipped.")
        return false
    end
    S.has_instance_field = true
    instance_field.clear()
    instance_field.set_enabled(true)
    instance_field.set_shadow_distance(360.0)

    local okCount = 0
    for _, def in ipairs(ARCHETYPE_DEFS) do
        local entry = find_manifest_entry(manifest, def.key)
        local relPath = strip_assets_prefix(entry and (entry.pemesh or entry.path or entry.model))
            or ("Models/City/" .. def.key .. ".pemesh")
        local tex = tex_paths_for(def.tex, manifest, entry)
        local opts = {
            lod1 = (entry and entry.lod1) or def.lod1,
            lod2 = (entry and entry.lod2) or def.lod2,
            min_dist = (entry and entry.min_dist) or def.min_dist,
            max_dist = (entry and entry.max_dist) or def.max_dist,
            casts_shadows = (entry and entry.casts_shadows ~= nil) and entry.casts_shadows or def.shadows,
            window_mode = (entry and entry.window_mode) or def.win,
            window_scale_x = (entry and entry.window_scale_x) or def.wx,
            window_scale_y = (entry and entry.window_scale_y) or def.wy,
            roughness = (entry and entry.roughness) or def.rough,
            metallic = (entry and entry.metallic) or def.metal,
            albedo_tex = tex.albedo,
            normal_tex = tex.normal,
            mr_tex = tex.mr,
        }
        if def.key == "road_block" or def.key:sub(1, 5) == "hlod_" then
            opts.max_dist = max(3600.0, opts.max_dist)
        end
        if tex.emissive then
            opts.emissive_tex = tex.emissive
        end
        local id = instance_field.register_pemesh(relPath, opts)
        S.archetypes[def.key] = id
        local bw, bh, bd = extract_base_dims(entry)
        S.archetype_meta[def.key] = {
            id = id,
            base_w = bw,
            base_h = bh,
            base_d = bd,
            min_dist = opts.min_dist,
            max_dist = opts.max_dist,
        }
        if id and id >= 0 then
            okCount = okCount + 1
        else
            pe_warn("[NeonMetropolis] Failed to register pemesh: " .. tostring(relPath))
        end
    end
    pe_log(string.format("[NeonMetropolis] Registered %d/%d instance_field archetypes", okCount, #ARCHETYPE_DEFS))
    return okCount > 0
end

-- Helper to scale desired world dimensions against authored pemesh dimensions
local function scale_for(key, targetW, targetH, targetD)
    local meta = S.archetype_meta[key]
    if not meta then return targetW, targetH, targetD end
    return targetW / meta.base_w, targetH / meta.base_h, targetD / meta.base_d
end

-- Push one instance (stride 10) into a per-archetype bucket table
local function push_inst(buckets, key, px, py, pz, yaw, sx, sy, sz, col, em, seed)
    local id = S.archetypes[key]
    if not id or id < 0 then return end
    local arr = buckets[key]
    if not arr then
        arr = {}
        buckets[key] = arr
    end
    local n = #arr
    arr[n + 1]  = px
    arr[n + 2]  = py
    arr[n + 3]  = pz
    arr[n + 4]  = yaw
    arr[n + 5]  = sx
    arr[n + 6]  = sy
    arr[n + 7]  = sz
    arr[n + 8]  = col
    arr[n + 9]  = em
    arr[n + 10] = seed
end

-- District classifier for (col, row) in 0..15
local function classify_district(col, row)
    if (col == 7 or col == 8) and (row == 7 or row == 8) then
        return "plaza"
    end
    if row >= 14 then
        return "waterfront"
    end
    local dx = col - 7.5
    local dz = row - 7.5
    local dist = sqrt(dx * dx + dz * dz)
    if dist <= 3.2 then
        return "downtown"
    elseif dist <= 5.5 then
        return "midtown"
    else
        return "residential"
    end
end

local function block_center(col, row)
    return (col - 7.5) * BLOCK_SIZE, (row - 7.5) * BLOCK_SIZE
end

-- Palettes per district
local GLASS_TINTS = {
    { 140, 195, 235 },
    { 165, 215, 245 },
    { 125, 175, 220 },
    { 175, 205, 225 },
}

local DECO_TINTS = {
    { 195, 185, 170 },
    { 175, 172, 168 },
    { 210, 194, 166 },
    { 158, 164, 175 },
}

local BRUTAL_TINTS = {
    { 148, 150, 154 },
    { 130, 134, 140 },
    { 165, 162, 156 },
}

local RES_TINTS = {
    { 188, 172, 158 },
    { 166, 174, 184 },
    { 196, 184, 166 },
    { 152, 158, 168 },
}

local CAR_TINTS = {
    { 215, 58, 52 },
    { 46, 135, 215 },
    { 225, 225, 230 },
    { 42, 46, 56 },
    { 230, 175, 48 },
    { 64, 185, 168 },
}

local function pick_tint(palette)
    local c = palette[rng_int(1, #palette)]
    return rgba8(c[1], c[2], c[3], 255)
end

-- Build static blocks (roads, buildings, podiums, spires, skybridges, viaduct ring, HLODs)
local function build_city_grid()
    S.blocks = {}
    S.hlod_cells = {}
    S.total_static_instances = 0
    S.total_hlod_instances = 0

    local quadOffsets = { { -24, -24 }, { 24, -24 }, { -24, 24 }, { 24, 24 } }

    for row = 0, GRID_N - 1 do
        S.blocks[row] = {}
        for col = 0, GRID_N - 1 do
            rng_seed(block_seed(col, row, 1))
            local bx, bz = block_center(col, row)
            local district = classify_district(col, row)
            local buckets = {}
            local hlodBuckets = {}
            local footprints = {} -- recorded for rooftop HVAC placement

            -- 1. Road ground slab on every single block (zero voids across 2x2 km)
            local roadMeta = S.archetype_meta["road_block"]
            local roadTargetH = roadMeta and roadMeta.base_h or 1.0
            local rsx, rsy, rsz = scale_for("road_block", 128.0, roadTargetH, 128.0)
            push_inst(buckets, "road_block", bx, 0.0, bz, 0.0, rsx, rsy, rsz, rgba8(215, 218, 225, 255), 0.0, rng_next())

            -- 2. Elevated Transit Viaduct Ring encircling downtown along col/row == 4 or 11
            -- viaduct_span is authored 32m along X, 11m tall, 10m wide; tile 4 spans per 128m block.
            local onRingNS = (col == 4 or col == 11) and (row >= 4 and row <= 11)
            local onRingEW = (row == 4 or row == 11) and (col >= 4 and col <= 11)
            if onRingNS then
                local vx = bx + (col == 4 and 54.0 or -54.0)
                local vsx, vsy, vsz = scale_for("viaduct_span", 32.0, 12.0, 10.0)
                for si = 0, 3 do
                    local vz = bz - 48.0 + si * 32.0
                    push_inst(buckets, "viaduct_span", vx, 0.0, vz, pi * 0.5, vsx, vsy, vsz, rgba8(170, 178, 190, 255), 0.35, rng_next())
                end
            end
            if onRingEW then
                local vz = bz + (row == 4 and 54.0 or -54.0)
                local vsx, vsy, vsz = scale_for("viaduct_span", 32.0, 12.0, 10.0)
                for si = 0, 3 do
                    local vx = bx - 48.0 + si * 32.0
                    push_inst(buckets, "viaduct_span", vx, 0.0, vz, 0.0, vsx, vsy, vsz, rgba8(170, 178, 190, 255), 0.35, rng_next())
                end
            end

            -- 3. District buildings
            local maxBlockH = 24.0
            local hlodKey = "hlod_residential"

            if district == "plaza" then
                hlodKey = "hlod_downtown"
                for qi, q in ipairs(quadOffsets) do
                    local px, pz = bx + q[1], bz + q[2]
                    local dOrigin = sqrt(px * px + pz * pz)
                    if dOrigin < 58.0 then
                        -- Open grand plaza square around (0, 0) for hero_prism_monument
                        local psx, psy, psz = scale_for("podium_arcade", 34.0, 2.2, 34.0)
                        push_inst(buckets, "podium_arcade", px, 0.0, pz, 0.0, psx, psy, psz, rgba8(190, 198, 212, 255), 0.5, rng_next())
                    else
                        -- Grand landmark supertall towers framing Central Plaza
                        local podH = 16.0
                        local psx, psy, psz = scale_for("podium_arcade", 38.0, podH, 38.0)
                        push_inst(buckets, "podium_arcade", px, 0.0, pz, 0.0, psx, psy, psz, pick_tint(DECO_TINTS), 0.9, rng_next())

                        local arch = (qi % 2 == 0) and "tower_glass" or "tower_deco"
                        local h = rng_range(155.0, 210.0)
                        local w = rng_range(26.0, 32.0)
                        local yaw = rng_int(0, 3) * (pi * 0.5)
                        local sx, sy, sz = scale_for(arch, w, h, w)
                        local tint = (arch == "tower_glass") and pick_tint(GLASS_TINTS) or pick_tint(DECO_TINTS)
                        local em = rng_range(1.1, 1.8)
                        push_inst(buckets, arch, px, podH, pz, yaw, sx, sy, sz, tint, em, rng_next())

                        local spH = rng_range(24.0, 38.0)
                        local ssx, ssy, ssz = scale_for("roof_spire", 4.0, spH, 4.0)
                        push_inst(buckets, "roof_spire", px, podH + h, pz, yaw, ssx, ssy, ssz, rgba8(210, 225, 240, 255), 1.6, rng_next())

                        footprints[#footprints + 1] = { x = px, y = podH + h, z = pz, w = w }
                        maxBlockH = max(maxBlockH, podH + h)
                    end
                end

            elseif district == "downtown" then
                hlodKey = "hlod_downtown"
                for qi, q in ipairs(quadOffsets) do
                    local px, pz = bx + q[1], bz + q[2]
                    local podH = rng_range(10.0, 16.0)
                    local psx, psy, psz = scale_for("podium_arcade", 36.0, podH, 36.0)
                    push_inst(buckets, "podium_arcade", px, 0.0, pz, 0.0, psx, psy, psz, pick_tint(DECO_TINTS), 0.85, rng_next())

                    local arch = (rng_f() < 0.62) and "tower_glass" or "tower_deco"
                    local h = rng_range(85.0, 205.0)
                    local w = rng_range(24.0, 31.0)
                    local yaw = rng_int(0, 3) * (pi * 0.5)
                    local sx, sy, sz = scale_for(arch, w, h, w)
                    local tint = (arch == "tower_glass") and pick_tint(GLASS_TINTS) or pick_tint(DECO_TINTS)
                    local em = rng_range(0.95, 1.65)
                    push_inst(buckets, arch, px, podH, pz, yaw, sx, sy, sz, tint, em, rng_next())

                    if h > 130.0 then
                        local spH = rng_range(16.0, 32.0)
                        local ssx, ssy, ssz = scale_for("roof_spire", 3.5, spH, 3.5)
                        push_inst(buckets, "roof_spire", px, podH + h, pz, yaw, ssx, ssy, ssz, rgba8(205, 220, 238, 255), 1.4, rng_next())
                    end

                    footprints[#footprints + 1] = { x = px, y = podH + h, z = pz, w = w }
                    maxBlockH = max(maxBlockH, podH + h)
                end

                -- Skybridges linking quadrant towers across the internal cross
                if rng_f() < 0.72 then
                    local by = rng_range(44.0, 88.0)
                    local bsx, bsy, bsz = scale_for("skybridge", 22.0, 4.2, 5.5)
                    push_inst(buckets, "skybridge", bx, by, bz - 24.0, 0.0, bsx, bsy, bsz, rgba8(170, 220, 245, 255), 1.35, rng_next())
                end
                if rng_f() < 0.65 then
                    local by = rng_range(48.0, 96.0)
                    local bsx, bsy, bsz = scale_for("skybridge", 22.0, 4.2, 5.5)
                    push_inst(buckets, "skybridge", bx + 24.0, by, bz, pi * 0.5, bsx, bsy, bsz, rgba8(170, 220, 245, 255), 1.35, rng_next())
                end

            elseif district == "midtown" then
                hlodKey = "hlod_midtown"
                for _, q in ipairs(quadOffsets) do
                    local px, pz = bx + q[1], bz + q[2]
                    local roll = rng_f()
                    local arch = (roll < 0.35) and "tower_brutalist" or ((roll < 0.68) and "tower_deco" or "midrise_block")
                    local h = (arch == "midrise_block") and rng_range(45.0, 76.0) or rng_range(62.0, 105.0)
                    local w = rng_range(24.0, 32.0)
                    local yaw = rng_int(0, 3) * (pi * 0.5)
                    local podH = 0.0
                    if arch ~= "midrise_block" and rng_f() < 0.6 then
                        podH = rng_range(8.0, 12.0)
                        local psx, psy, psz = scale_for("podium_arcade", 34.0, podH, 34.0)
                        push_inst(buckets, "podium_arcade", px, 0.0, pz, yaw, psx, psy, psz, pick_tint(BRUTAL_TINTS), 0.7, rng_next())
                    end
                    local sx, sy, sz = scale_for(arch, w, h, w)
                    local tint = (arch == "tower_brutalist") and pick_tint(BRUTAL_TINTS)
                        or ((arch == "tower_deco") and pick_tint(DECO_TINTS) or pick_tint(RES_TINTS))
                    push_inst(buckets, arch, px, podH, pz, yaw, sx, sy, sz, tint, rng_range(0.75, 1.35), rng_next())
                    footprints[#footprints + 1] = { x = px, y = podH + h, z = pz, w = w }
                    maxBlockH = max(maxBlockH, podH + h)
                end

            elseif district == "waterfront" then
                hlodKey = "hlod_waterfront"
                if row == 15 then
                    -- Coastal promenade terrace with low pavilions
                    for i = 1, 2 do
                        local px = bx + (i == 1 and -24.0 or 24.0)
                        local pz = bz - 14.0
                        local psx, psy, psz = scale_for("podium_arcade", 34.0, 6.0, 26.0)
                        push_inst(buckets, "podium_arcade", px, 0.0, pz, 0.0, psx, psy, psz, rgba8(185, 200, 212, 255), 0.85, rng_next())
                        footprints[#footprints + 1] = { x = px, y = 6.0, z = pz, w = 24.0 }
                    end
                    maxBlockH = 12.0
                else
                    for _, q in ipairs(quadOffsets) do
                        local px, pz = bx + q[1], bz + q[2]
                        local h = rng_range(22.0, 48.0)
                        local w = rng_range(24.0, 30.0)
                        local yaw = rng_int(0, 3) * (pi * 0.5)
                        local sx, sy, sz = scale_for("midrise_block", w, h, w)
                        push_inst(buckets, "midrise_block", px, 0.0, pz, yaw, sx, sy, sz, pick_tint(RES_TINTS), rng_range(0.7, 1.2), rng_next())
                        footprints[#footprints + 1] = { x = px, y = h, z = pz, w = w }
                        maxBlockH = max(maxBlockH, h)
                    end
                end

            else
                -- Outer Residential / Mixed Grid
                hlodKey = "hlod_residential"
                for _, q in ipairs(quadOffsets) do
                    if rng_f() < 0.88 then
                        local px, pz = bx + q[1], bz + q[2]
                        local h = rng_range(18.0, 52.0)
                        local w = rng_range(22.0, 30.0)
                        local yaw = rng_int(0, 3) * (pi * 0.5)
                        local sx, sy, sz = scale_for("midrise_block", w, h, w)
                        push_inst(buckets, "midrise_block", px, 0.0, pz, yaw, sx, sy, sz, pick_tint(RES_TINTS), rng_range(0.6, 1.15), rng_next())
                        footprints[#footprints + 1] = { x = px, y = h, z = pz, w = w }
                        maxBlockH = max(maxBlockH, h)
                    end
                end
            end

            -- 4. HLOD proxy block for distant skyline (> 440 m)
            local hsx, hsy, hsz = scale_for(hlodKey, 94.0, max(12.0, maxBlockH * 0.88), 94.0)
            local hcol = (district == "downtown" or district == "plaza") and rgba8(155, 185, 215, 255)
                or ((district == "midtown") and rgba8(165, 168, 176, 255) or rgba8(172, 168, 162, 255))
            push_inst(hlodBuckets, hlodKey, bx, 0.0, bz, 0.0, hsx, hsy, hsz, hcol, 0.9, rng_next())

            -- Upload static structural cell
            local staticCell = row * GRID_N + col
            if S.has_instance_field then
                for k, flat in pairs(buckets) do
                    local id = S.archetypes[k]
                    local cnt = floor(#flat / 10)
                    if id and id >= 0 and cnt > 0 then
                        instance_field.set_cell_instances(staticCell, id, flat, cnt)
                        S.total_static_instances = S.total_static_instances + cnt
                    end
                end
                local hlodCell = 20000 + staticCell
                S.hlod_cells[hlodCell] = hlodBuckets
                for k, flat in pairs(hlodBuckets) do
                    local id = S.archetypes[k]
                    local cnt = floor(#flat / 10)
                    if id and id >= 0 and cnt > 0 then
                        instance_field.set_cell_instances(hlodCell, id, flat, cnt)
                        S.total_hlod_instances = S.total_hlod_instances + cnt
                    end
                end
            end

            S.blocks[row][col] = {
                district = district,
                bx = bx,
                bz = bz,
                footprints = footprints,
            }
        end
    end
end

-- Build & upload streamable fine street props for a single cell (cellKey = 10000 + row*16 + col)
local function load_prop_cell(col, row)
    local cellKey = 10000 + row * GRID_N + col
    if S.loaded_prop_cells[cellKey] then return end

    local blk = S.blocks[row] and S.blocks[row][col]
    if not blk then return end

    rng_seed(block_seed(col, row, 99))
    local bx, bz = blk.bx, blk.bz
    local district = blk.district
    local buckets = {}
    local lamps = {}
    local cars = {}

    -- Streetlamps along perimeter avenues (±51 m) and inner plaza/cross walks
    local lampCoords = { -45, -18, 0, 18, 45 }
    local lsx, lsy, lsz = scale_for("streetlamp", 1.0, 6.5, 1.0)
    local isPlazaLike = (district == "plaza" or district == "waterfront")
    for _, off in ipairs(lampCoords) do
        local candidates = {
            { bx - 51.0, bz + off, 0.0 },
            { bx + 51.0, bz + off, pi },
            { bx + off, bz - 51.0, pi * 0.5 },
            { bx + off, bz + 51.0, -pi * 0.5 },
        }
        for _, c in ipairs(candidates) do
            push_inst(buckets, "streetlamp", c[1], 0.0, c[2], c[3], lsx, lsy, lsz, rgba8(180, 188, 200, 255), 0.12, rng_next())
            if isPlazaLike and rng_f() < 0.45 then
                lamps[#lamps + 1] = { c[1], 6.4, c[2], 0.22, 0.88, 0.96, 22.0, 32.0 }
            else
                lamps[#lamps + 1] = { c[1], 6.4, c[2], 1.0, 0.72, 0.36, 18.0, 26.0 }
            end
        end
    end

    -- Street trees lining avenues, medians & plazas
    local tsx, tsy, tsz = scale_for("street_tree", 4.2, 6.8, 4.2)
    local treeOffsets = { -54, -38, -22, -7, 7, 22, 38, 54 }
    for _, off in ipairs(treeOffsets) do
        local tspots = {
            { bx - 48.0, bz + off },
            { bx + 48.0, bz + off },
            { bx + off, bz - 48.0 },
            { bx + off, bz + 48.0 },
        }
        for _, ts in ipairs(tspots) do
            if rng_f() < (isPlazaLike and 0.92 or 0.84) then
                local sc = rng_range(0.82, 1.24)
                local colTree = rgba8(rng_int(96, 138), rng_int(164, 210), rng_int(96, 134), 255)
                push_inst(buckets, "street_tree", ts[1], 0.0, ts[2], rng_range(0, pi * 2), tsx * sc, tsy * sc, tsz * sc, colTree, 0.04, rng_next())
            end
        end
    end

    -- Plaza kiosks / commercial street pavilions
    local kioskCount = isPlazaLike and 10 or ((district == "downtown" or district == "midtown") and 6 or 4)
    local ksx, ksy, ksz = scale_for("plaza_kiosk", 4.5, 3.4, 3.5)
    for _ = 1, kioskCount do
        local kx, kz, kyaw
        if isPlazaLike then
            kx = bx + rng_range(-38.0, 38.0)
            kz = bz + rng_range(-38.0, 38.0)
            kyaw = rng_int(0, 3) * (pi * 0.5)
        else
            local side = rng_int(1, 4)
            local along = rng_range(-36.0, 36.0)
            if side == 1 then kx, kz, kyaw = bx - 44.0, bz + along, 0.0
            elseif side == 2 then kx, kz, kyaw = bx + 44.0, bz + along, pi
            elseif side == 3 then kx, kz, kyaw = bx + along, bz - 44.0, pi * 0.5
            else kx, kz, kyaw = bx + along, bz + 44.0, -pi * 0.5 end
        end
        push_inst(buckets, "plaza_kiosk", kx, 0.0, kz, kyaw, ksx, ksy, ksz, rgba8(195, 210, 225, 255), 1.4, rng_next())
    end

    -- Cars along the outer perimeter roadway lanes (±56.5 m)
    local csx, csy, csz = scale_for("city_car", 2.1, 1.5, 4.4)
    local lanes = {
        { axis = "z", laneOff = -56.5, dir =  1.0, yaw = 0.0 },
        { axis = "z", laneOff =  56.5, dir = -1.0, yaw = pi },
        { axis = "x", laneOff = -56.5, dir =  1.0, yaw = pi * 0.5 },
        { axis = "x", laneOff =  56.5, dir = -1.0, yaw = -pi * 0.5 },
    }
    for _, ln in ipairs(lanes) do
        local carCount = (district == "downtown" or district == "midtown") and 8 or 5
        for ci = 1, carCount do
            local along = -52.0 + (ci - 0.5) * (104.0 / carCount) + rng_range(-3.0, 3.0)
            local px = (ln.axis == "z") and (bx + ln.laneOff) or (bx + along)
            local pz = (ln.axis == "z") and (bz + along) or (bz + ln.laneOff)
            local tint = pick_tint(CAR_TINTS)
            local seed = rng_next()
            local speed = rng_range(9.0, 15.0)
            push_inst(buckets, "city_car", px, 0.0, pz, ln.yaw, csx, csy, csz, tint, 1.35, seed)
            cars[#cars + 1] = {
                px = px, py = 0.0, pz = pz, yaw = ln.yaw,
                sx = csx, sy = csy, sz = csz, col = tint, em = 1.35, seed = seed,
                dirx = (ln.axis == "x") and ln.dir or 0.0,
                dirz = (ln.axis == "z") and ln.dir or 0.0,
                minX = bx - 62.0, maxX = bx + 62.0,
                minZ = bz - 62.0, maxZ = bz + 62.0,
                speed = speed,
            }
        end
    end

    -- Rooftop HVAC clusters on block buildings
    local hsx, hsy, hsz = scale_for("roof_hvac", 3.4, 2.2, 4.2)
    for _, fp in ipairs(blk.footprints) do
        local count = (fp.w >= 26.0) and 6 or 3
        for _ = 1, count do
            local hx = fp.x + rng_range(-fp.w * 0.28, fp.w * 0.28)
            local hz = fp.z + rng_range(-fp.w * 0.28, fp.w * 0.28)
            push_inst(buckets, "roof_hvac", hx, fp.y, hz, rng_int(0, 3) * (pi * 0.5), hsx, hsy, hsz, rgba8(168, 174, 182, 255), 0.15, rng_next())
        end
    end

    local cellTotal = 0
    if S.has_instance_field then
        for k, flat in pairs(buckets) do
            local id = S.archetypes[k]
            local cnt = floor(#flat / 10)
            if id and id >= 0 and cnt > 0 then
                instance_field.set_cell_instances(cellKey, id, flat, cnt)
                cellTotal = cellTotal + cnt
            end
        end
    end

    S.loaded_prop_cells[cellKey] = cellTotal
    S.cell_lamps[cellKey] = lamps
    S.cell_cars[cellKey] = cars
    S.total_prop_instances = S.total_prop_instances + cellTotal
end

local function unload_prop_cell(cellKey)
    local prev = S.loaded_prop_cells[cellKey]
    if not prev then return end
    if S.has_instance_field then
        instance_field.remove_cell(cellKey)
    end
    S.total_prop_instances = max(0, S.total_prop_instances - prev)
    S.loaded_prop_cells[cellKey] = nil
    S.cell_lamps[cellKey] = nil
    S.cell_cars[cellKey] = nil
end

local function sync_prop_streamer(camPos)
    local camCol = clamp(floor((camPos.x + HALF_CITY) / BLOCK_SIZE), 0, GRID_N - 1)
    local camRow = clamp(floor((camPos.z + HALF_CITY) / BLOCK_SIZE), 0, GRID_N - 1)

    for dr = -STREAM_LOAD_RADIUS, STREAM_LOAD_RADIUS do
        local r = camRow + dr
        if r >= 0 and r < GRID_N then
            for dc = -STREAM_LOAD_RADIUS, STREAM_LOAD_RADIUS do
                local c = camCol + dc
                if c >= 0 and c < GRID_N then
                    load_prop_cell(c, r)
                end
            end
        end
    end

    local toRemove = {}
    for cellKey, _ in pairs(S.loaded_prop_cells) do
        local idx = cellKey - 10000
        local r = floor(idx / GRID_N)
        local c = idx % GRID_N
        if max(abs(c - camCol), abs(r - camRow)) > STREAM_UNLOAD_RADIUS then
            toRemove[#toRemove + 1] = cellKey
        end
    end
    for _, cellKey in ipairs(toRemove) do
        unload_prop_cell(cellKey)
    end
end

-- Update moving traffic inside the closest 3x3 cells
local car_scratch = {}
local function update_local_traffic(camPos, dt)
    if not S.has_instance_field then return end
    local carId = S.archetypes["city_car"]
    if not carId or carId < 0 then return end

    local camCol = clamp(floor((camPos.x + HALF_CITY) / BLOCK_SIZE), 0, GRID_N - 1)
    local camRow = clamp(floor((camPos.z + HALF_CITY) / BLOCK_SIZE), 0, GRID_N - 1)

    for dr = -1, 1 do
        local r = camRow + dr
        if r >= 0 and r < GRID_N then
            for dc = -1, 1 do
                local c = camCol + dc
                if c >= 0 and c < GRID_N then
                    local cellKey = 10000 + r * GRID_N + c
                    local cars = S.cell_cars[cellKey]
                    if cars and #cars > 0 then
                        local count = #cars
                        for i = 1, count do
                            local car = cars[i]
                            car.px = car.px + car.dirx * car.speed * dt
                            car.pz = car.pz + car.dirz * car.speed * dt
                            if car.px > car.maxX then car.px = car.minX
                            elseif car.px < car.minX then car.px = car.maxX end
                            if car.pz > car.maxZ then car.pz = car.minZ
                            elseif car.pz < car.minZ then car.pz = car.maxZ end

                            local b = (i - 1) * 10
                            car_scratch[b + 1]  = car.px
                            car_scratch[b + 2]  = car.py
                            car_scratch[b + 3]  = car.pz
                            car_scratch[b + 4]  = car.yaw
                            car_scratch[b + 5]  = car.sx
                            car_scratch[b + 6]  = car.sy
                            car_scratch[b + 7]  = car.sz
                            car_scratch[b + 8]  = car.col
                            car_scratch[b + 9]  = car.em
                            car_scratch[b + 10] = car.seed
                        end
                        instance_field.set_cell_instances(cellKey, carId, car_scratch, count)
                    end
                end
            end
        end
    end
end

-- Forward+ point light pool management
local function init_light_pool()
    if not lights or not lights.add_point then return end
    local existing = lights.get_point_lights and #lights.get_point_lights() or 0
    S.light_pool_base = existing
    S.light_pool_count = LIGHT_POOL_SIZE
    for i = 0, LIGHT_POOL_SIZE - 1 do
        lights.add_point()
        lights.set_point_light(S.light_pool_base + i, vec3(0, -100, 0), vec3(1, 0.7, 0.35), 0.0, 0.1)
    end
end

local function sync_light_pool(camPos, force)
    if S.light_pool_count <= 0 or not lights or not lights.set_point_light then return end
    local dx = camPos.x - S.last_light_pos[1]
    local dy = camPos.y - S.last_light_pos[2]
    local dz = camPos.z - S.last_light_pos[3]
    local movedSq = dx * dx + dy * dy + dz * dz
    if not force and (movedSq < LIGHT_SYNC_DIST * LIGHT_SYNC_DIST or S.light_timer < LIGHT_SYNC_INTERVAL) then
        return
    end

    S.last_light_pos = { camPos.x, camPos.y, camPos.z }
    S.light_timer = 0.0

    local candidates = {}
    for _, list in pairs(S.cell_lamps) do
        for i = 1, #list do
            local lm = list[i]
            local lx, ly, lz = lm[1] - camPos.x, lm[2] - camPos.y, lm[3] - camPos.z
            local d2 = lx * lx + ly * ly + lz * lz
            candidates[#candidates + 1] = { d2 = d2, lm = lm }
        end
    end
    table.sort(candidates, function(a, b) return a.d2 < b.d2 end)

    local used = min(S.light_pool_count, #candidates)
    for i = 0, used - 1 do
        local lm = candidates[i + 1].lm
        lights.set_point_light(
            S.light_pool_base + i,
            vec3(lm[1], lm[2], lm[3]),
            vec3(lm[4], lm[5], lm[6]),
            lm[7],
            lm[8]
        )
    end
    for i = used, S.light_pool_count - 1 do
        lights.set_point_light(S.light_pool_base + i, vec3(0, -100, 0), vec3(0, 0, 0), 0.0, 0.1)
    end
    S.active_lights = used
end

-- Hero monument loader in Central Plaza
local function style_hero_monument(node)
    S.hero_node = node
    if material and material.set then
        pcall(material.set, node, "base_color", vec4(0.86, 0.74, 0.48, 1.0))
        pcall(material.set, node, "metallic", 0.88)
        pcall(material.set, node, "roughness", 0.14)
        pcall(material.set, node, "emissive", vec3(0.14, 0.62, 0.85))
    end
end

local function load_hero_monument(manifest)
    if scene and scene.get_entities then
        local ok, ents = pcall(scene.get_entities)
        if ok and type(ents) == "table" then
            for _, e in ipairs(ents) do
                local n = e and e.node
                if n and n:is_valid() and (e.label == "HeroPrismMonument" or (n.get_name and n:get_name() == "HeroPrismMonument")) then
                    style_hero_monument(n)
                    pe_log("[NeonMetropolis] Hero prism monument bound from scene (clustered mesh)")
                    return
                end
            end
        end
    end
    if not load_model_async then return end
    local heroEntry = find_manifest_entry(manifest, "hero_prism_monument")
    local heroRel = strip_assets_prefix(heroEntry and (heroEntry.pemesh or heroEntry.path))
        or "Models/City/hero_prism_monument.pemesh"
    if manifest and type(manifest.hero) == "string" then
        heroRel = strip_assets_prefix(manifest.hero) or heroRel
    elseif manifest and type(manifest.hero) == "table" and (manifest.hero.pemesh or manifest.hero.path) then
        heroRel = strip_assets_prefix(manifest.hero.pemesh or manifest.hero.path) or heroRel
    end
    local base = (assets_path or "Assets/"):gsub("\\", "/")
    if base:sub(-1) ~= "/" then base = base .. "/" end
    local absPath = base .. heroRel

    load_model_async(absPath, function(node, err)
        if not node or not node:is_valid() then
            pe_warn("[NeonMetropolis] Hero monument not loaded (" .. tostring(err or absPath) .. ")")
            return
        end
        S.hero_node = node
        node:set_name("HeroPrismMonument")
        node:set_position(vec3(0.0, 0.0, 0.0))
        if material and material.set then
            pcall(material.set, node, "metallic", 0.92)
            pcall(material.set, node, "roughness", 0.12)
            pcall(material.set, node, "emissive", vec3(0.18, 0.78, 0.98))
        end
        pe_log("[NeonMetropolis] Hero prism monument placed at Central Plaza (0, 0, 0)")
    end)
end

-- Telemetry HUD via runtime_ui overlay quads
local HUD_SCREEN = "city_hud"
local hud_cleared = false

local function hud_quad(id, x, y, w, h, fill, border, label, fontScale, textCol, alignH, z, radius)
    runtime_ui.set_quad(HUD_SCREEN, id, {
        style = "text",
        label = label or "",
        x = x,
        y = y,
        width = w,
        height = h,
        z = z or 10,
        fill = fill or { 0, 0, 0, 0 },
        border = border or { 0, 0, 0, 0 },
        accent = { 0, 0, 0, 0 },
        text_color = textCol or { 0.92, 0.96, 1.0, 1.0 },
        font_scale = fontScale or 1.0,
        align_h = alignH or "left",
        align_v = "middle",
        corner_radius = radius or 0,
        no_input = true,
        visible = true,
    })
end

local function update_hud()
    if not runtime_ui then return end
    if not S.hud_visible then
        if not hud_cleared then
            pcall(runtime_ui.hide, HUD_SCREEN)
            hud_cleared = true
        end
        return
    end
    hud_cleared = false
    pcall(runtime_ui.show, HUD_SCREEN)
    pcall(runtime_ui.set_screen_overlay, HUD_SCREEN, true)

    local surf = runtime_ui.get_surface_size and runtime_ui.get_surface_size() or { ui_scale = 1.0 }
    local k = 1.0 / max(0.5, surf.ui_scale or 1.0)

    local st = (S.has_instance_field and instance_field.stats()) or {
        archetypes = 0, cells = 0, instances = 0,
        visible_cells = 0, visible_draws = 0, visible_instances = 0, visible_tris = 0, gpu_bytes = 0,
    }

    local viewLabel = S.flyover and "Flyover Tour" or (VIEWPOINTS[S.active_view] and VIEWPOINTS[S.active_view].name or "Free-Fly")
    local hlodStr = S.hlod_enabled and "ON" or "OFF"
    local shadStr = S.shadows_enabled and "ON" or "OFF"
    local giStr = S.gi_enabled and "RT-GI" or (S.ssr_enabled and "SSR" or "OFF")

    local line1 = string.format("NEON METROPOLIS  2x2 km   |   %s", viewLabel)
    local line2 = string.format("FPS: %.1f (%.2f ms)   |   Total Inst: %d   |   Cells: %d (Streamed: %d)",
        S.fps_smooth, S.ms_smooth, st.instances or 0, st.cells or 0, S.total_prop_instances)
    local line3 = string.format("Visible: %d cells  |  %d draws  |  %d inst  |  %d tris  |  Lights: %d/%d",
        st.visible_cells or 0, st.visible_draws or 0, st.visible_instances or 0, st.visible_tris or 0,
        S.active_lights, S.light_pool_count)
    local line4 = string.format("HLOD [H]: %s   |   Shadows [S]: %s   |   GI/Refl [G]: %s   |   [1-5] Views  [F] Fly  [U] HUD",
        hlodStr, shadStr, giStr)

    local x, y, w, h = 16, 16, 650, 108
    hud_quad("bg", x, y, w, h, { 0.03, 0.05, 0.09, 0.84 }, { 0.20, 0.78, 0.96, 0.65 }, "", 1.0, nil, "left", 1, 8)
    hud_quad("l1", x + 14, y + 8,  w - 28, 22, nil, nil, line1, 1.02 * k, { 0.45, 0.92, 1.0, 1.0 }, "left", 2)
    hud_quad("l2", x + 14, y + 32, w - 28, 20, nil, nil, line2, 0.88 * k, { 0.94, 0.96, 1.0, 1.0 }, "left", 2)
    hud_quad("l3", x + 14, y + 54, w - 28, 20, nil, nil, line3, 0.88 * k, { 1.0, 0.85, 0.46, 1.0 }, "left", 2)
    hud_quad("l4", x + 14, y + 78, w - 28, 20, nil, nil, line4, 0.80 * k, { 0.70, 0.78, 0.88, 1.0 }, "left", 2)
end

-- Feature toggles
local function set_hlod_enabled(enabled)
    if enabled == nil then
        enabled = not S.hlod_enabled
    else
        enabled = not not enabled
    end
    S.hlod_enabled = enabled

    if S.has_instance_field then
        for _, key in ipairs(DETAIL_BUILDING_KEYS) do
            local meta = S.archetype_meta[key]
            if meta and meta.id and meta.id >= 0 then
                if enabled then
                    instance_field.set_dist_range(meta.id, meta.min_dist, meta.max_dist)
                else
                    instance_field.set_dist_range(meta.id, 0.0, 3600.0)
                end
            end
        end
        for _, key in ipairs(HLOD_KEYS) do
            local meta = S.archetype_meta[key]
            if meta and meta.id and meta.id >= 0 then
                if enabled then
                    instance_field.set_dist_range(meta.id, meta.min_dist, meta.max_dist)
                else
                    instance_field.set_dist_range(meta.id, 999999.0, 999999.0)
                end
            end
        end
        for cellKey, hlodBuckets in pairs(S.hlod_cells) do
            if enabled then
                for k, flat in pairs(hlodBuckets) do
                    local id = S.archetypes[k]
                    local cnt = floor(#flat / 10)
                    if id and id >= 0 and cnt > 0 then
                        instance_field.set_cell_instances(cellKey, id, flat, cnt)
                    end
                end
            else
                instance_field.remove_cell(cellKey)
            end
        end
    end
    update_hud()
    return S.hlod_enabled
end

local function toggle_gi_ssr()
    local rtSupported = settings and settings.is_ray_tracing_supported and settings.is_ray_tracing_supported() or false
    if rtSupported then
        S.gi_enabled = not S.gi_enabled
        if S.gi_enabled then
            pcall(settings.set_render_mode, "hybrid")
            pcall(settings.set, "global_illumination", true)
            pcall(settings.set, "ssr", true)
            S.ssr_enabled = true
        else
            pcall(settings.set, "global_illumination", false)
            pcall(settings.set_render_mode, "raster")
        end
    else
        S.ssr_enabled = not S.ssr_enabled
        pcall(settings.set, "ssr", S.ssr_enabled)
    end
end

local function set_viewpoint(index)
    local idx = clamp(floor(tonumber(index) or 1), 1, #VIEWPOINTS)
    local vp = VIEWPOINTS[idx]
    local cam = get_camera()
    if not cam then return false end

    S.active_view = idx
    S.flyover = false
    local pos = vec3(vp.pos[1], vp.pos[2], vp.pos[3])
    local tgt = vec3(vp.target[1], vp.target[2], vp.target[3])
    cam:set_position(pos)
    cam:look_at(tgt)

    sync_prop_streamer(pos)
    sync_light_pool(pos, true)
    update_hud()
    return true
end

-- Free-fly & flyover camera update
local function update_camera(dt)
    local cam = get_camera()
    if not cam then return end

    if S.flyover then
        S.flyover_t = S.flyover_t + dt * 0.14
        local t = S.flyover_t
        local radius = 260.0 + 130.0 * sin(t * 0.55)
        local cx = sin(t) * radius
        local cz = cos(t) * radius
        local cy = 58.0 + 36.0 * sin(t * 0.8)
        cam:set_position(vec3(cx, cy, cz))
        cam:look_at(vec3(sin(t + 0.45) * 45.0, 42.0, cos(t + 0.45) * 45.0))
        return
    end

    -- Right-mouse drag look + RMB-gated WASD/QE free-fly (matches PhasmaEngine fly_camera_play.lua,
    -- and prevents 'S' backward from colliding with the 'S' Shadows toggle).
    local rmb = input and input.is_right_mouse_down and input.is_right_mouse_down()
    local focused = (not input.is_viewport_focused) or input.is_viewport_focused()
    if rmb and focused then
        if not input.is_relative_mouse() then
            input.set_relative_mouse(true)
            S.skip_next_look = true
        end
        local md = input.get_mouse_delta()
        if S.skip_next_look then
            S.skip_next_look = false
        elseif md and (md.x ~= 0 or md.y ~= 0) then
            cam:rotate(md.x * 0.35, md.y * 0.35)
        end

        local speed = S.cam_speed
        if key_down("Left Shift") then speed = speed * 3.0 end
        local step = speed * dt

        if key_down("W") then cam:move("forward", step) end
        if key_down("S") then cam:move("backward", step) end
        if key_down("A") then cam:move("left", step) end
        if key_down("D") then cam:move("right", step) end

        local dy = 0.0
        if key_down("E") or key_down("Space") then dy = dy + step end
        if key_down("Q") or key_down("Left Ctrl") then dy = dy - step end
        if dy ~= 0.0 then
            local p = cam:get_position()
            cam:set_position(vec3(p.x, max(1.8, p.y + dy), p.z))
        end
    else
        if input and input.is_relative_mouse and input.is_relative_mouse() then
            input.set_relative_mouse(false)
        end
        S.skip_next_look = false
    end

    -- Arrow keys always pan/orbit gently even without RMB
    local panSpeed = (key_down("Left Shift") and S.cam_speed * 3.0 or S.cam_speed) * dt
    if key_down("Up") then cam:move("forward", panSpeed) end
    if key_down("Down") then cam:move("backward", panSpeed) end
    if key_down("Left") then cam:rotate(-55.0 * dt, 0) end
    if key_down("Right") then cam:rotate(55.0 * dt, 0) end
end

-- MCP / automation globals
_G.city_set_view = function(index)
    return set_viewpoint(index)
end

_G.city_toggle_hlod = function(enabled)
    return set_hlod_enabled(enabled)
end

_G.city_get_stats = function()
    local cam = get_camera()
    local pos = cam and cam:get_position() or vec3(0, 0, 0)
    local st = (S.has_instance_field and instance_field.stats()) or {}
    local streamedCount = 0
    for _ in pairs(S.loaded_prop_cells) do
        streamedCount = streamedCount + 1
    end
    return {
        fps = S.fps_smooth,
        delta_ms = S.ms_smooth,
        active_view = S.active_view,
        view_name = S.flyover and "Flyover" or (VIEWPOINTS[S.active_view] and VIEWPOINTS[S.active_view].name or "Custom"),
        flyover = S.flyover,
        hlod_enabled = S.hlod_enabled,
        shadows_enabled = S.shadows_enabled,
        gi_enabled = S.gi_enabled,
        ssr_enabled = S.ssr_enabled,
        streamed_cells = streamedCount,
        streamed_props = S.total_prop_instances,
        active_lights = S.active_lights,
        camera_pos = { x = pos.x, y = pos.y, z = pos.z },
        instance_field = st,
    }
end

-- Lifecycle hooks
function init()
    if S.initialized then return end
    S.initialized = true

    local cam = get_camera()
    if cam then
        cam:set_near(0.5)
        cam:set_far(4500.0)
        cam:set_fov(68.75) -- ~1.2 rad horizontal FOV
    end

    local manifest = load_city_manifest()
    register_archetypes(manifest)
    build_city_grid()
    init_light_pool()
    load_hero_monument(manifest)

    set_viewpoint(1)
    pe_log(string.format(
        "[NeonMetropolis] Ready: %d static instances, %d HLOD instances, %d streamed street props",
        S.total_static_instances, S.total_hlod_instances, S.total_prop_instances
    ))
end

function update(dt)
    if not S.initialized then init() end
    local frameDt = clamp(dt or 0.016, 0.0001, 0.1)

    if engine and engine.get_metrics then
        local m = engine.get_metrics()
        if m and m.fps and m.delta_ms then
            S.fps_smooth = lerp(S.fps_smooth, m.fps, 0.12)
            S.ms_smooth = lerp(S.ms_smooth, m.delta_ms, 0.12)
        end
    end

    -- Hotkeys
    local rmbDown = input and input.is_right_mouse_down and input.is_right_mouse_down()
    for i = 1, 5 do
        if key_just_pressed(tostring(i)) then
            set_viewpoint(i)
        end
    end
    if key_just_pressed("F") then
        S.flyover = not S.flyover
        update_hud()
    end
    if key_just_pressed("H") then
        set_hlod_enabled(nil)
    end
    if key_just_pressed("G") then
        toggle_gi_ssr()
        update_hud()
    end
    if not rmbDown and key_just_pressed("S") then
        S.shadows_enabled = not S.shadows_enabled
        if settings and settings.set then
            pcall(settings.set, "shadows", S.shadows_enabled)
        end
        update_hud()
    end
    if key_just_pressed("U") then
        S.hud_visible = not S.hud_visible
        update_hud()
    end

    update_camera(frameDt)

    local cam = get_camera()
    local pos = cam and cam:get_position() or vec3(0, 12, 220)
    sync_prop_streamer(pos)
    update_local_traffic(pos, frameDt)

    S.light_timer = S.light_timer + frameDt
    sync_light_pool(pos, false)

    S.hud_timer = S.hud_timer + frameDt
    if S.hud_timer >= 0.1 then
        S.hud_timer = 0.0
        update_hud()
    end
end

function destroy()
    if S.has_instance_field and instance_field and instance_field.clear then
        pcall(instance_field.clear)
    end
    if runtime_ui and runtime_ui.hide then
        pcall(runtime_ui.hide, HUD_SCREEN)
    end
end

hooks {
    init = init,
    update = update,
    destroy = destroy,
}
