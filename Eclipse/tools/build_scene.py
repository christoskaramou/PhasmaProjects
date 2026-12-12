"""Merge cooked observatory pieces into the PE scene and its Lua cue sheet."""
import json
from pathlib import Path

tools = Path(__file__).resolve().parent
assets = tools.parent / "Assets"
nodes, sources, meshes, cues = [], [], [], []
names = set()


def node(name, flags=0, pos=(0, 0, 0), **extras):
    if name in names:
        raise ValueError(f"duplicate node {name}")
    names.add(name)
    nodes.append(dict(name=name, parent=-1, component_flags=flags,
                      local_matrix=[1,0,0,0, 0,1,0,0, 0,0,1,0, *pos,1], **extras))


camera = dict(projection="perspective", fovx=1.45, near_plane=.1,
              far_plane=1600., speed=5., euler=[0., 3.141593, 0.])
start = [0., 2., 49.]
node("Observer", 8, start, camera=camera)
node("Scene Settings", 16384)
node("Helios", 2, (0,20,-50), light=dict(type="directional", color=[1,.76,.46,5.]))
# Local -Z follows incoming sunlight; tilt 20.56 degrees below horizontal.
nodes[-1]["local_matrix"][:12] = [-1,0,0,0, 0,.93633,.35112,0, 0,.35112,-.93633,0]
for name, pos, color, radius in [
    ("Heart", (0,10,5), [1,.48,.12,1], 23),
    ("Threshold", (0,5,34), [1,.56,.2,9], 13),
    ("Vigil", (0,4,46), [1,.62,.27,7], 10),
    ("Lunar fill", (-9,15,12), [.34,.57,1,4], 32),
    ("Rim", (12,18,-6), [1,.68,.34,3], 32)]:
    node(name, 2, pos, light=dict(type="point", color=color, radius=radius))


def lua(value):
    if isinstance(value, list):
        return "{" + ",".join(map(lua, value)) + "}"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


for part in ("portico", "orrery", "horizon"):
    path = tools / (part + ".json")
    for p in json.loads(path.read_text(encoding="utf-8-sig")):
        i = len(meshes)
        pos = p.get("pos", [0,0,0])
        node(p["name"], pos=pos, mesh_refs=[i])
        sources.append(dict(path="../Objects/" + p["mesh"]))
        meshes.append(dict(source=i, source_mesh=0))
        # Preserve the dome's UV seam and curvature at the far plane.
        if p["name"] == "Horizon_Air":
            meshes[-1]["lod_enabled"] = False
        cues.append(lua([p["name"], p.get("motion","static"), p.get("index",0), pos,
                         p.get("color",[.7,.5,.3]), p.get("metal",0), p.get("rough",.55),
                         p.get("emission",[0,0,0]), p.get("texture","") or ""]))

scene = dict(nodes=nodes, sources=sources, meshes=meshes, lights=[], active_camera=0,
             cameras=[dict(camera, name="Observer", position=start, node_index=0)],
             scene_scripts=dict(on_play=["Assets/Scripts/eclipse.lua"]),
             settings=dict(hdr=True, taa=True, fxaa=True, cas_sharpening=True, cas_sharpness=.25,
                           bloom=True, bloom_strength=.65, bloom_range=1.6,
                           tonemapping=True, shadows=True, shadow_distance=95.,
                           gtao=True, ssao=False, ssr=True, global_illumination=False,
                           fog=False, motion_blur=False))
(assets / "Scenes/main.pescene").write_text(json.dumps(scene, indent=1), encoding="utf8")
(assets / "Scripts/cues.lua").write_text("return {\n" + ",\n".join(cues) + "\n}\n", encoding="utf8")
print(len(cues), "pieces")
