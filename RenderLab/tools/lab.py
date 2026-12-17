"""Meridian Observatory scene authoring in PE's column-major scene format."""
from math import atan2, cos, hypot, radians, sin


def _aim(direction):
    x, y, z = direction
    if not (x or y or z):
        raise ValueError("Zero viewing direction")

    return [-atan2(y, hypot(x, z)), atan2(x, z), 0]


def _matrix(pos, angles=(0, 0, 0), scale=(1, 1, 1)):
    # GLM quat(euler): local X, then Y, then Z. Scale the columns before translation.
    cx, cy, cz = map(cos, angles)
    sx, sy, sz = map(sin, angles)
    columns = [
        (cy * cz, cy * sz, -sy),
        (sx * sy * cz - cx * sz, sx * sy * sz + cx * cz, sx * cy),
        (cx * sy * cz + sx * sz, cx * sy * sz - sx * cz, cx * cy),
    ]
    matrix = []
    for axis, column in enumerate(columns):
        matrix.extend(round(scale[axis] * v, 10) for v in column)
        matrix.append(0)

    return matrix + [*pos, 1]


class Scene:
    def __init__(self, code, title, *, eye=(0, 3, 12), target=(0, 1.5, 0), fov=1.25, settings=None):
        self.code = code
        self.title = title
        self.script = ""
        self.guide = ""
        self.nodes = []
        self.meshes = []
        self.sources = []
        # PE retains omitted pipeline values across scene loads. Reset the lab controls before overrides.
        self.settings = dict(
            render_scale=1., frustum_culling=True, occlusion_culling=False, occlusion_culling_bias=.002,
            lod_enabled=True, forward_plus=True, randomize_lights=False,
            freeze_frustum_culling=False, draw_aabbs=False, draw_grid=False, selection_outline=False,
            shadow_map_size=2048, num_cascades=4, shadow_distance=250., shadow_cascade_lambda=.85,
            shadow_normal_bias=1.5, shadow_fade_fraction=.15, shadow_filter_radius=.75,
            render_mode=0, hdr=True, tonemapping=True, shadows=True, linear_color=False, openpbr=False,
            bloom=False, taa=False, fxaa=False, cas_sharpening=False, ssao=False, gtao=False, ssr=False,
            global_illumination=False, fog=False, motion_blur=False, dof=False,
        )
        self.settings.update(settings or {})

        angles = _aim([t - e for t, e in zip(target, eye)])
        self.camera = dict(name="Observer", position=list(eye), node_index=0, projection="perspective",
                           fovx=fov, near_plane=.1, far_plane=1600., speed=5., euler=angles)
        self.node("Observer", flags=8, camera=self.camera, local_matrix=_matrix(eye, angles))
        self.node("Scene Settings", flags=16384)

    def node(self, name, pos=(0, 0, 0), *, flags=0, **extra):
        node = dict(name=name, parent=-1, component_flags=flags, local_matrix=_matrix(pos))
        node.update(extra)
        self.nodes.append(node)
        return node

    def _shape(self, kind, params, name, pos, size, color, *, rotation=(0, 0, 0), metal=0, rough=.55,
               emission=(0, 0, 0), alpha=1, render_type=1, double_sided=False):
        # SceneSerializer::ClaimMesh clones material state on repeated source references.
        source = dict(primitive_type=kind, primitive_params=list(params))
        if source not in self.sources:
            self.sources.append(source)

        factors = [
            [*color, alpha, *emission, 0, metal, rough, .5, 1, 0, 1, 0, 0],
            [0, 0, 1.5, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        ]
        if any(len(row) != 16 for row in factors):
            raise ValueError(f"{name}: expected RGB triples")

        self.meshes.append(dict(source=self.sources.index(source), source_mesh=0, render_type=render_type,
                                double_sided=double_sided, material_factors=factors))
        matrix = _matrix(pos, tuple(map(radians, rotation)), size)
        return self.node(name, local_matrix=matrix, mesh_refs=[len(self.meshes) - 1])

    def box(self, name, pos, size, color, **options):
        return self._shape("cube", (1,), name, pos, size, color, **options)

    def sphere(self, name, pos, radius, color, **options):
        return self._shape("uv_sphere", (1, 48, 32), name, pos, (radius,) * 3, color, **options)

    def torus(self, name, pos, major, minor, color, **options):
        return self._shape("torus", (major, minor, 64, 16), name, pos, (1,) * 3, color, **options)

    def sun(self, direction=(.35, -1, -.4), color=(1, .91, .79), power=4):
        # PE cameras look along local +Z, lights along local -Z.
        angles = _aim([-v for v in direction])
        light = dict(type="directional", color=[*color, power])
        count = sum(n.get("light", {}).get("type") == "directional" for n in self.nodes)
        return self.node(f"Sun {count + 1}", flags=2, light=light, local_matrix=_matrix((0, 20, 0), angles))

    def point(self, name, pos, color, power, radius):
        light = dict(type="point", color=[*color, power], radius=radius)
        return self.node(name, pos, flags=2, light=light)

    def document(self):
        names = set()
        for node in self.nodes:
            name = node["name"]
            if not name.strip() or not name.isascii() or name in names:
                raise ValueError(f"{self.code}: duplicate or invalid node name {name!r}")
            names.add(name)

        doc = dict(nodes=self.nodes, sources=self.sources, meshes=self.meshes, lights=[],
                   active_camera=0, cameras=[self.camera], settings=self.settings)
        if self.script:
            doc["scene_scripts"] = dict(on_play=[f"Assets/Scripts/{self.code}.lua"])
        return doc
