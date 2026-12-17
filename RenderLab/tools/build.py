"""Run python -B tools/build.py [R01 R02 ...]. Full builds also refresh SCENES.md."""
import argparse
import json
from importlib import import_module
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("temporal", "lighting", "rays", "color", "layers", "visibility", "materials", "tools_view", "combined", "cedar")
# Stable tracker order, not scheduling order.
PASSES = """
Culling Shadow CullPhase1 Depth DepthPyramid OcclusionCulling DepthLate GBufferOpaque VoxelHiZ
SSAO GTAO ForwardPlusLightCulling LightOpaque GlobalIllumination GBufferTransparent LightTransparent
Lines RayTracing RTDepthResolve ParticleCompute Particle SSR FXAA Aabbs TAA Sharpen Upsample Tonemap
ColorGrading BloomBF BloomH BloomV DOF MotionBlur Grid SelectionOutline ScreenProbes Reflections
VisibilityDebug MaterialThin MaterialShade OpenPBRSkinning OpenPBRForward ProbeGizmos ClusterVisResolve
VirtualShadowMap BloomDown2 BloomDown3 BloomDown4
""".split()
CODES = {"All": "Combined showcase", "Sky": "Atmosphere", "Cedar": "Forest retreat"}
CODES.update({f"R{i:02}": name for i, name in enumerate(PASSES, 1)})


def collect(codes):
    scenes = {}
    for module in MODULES:
        if module == "cedar" and "Cedar" not in codes:
            continue

        for scene in import_module(module).scenes():
            if scene.code not in CODES or scene.code in scenes:
                raise ValueError(f"{module}: unexpected or duplicate code {scene.code}")
            scenes[scene.code] = scene

    missing = codes - scenes.keys()
    if missing:
        raise ValueError(f"Missing scenes: {sorted(missing)}")
    return [scenes[code] for code in CODES if code in codes]


def outputs(scenes, full):
    files = {}
    guide = ["# Meridian Observatory: scene guide"]
    for scene in scenes:
        code = scene.code
        if not scene.title.strip() or not scene.guide.strip() or len(scene.nodes) <= 2:
            raise ValueError(f"{code}: missing title, guide or scene content")

        doc = scene.document()
        data = json.dumps(doc, allow_nan=False, separators=(",", ":"))
        files[f"Assets/Scenes/{code}.pescene"] = data + "\n"
        if scene.script:
            if not scene.script.strip():
                raise ValueError(f"{code}: empty script")
            files[doc["scene_scripts"]["on_play"][0]] = scene.script.rstrip() + "\n"

        mode = "Play" if scene.script else "Static"
        guide.extend([f"## {code} — {CODES[code]}: {scene.title.strip()}",
                      f"[{code}.pescene](Assets/Scenes/{code}.pescene) · {mode}", scene.guide.strip()])

    if full:
        files["SCENES.md"] = "\n\n".join(guide) + "\n"
    return files


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(text.encode("utf-8"))
    Path(temp.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("codes", nargs="*", metavar="CODE")
    parser.add_argument("--check", action="store_true", help="Verify generated files without writing")
    args = parser.parse_args()
    requested = args.codes or CODES
    codes = set(requested)
    if len(codes) != len(requested) or codes.difference(CODES):
        parser.error("Use distinct codes R01 through R49, Sky, All or Cedar")

    files = outputs(collect(codes), codes == set(CODES))
    if args.check:
        stale = [name for name, data in files.items()
                 if not (ROOT / name).is_file() or (ROOT / name).read_bytes().replace(b"\r\n", b"\n") != data.encode("utf-8")]
        if stale:
            parser.error("Missing or stale: " + ", ".join(stale))
        print(f"Checked {len(codes)} scenes, {len(files)} files")
        return

    for relative, text in files.items():
        write(ROOT / relative, text)
    print(f"Built {len(codes)} scenes, {len(files)} files")


if __name__ == "__main__":
    main()
