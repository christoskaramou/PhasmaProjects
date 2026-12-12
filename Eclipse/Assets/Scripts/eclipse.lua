local cues = assert(load(assert(fs.read("Scripts/cues.lua")), "cues", "bt", _ENV))()
local cam = scene.get_active_camera()
local sin, cos, pi = math.sin, math.cos, math.pi
local function clamp(x,a,b) return math.max(a, math.min(b,x)) end
local function ease(t,a,b)
    local f = clamp((t-a)/(b-a),0,1)
    return f*f*(3-2*f)
end

-- Time, dolly, focus, horizontal lens angle. Hermite derivatives are in metres/sec.
local path = {
    {0,0,2,49, 0,3,30, 78},
    {10,0,2.4,39, 0,5,30, 73},
    {18,0,2,30, 0,9,0, 85},
    {27,-4,2,20, 0,11,0, 94},
    {38,-13,7,15, -2,12,0, 90},
    {48,-5,18,16, 0,13,0, 94},
    {56,9,12,19, 0,12,0, 94},
    {62,5,5,22, 0,12,0, 92},
    {68,0,3,24, 0,12,0, 85},
    {71,0,3,24, 0,12,0, 85},
    {76,-3,12,26, 0,8,0, 98},
    {80,-6,19,25, 0,7,0, 95},
    {86,-10,25,39, 0,13,0, 79},
    {90,-12,28,48, 0,13,0, 69},
}
local function slope(i,k)
    local a,b,c = path[i-1],path[i],path[i+1]
    if not a or not c or (b[k]-a[k])*(c[k]-b[k])<=0 then return 0 end
    return (c[k]-a[k])/(c[1]-a[1])
end
local x,y,z,yaw,pitch,lens
local function shot(t)
    local i=1
    while t>path[i+1][1] do i=i+1 end
    local a,b=path[i],path[i+1]
    local d=b[1]-a[1]
    local u=(t-a[1])/d
    local function at(k)
        return a[k]+(b[k]-a[k])*u*u*(3-2*u)
            +d*u*(1-u)*((1-u)*slope(i,k)-u*slope(i+1,k))
    end
    x,y,z,lens=at(2),at(3),at(4),at(8)
    local dx,dz=at(5)-x,z-at(7)
    yaw=math.atan(dx,dz)
    pitch=math.atan(at(6)-y,math.sqrt(dx*dx+dz*dz))
end
shot(0)

local function prepare()
    for _,p in ipairs(cues) do
        local n=assert(scene.find_model(p[1]),p[1])
        p.node=n
        local c,e=p[5],p[8]
        material.set(n,"base_color",vec4(c[1],c[2],c[3],1))
        material.set(n,"metallic",p[6])
        material.set(n,"roughness",p[7])
        material.set(n,"emissive",vec3(e[1],e[2],e[3]))
        if p[9]~="" then
            material.set_texture(n,p[2]=="sky" and "emissive" or "base_color","Textures/"..p[9])
        end
    end
end

local function motes(pos,v,count,radius,size,color,life)
    return particles.add_emitter{position=pos,velocity=v,count=count,spawn_radius=radius,
        size_min=size*.32,size_max=size,life_min=life*.6,life_max=life,
        color_start=color,color_end=vec4(.8,.3,.08,0),gravity=vec3(0,0,0),
        noise_strength=.15,drag=.08,spawn_rate=count/life}
end
motes(vec3(0,4,40),vec3(.04,.1,0),850,10,.023,vec4(2,1.3,.55,.55),9)
motes(vec3(0,5,31),vec3(.1,-.38,1.3),1400,4,.023,vec4(1,.7,.4,.24),6)
local sparks=motes(vec3(0,6,1),vec3(0,1.5,0),3800,11,.039,vec4(2,.92,.3,.64),6)
particles.set_emitter(sparks,"spawn_rate",0)
for _,p in ipairs(cues) do
    if p[2]=="waterfall" then
        -- World-baked cataract lips, horizon.py:cataracts.
        for _,a in ipairs({{-67,24,-59},{91,35,-96},{-126,34,63},{74,19,79}}) do
            motes(vec3(a[1],a[2],a[3]),vec3(0,-6,3),450,3,.12,vec4(.8,.9,1,.18),3)
        end
    end
end

local t,phase,extra=0,0,0
local free,paused,help=false,false,true
local function animate()
    local door=ease(t,6,16)
    local night=ease(phase,.1,1)
    local total=ease(phase,.94,1)
    local align=ease(phase,.78,1)
    local wave=ease(t,71,79)
    local pulse=math.sin(pi*wave)
    local spin=t*.015+math.max(0,t-24)*.066+extra
    for _,p in ipairs(cues) do
        local n,m,i,a,e=p.node,p[2],p[3],p[4],p[8]
        local power
        if m=="ring" then
            local angle=spin*(1+i*.25)*(-1)^i
            local f=1-align
            n:set_rotation(vec3(47*f*sin(angle+i),63*f*cos(angle*.8+i),math.deg(angle)))
            power=.025+night*night+2*pulse
        elseif m=="doorL" or m=="doorR" then
            n:set_position(vec3(a[1]+(m=="doorL" and -5 or 5)*door,a[2],a[3]))
        elseif m=="moon" then
            n:set_position(vec3(a[1]+150*(1-phase),a[2],a[3]))
            local haze=1-night
            material.set(n,"emissive",vec3(.26*haze,.23*haze,.37*haze))
        elseif m=="wave" then
            local r=wave<1 and .001+wave*wave*52 or .001
            n:set_scale(vec3(r,1,r))
            power=pulse*4
        elseif m=="sky" and p[9]~="" then
            material.set(n,"emissive",vec3(e[1]*(.47-.41*night),e[2]*(.43-.26*night),e[3]*(.45+.08*night)))
        elseif m=="sky" or m=="waterfall" then
            material.set(n,"emissive",vec3(e[1]*(1.6-1.42*night),e[2]*(1.45-1.17*night),e[3]*(1.4-.78*night)))
        elseif m=="glow" and p[1]=="Horizon_Stars" then
            local s=night<.25 and 1.2 or 1
            n:set_scale(vec3(s,s,s))
            power=ease(night,.25,1)
        elseif m=="corona" then
            local scale=.001+.999*total
            n:set_scale(vec3(scale,scale,scale))
            power=total
        elseif m=="glow" then power=.035+night+2*pulse end
        if power and e[1]+e[2]+e[3]>0 then
            material.set(n,"emissive",vec3(e[1]*power,e[2]*power,e[3]*power))
        end
    end
    lights.set_directional_light(0,vec3(0,20,-50),vec3(1-.74*night,.76-.34*night,.46+.54*night),5-4.58*night)
    lights.set_point_light(0,vec3(0,10,9),vec3(1,.61,.27),9+night*6+pulse*12,23)
    settings.set("IBL_intensity",.22+door*(.68-.67*night))
    particles.set_emitter(sparks,"spawn_rate",math.floor(670*ease(phase,.55,.98)+1600*pulse))
end

local screen="eclipse"
runtime_ui.clear(screen)
runtime_ui.set_screen_overlay(screen,true)
runtime_ui.show(screen)
local keys={}
local down=input.is_key_down_raw
local function tap(k)
    local old=keys[k]
    keys[k]=down(k)
    return keys[k] and not old
end
local function axis(a,b) return (down(a) and 1 or 0)-(down(b) and 1 or 0) end
local features={"shadows","gtao","ssr","global_illumination","bloom","taa"}
local labels={"Shadow","AO","SSR","GI","Bloom","TAA"}
local function panel(ms)
    local status={}
    for i,k in ipairs(features) do
        status[i]=i.." "..labels[i]..(settings.get(k) and "+" or "-")
    end
    local lines={
        string.format("E C L I P S E    /    %05.1fs    %s    %3d%%    |    %.0f fps   %.1f ms",t,paused and "HOLD" or "LIVE",phase*100,1000/ms,ms),
        "WASD  fly    QE  rise/fall    Arrows  look    ZX  lens    H  hide",
        "Space  hold    JL  seek    UI  eclipse    OP  rings    R  replay    Tab  film",
        table.concat(status,"    "),
    }
    local s=math.min(1.25,runtime_ui.get_surface_size().width/620)
    for i,label in ipairs(lines) do
        runtime_ui.set_quad(screen,"line"..i,{style="text",label=label,x=18*s,y=(18+27*(i-1))*s,
            width=580*s,height=27*s,z=10,align_h="center",align_v="middle",font_scale=.91*s,
            text_color=i==1 and {1,.79,.43,1} or {.9,.93,1,1},fill={.022,.033,.062,.84},
            border={0,0,0,0},accent={0,0,0,0},visible=true,no_input=true})
    end
end
local frame,ms=0,16
script.on_update("eclipse",function()
    frame=frame+1
    if frame==1 or frame==6 or frame==20 then prepare() end
    local raw=engine.get_metrics().delta_ms
    ms=ms*.92+.08*math.max(.01,raw)
    local dt=clamp(raw*.001,0,.2)
    if tap("Tab") then
        free=not free
        paused=free
        help=true
        extra=0
        runtime_ui.clear(screen)
        runtime_ui.show(screen)
    end
    if tap("R") then
        t,extra,free,paused=0,0,false,false
        runtime_ui.clear(screen)
    end
    if free then
        if tap("H") then help=not help; runtime_ui.clear(screen); runtime_ui.show(screen) end
        if tap("Space") then paused=not paused end
        local seek=axis("L","J")
        if seek~=0 then t=clamp(t+seek*dt*9,0,89.99); paused=true end
        local eclipse=axis("I","U")
        if eclipse~=0 then phase=clamp(phase+eclipse*dt*.25,0,1); paused=true end
        extra=extra+axis("P","O")*dt
        yaw=yaw+axis("Right","Left")*dt
        pitch=clamp(pitch+axis("Up","Down")*dt,-1.54,1.54)
        lens=clamp(lens+axis("X","Z")*dt*35,25,115)
        local f,r=axis("W","S")*dt*9,axis("D","A")*dt*9
        x=x+f*sin(yaw)*cos(pitch)+r*cos(yaw)
        y=y+f*sin(pitch)+axis("Q","E")*dt*9
        z=z-f*cos(yaw)*cos(pitch)+r*sin(yaw)
        for i,k in ipairs(features) do
            if tap(tostring(i)) then settings.set(k,not settings.get(k)) end
        end
        if seek~=0 then phase=ease(t,30,68)-ease(t,74,89) end
    end
    if not paused then
        t=(t+dt)%90
        phase=ease(t,30,68)-ease(t,74,89)
    end
    if not free then shot(t) elseif help then panel(ms) end
    cam:set_position(vec3(x,y,z))
    cam:look_at(vec3(x+sin(yaw)*cos(pitch),y+sin(pitch),z-cos(yaw)*cos(pitch)))
    cam:set_fov(lens)
    animate()
    if frame==20 then print("[Eclipse] Ready: "..#cues.." pieces") end
end,"play")
