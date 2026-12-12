"""Launch NeonMetropolis in PhasmaPlayer (Vulkan and/or DX12), capture all 5 views,
measure HLOD ON vs OFF + streaming performance, and inspect PhasmaEngine.log."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
ENGINE_RELEASE = Path(r"C:\Users\Christos\repos\PhasmaEngine\build-ninja-physics\Release")
CAPTURES_DIR = PROJECT_DIR / "captures"


def mcp_call(url: str, tool: str, arguments: dict, req_id: int = 1, timeout: float = 30.0) -> dict:
    payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    parsed = json.loads(raw)
    if "error" in parsed:
        raise RuntimeError(f"MCP error: {parsed['error']}")
    return parsed.get("result", {})


def extract_text(result: dict) -> str:
    content = result.get("content", [])
    parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
    return "\n".join(parts)


def stage_runtime(api: str, mcp_port: int) -> Path:
    runtime = Path(os.environ["LOCALAPPDATA"]) / "PhasmaGames" / f"NeonMetropolis_{api}"
    runtime.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE_RELEASE / "PhasmaPlayer.exe", runtime / "PhasmaPlayer.exe")
    for dll in ENGINE_RELEASE.glob("*.dll"):
        if "_live_" not in dll.name:
            shutil.copy2(dll, runtime / dll.name)
    for folder in ("RuntimeAssets", "MaterialX"):
        src = ENGINE_RELEASE / folder
        dst = runtime / folder
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)

    agent_dir = PROJECT_DIR / "Assets" / "Agent"
    agent_dir.mkdir(parents=True, exist_ok=True)
    (agent_dir / "agent_config.json").write_text(
        json.dumps({"mcp": True, "mcp_port": mcp_port}, indent=2),
        encoding="utf-8",
    )

    settings = {
        "project_path": str(PROJECT_DIR / "Assets").replace("\\", "/"),
        "project_manifest": "",
        "startup_scene": "Scenes/metropolis.pescene",
        "graphics_api": api,
        "live_profiler": False,
        "background_fps_cap": False,
    }
    (runtime / "phasma_settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    log_path = runtime / "PhasmaEngine.log"
    if log_path.exists():
        log_path.unlink()
    return runtime


def wait_for_mcp(url: str, proc: subprocess.Popen, timeout: float = 120.0) -> None:
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"PhasmaPlayer exited early with code {proc.returncode}")
        try:
            res = mcp_call(url, "execute_lua", {"code": "return 'ready'"}, timeout=5.0)
            if "ready" in extract_text(res):
                return
        except Exception as exc:
            last_err = exc
        time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for MCP at {url}: {last_err}")


def eval_lua(url: str, code: str) -> str:
    res = mcp_call(url, "execute_lua", {"code": code})
    if res.get("isError"):
        raise RuntimeError(f"Lua error: {extract_text(res)}")
    return extract_text(res).strip()


def take_shot(url: str, dest: Path) -> None:
    res = mcp_call(url, "take_screenshot", {})
    txt = extract_text(res)
    info = json.loads(txt)
    src = Path(info["path"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def sample_metrics(url: str, samples: int = 5, interval: float = 0.5) -> dict:
    fps_list = []
    ms_list = []
    last_stats = {}
    for _ in range(samples):
        time.sleep(interval)
        raw = eval_lua(
            url,
            """
            local m = engine.get_metrics()
            local s = _G.city_get_stats and _G.city_get_stats() or {}
            local f = instance_field.stats()
            return string.format(
                '{"fps":%.2f,"cpu_ms":%.3f,"gpu_ms":%.3f,"vram_mb":%.1f,"archetypes":%d,"cells":%d,"instances":%d,"vis_cells":%d,"vis_draws":%d,"vis_inst":%d,"vis_tris":%d,"gpu_bytes":%d,"streamed":%d,"lights":%d}',
                m.fps or 0, m.cpu_ms or 0, m.gpu_ms or 0, (m.vram_used_mb or m.vram_mb or 0),
                f.archetypes or 0, f.cells or 0, f.instances or 0,
                f.visible_cells or 0, f.visible_draws or 0, f.visible_instances or 0,
                f.visible_tris or 0, f.gpu_bytes or 0,
                (s.streamed_cells or 0), (s.active_lights or 0)
            )
            """,
        )
        # execute_lua may wrap return value in JSON or plain text
        try:
            outer = json.loads(raw)
            if isinstance(outer, dict) and "output" in outer:
                txt = outer["output"]
                s = txt.find("{")
                e = txt.rfind("}")
                d = json.loads(txt[s : e + 1])
            elif isinstance(outer, dict) and "result" in outer:
                d = json.loads(outer["result"]) if isinstance(outer["result"], str) else outer["result"]
            else:
                d = outer
        except Exception:
            start = raw.find("{")
            end = raw.rfind("}")
            d = json.loads(raw[start : end + 1])
        fps_list.append(d["fps"])
        ms_list.append(d["gpu_ms"] if d["gpu_ms"] > 0 else (1000.0 / max(d["fps"], 0.01)))
        last_stats = d
    fps_list.sort()
    ms_list.sort()
    last_stats["median_fps"] = fps_list[len(fps_list) // 2]
    last_stats["median_ms"] = ms_list[len(ms_list) // 2]
    return last_stats


def run_api(api: str, mcp_port: int) -> dict:
    print(f"\n=== Testing NeonMetropolis on {api.upper()} ===")
    runtime = stage_runtime(api, mcp_port)
    url = f"http://127.0.0.1:{mcp_port}/mcp"
    stdout_f = open(runtime / "stdout.log", "w", encoding="utf-8")
    stderr_f = open(runtime / "stderr.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [str(runtime / "PhasmaPlayer.exe"), "--api", api],
        cwd=str(runtime),
        stdout=stdout_f,
        stderr=stderr_f,
    )
    report = {"api": api, "views": {}, "hlod_compare": {}, "warnings": [], "errors": []}
    try:
        wait_for_mcp(url, proc)
        print(f"[{api}] MCP connected.")
        # Give scene a moment to finish async hero model load and initial frames
        time.sleep(2.5)
        eval_lua(url, "engine.set_background_fps_cap(false)")
        eval_lua(url, "if rhi and rhi.change_present_mode then rhi.change_present_mode('immediate') end")
        time.sleep(1.0)

        # Hide HUD for clean captures or keep on? Let's capture clean views 1..5, plus view1_hud!
        view_names = {
            1: "view1_street_canyon",
            2: "view2_central_plaza",
            3: "view3_rooftop_dusk",
            4: "view4_aerial_skyline",
            5: "view5_window_detail_aa",
        }
        out_dir = CAPTURES_DIR / api
        out_dir.mkdir(parents=True, exist_ok=True)

        for idx, slug in view_names.items():
            eval_lua(url, f"_G.city_set_view({idx})")
            time.sleep(1.2)  # let TAA settle and streamer finish
            stats = sample_metrics(url, samples=5, interval=0.35)
            shot_path = out_dir / f"{slug}.png"
            take_shot(url, shot_path)
            report["views"][slug] = stats
            print(
                f"[{api}] View {idx} ({slug}): {stats['median_fps']:.1f} FPS "
                f"| vis_draws={stats['vis_draws']} vis_inst={stats['vis_inst']} "
                f"vis_tris={stats['vis_tris']} total_inst={stats['instances']}"
            )

        # HLOD ON vs OFF on Aerial Skyline (View 4)
        eval_lua(url, "_G.city_set_view(4)")
        eval_lua(url, "_G.city_toggle_hlod(true)")
        time.sleep(1.0)
        hlod_on = sample_metrics(url, samples=5, interval=0.4)
        eval_lua(url, "_G.city_toggle_hlod(false)")
        time.sleep(1.0)
        hlod_off = sample_metrics(url, samples=5, interval=0.4)
        take_shot(url, out_dir / "view4_aerial_no_hlod.png")
        eval_lua(url, "_G.city_toggle_hlod(true)")
        report["hlod_compare"] = {"hlod_on": hlod_on, "hlod_off": hlod_off}
        print(
            f"[{api}] Aerial HLOD ON:  {hlod_on['median_fps']:.1f} FPS, draws={hlod_on['vis_draws']}, tris={hlod_on['vis_tris']}\n"
            f"[{api}] Aerial HLOD OFF: {hlod_off['median_fps']:.1f} FPS, draws={hlod_off['vis_draws']}, tris={hlod_off['vis_tris']}"
        )
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        stdout_f.close()
        stderr_f.close()

        log_path = runtime / "PhasmaEngine.log"
        if log_path.exists():
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            (CAPTURES_DIR / f"log_{api}.txt").write_text(log_text, encoding="utf-8")
            for line in log_text.splitlines():
                low = line.lower()
                if "[warn" in low or "warning" in low:
                    report["warnings"].append(line)
                if "[err" in low or "error" in low or "vuid-" in low or "d3d12 error" in low:
                    report["errors"].append(line)
            print(f"[{api}] Log: {len(report['warnings'])} warnings, {len(report['errors'])} errors.")
            for w in report["warnings"][:10]:
                print("  WARN:", w)
            for e in report["errors"][:10]:
                print("  ERR: ", e)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apis", nargs="+", default=["vulkan", "dx12"])
    parser.add_argument("--port", type=int, default=8889)
    args = parser.parse_args()

    CAPTURES_DIR.mkdir(parents=True, exist_ok=True)
    results = {}
    for i, api in enumerate(args.apis):
        results[api] = run_api(api, args.port + i)

    out_json = CAPTURES_DIR / "benchmark_results.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved benchmark results to {out_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
