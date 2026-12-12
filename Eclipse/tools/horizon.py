"""Run python Eclipse/tools/horizon.py [PhasmaCook.exe]. Requires numpy, scipy, Pillow."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from numpy import sin, cos, pi, exp
from scipy.ndimage import map_coordinates
from PIL import Image

here = Path(__file__).resolve().parent
objects = here.parent / "Assets/Objects/horizon"
rng = np.random.default_rng(318)
nodes = []
batch = []
black = [0, 0, 0]
sun = [0, 199.5, -500]


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def grid(p, reverse=False):
    # Independent grids may be stacked on the leading axis.
    i = np.arange(p.size // 3).reshape(p.shape[:-1])[..., :-1, :-1].ravel()
    w = p.shape[-2]
    faces = i[:, None] + [0, 1, w, w, 1, w+1]
    faces = faces.reshape(-1, 3)
    return p.reshape(-1, 3), faces[:, ::-1] if reverse else faces


def mesh(name, v, f, color=black, emission=black, motion="static", pos=None, normal=None, uv=None):
    a, b, c = v[f].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    good = np.linalg.norm(cross, axis=1) > 1e-6
    f = f[good]
    if normal is None:
        normal = np.zeros_like(v)
        for corner in f.T:
            np.add.at(normal, corner, cross[good])
    idx, faces = np.unique(f.ravel(), return_inverse=True)
    n = unit(normal[idx])
    assert len(f) and np.all(np.linalg.norm(n, axis=1) > .99)
    src = tmp / (name + ".obj")
    with src.open("w") as out:
        out.write("o horizon\n")
        if uv is None:
            out.write("vt 0 0\n")
        else:
            np.savetxt(out, uv[idx], "vt %.7f %.7f")
        np.savetxt(out, v[idx], "v %.6f %.6f %.6f")
        np.savetxt(out, n, "vn %.6f %.6f %.6f")
        corner = "%d/1/%d" if uv is None else "%d/%d/%d"
        np.savetxt(out, np.repeat(faces.reshape(-1, 3)+1, corner.count("%d"), axis=1),
                   "f " + " ".join([corner]*3))
    dst = objects / (name + ".pemesh")
    batch.append(f"{src}\t{dst}\n")
    node = dict(name="Horizon_"+name, mesh="horizon/"+dst.name, color=color,
                rough=.98, emission=emission, motion=motion)
    if pos is not None:
        node["pos"] = pos
    nodes.append(node)
    return len(f)


def noise(x, z, scale):
    return map_coordinates(rng.normal(size=(256, 256)), [x/scale, z/scale],
                           order=3, mode="grid-wrap")


def polar(lo, hi, rows, cols):
    r = np.linspace(lo, hi, rows)[:, None]
    a = np.linspace(-pi, pi, cols+1)
    return r*sin(a), -r*cos(a), r, a


def terrain():
    # Creased ridges, snow accumulating only on cold, less steep faces.
    for layer, radius in enumerate([150, 305, 550]):
        x, z, r, a = polar(.66*radius, 1.36*radius, 76, 720)
        ridges = sum((.6-abs(noise(x, z, radius*s)))*s**.82
                     for s in [.19, .09, .044, .021, .01, .005])
        envelope = np.maximum(0, 1-abs(r/radius-1)*3)
        height = (.27+.04*layer + ridges*.83) * envelope
        ceiling = .184+.4*np.minimum(1, abs(a))**2
        y = radius*np.minimum(height, ceiling-.14*abs(ridges))-42
        assert np.all(y[abs(x)<.16*(-z)] < .25*(-z[abs(x)<.16*(-z)]))
        v, f = grid(xyz(x,y,z))
        u,b,c = v[f].transpose(1,0,2)
        n = unit(np.cross(b-u,c-u))
        assert np.mean(n[:,1]) > 0
        snow = (n[:,1] > .48) & (u[:,1] > radius*(.05+.03*sin(u[:,0]*.15)))
        haze = np.array([.054,.07,.106]) * [1,2.1,3.8][layer]
        for cap in [False, True]:
            color = np.array([.64,.67,.71] if cap else [.14,.15,.19])*(1-.23*layer)
            mesh(("Firn" if cap else "Slate")+str(layer), v, f[snow==cap],
                 color.tolist(), haze.tolist(), "sky")

    x,z,r,a = polar(.5, 930, 184, 768)
    r = .5 + 929.5*((r-.5)/929.5)**1.85
    x,z = r*sin(a), -r*cos(a)
    y = -29 + 4*noise(x,z,36)
    for s in [15,7,3,1.5]:
        y += s**.68 * (.53-abs(noise(x,z,s)+.12*y+3.5))
    y = np.minimum(y,-12)
    mesh("CloudSea", *grid(xyz(x,y,z)), [.36,.32,.31], [.33,.32,.39], "sky")


def cataracts():
    t = np.linspace(0,1,55)[:,None]
    a = np.linspace(-pi,pi,160)
    cliffs, jets = [], []
    for x,z,h,r in [(-67,-81,23,20),(91,-124,34,26),(-126,38,33,23),(74,62,18,16)]:
        bank = 1-exp(-(a/.38)**2)
        ridge = .23*sin(5*a+2*t)+.13*sin(9*a-2*t)+.06*sin(31*a+t)
        radius = r*(1+bank*(ridge+.8*(1-t)**2)+.025*sin(22*a+32*t))
        radius *= np.minimum(1, (1-t)*14)
        y = np.minimum(h,-44+t*(h+51)) + bank*(.24+.4*sin(3*a)+.13*sin(11*a))*radius
        cliffs.append(xyz(x+radius*sin(a),y,z+radius*cos(a)))
        for j in range(24):
            u = np.linspace(-1,1,4)
            offset = rng.uniform(-.32,.32)
            dx = r*offset + u*rng.uniform(.09,.55)*(1+t)+.22*t*sin(13*t+j)
            jets.append(xyz(x+dx, h+.25-(h+39)*t*t, z+r*(.87+.51*t)+.4*sin(j)))
    mesh("Basalt", *grid(np.array(cliffs)), [.23,.21,.23], [.098,.117,.17],"sky")
    mesh("Falls", *grid(np.array(jets),True), [.12,.16,.23], [.29,.35,.46],"waterfall")


def atmosphere():
    # Continuous scattering ramp on the distant dome. UV seam is behind the hall.
    lon = np.linspace(-pi,pi,193)
    lat = np.linspace(-pi/2,pi/2,97)[:,None]
    p = 1160*xyz(sin(lon)*cos(lat),sin(lat),-cos(lon)*cos(lat))
    uv = np.stack(np.broadcast_arrays(lon/(2*pi)+.5,lat/pi+.5),axis=-1)
    mesh("Air",*grid(p),black,[2.8,2.1,1.8],"sky",normal=-p.reshape(-1,3),uv=uv.reshape(-1,2))
    nodes[-1]["texture"] = "horizon/air.png"
    lon = np.linspace(-pi,pi,3072,dtype=np.float32)[None,:]
    lat = np.linspace(pi/2,-pi/2,1536,dtype=np.float32)[:,None]
    height = np.maximum(0,lat)
    angle = np.arccos(np.clip(sin(lat)*.351123+cos(lat)*cos(lon)*.936329,-1,1))
    halo = exp(-angle*5.4)
    # Wind-stretched high cirrus, independent of the cloud sea geometry below.
    x,y = np.broadcast_arrays(lon,lat*4+.24*sin(4*lon))
    mist = sum(noise(x,y,s)*s**.42 for s in [.29,.13,.06,.025,.01])
    cirrus = np.maximum(0,mist-.35)**1.5 * exp(-((lat-.37)/.3)**2) * cos(lon*.5)**2
    light = (np.array([.04,.105,.27])+exp(-height*4.2)[...,None]*[1.23,.54,.15]
             +halo[...,None]*[3.6,1.9,.55]+cirrus[...,None]*[.28,.17,.1])
    path = here.parent/"Assets/Textures/horizon/air.png"
    path.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(np.uint8(255*np.clip(light/[2.8,2.1,1.8],0,1)**(1/2.2))).save(path)


def heavens():
    atmosphere()

    a = rng.uniform(-pi,pi,(1700,1,1))
    y = rng.uniform(.04,.999,(len(a),1,1))
    d = xyz(sin(a)*np.sqrt(1-y*y),y,-cos(a)*np.sqrt(1-y*y))
    right = xyz(cos(a),0,sin(a))
    size = rng.uniform(.22,1,(len(a),1,1))**2
    centers = 1020*d.reshape(-1,1,1,3)
    dx = right.reshape(-1,1,1,3)*np.array([-1,1]).reshape(1,1,2,1)
    dy = np.cross(right,d).reshape(-1,1,1,3)*np.array([-1,1]).reshape(1,2,1,1)
    stars = centers + size.reshape(-1,1,1,1)*(dx+dy)
    assert stars.shape == (1700,2,2,3)
    mesh("Stars",*grid(stars),black,[2.8,3.4,5],"glow")

    lat = np.linspace(-pi/2,pi/2,97)[:,None]
    a = np.linspace(0,2*pi,257)
    ball = xyz(sin(a)*cos(lat),sin(lat),cos(a)*cos(lat))
    mesh("Helios",*grid(ball*61),black,[16,8.2,2.7],"sun",sun)
    # Move along the hero ray, not just Z. Separate the solids in depth.
    moon = (np.array(sun)*.76 + np.array([0,3,24])*.24).tolist()
    mesh("Selene",*grid(ball*45.4),black,black,"moon",moon)

    # Streamers bend into paired magnetic lobes; surface normal faces hero.
    t = np.linspace(0,1,18)[None,:,None]
    side = np.array([-1,1])
    angle = rng.uniform(0,2*pi,(1400,1,1))
    for k in range(2):
        length = rng.exponential(6+9*k,angle.shape).clip(2,54)*(1+.45*cos(2*angle))
        r = 60+t*length
        a = angle+.0025*side*(1-.92*t)+.09*t*sin(6*angle+2*t)
        depth = -3-9*t*t
        p = xyz(r*cos(a),r*sin(a)*.936329-depth*.351123,r*sin(a)*.351123+depth*.936329)
        mesh("Plumes"+str(k), *grid(p, True), black,
             [8,4.6,1.8] if not k else [1.9,1.3,.77],"corona",sun)


if __name__ == "__main__":
    cook = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else (
        here.parents[2]/"PhasmaEngine/build-ninja-physics/Release/PhasmaCook.exe")
    objects.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as path:
        tmp = Path(path)
        terrain()
        cataracts()
        heavens()
        manifest = tmp/"batch.txt"
        manifest.write_text("".join(batch), encoding="utf8")
        run = subprocess.run([cook,"--batch",manifest],cwd=cook.parent,capture_output=True,text=True)
        log = run.stdout+run.stderr
        print("\n".join(l for l in log.splitlines() if any(
            key in l.lower() for key in ["warn","error","fail","batch done"])))
        if run.returncode or f"{len(batch)} ok" not in log:
            raise SystemExit(log[-1200:])
        assert all((objects/Path(n["mesh"]).name).stat().st_size>100 for n in nodes)
        (here/"horizon.json").write_text(json.dumps(nodes,indent=2))
