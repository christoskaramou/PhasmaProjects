#!/usr/bin/env python3
"""Procedural architectural asset pipeline for NeonMetropolis.

Generates:
  1. 12 seamless 1024x1024 PBR trim-sheet PNGs in Assets/Textures/City/
  2. 19 clean architectural .obj meshes in Assets/Models/Source/
  3. Assets/city_manifest.json

Optionally cooks all 18 instanced meshes via `PhasmaCook --batch` and
`hero_prism_monument` via `PhasmaCook ... --clusters` into Assets/Models/City/.

Usage:
  python tools/build_city_kit.py [--cook] [--cook-exe PATH]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "Assets"
SOURCE_DIR = ASSETS_DIR / "Models" / "Source"
CITY_DIR = ASSETS_DIR / "Models" / "City"
TEX_DIR = ASSETS_DIR / "Textures" / "City"
MANIFEST_PATH = ASSETS_DIR / "city_manifest.json"
DEFAULT_COOK_EXE = Path(r"C:\Users\Christos\repos\PhasmaEngine\build-ninja-physics\Release\PhasmaCook.exe")

TEX_SIZE = 1024


# ---------------------------------------------------------------------------
# Texture Helpers (Seamless Periodic Noise, Anti-Aliased Trim Sheets, Normal)
# ---------------------------------------------------------------------------

def _periodic_value_noise(size: int, grid: int, seed: int) -> np.ndarray:
    """Bilinearly interpolated seamless periodic 2D value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    base = rng.random((grid, grid), dtype=np.float32)
    coords = np.linspace(0.0, grid, size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % grid
    x1 = (x0 + 1) % grid
    fx = coords - np.floor(coords)
    # Quintic smoothstep for zero-derivative seams
    sx = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    sx2d = sx[None, :]
    sy2d = sx[:, None]
    v00 = base[x0[:, None], x0[None, :]]
    v10 = base[x0[:, None], x1[None, :]]
    v01 = base[x1[:, None], x0[None, :]]
    v11 = base[x1[:, None], x1[None, :]]
    top = v00 * (1.0 - sx2d) + v10 * sx2d
    bot = v01 * (1.0 - sx2d) + v11 * sx2d
    return top * (1.0 - sy2d) + bot * sy2d


def periodic_fbm(size: int, octaves: Sequence[tuple[int, float]], seed: int) -> np.ndarray:
    """Multi-octave seamless periodic fBm normalized to [0, 1]."""
    acc = np.zeros((size, size), dtype=np.float32)
    weight_sum = 0.0
    for idx, (grid, w) in enumerate(octaves):
        acc += w * _periodic_value_noise(size, grid, seed + idx * 97)
        weight_sum += w
    return np.clip(acc / max(weight_sum, 1e-6), 0.0, 1.0)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def height_to_normal_png(height: np.ndarray, strength: float) -> np.ndarray:
    """Convert a periodic heightmap [0, 1] to tangent-space RGB uint8 normal map.

    Matches PhasmaEngine's Assimp (aiProcess_FlipUVs) + GBufferPS.hlsl TBN:
    B = dP/dv_vulkan points +y_img (down), so nx = -dh/dx_img, ny = -dh/dy_img.
    """
    h = height.astype(np.float32)
    dh_dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * (0.5 * strength)
    dh_dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * (0.5 * strength)
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)


def save_rgb_png(path: Path, arr: np.ndarray) -> None:
    arr_u8 = np.clip(np.round(arr), 0, 255).astype(np.uint8) if arr.dtype != np.uint8 else arr
    Image.fromarray(arr_u8, mode="RGB").save(path, format="PNG", optimize=True)


def save_pbr_set(name: str, albedo: np.ndarray, height: np.ndarray, roughness: np.ndarray, metallic: np.ndarray, normal_strength: float) -> None:
    """Write <name>_albedo.png, <name>_normal.png, <name>_mr.png (glTF: G=roughness, B=metallic)."""
    albedo_u8 = np.clip(np.round(albedo * 255.0), 0, 255).astype(np.uint8)
    normal_u8 = height_to_normal_png(height, normal_strength)
    ao_hint = np.clip(0.82 + 0.18 * height, 0.0, 1.0)  # subtle crevice occlusion in R channel
    ao_b, r_b, m_b = np.broadcast_arrays(ao_hint, np.clip(roughness, 0.0, 1.0), np.clip(metallic, 0.0, 1.0))
    mr = np.stack([ao_b, r_b, m_b], axis=-1)
    mr_u8 = np.clip(np.round(mr * 255.0), 0, 255).astype(np.uint8)
    save_rgb_png(TEX_DIR / f"{name}_albedo.png", albedo_u8)
    save_rgb_png(TEX_DIR / f"{name}_normal.png", normal_u8)
    save_rgb_png(TEX_DIR / f"{name}_mr.png", mr_u8)


def generate_textures() -> None:
    """Generate all 12 seamless 1024x1024 PBR trim-sheet PNGs."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    n = TEX_SIZE
    u = np.linspace(0.0, 1.0, n, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, n, endpoint=False, dtype=np.float32)[:, None]
    px = 1.0 / n

    # 1. FACADE: architectural precast limestone/concrete panels, floor bands, pilasters
    grain = periodic_fbm(n, [(8, 0.45), (24, 0.30), (64, 0.15), (192, 0.10)], seed=101)
    speck = periodic_fbm(n, [(128, 0.6), (384, 0.4)], seed=102)
    cols, rows = 4.0, 3.0  # 4 bays horizontally x 3 floor bands vertically (3m x 4m per 12m tile)
    fu = (u * cols) % 1.0
    fv = (v * rows) % 1.0
    du_edge = np.minimum(fu, 1.0 - fu)
    dv_edge = np.minimum(fv, 1.0 - fv)

    # Anti-aliased panel joints and horizontal spandrel floor bands
    joint_u = smoothstep(0.012, 0.026, du_edge)
    joint_v = smoothstep(0.014, 0.030, dv_edge)
    panel_mask = joint_u * joint_v

    # Subtle vertical pilaster fluting along left/right of each bay + spandrel band at floor line
    pilaster = 1.0 - smoothstep(0.025, 0.095, du_edge)
    spandrel = 1.0 - smoothstep(0.030, 0.160, dv_edge)
    reveal_line = smoothstep(0.155, 0.175, dv_edge) * (1.0 - smoothstep(0.175, 0.195, dv_edge))

    # Per-panel subtle tonal variation
    bay_id = np.floor(u * cols) + 7.0 * np.floor(v * rows)
    panel_tone = 0.96 + 0.06 * np.sin(bay_id * 2.37 + 0.5)

    base_stone = np.array([0.74, 0.72, 0.68], dtype=np.float32)[None, None, :]
    trim_stone = np.array([0.64, 0.63, 0.60], dtype=np.float32)[None, None, :]
    joint_col = np.array([0.36, 0.35, 0.33], dtype=np.float32)[None, None, :]

    albedo = base_stone * (0.88 + 0.18 * grain[..., None]) * (0.94 + 0.10 * speck[..., None])
    albedo = albedo * panel_tone[..., None]
    albedo = albedo * (1.0 - 0.25 * spandrel[..., None]) + trim_stone * (0.25 * spandrel[..., None])
    albedo = albedo * (0.94 + 0.08 * pilaster[..., None])
    albedo = joint_col * (1.0 - panel_mask[..., None]) + albedo * panel_mask[..., None]
    albedo = albedo * (1.0 - 0.28 * reveal_line[..., None])

    height = (
        0.58 * panel_mask
        + 0.14 * pilaster * panel_mask
        + 0.12 * spandrel * panel_mask
        - 0.14 * reveal_line
        + 0.10 * grain
        + 0.05 * speck
    )
    height = np.clip(height, 0.0, 1.0)
    roughness = np.clip(0.88 - 0.10 * pilaster + 0.08 * (1.0 - panel_mask) + 0.08 * grain, 0.65, 1.0)
    metallic = np.clip(0.15 + 0.20 * reveal_line + 0.08 * spandrel, 0.05, 0.45)
    save_pbr_set("facade", albedo, height, roughness, metallic, normal_strength=7.5)

    # 2. GLASS: blue-slate curtain wall with crisp anodized aluminum mullions
    g_noise = periodic_fbm(n, [(6, 0.5), (18, 0.3), (64, 0.2)], seed=201)
    g_cols, g_rows = 4.0, 3.0
    gu = (u * g_cols) % 1.0
    gv = (v * g_rows) % 1.0
    dgu = np.minimum(gu, 1.0 - gu)
    dgv = np.minimum(gv, 1.0 - gv)

    # Thick anodized mullions around every pane + subtle secondary horizontal transom
    mullion_u = 1.0 - smoothstep(0.055, 0.068, dgu)
    mullion_v = 1.0 - smoothstep(0.065, 0.080, dgv)
    transom = 1.0 - smoothstep(0.022, 0.032, np.abs(gv - 0.30))
    mullion = np.clip(np.maximum(np.maximum(mullion_u, mullion_v), transom), 0.0, 1.0)

    # Inner bevel gasket around mullion
    gasket = (1.0 - smoothstep(0.068, 0.090, np.minimum(dgu, dgv))) * (1.0 - mullion)

    pane_id = np.floor(u * g_cols) * 3.1 + np.floor(v * g_rows) * 5.7
    pane_shift = 0.88 + 0.16 * np.sin(pane_id)
    # Subtle skyward vertical reflection gradient inside each pane (seamless within each pane)
    pane_grad = 0.84 + 0.24 * smoothstep(0.08, 0.92, 1.0 - gv)

    glass_col = np.array([0.14, 0.25, 0.36], dtype=np.float32)[None, None, :]
    glass_tint = glass_col * pane_shift[..., None] * pane_grad[..., None] * (0.90 + 0.18 * g_noise[..., None])
    alu_col = np.array([0.52, 0.55, 0.59], dtype=np.float32)[None, None, :] * (0.94 + 0.12 * g_noise[..., None])
    gasket_col = np.array([0.08, 0.09, 0.11], dtype=np.float32)[None, None, :]

    albedo = glass_tint * (1.0 - mullion[..., None]) + alu_col * mullion[..., None]
    albedo = albedo * (1.0 - 0.75 * gasket[..., None]) + gasket_col * (0.75 * gasket[..., None])

    height = 0.20 + 0.65 * mullion - 0.12 * gasket + 0.04 * g_noise * (1.0 - mullion)
    height = np.clip(height, 0.0, 1.0)
    roughness = np.clip(0.11 * (1.0 - mullion) + 0.42 * mullion + 0.35 * gasket + 0.03 * g_noise, 0.06, 0.85)
    metallic = np.clip(0.10 * (1.0 - mullion) + 0.94 * mullion * (1.0 - gasket), 0.05, 0.96)
    save_pbr_set("glass", albedo, height, roughness, metallic, normal_strength=6.5)

    # 3. ROAD: trim-sheet with seamless horizontal bands in U:
    #    v in [0.00, 0.50): wet-sheen asphalt grain + aggregate micro-normal
    #    v in [0.50, 0.85): granite sidewalk paving tiles + subtle curb bevel
    #    v in [0.85, 1.00]: crisp crosswalk zebra stripes on dark asphalt
    agg = periodic_fbm(n, [(32, 0.25), (96, 0.35), (256, 0.40)], seed=301)
    puddle = periodic_fbm(n, [(4, 0.55), (12, 0.30), (32, 0.15)], seed=302)
    granite_noise = periodic_fbm(n, [(16, 0.35), (64, 0.35), (192, 0.30)], seed=303)

    # Asphalt region (seamless horizontally in U, smooth puddle variation)
    asphalt_col = np.array([0.11, 0.12, 0.135], dtype=np.float32)[None, None, :] * (0.78 + 0.36 * agg[..., None])
    wet_mask = smoothstep(0.46, 0.66, puddle)
    asphalt_col = asphalt_col * (1.0 - 0.24 * wet_mask[..., None])
    asphalt_rough = np.clip(0.56 - 0.30 * wet_mask + 0.14 * agg, 0.16, 0.78)
    asphalt_height = 0.45 + 0.35 * agg * (1.0 - 0.5 * wet_mask)

    # Granite sidewalk paving tiles (8 x 4 tile grid in [0.50, 0.85))
    sw_u = (u * 8.0) % 1.0
    sw_v = np.clip((v - 0.50) / 0.35, 0.0, 1.0) * 3.0 % 1.0
    dsu = np.minimum(sw_u, 1.0 - sw_u)
    dsv = np.minimum(sw_v, 1.0 - sw_v)
    tile_mask = smoothstep(0.018, 0.036, dsu) * smoothstep(0.022, 0.044, dsv)
    tile_id = np.floor(u * 8.0) * 1.9 + np.floor(np.clip((v - 0.50) / 0.35, 0.0, 0.999) * 3.0) * 4.3
    tile_tone = 0.94 + 0.08 * np.sin(tile_id)
    granite_col = np.array([0.48, 0.48, 0.49], dtype=np.float32)[None, None, :] * (0.86 + 0.24 * granite_noise[..., None]) * tile_tone[..., None]
    granite_col = granite_col * (0.55 + 0.45 * tile_mask[..., None])
    granite_rough = np.clip(0.72 + 0.16 * (1.0 - tile_mask) + 0.10 * granite_noise, 0.55, 0.95)
    granite_height = 0.35 + 0.45 * tile_mask + 0.14 * granite_noise * tile_mask

    # Crosswalk zebra stripes in [0.85, 1.00]: 8 stripes across U
    cw_u = (u * 8.0) % 1.0
    dcw = np.minimum(cw_u, 1.0 - cw_u)
    # Stripe covers [0.22, 0.78] of each period, leaving dark asphalt gap
    stripe_u = smoothstep(0.20, 0.23, cw_u) * (1.0 - smoothstep(0.77, 0.80, cw_u))
    cw_v = np.clip((v - 0.85) / 0.15, 0.0, 1.0)
    stripe_v = smoothstep(0.06, 0.12, cw_v) * (1.0 - smoothstep(0.88, 0.94, cw_v))
    paint_mask = stripe_u * stripe_v * (0.85 + 0.15 * agg)
    paint_col = np.array([0.88, 0.89, 0.90], dtype=np.float32)[None, None, :]
    cw_col = asphalt_col * (1.0 - paint_mask[..., None]) + paint_col * paint_mask[..., None]
    cw_rough = asphalt_rough * (1.0 - paint_mask) + 0.38 * paint_mask
    cw_height = asphalt_height + 0.08 * paint_mask

    # Blend bands cleanly
    m_sw = smoothstep(0.50 - 2 * px, 0.50 + 2 * px, v) * (1.0 - smoothstep(0.85 - 2 * px, 0.85 + 2 * px, v))
    m_cw = smoothstep(0.85 - 2 * px, 0.85 + 2 * px, v)
    m_as = np.clip(1.0 - m_sw - m_cw, 0.0, 1.0)

    r_albedo = asphalt_col * m_as[..., None] + granite_col * m_sw[..., None] + cw_col * m_cw[..., None]
    r_height = asphalt_height * m_as + granite_height * m_sw + cw_height * m_cw
    r_rough = asphalt_rough * m_as + granite_rough * m_sw + cw_rough * m_cw
    r_metal = np.full((n, n), 0.04, dtype=np.float32)
    save_pbr_set("road", r_albedo, r_height, r_rough, r_metal, normal_strength=6.0)

    # 4. METAL: brushed gunmetal & warm architectural brass paneling
    #    Seamless in both U and V; lower V strip & ribs show warm brushed brass, upper shows gunmetal panels
    brush_fine = periodic_fbm(n, [(8, 0.25), (32, 0.35), (128, 0.40)], seed=401)
    # Stretch horizontally for directional brushed grain (average neighboring horizontal frequencies)
    brush_streak = periodic_fbm(n, [(4, 0.2), (24, 0.4), (96, 0.4)], seed=402)
    brush_dir = 0.65 * brush_streak + 0.35 * np.roll(brush_streak, 3, axis=1)
    brush_dir = 0.5 * brush_dir + 0.5 * np.roll(brush_dir, -5, axis=1)

    mu = (u * 4.0) % 1.0
    mv = (v * 4.0) % 1.0
    dmu = np.minimum(mu, 1.0 - mu)
    dmv = np.minimum(mv, 1.0 - mv)
    seam = smoothstep(0.014, 0.028, dmu) * smoothstep(0.014, 0.028, dmv)

    # Alternating architectural panel inlay: gunmetal body with warm brass horizontal accent band
    brass_band = smoothstep(0.10, 0.13, mv) * (1.0 - smoothstep(0.32, 0.35, mv)) * seam
    gunmetal_col = np.array([0.22, 0.24, 0.27], dtype=np.float32)[None, None, :]
    brass_col = np.array([0.74, 0.56, 0.28], dtype=np.float32)[None, None, :]
    seam_col = np.array([0.10, 0.11, 0.12], dtype=np.float32)[None, None, :]

    m_albedo = gunmetal_col * (1.0 - brass_band[..., None]) + brass_col * brass_band[..., None]
    m_albedo = m_albedo * (0.86 + 0.24 * brush_dir[..., None]) * (0.94 + 0.10 * brush_fine[..., None])
    m_albedo = seam_col * (1.0 - seam[..., None]) + m_albedo * seam[..., None]

    m_height = 0.25 + 0.55 * seam + 0.10 * brass_band + 0.08 * brush_dir
    m_rough = np.clip(0.34 - 0.08 * brass_band + 0.12 * (1.0 - seam) + 0.10 * (1.0 - brush_dir), 0.18, 0.65)
    m_metal = np.clip(0.90 * seam + 0.06 * brass_band + 0.60 * (1.0 - seam), 0.55, 0.98)
    save_pbr_set("metal", m_albedo, m_height, m_rough, m_metal, normal_strength=7.0)


# ---------------------------------------------------------------------------
# Clean 3D Geometry Builder (Right-Handed Y-Up, CCW Outward Winding, Meter UVs)
# ---------------------------------------------------------------------------

def _norm(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else np.array([0.0, 1.0, 0.0], dtype=np.float64)


class MeshBuilder:
    """Builds clean triangulated OBJ meshes with explicit normals, UVs, and optional vertex colors."""

    def __init__(self, name: str, use_vertex_colors: bool = False) -> None:
        self.name = name
        self.use_vertex_colors = use_vertex_colors
        self.positions: list[tuple[float, float, float]] = []
        self.colors: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.normals: list[tuple[float, float, float]] = []
        # Each face is 3 corners: ((vi, ti, ni), (vi, ti, ni), (vi, ti, ni))
        self.faces: list[tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = []

    def add_vertex(self, pos: Sequence[float], color: Sequence[float] = (1.0, 1.0, 1.0)) -> int:
        self.positions.append((float(pos[0]), float(pos[1]), float(pos[2])))
        if self.use_vertex_colors:
            self.colors.append((float(color[0]), float(color[1]), float(color[2])))
        return len(self.positions)

    def add_uv(self, uv: Sequence[float]) -> int:
        self.uvs.append((float(uv[0]), float(uv[1])))
        return len(self.uvs)

    def add_normal(self, n: Sequence[float]) -> int:
        nn = _norm(np.asarray(n, dtype=np.float64))
        self.normals.append((float(nn[0]), float(nn[1]), float(nn[2])))
        return len(self.normals)

    def add_tri_idx(
        self,
        c0: tuple[int, int, int],
        c1: tuple[int, int, int],
        c2: tuple[int, int, int],
        expected_normal: Sequence[float] | None = None,
    ) -> None:
        p0 = np.asarray(self.positions[c0[0] - 1], dtype=np.float64)
        p1 = np.asarray(self.positions[c1[0] - 1], dtype=np.float64)
        p2 = np.asarray(self.positions[c2[0] - 1], dtype=np.float64)
        cross = np.cross(p1 - p0, p2 - p0)
        area2 = np.linalg.norm(cross)
        if area2 < 1e-10:
            return
        if expected_normal is not None:
            if np.dot(cross, np.asarray(expected_normal, dtype=np.float64)) < 0.0:
                c1, c2 = c2, c1
        self.faces.append((c0, c1, c2))

    def add_quad_flat(
        self,
        p0: Sequence[float],
        p1: Sequence[float],
        p2: Sequence[float],
        p3: Sequence[float],
        expected_normal: Sequence[float] | None = None,
        tile_m: float = 12.0,
        uvs: Sequence[tuple[float, float]] | None = None,
        color: Sequence[float] = (1.0, 1.0, 1.0),
    ) -> None:
        """Add a flat quad (p0, p1, p2, p3) with outward CCW winding and world-meter UVs."""
        pts = [np.asarray(p, dtype=np.float64) for p in (p0, p1, p2, p3)]
        e1 = pts[1] - pts[0]
        e2 = pts[2] - pts[0]
        raw_n = np.cross(e1, e2)
        if np.linalg.norm(raw_n) < 1e-10:
            raw_n = np.cross(pts[2] - pts[0], pts[3] - pts[0])
        if np.linalg.norm(raw_n) < 1e-10:
            return
        n = _norm(raw_n)
        if expected_normal is not None and np.dot(n, np.asarray(expected_normal, dtype=np.float64)) < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            if uvs is not None:
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            n = -n

        ni = self.add_normal(n)
        vis = [self.add_vertex(p, color) for p in pts]
        if uvs is not None:
            tis = [self.add_uv(uv) for uv in uvs]
        else:
            tis = [self.add_uv(_world_meter_uv(p, n, tile_m)) for p in pts]

        self.add_tri_idx((vis[0], tis[0], ni), (vis[1], tis[1], ni), (vis[2], tis[2], ni), n)
        self.add_tri_idx((vis[0], tis[0], ni), (vis[2], tis[2], ni), (vis[3], tis[3], ni), n)

    def add_box(
        self,
        cx: float,
        y0: float,
        cz: float,
        sx: float,
        sy: float,
        sz: float,
        tile_m: float = 12.0,
        color: Sequence[float] = (1.0, 1.0, 1.0),
        omit_bottom: bool = False,
        omit_top: bool = False,
    ) -> None:
        """Add an axis-aligned box resting at y0..y0+sy centered at (cx, cz)."""
        hx, hz = sx * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        z0, z1 = cz - hz, cz + hz
        y1 = y0 + sy

        # +Z front
        self.add_quad_flat((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), tile_m, color=color)
        # -Z back
        self.add_quad_flat((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), tile_m, color=color)
        # +X right
        self.add_quad_flat((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), tile_m, color=color)
        # -X left
        self.add_quad_flat((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), tile_m, color=color)
        if not omit_top:
            self.add_quad_flat((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), tile_m, color=color)
        if not omit_bottom:
            self.add_quad_flat((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), tile_m, color=color)

    def add_prism_loft(
        self,
        poly0: Sequence[tuple[float, float]],
        y0: float,
        poly1: Sequence[tuple[float, float]],
        y1: float,
        tile_m: float = 12.0,
        cap_bottom: bool = True,
        cap_top: bool = True,
        smooth_sides: bool = False,
        color: Sequence[float] = (1.0, 1.0, 1.0),
    ) -> None:
        """Loft a closed CCW XZ polygon (in top-down +Y view) from y0 to y1."""
        # Ensure polygons are ordered CCW when viewed from +Y (signed area > 0 in (x, -z))
        p0 = list(poly0)
        p1 = list(poly1)
        assert len(p0) == len(p1) and len(p0) >= 3
        if _poly_signed_area_top(p0) < 0.0:
            p0.reverse()
            p1.reverse()

        n = len(p0)
        # Side faces
        if not smooth_sides:
            for i in range(n):
                j = (i + 1) % n
                a = (p0[i][0], y0, p0[i][1])
                b = (p0[j][0], y0, p0[j][1])
                c = (p1[j][0], y1, p1[j][1])
                d = (p1[i][0], y1, p1[i][1])
                # Outward normal hint from edge direction in XZ
                ex, ez = p0[j][0] - p0[i][0], p0[j][1] - p0[i][1]
                out_hint = (-ez, 0.0, ex)
                self.add_quad_flat(a, b, c, d, expected_normal=out_hint, tile_m=tile_m, color=color)
        else:
            # Smooth perimeter normals + continuous perimeter arc-length UVs
            arc0 = [0.0]
            for i in range(n):
                j = (i + 1) % n
                arc0.append(arc0[-1] + math.hypot(p0[j][0] - p0[i][0], p0[j][1] - p0[i][1]))
            side_h = math.hypot(y1 - y0, (p1[0][0] - p0[0][0]) ** 2 + (p1[0][1] - p0[0][1]) ** 2)
            v0 = y0 / tile_m
            v1 = y1 / tile_m
            if abs(v1 - v0) < 1e-5:
                v1 = v0 + max(side_h / tile_m, 0.05)

            face_normals = []
            for i in range(n):
                j = (i + 1) % n
                va = np.array([p0[i][0], y0, p0[i][1]])
                vb = np.array([p0[j][0], y0, p0[j][1]])
                vd = np.array([p1[i][0], y1, p1[i][1]])
                fn = _norm(np.cross(vb - va, vd - va))
                face_normals.append(fn)

            v_bot = [self.add_vertex((p0[i][0], y0, p0[i][1]), color) for i in range(n)]
            v_top = [self.add_vertex((p1[i][0], y1, p1[i][1]), color) for i in range(n)]
            n_idx = []
            for i in range(n):
                fn_prev = face_normals[(i - 1) % n]
                fn_curr = face_normals[i]
                n_idx.append(self.add_normal(_norm(fn_prev + fn_curr)))
            uv_bot = [self.add_uv((arc0[i] / tile_m, v0)) for i in range(n + 1)]
            uv_top = [self.add_uv((arc0[i] / tile_m, v1)) for i in range(n + 1)]

            for i in range(n):
                j = (i + 1) % n
                c0 = (v_bot[i], uv_bot[i], n_idx[i])
                c1 = (v_bot[j], uv_bot[i + 1], n_idx[j])
                c2 = (v_top[j], uv_top[i + 1], n_idx[j])
                c3 = (v_top[i], uv_top[i], n_idx[i])
                self.add_tri_idx(c0, c1, c2, face_normals[i])
                self.add_tri_idx(c0, c2, c3, face_normals[i])

        if cap_top:
            self._add_convex_cap(p1, y1, +1.0, tile_m, color)
        if cap_bottom:
            self._add_convex_cap(p0, y0, -1.0, tile_m, color)

    def _add_convex_cap(
        self,
        poly_ccw_top: Sequence[tuple[float, float]],
        y: float,
        ny: float,
        tile_m: float,
        color: Sequence[float],
    ) -> None:
        pts = [(px, y, pz) for px, pz in poly_ccw_top]
        n = (0.0, ny, 0.0)
        ni = self.add_normal(n)
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        center_p = (cx, y, cz)
        vc = self.add_vertex(center_p, color)
        tc = self.add_uv(_world_meter_uv(center_p, n, tile_m))
        vis = [self.add_vertex(p, color) for p in pts]
        tis = [self.add_uv(_world_meter_uv(p, n, tile_m)) for p in pts]
        m = len(pts)
        for i in range(m):
            j = (i + 1) % m
            self.add_tri_idx((vc, tc, ni), (vis[i], tis[i], ni), (vis[j], tis[j], ni), n)

    def add_cylinder(
        self,
        cx: float,
        y0: float,
        cz: float,
        r0: float,
        r1: float,
        h: float,
        segs: int = 16,
        tile_m: float = 4.0,
        cap_bottom: bool = True,
        cap_top: bool = True,
        smooth: bool = True,
        color: Sequence[float] = (1.0, 1.0, 1.0),
    ) -> None:
        p0 = [(cx + r0 * math.cos(2.0 * math.pi * k / segs), cz - r0 * math.sin(2.0 * math.pi * k / segs)) for k in range(segs)]
        p1 = [(cx + r1 * math.cos(2.0 * math.pi * k / segs), cz - r1 * math.sin(2.0 * math.pi * k / segs)) for k in range(segs)]
        self.add_prism_loft(p0, y0, p1, y0 + h, tile_m=tile_m, cap_bottom=cap_bottom, cap_top=cap_top, smooth_sides=smooth, color=color)

    def add_swept_profile(
        self,
        centers: Sequence[Sequence[float]],
        radii: Sequence[tuple[float, float]],
        segs: int = 8,
        tile_m: float = 4.0,
        cap_ends: bool = True,
        smooth: bool = True,
        color: Sequence[float] = (1.0, 1.0, 1.0),
    ) -> None:
        """Sweep an elliptical/polygonal ring along a 3D spine using parallel transport frames."""
        pts = [np.asarray(c, dtype=np.float64) for c in centers]
        m = len(pts)
        assert m >= 2 and len(radii) == m
        tangents = []
        for i in range(m):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == m - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tangents.append(_norm(t))

        ref = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        if abs(np.dot(tangents[0], ref)) > 0.9:
            ref = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        b0 = _norm(np.cross(tangents[0], ref))
        n0 = _norm(np.cross(b0, tangents[0]))

        frames = [(tangents[0], n0, b0)]
        for i in range(1, m):
            t_prev, n_prev, b_prev = frames[-1]
            t_cur = tangents[i]
            axis = np.cross(t_prev, t_cur)
            if np.linalg.norm(axis) > 1e-8:
                axis = _norm(axis)
                angle = math.acos(max(-1.0, min(1.0, float(np.dot(t_prev, t_cur)))))
                n_cur = _rodrigues(n_prev, axis, angle)
                b_cur = _norm(np.cross(t_cur, n_cur))
            else:
                n_cur, b_cur = n_prev, b_prev
            frames.append((t_cur, n_cur, b_cur))

        arc = [0.0]
        for i in range(1, m):
            arc.append(arc[-1] + float(np.linalg.norm(pts[i] - pts[i - 1])))

        ring_verts = []
        ring_norms = []
        ring_uvs = []
        for i in range(m):
            _, nn, bb = frames[i]
            rx, ry = radii[i]
            perim = 2.0 * math.pi * max(0.5 * (rx + ry), 0.05)
            vs, ns, uvs = [], [], []
            for k in range(segs + 1):
                ang = 2.0 * math.pi * (k % segs) / segs
                ca, sa = math.cos(ang), math.sin(ang)
                offset = nn * (rx * ca) + bb * (ry * sa)
                p = pts[i] + offset
                out_n = _norm(nn * (ca / max(rx, 1e-4)) + bb * (sa / max(ry, 1e-4)))
                if k < segs:
                    vs.append(self.add_vertex(p, color))
                    ns.append(self.add_normal(out_n))
                uvs.append(self.add_uv((k / segs * perim / tile_m, arc[i] / tile_m)))
            ring_verts.append(vs)
            ring_norms.append(ns)
            ring_uvs.append(uvs)

        for i in range(m - 1):
            for k in range(segs):
                kn = (k + 1) % segs
                v00, v01 = ring_verts[i][k], ring_verts[i][kn]
                v10, v11 = ring_verts[i + 1][k], ring_verts[i + 1][kn]
                t00, t01 = ring_uvs[i][k], ring_uvs[i][k + 1]
                t10, t11 = ring_uvs[i + 1][k], ring_uvs[i + 1][k + 1]
                p00 = np.asarray(self.positions[v00 - 1])
                p01 = np.asarray(self.positions[v01 - 1])
                p10 = np.asarray(self.positions[v10 - 1])
                face_n = _norm(np.cross(p01 - p00, p10 - p00))
                out_approx = _norm(0.5 * (np.asarray(self.normals[ring_norms[i][k] - 1]) + np.asarray(self.normals[ring_norms[i][kn] - 1])))
                if np.dot(face_n, out_approx) < 0.0:
                    face_n = -face_n
                if smooth:
                    n00, n01 = ring_norms[i][k], ring_norms[i][kn]
                    n10, n11 = ring_norms[i + 1][k], ring_norms[i + 1][kn]
                else:
                    ni = self.add_normal(face_n)
                    n00 = n01 = n10 = n11 = ni
                self.add_tri_idx((v00, t00, n00), (v01, t01, n01), (v11, t11, n11), face_n)
                self.add_tri_idx((v00, t00, n00), (v11, t11, n11), (v10, t10, n10), face_n)

        if cap_ends:
            for end_idx, cap_sign in ((0, -1.0), (m - 1, 1.0)):
                cap_n = tangents[end_idx] * cap_sign
                ni = self.add_normal(cap_n)
                vc = self.add_vertex(pts[end_idx], color)
                tc = self.add_uv((0.5, 0.5))
                vs = ring_verts[end_idx]
                _, nn, bb = frames[end_idx]
                uvs_cap = []
                for k in range(segs):
                    ang = 2.0 * math.pi * k / segs
                    uvs_cap.append(self.add_uv((0.5 + 0.4 * math.cos(ang), 0.5 + 0.4 * math.sin(ang))))
                for k in range(segs):
                    kn = (k + 1) % segs
                    self.add_tri_idx((vc, tc, ni), (vs[k], uvs_cap[k], ni), (vs[kn], uvs_cap[kn], ni), cap_n)

    def add_faceted_pod(
        self,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float,
        rz: float,
        subdivisions: int = 1,
        tile_m: float = 4.0,
        color: Sequence[float] = (1.0, 1.0, 1.0),
        seed: int = 1,
    ) -> None:
        """Add a crisp faceted icosphere foliage pod with slight organic vertex jitter."""
        t = (1.0 + math.sqrt(5.0)) * 0.5
        verts = [
            (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
            (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
            (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
        ]
        verts = [_norm(np.array(v, dtype=np.float64)) for v in verts]
        tris = [
            (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
            (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
            (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
            (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
        ]
        for _ in range(subdivisions):
            mid_cache: dict[tuple[int, int], int] = {}
            new_tris = []

            def midpoint(a: int, b: int) -> int:
                key = (min(a, b), max(a, b))
                if key not in mid_cache:
                    verts.append(_norm(0.5 * (verts[a] + verts[b])))
                    mid_cache[key] = len(verts) - 1
                return mid_cache[key]

            for a, b, c in tris:
                ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
                new_tris.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
            tris = new_tris

        rng = np.random.default_rng(seed)
        scaled = []
        for v in verts:
            jit = 0.90 + 0.18 * float(rng.random())
            scaled.append(np.array([cx + v[0] * rx * jit, cy + v[1] * ry * jit, cz + v[2] * rz * jit], dtype=np.float64))

        c_arr = np.array([cx, cy, cz], dtype=np.float64)
        for a, b, c in tris:
            pa, pb, pc = scaled[a], scaled[b], scaled[c]
            fn = _norm(np.cross(pb - pa, pc - pa))
            if np.dot(fn, (pa + pb + pc) / 3.0 - c_arr) < 0.0:
                pb, pc = pc, pb
                fn = -fn
            ni = self.add_normal(fn)
            va = self.add_vertex(pa, color)
            vb = self.add_vertex(pb, color)
            vc = self.add_vertex(pc, color)
            ta = self.add_uv(_world_meter_uv(pa, fn, tile_m))
            tb = self.add_uv(_world_meter_uv(pb, fn, tile_m))
            tc = self.add_uv(_world_meter_uv(pc, fn, tile_m))
            self.add_tri_idx((va, ta, ni), (vb, tb, ni), (vc, tc, ni), fn)

    def center_xz_and_ground(self) -> tuple[float, float, float]:
        """Translate vertices so min_y == 0 and XZ bbox center == (0, 0). Returns (sx, sy, sz)."""
        arr = np.asarray(self.positions, dtype=np.float64)
        bmin = arr.min(axis=0)
        bmax = arr.max(axis=0)
        cx = 0.5 * (bmin[0] + bmax[0])
        cz = 0.5 * (bmin[2] + bmax[2])
        min_y = bmin[1]
        if abs(cx) > 1e-6 or abs(min_y) > 1e-6 or abs(cz) > 1e-6:
            self.positions = [(x - cx, y - min_y, z - cz) for x, y, z in self.positions]
        size = bmax - bmin
        return (float(size[0]), float(size[1]), float(size[2]))

    def validate(self) -> dict[str, float | int]:
        """Validate outward CCW winding, finite normals/UVs, non-degenerate triangles, and pivot."""
        arr = np.asarray(self.positions, dtype=np.float64)
        bmin = arr.min(axis=0)
        bmax = arr.max(axis=0)
        cx = 0.5 * (bmin[0] + bmax[0])
        cz = 0.5 * (bmin[2] + bmax[2])
        assert abs(bmin[1]) < 1e-4, f"{self.name}: min_y={bmin[1]} != 0"
        assert abs(cx) < 1e-3 and abs(cz) < 1e-3, f"{self.name}: XZ not centered ({cx}, {cz})"

        bad_norm = 0
        degen_geo = 0
        degen_uv = 0
        for c0, c1, c2 in self.faces:
            p0 = arr[c0[0] - 1]
            p1 = arr[c1[0] - 1]
            p2 = arr[c2[0] - 1]
            gn = np.cross(p1 - p0, p2 - p0)
            g_area = np.linalg.norm(gn)
            if g_area < 1e-9:
                degen_geo += 1
                continue
            gn /= g_area
            n_avg = (
                np.asarray(self.normals[c0[2] - 1])
                + np.asarray(self.normals[c1[2] - 1])
                + np.asarray(self.normals[c2[2] - 1])
            )
            if np.dot(gn, n_avg) <= 0.0:
                bad_norm += 1

            uv0 = np.asarray(self.uvs[c0[1] - 1])
            uv1 = np.asarray(self.uvs[c1[1] - 1])
            uv2 = np.asarray(self.uvs[c2[1] - 1])
            du1 = uv1 - uv0
            du2 = uv2 - uv0
            uv_area = abs(du1[0] * du2[1] - du1[1] * du2[0])
            if uv_area < 1e-11:
                degen_uv += 1

        assert bad_norm == 0, f"{self.name}: {bad_norm} triangles have inward winding!"
        assert degen_geo == 0, f"{self.name}: {degen_geo} degenerate geometry triangles!"
        assert degen_uv == 0, f"{self.name}: {degen_uv} degenerate UV triangles!"
        return {
            "vertices": len(self.positions),
            "triangles": len(self.faces),
            "sx": round(float(bmax[0] - bmin[0]), 3),
            "sy": round(float(bmax[1] - bmin[1]), 3),
            "sz": round(float(bmax[2] - bmin[2]), 3),
        }

    def write_obj(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(f"# NeonMetropolis modular asset: {self.name}\n")
            f.write(f"o {self.name}\n")
            if self.use_vertex_colors:
                for (x, y, z), (r, g, b) in zip(self.positions, self.colors):
                    f.write(f"v {x:.6f} {y:.6f} {z:.6f} {r:.4f} {g:.4f} {b:.4f}\n")
            else:
                for x, y, z in self.positions:
                    f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
            for u, v in self.uvs:
                f.write(f"vt {u:.6f} {v:.6f}\n")
            for nx, ny, nz in self.normals:
                f.write(f"vn {nx:.6f} {ny:.6f} {nz:.6f}\n")
            for c0, c1, c2 in self.faces:
                f.write(f"f {c0[0]}/{c0[1]}/{c0[2]} {c1[0]}/{c1[1]}/{c1[2]} {c2[0]}/{c2[1]}/{c2[2]}\n")


def _rodrigues(v: np.ndarray, axis: np.ndarray, angle: float) -> np.ndarray:
    ca, sa = math.cos(angle), math.sin(angle)
    return v * ca + np.cross(axis, v) * sa + axis * np.dot(axis, v) * (1.0 - ca)


def _poly_signed_area_top(poly: Sequence[tuple[float, float]]) -> float:
    """Signed area in (x, -z) plane; >0 means CCW when viewed from +Y."""
    s = 0.0
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        s += x0 * (-z1) - x1 * (-z0)
    return 0.5 * s


def _world_meter_uv(pos: Sequence[float], normal: Sequence[float], tile_m: float) -> tuple[float, float]:
    """Continuous right-handed world-meter architectural UV mapping."""
    x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
    nx, ny, nz = float(normal[0]), float(normal[1]), float(normal[2])
    if abs(ny) > 0.72:
        return (x / tile_m, (-z if ny > 0.0 else z) / tile_m)
    horiz_len = math.hypot(nx, nz)
    if horiz_len > 1e-6:
        tx, tz = nz / horiz_len, -nx / horiz_len
    else:
        tx, tz = 1.0, 0.0
    u = (x * tx + z * tz) / tile_m
    v = y / tile_m
    return (u, v)


def _chamfer_rect(hx: float, hz: float, ch: float, cx: float = 0.0, cz: float = 0.0) -> list[tuple[float, float]]:
    """Return 8-point CCW (viewed from +Y) chamfered rectangle."""
    ch = min(ch, hx * 0.48, hz * 0.48)
    pts = [
        (cx + hx - ch, cz + hz),
        (cx + hx, cz + hz - ch),
        (cx + hx, cz - hz + ch),
        (cx + hx - ch, cz - hz),
        (cx - hx + ch, cz - hz),
        (cx - hx, cz - hz + ch),
        (cx - hx, cz + hz - ch),
        (cx - hx + ch, cz + hz),
    ]
    if _poly_signed_area_top(pts) < 0.0:
        pts.reverse()
    return pts


def _regular_poly(r: float, segs: int, rot_rad: float = 0.0, cx: float = 0.0, cz: float = 0.0) -> list[tuple[float, float]]:
    return [
        (cx + r * math.cos(rot_rad + 2.0 * math.pi * k / segs), cz - r * math.sin(rot_rad + 2.0 * math.pi * k / segs))
        for k in range(segs)
    ]


# ---------------------------------------------------------------------------
# 19 Architectural & Infrastructure Mesh Builders
# ---------------------------------------------------------------------------

def build_tower_deco() -> MeshBuilder:
    m = MeshBuilder("tower_deco")
    tile = 12.0

    def add_deco_tier(y0: float, y1: float, width: float, bays: int, pilaster_w: float, pilaster_d: float) -> None:
        inner_w = width - 2.0 * pilaster_d
        m.add_box(0.0, y0, 0.0, inner_w, y1 - y0, inner_w, tile_m=tile)
        half = width * 0.5
        corner = pilaster_w * 1.35
        # 4 corner piers
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                m.add_box(
                    sx * (half - corner * 0.5),
                    y0,
                    sz * (half - corner * 0.5),
                    corner,
                    y1 - y0,
                    corner,
                    tile_m=tile,
                )
        # Intermediate vertical pilasters on all 4 facades
        span = width - 2.0 * corner
        if bays > 1 and span > 1.0:
            step = span / bays
            for k in range(1, bays):
                pos = -half + corner + k * step
                m.add_box(pos, y0, half - pilaster_d * 0.5, pilaster_w, y1 - y0, pilaster_d, tile_m=tile)
                m.add_box(pos, y0, -(half - pilaster_d * 0.5), pilaster_w, y1 - y0, pilaster_d, tile_m=tile)
                m.add_box(half - pilaster_d * 0.5, y0, pos, pilaster_d, y1 - y0, pilaster_w, tile_m=tile)
                m.add_box(-(half - pilaster_d * 0.5), y0, pos, pilaster_d, y1 - y0, pilaster_w, tile_m=tile)

    # Base shaft: 24x24 m, 0..39 m (65% of 60m)
    add_deco_tier(0.0, 38.4, 24.0, bays=5, pilaster_w=1.05, pilaster_d=0.55)
    m.add_box(0.0, 38.4, 0.0, 24.6, 0.6, 24.6, tile_m=tile)  # cornice ledge

    # First setback: 18.4x18.4 m, 39..51 m (65%..85%)
    add_deco_tier(39.0, 50.5, 18.4, bays=4, pilaster_w=0.90, pilaster_d=0.45)
    m.add_box(0.0, 50.5, 0.0, 19.0, 0.5, 19.0, tile_m=tile)

    # Second setback: 13.2x13.2 m, 51..58.8 m + parapet rim up to 60 m
    add_deco_tier(51.0, 58.6, 13.2, bays=3, pilaster_w=0.75, pilaster_d=0.38)
    m.add_box(0.0, 58.6, 0.0, 13.6, 0.4, 13.6, tile_m=tile)
    # Parapet rim around roof well
    pw = 0.75
    ph = 1.0
    m.add_box(0.0, 59.0, 6.8 - pw * 0.5, 13.6, ph, pw, tile_m=tile)
    m.add_box(0.0, 59.0, -(6.8 - pw * 0.5), 13.6, ph, pw, tile_m=tile)
    m.add_box(6.8 - pw * 0.5, 59.0, 0.0, pw, ph, 13.6 - 2 * pw, tile_m=tile)
    m.add_box(-(6.8 - pw * 0.5), 59.0, 0.0, pw, ph, 13.6 - 2 * pw, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_tower_glass() -> MeshBuilder:
    m = MeshBuilder("tower_glass")
    tile = 12.0

    # Lower shaft: 26x26 m chamfered octagonal corners, 0..38.0 m
    outer = _chamfer_rect(13.0, 13.0, 3.4)
    m.add_prism_loft(outer, 0.0, outer, 38.0, tile_m=tile)

    # Subtle horizontal spandrel bands along lower & upper shaft
    spandrel_outer = _chamfer_rect(13.18, 13.18, 3.45)
    for y_band in (12.0, 25.0, 54.0):
        m.add_prism_loft(spandrel_outer, y_band, spandrel_outer, y_band + 0.55, tile_m=tile)

    # Recessed mechanical mid-band at ~55% height (38.0..42.0 m)
    mech_inner = _chamfer_rect(11.6, 11.6, 3.0)
    m.add_prism_loft(spandrel_outer, 38.0, spandrel_outer, 38.5, tile_m=tile)
    m.add_prism_loft(mech_inner, 38.5, mech_inner, 41.5, tile_m=tile)
    m.add_prism_loft(spandrel_outer, 41.5, spandrel_outer, 42.0, tile_m=tile)

    # Upper shaft: 42.0..65.5 m
    m.add_prism_loft(outer, 42.0, outer, 65.5, tile_m=tile)
    # Recessed rooftop deck core
    core = _chamfer_rect(10.8, 10.8, 2.5)
    m.add_prism_loft(core, 65.5, core, 68.0, tile_m=tile)

    # Angled glass crown fins rising to 72.0 m on all 4 sides
    for rot_deg in (0, 90, 180, 270):
        rad = math.radians(rot_deg)
        c, s = math.cos(rad), math.sin(rad)

        def rot_xz(px: float, pz: float) -> tuple[float, float]:
            return (px * c - pz * s, px * s + pz * c)

        # Sloped fin along +Z edge in local frame, rising from y=65.5..72.0
        # Outer edge slopes inward slightly as it rises
        fin_bot = [rot_xz(-8.5, 13.0), rot_xz(8.5, 13.0), rot_xz(8.5, 11.6), rot_xz(-8.5, 11.6)]
        fin_top = [rot_xz(-6.2, 11.8), rot_xz(6.2, 11.8), rot_xz(6.2, 11.0), rot_xz(-6.2, 11.0)]
        m.add_prism_loft(fin_bot, 65.5, fin_top, 72.0, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_tower_brutalist() -> MeshBuilder:
    m = MeshBuilder("tower_brutalist")
    tile = 12.0

    # 4 tiers of ~12 m each; footprint 28x22 m, height 48 m
    def add_brutalist_tier(y0: float, y1: float, sx: float, sz: float, cx: float = 0.0, cz: float = 0.0, nx_bays: int = 4, nz_bays: int = 3) -> None:
        # Recessed glazed/balcony core
        core_sx, core_sz = sx - 2.4, sz - 2.4
        m.add_box(cx, y0, cz, core_sx, y1 - y0, core_sz, tile_m=tile)
        # Concrete floor slab overhang at bottom & top of tier
        m.add_box(cx, y0, cz, sx, 0.70, sz, tile_m=tile)
        m.add_box(cx, y1 - 0.75, cz, sx, 0.75, sz, tile_m=tile)
        # Balcony low concrete parapet rim on recessed bays
        bh = 1.05
        bw = 0.35
        m.add_box(cx, y0 + 0.70, cz + (sz * 0.5 - 0.35), sx - 0.6, bh, bw, tile_m=tile)
        m.add_box(cx, y0 + 0.70, cz - (sz * 0.5 - 0.35), sx - 0.6, bh, bw, tile_m=tile)
        m.add_box(cx + (sx * 0.5 - 0.35), y0 + 0.70, cz, bw, bh, sz - 0.6, tile_m=tile)
        m.add_box(cx - (sx * 0.5 - 0.35), y0 + 0.70, cz, bw, bh, sz - 0.6, tile_m=tile)

        # Heavy vertical shear fins along X and Z
        fin_h = y1 - y0 - 1.45
        fin_y = y0 + 0.70
        for i in range(nx_bays + 1):
            fx = cx - sx * 0.5 + 0.55 + i * (sx - 1.1) / nx_bays
            m.add_box(fx, fin_y, cz + sz * 0.5 - 0.65, 0.85, fin_h, 1.30, tile_m=tile)
            m.add_box(fx, fin_y, cz - sz * 0.5 + 0.65, 0.85, fin_h, 1.30, tile_m=tile)
        for j in range(1, nz_bays):
            fz = cz - sz * 0.5 + 0.55 + j * (sz - 1.1) / nz_bays
            m.add_box(cx + sx * 0.5 - 0.65, fin_y, fz, 1.30, fin_h, 0.85, tile_m=tile)
            m.add_box(cx - sx * 0.5 + 0.65, fin_y, fz, 1.30, fin_h, 0.85, tile_m=tile)

    add_brutalist_tier(0.0, 12.0, 28.0, 22.0, nx_bays=4, nz_bays=3)
    add_brutalist_tier(12.0, 24.0, 28.0, 22.0, nx_bays=4, nz_bays=3)
    add_brutalist_tier(24.0, 36.0, 28.0, 22.0, nx_bays=4, nz_bays=3)

    # Asymmetrical upper terrace at y=36..48 m: main mass shifted to -X, open terrace on +X
    add_brutalist_tier(36.0, 48.0, 18.0, 20.0, cx=-5.0, cz=0.0, nx_bays=3, nz_bays=3)
    # Terrace parapet around the +X exposed roof deck (x in [4..14], z in [-11..11])
    m.add_box(9.0, 36.0, 10.6, 10.0, 1.1, 0.5, tile_m=tile)
    m.add_box(9.0, 36.0, -10.6, 10.0, 1.1, 0.5, tile_m=tile)
    m.add_box(13.75, 36.0, 0.0, 0.5, 1.1, 20.7, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_midrise_block() -> MeshBuilder:
    m = MeshBuilder("midrise_block")
    tile = 12.0
    # Ground retail recessed core (0..4.2 m), footprint 20x14 m inside 22x16 m
    m.add_box(0.0, 0.0, 0.0, 20.0, 4.2, 14.0, tile_m=tile)
    # Ground-floor overhang canopy/lintel slab (4.2..4.8 m)
    m.add_box(0.0, 4.2, 0.0, 22.2, 0.6, 16.2, tile_m=tile)

    # Upper 5 stories (4.8..21.2 m): 22x16 m with recessed window bays & piers
    m.add_box(0.0, 4.8, 0.0, 21.1, 16.4, 15.1, tile_m=tile)
    # Vertical facade piers
    for i in range(6):
        px = -10.6 + i * (21.2 / 5.0)
        m.add_box(px, 4.8, 7.75, 0.85, 16.4, 0.5, tile_m=tile)
        m.add_box(px, 4.8, -7.75, 0.85, 16.4, 0.5, tile_m=tile)
    for j in range(5):
        pz = -7.6 + j * (15.2 / 4.0)
        m.add_box(10.75, 4.8, pz, 0.5, 16.4, 0.85, tile_m=tile)
        m.add_box(-10.75, 4.8, pz, 0.5, 16.4, 0.85, tile_m=tile)

    # Cornice trim (21.2..21.8 m) & roof parapet
    m.add_box(0.0, 21.2, 0.0, 22.6, 0.6, 16.6, tile_m=tile)
    m.add_box(0.0, 21.8, 7.8, 22.0, 0.7, 0.4, tile_m=tile)
    m.add_box(0.0, 21.8, -7.8, 22.0, 0.7, 0.4, tile_m=tile)
    m.add_box(10.8, 21.8, 0.0, 0.4, 0.7, 15.2, tile_m=tile)
    m.add_box(-10.8, 21.8, 0.0, 0.4, 0.7, 15.2, tile_m=tile)

    # Rooftop stair penthouse (21.8..24.0 m)
    m.add_box(-5.0, 21.8, -3.2, 5.8, 1.9, 4.6, tile_m=tile)
    m.add_box(-5.0, 23.7, -3.2, 6.2, 0.3, 5.0, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_podium_arcade() -> MeshBuilder:
    m = MeshBuilder("podium_arcade")
    tile = 12.0

    # Recessed commercial core: 22x22 m, height 7.0 m (with deeper entrance vestibule on +Z)
    m.add_box(0.0, 0.0, -0.5, 22.0, 7.0, 21.0, tile_m=tile)
    # Entrance portal surround on +Z
    m.add_box(-4.8, 0.0, 10.6, 1.4, 7.0, 1.4, tile_m=tile)
    m.add_box(4.8, 0.0, 10.6, 1.4, 7.0, 1.4, tile_m=tile)
    m.add_box(0.0, 5.4, 10.6, 11.0, 1.6, 1.4, tile_m=tile)

    # Colonnade columns around 28x28 m perimeter (7 per side at +/-13.5 m)
    col_coords = [-13.5 + i * 4.5 for i in range(7)]
    placed = set()
    for x in col_coords:
        for z in (-13.5, 13.5):
            placed.add((round(x, 3), round(z, 3)))
    for z in col_coords:
        for x in (-13.5, 13.5):
            placed.add((round(x, 3), round(z, 3)))
    for cx, cz in sorted(placed):
        m.add_box(cx, 0.0, cz, 1.15, 0.55, 1.15, tile_m=tile)  # plinth
        m.add_box(cx, 0.55, cz, 0.85, 5.95, 0.85, tile_m=tile)  # shaft
        m.add_box(cx, 6.50, cz, 1.10, 0.50, 1.10, tile_m=tile)  # capital

    # Upper entablature fascia (7.0..8.6 m) + cornice cap (8.6..9.0 m)
    m.add_box(0.0, 7.0, 0.0, 28.0, 1.6, 28.0, tile_m=tile)
    m.add_box(0.0, 8.6, 0.0, 28.6, 0.4, 28.6, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_roof_spire() -> MeshBuilder:
    m = MeshBuilder("roof_spire")
    tile = 4.0

    # Stepped base collar (8x8 m, 0..3.5 m)
    base_oct = _chamfer_rect(4.0, 4.0, 1.2)
    m.add_prism_loft(base_oct, 0.0, base_oct, 1.8, tile_m=tile)
    mid_oct = _chamfer_rect(3.0, 3.0, 0.9)
    m.add_prism_loft(mid_oct, 1.8, mid_oct, 3.5, tile_m=tile)

    # Diagonal buttress fins
    for ang in (45, 135, 225, 315):
        rad = math.radians(ang)
        bx, bz = 2.6 * math.cos(rad), 2.6 * math.sin(rad)
        tx, tz = 1.1 * math.cos(rad), 1.1 * math.sin(rad)
        m.add_swept_profile([(bx, 1.2, bz), (tx, 7.5, tz)], [(0.32, 0.32), (0.14, 0.14)], segs=6, tile_m=tile, smooth=False)

    # Tapered 12-sided spire mast (3.5..21.2 m)
    m.add_cylinder(0.0, 3.5, 0.0, 1.45, 0.24, 17.7, segs=12, tile_m=tile, smooth=True)

    # 3 structural collar rings
    for ry, rr, rh in ((7.0, 1.75, 0.45), (12.0, 1.25, 0.40), (17.0, 0.78, 0.35)):
        m.add_cylinder(0.0, ry, 0.0, rr, rr * 0.94, rh, segs=16, tile_m=tile, smooth=True)

    # Beacon lantern + slender needle tip (21.2..24.0 m)
    m.add_cylinder(0.0, 21.2, 0.0, 0.42, 0.42, 0.8, segs=12, tile_m=tile, smooth=True)
    m.add_cylinder(0.0, 22.0, 0.0, 0.16, 0.03, 2.0, segs=8, tile_m=tile, smooth=True)

    m.center_xz_and_ground()
    return m


def build_roof_hvac() -> MeshBuilder:
    m = MeshBuilder("roof_hvac")
    tile = 4.0

    # Steel equipment skid base (6.0 x 4.0 x 0.25 m)
    m.add_box(0.0, 0.0, 0.0, 6.0, 0.25, 4.0, tile_m=tile)

    # Left: louvered cooling tower (x = -1.65, z = 0)
    m.add_cylinder(-1.65, 0.25, 0.0, 1.25, 1.18, 2.45, segs=16, tile_m=tile, smooth=True)
    # Fan shroud flare on top (y = 2.70..3.50 m)
    m.add_cylinder(-1.65, 2.70, 0.0, 1.05, 0.88, 0.80, segs=16, tile_m=tile, smooth=True)
    m.add_cylinder(-1.65, 2.85, 0.0, 0.35, 0.25, 0.45, segs=12, tile_m=tile, smooth=True)

    # Right: twin mechanical penthouse AHU units
    m.add_box(1.55, 0.25, -0.90, 2.5, 2.15, 1.55, tile_m=tile)
    m.add_box(1.55, 2.40, -0.90, 2.62, 0.16, 1.67, tile_m=tile)
    m.add_box(1.70, 0.25, 1.05, 2.1, 1.70, 1.30, tile_m=tile)
    m.add_box(1.70, 1.95, 1.05, 2.22, 0.14, 1.42, tile_m=tile)

    # Connecting rectangular duct manifold + vertical riser elbows
    m.add_box(-0.15, 1.35, -0.85, 1.4, 0.65, 0.65, tile_m=tile)
    m.add_box(0.15, 1.05, 0.95, 1.5, 0.55, 0.55, tile_m=tile)
    m.add_box(-0.45, 0.25, 0.95, 0.55, 1.35, 0.55, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_skybridge() -> MeshBuilder:
    m = MeshBuilder("skybridge")
    tile = 6.0

    # Structural bottom girder deck (24 x 4.0 x 0.65 m)
    m.add_box(0.0, 0.0, 0.0, 24.0, 0.65, 4.0, tile_m=tile)
    # Roof canopy (3.90..4.50 m)
    m.add_box(0.0, 3.90, 0.0, 24.0, 0.40, 4.0, tile_m=tile)
    m.add_box(0.0, 4.30, 0.0, 23.4, 0.20, 3.2, tile_m=tile)
    # End bulkhead collars
    m.add_box(-11.6, 0.65, 0.0, 0.8, 3.25, 4.0, tile_m=tile)
    m.add_box(11.6, 0.65, 0.0, 0.8, 3.25, 4.0, tile_m=tile)

    # Recessed glazed corridor enclosure (z in [-1.62, 1.62], y in [0.65, 3.90])
    m.add_box(0.0, 0.65, 0.0, 22.4, 3.25, 3.24, tile_m=tile)

    # Side Warren steel truss chords & diagonals along 6 bays (4 m each, x in [-11.2, 11.2])
    bays = 6
    x_start, x_end = -11.2, 11.2
    dx = (x_end - x_start) / bays
    for sz in (-1.85, 1.85):
        # Top & bottom outer truss chords
        m.add_box(0.0, 0.65, sz, 22.8, 0.24, 0.28, tile_m=tile)
        m.add_box(0.0, 3.66, sz, 22.8, 0.24, 0.28, tile_m=tile)
        for i in range(bays + 1):
            vx = x_start + i * dx
            m.add_box(vx, 0.65, sz, 0.24, 3.25, 0.26, tile_m=tile)
        for i in range(bays):
            xa = x_start + i * dx
            xb = x_start + (i + 1) * dx
            ya, yb = (0.78, 3.75) if (i % 2 == 0) else (3.75, 0.78)
            m.add_swept_profile([(xa, ya, sz), (xb, yb, sz)], [(0.11, 0.11), (0.11, 0.11)], segs=4, tile_m=tile, smooth=False)

    m.center_xz_and_ground()
    return m


def build_viaduct_span() -> MeshBuilder:
    m = MeshBuilder("viaduct_span")
    tile = 12.0

    # Twin tapered concrete piers at x = -8.0 and +8.0
    for px in (-8.0, 8.0):
        # Footing plinth (0..0.9 m)
        f_poly = _chamfer_rect(1.5, 2.3, 0.3, cx=px, cz=0.0)
        m.add_prism_loft(f_poly, 0.0, f_poly, 0.9, tile_m=tile)
        # Tapered shaft (0.9..7.3 m)
        s0 = _chamfer_rect(1.25, 1.95, 0.25, cx=px, cz=0.0)
        s1 = _chamfer_rect(1.05, 1.65, 0.22, cx=px, cz=0.0)
        m.add_prism_loft(s0, 0.9, s1, 7.3, tile_m=tile)
        # Hammerhead flared pier cap (7.3..8.6 m)
        c0 = _chamfer_rect(1.15, 1.85, 0.22, cx=px, cz=0.0)
        c1 = _chamfer_rect(1.35, 4.20, 0.28, cx=px, cz=0.0)
        m.add_prism_loft(c0, 7.3, c1, 8.6, tile_m=tile)

    # Box-girder deck spine along X (x in [-16, 16], y in [8.6, 10.1], z flares from +-3.1 to +-5.0)
    # Use swept trapezoid cross-section in YZ extruded along X
    # Bottom corners z=-3.1..+3.1 at y=8.6, top deck corners z=-5.0..+5.0 at y=10.1
    pts_yz = [(-3.1, 8.6), (3.1, 8.6), (5.0, 9.75), (5.0, 10.1), (-5.0, 10.1), (-5.0, 9.75)]
    for i in range(len(pts_yz)):
        j = (i + 1) % len(pts_yz)
        y0, z0 = pts_yz[i][1], pts_yz[i][0]
        y1, z1 = pts_yz[j][1], pts_yz[j][0]
        # Outward normal in YZ
        dy, dz = y1 - y0, z1 - z0
        ny, nz = -dz, dy
        m.add_quad_flat((-16.0, y0, z0), (16.0, y0, z0), (16.0, y1, z1), (-16.0, y1, z1), expected_normal=(0.0, ny, nz), tile_m=tile)
    # End caps at x = -16 and x = +16
    for sx, nx in ((-16.0, -1.0), (16.0, 1.0)):
        # Split trapezoid into 2 quads (lower trapezoid + upper rect)
        m.add_quad_flat((sx, 8.6, -3.1), (sx, 8.6, 3.1), (sx, 9.75, 5.0), (sx, 9.75, -5.0), expected_normal=(nx, 0, 0), tile_m=tile)
        m.add_quad_flat((sx, 9.75, -5.0), (sx, 9.75, 5.0), (sx, 10.1, 5.0), (sx, 10.1, -5.0), expected_normal=(nx, 0, 0), tile_m=tile)

    # Side safety parapet barriers (y = 10.1..11.0 m)
    m.add_box(0.0, 10.1, 4.75, 32.0, 0.90, 0.50, tile_m=tile)
    m.add_box(0.0, 10.1, -4.75, 32.0, 0.90, 0.50, tile_m=tile)
    # Dual transit rail plinths on deck
    m.add_box(0.0, 10.1, 1.80, 32.0, 0.20, 0.70, tile_m=tile)
    m.add_box(0.0, 10.1, -1.80, 32.0, 0.20, 0.70, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_road_block() -> MeshBuilder:
    """128x128 m city block slab with 16m asphalt perimeter, crosswalk UV strips, and 96x96m chamfered granite sidewalk."""
    m = MeshBuilder("road_block")
    # Trim-sheet V bands in road_*.png (PNG top-down v_png):
    #   Asphalt:   v_png in [0.04, 0.46] -> v_obj = 1 - v_png in [0.54, 0.96] (after Assimp aiProcess_FlipUVs)
    #   Sidewalk:  v_png in [0.53, 0.82] -> v_obj = 1 - v_png in [0.18, 0.47]
    #   Crosswalk: v_png in [0.87, 0.98] -> v_obj = 1 - v_png in [0.02, 0.13]

    def add_road_rect(x0: float, x1: float, z0: float, z1: float, y: float, v_png_lo: float, v_png_hi: float, u_scale: float = 8.0, swap_uv: bool = False) -> None:
        if x1 <= x0 + 1e-6 or z1 <= z0 + 1e-6:
            return
        v_lo = 1.0 - v_png_hi
        v_hi = 1.0 - v_png_lo
        if not swap_uv:
            u0, u1 = x0 / u_scale, x1 / u_scale
            uvs = [(u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi)]
        else:
            u0, u1 = z0 / u_scale, z1 / u_scale
            uvs = [(u0, v_hi), (u0, v_lo), (u1, v_lo), (u1, v_hi)]
        m.add_quad_flat((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), expected_normal=(0, 1, 0), uvs=uvs)

    # Outer 128x128 m solid asphalt skirt & bottom cap (y = 0.0..0.02 m)
    asph_uv = [(0, 0.55), (16, 0.55), (16, 0.95), (0, 0.95)]
    for (p0, p1, p2, p3, n) in (
        ((-64, 0.0, 64), (64, 0.0, 64), (64, 0.02, 64), (-64, 0.02, 64), (0, 0, 1)),
        ((64, 0.0, -64), (-64, 0.0, -64), (-64, 0.02, -64), (64, 0.02, -64), (0, 0, -1)),
        ((64, 0.0, 64), (64, 0.0, -64), (64, 0.02, -64), (64, 0.02, 64), (1, 0, 0)),
        ((-64, 0.0, -64), (-64, 0.0, 64), (-64, 0.02, 64), (-64, 0.02, -64), (-1, 0, 0)),
    ):
        m.add_quad_flat(p0, p1, p2, p3, expected_normal=n, uvs=asph_uv)
    # Bottom face at y=0.0
    m.add_quad_flat((-64, 0.0, -64), (64, 0.0, -64), (64, 0.0, 64), (-64, 0.0, 64), expected_normal=(0, -1, 0), uvs=asph_uv)

    # Top asphalt partitioned into clean non-overlapping strips at y=0.02:
    # Inner sidewalk footprint is [-48, 48] x [-48, 48] (with 4m chamfer corners, filled below)
    # Crosswalks sit near corners:
    #   North/South avenues (z in [48, 64] and [-64, -48]): crosswalks at x in [-46, -42] and [42, 46]
    #   East/West avenues (x in [48, 64] and [-64, -48]): crosswalks at z in [-46, -42] and [42, 46]
    y_asph = 0.02
    x_splits = [-64.0, -48.0, -46.0, -42.0, 42.0, 46.0, 48.0, 64.0]
    z_splits = [-64.0, -48.0, -46.0, -42.0, 42.0, 46.0, 48.0, 64.0]

    for ix in range(len(x_splits) - 1):
        xa, xb = x_splits[ix], x_splits[ix + 1]
        for iz in range(len(z_splits) - 1):
            za, zb = z_splits[iz], z_splits[iz + 1]
            # Skip interior 96x96 m (handled by raised granite sidewalk)
            if -48.0 <= xa and xb <= 48.0 and -48.0 <= za and zb <= 48.0:
                continue
            is_cw_ns = (-48.0 <= xa and xb <= 48.0) and ((xa == -46.0 and xb == -42.0) or (xa == 42.0 and xb == 46.0)) and (za >= 48.0 or zb <= -48.0)
            is_cw_ew = (-48.0 <= za and zb <= 48.0) and ((za == -46.0 and zb == -42.0) or (za == 42.0 and zb == 46.0)) and (xa >= 48.0 or xb <= -48.0)
            if is_cw_ns:
                add_road_rect(xa, xb, za, zb, y_asph, 0.87, 0.98, u_scale=8.0, swap_uv=True)
            elif is_cw_ew:
                add_road_rect(xa, xb, za, zb, y_asph, 0.87, 0.98, u_scale=8.0, swap_uv=False)
            else:
                # Tile asphalt strip smoothly within v_png [0.05, 0.45]
                if abs(xb - xa) >= abs(zb - za):
                    add_road_rect(xa, xb, za, zb, y_asph, 0.05, 0.45, u_scale=16.0, swap_uv=False)
                else:
                    add_road_rect(xa, xb, za, zb, y_asph, 0.05, 0.45, u_scale=16.0, swap_uv=True)

    # Raised 96x96 m granite sidewalk with 4.0 m chamfered corners (y = 0.02..0.22 m)
    sw_poly = _chamfer_rect(48.0, 48.0, 4.0)
    # Curb walls from y=0.02 to y=0.22 mapped to granite band (v_png [0.54, 0.62] -> v_obj [0.38, 0.46])
    n_sw = len(sw_poly)
    for i in range(n_sw):
        j = (i + 1) % n_sw
        p_a = sw_poly[i]
        p_b = sw_poly[j]
        seg_len = math.hypot(p_b[0] - p_a[0], p_b[1] - p_a[1])
        ex, ez = p_b[0] - p_a[0], p_b[1] - p_a[1]
        out_n = (-ez, 0.0, ex)
        uvs_curb = [(0.0, 0.38), (seg_len / 6.0, 0.38), (seg_len / 6.0, 0.46), (0.0, 0.46)]
        m.add_quad_flat((p_a[0], 0.02, p_a[1]), (p_b[0], 0.02, p_b[1]), (p_b[0], 0.22, p_b[1]), (p_a[0], 0.22, p_a[1]), expected_normal=out_n, uvs=uvs_curb)

    # Fill chamfered corner asphalt triangles at y=0.02 (v_png [0.08, 0.42] -> v_obj [0.58, 0.92])
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            c_outer = (sx * 48.0, 0.02, sz * 48.0)
            c_x = (sx * 44.0, 0.02, sz * 48.0)
            c_z = (sx * 48.0, 0.02, sz * 44.0)
            ni = m.add_normal((0, 1, 0))
            v0 = m.add_vertex(c_outer)
            v1 = m.add_vertex(c_x)
            v2 = m.add_vertex(c_z)
            t0 = m.add_uv((0.0, 0.92))
            t1 = m.add_uv((0.5, 0.92))
            t2 = m.add_uv((0.0, 0.58))
            m.add_tri_idx((v0, t0, ni), (v1, t1, ni), (v2, t2, ni), (0, 1, 0))

    # Top granite sidewalk deck partitioned into 8x8 m tile quads in v_png [0.53, 0.82] + 4 chamfer corner triangles
    grid_x = [-44.0 + i * 8.0 for i in range(12)]  # -44 .. +44 in 8m steps
    grid_z = [-48.0, -44.0] + [-44.0 + i * 8.0 for i in range(1, 11)] + [44.0, 48.0]
    for ix in range(len(grid_x) - 1):
        for iz in range(len(grid_z) - 1):
            add_road_rect(grid_x[ix], grid_x[ix + 1], grid_z[iz], grid_z[iz + 1], 0.22, 0.53, 0.82, u_scale=8.0)
    wing_z = [-44.0 + i * 8.0 for i in range(12)]
    for iz in range(len(wing_z) - 1):
        add_road_rect(-48.0, -44.0, wing_z[iz], wing_z[iz + 1], 0.22, 0.53, 0.82, u_scale=8.0)
        add_road_rect(44.0, 48.0, wing_z[iz], wing_z[iz + 1], 0.22, 0.53, 0.82, u_scale=8.0)
    # 4 chamfer corner sidewalk triangles at y=0.22 (v_png [0.54, 0.81] -> v_obj [0.19, 0.46])
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            p_in = (sx * 44.0, 0.22, sz * 44.0)
            p_x = (sx * 44.0, 0.22, sz * 48.0)
            p_z = (sx * 48.0, 0.22, sz * 44.0)
            ni = m.add_normal((0, 1, 0))
            v0, v1, v2 = m.add_vertex(p_in), m.add_vertex(p_x), m.add_vertex(p_z)
            t0, t1, t2 = m.add_uv((0.0, 0.46)), m.add_uv((0.5, 0.46)), m.add_uv((0.0, 0.19))
            m.add_tri_idx((v0, t0, ni), (v1, t1, ni), (v2, t2, ni), (0, 1, 0))

    m.center_xz_and_ground()
    return m


def build_streetlamp() -> MeshBuilder:
    m = MeshBuilder("streetlamp")
    tile = 2.5

    # Pole anchored at x = -0.75 so overall bbox centers cleanly around (0, 0)
    px = -0.75
    # Cast octagonal plinth (0..0.70 m)
    m.add_cylinder(px, 0.0, 0.0, 0.20, 0.16, 0.70, segs=10, tile_m=tile, smooth=True)
    # Tapered vertical shaft (0.70..6.80 m)
    m.add_cylinder(px, 0.70, 0.0, 0.11, 0.075, 6.10, segs=12, tile_m=tile, smooth=True)
    # Small rear finial counterweight bracket at x=-0.95
    m.add_box(px - 0.12, 6.65, 0.0, 0.22, 0.18, 0.14, tile_m=tile)

    # Smooth arched gooseneck arm curving from (-0.75, 6.80, 0) up to 8.50 m apex and out to (+0.78, 8.15, 0)
    spine = []
    radii = []
    steps = 12
    for i in range(steps + 1):
        t = i / steps
        x = px + 1.53 * t
        y = 6.80 + 1.70 * math.sin(math.pi * 0.65 * t) + 0.15 * t
        if y > 8.46:
            y = 8.46 - (y - 8.46) * 0.4
        spine.append((x, y, 0.0))
        r = 0.072 * (1.0 - 0.35 * t)
        radii.append((r, r))
    m.add_swept_profile(spine, radii, segs=10, tile_m=tile, smooth=True)

    # Sleek modern lantern head at tip (+0.75..+1.15, y=8.05..8.28)
    m.add_box(0.88, 8.05, 0.0, 0.56, 0.16, 0.32, tile_m=tile)
    m.add_box(0.88, 7.98, 0.0, 0.44, 0.07, 0.24, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_street_tree() -> MeshBuilder:
    m = MeshBuilder("street_tree", use_vertex_colors=True)
    tile = 4.0
    granite = (0.68, 0.68, 0.68)
    soil = (0.30, 0.24, 0.18)
    bark = (0.42, 0.30, 0.21)
    leaf_a = (0.24, 0.52, 0.27)
    leaf_b = (0.30, 0.60, 0.31)
    leaf_c = (0.20, 0.46, 0.24)

    # Chamfered granite planter box (1.8 x 1.8 m, height 0.55 m)
    outer = _chamfer_rect(0.90, 0.90, 0.18)
    m.add_prism_loft(outer, 0.0, outer, 0.48, tile_m=tile, color=granite)
    # Soil bed inside top rim
    m.add_box(0.0, 0.48, 0.0, 1.44, 0.04, 1.44, tile_m=tile, color=soil)
    # 4 planter rim curbs (y = 0.48..0.56 m)
    m.add_box(0.0, 0.48, 0.78, 1.76, 0.08, 0.22, tile_m=tile, color=granite)
    m.add_box(0.0, 0.48, -0.78, 1.76, 0.08, 0.22, tile_m=tile, color=granite)
    m.add_box(0.78, 0.48, 0.0, 0.22, 0.08, 1.34, tile_m=tile, color=granite)
    m.add_box(-0.78, 0.48, 0.0, 0.22, 0.08, 1.34, tile_m=tile, color=granite)

    # Tapered trunk + 3 primary limbs
    m.add_cylinder(0.0, 0.50, 0.0, 0.20, 0.13, 2.8, segs=10, tile_m=tile, smooth=True, color=bark)
    limb_specs = [
        ((0.0, 2.7, 0.0), (0.85, 4.3, 0.55)),
        ((0.0, 2.9, 0.0), (-0.90, 4.4, 0.45)),
        ((0.0, 2.8, 0.0), (0.10, 4.5, -0.95)),
    ]
    for p0, p1 in limb_specs:
        m.add_swept_profile([p0, p1], [(0.11, 0.11), (0.06, 0.06)], segs=8, tile_m=tile, smooth=True, color=bark)

    # Multi-tiered faceted canopy clusters (max top height = 7.0 m, radius <= 2.3 m)
    pods = [
        (0.0, 5.45, 0.0, 1.55, 1.55, 1.55, leaf_b, 11),
        (1.05, 4.65, 0.65, 1.25, 1.05, 1.25, leaf_a, 12),
        (-1.05, 4.75, 0.55, 1.25, 1.10, 1.25, leaf_c, 13),
        (0.15, 4.85, -1.05, 1.25, 1.10, 1.25, leaf_a, 14),
        (0.0, 6.20, 0.0, 1.05, 0.80, 1.05, leaf_b, 15),
    ]
    for px, py, pz, rx, ry, rz, col, sd in pods:
        m.add_faceted_pod(px, py, pz, rx, ry, rz, subdivisions=1, tile_m=tile, color=col, seed=sd)

    m.center_xz_and_ground()
    return m


def build_plaza_kiosk() -> MeshBuilder:
    m = MeshBuilder("plaza_kiosk")
    tile = 4.0

    # Granite/steel curb plinth (4.0 x 2.5 x 0.14 m)
    m.add_box(0.0, 0.0, 0.0, 4.0, 0.14, 2.5, tile_m=tile)
    # 4 vertical steel frame columns
    for sx in (-1.85, 1.85):
        for sz in (-1.05, 1.05):
            m.add_box(sx, 0.14, sz, 0.14, 2.81, 0.14, tile_m=tile)
    # Rear glazed shelter wall & side windbreak wings
    m.add_box(0.0, 0.24, -1.05, 3.60, 2.66, 0.08, tile_m=tile)
    m.add_box(-1.85, 0.24, -0.10, 0.08, 2.66, 1.80, tile_m=tile)
    # Cantilevered flat beveled roof canopy (2.95..3.20 m)
    m.add_box(0.0, 2.95, 0.0, 4.0, 0.25, 2.5, tile_m=tile)
    # Interior bench + transit info totem
    m.add_box(-0.55, 0.14, -0.55, 1.80, 0.44, 0.50, tile_m=tile)
    m.add_box(1.15, 0.14, -0.55, 0.65, 2.05, 0.30, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_city_car() -> MeshBuilder:
    """Clean stylized urban sedan oriented along +Z (4.4 x 1.9 m, height 1.45 m)."""
    m = MeshBuilder("city_car")
    tile = 3.0

    # 4 wheels centered at x = +-0.80, z = +-1.32, radius = 0.32 -> y in [0.0, 0.64]
    for wx in (-0.80, 0.80):
        for wz in (-1.32, 1.32):
            # Cylinder axis is Y by default; sweep a wheel along X for clean wheel orientation!
            x_in = wx - 0.12 if wx > 0 else wx + 0.12
            x_out = wx + 0.12 if wx > 0 else wx - 0.12
            xa, xb = min(x_in, x_out), max(x_in, x_out)
            m.add_swept_profile([(xa, 0.32, wz), (xb, 0.32, wz)], [(0.32, 0.32), (0.32, 0.32)], segs=16, tile_m=tile, smooth=True)

    # Lower body chassis in 3 longitudinal lofted sections along Z (-2.20 to +2.20)
    # Keep underside clearance y=0.20..0.24 above wheel bottoms
    # Section A: rear trunk/bumper (-2.20 .. -0.80)
    m.add_box(0.0, 0.22, -1.50, 1.84, 0.64, 1.40, tile_m=tile)
    # Section B: mid cabin floor/doors (-0.80 .. +0.85)
    m.add_box(0.0, 0.20, 0.025, 1.90, 0.68, 1.65, tile_m=tile)
    # Section C: tapered hood toward +Z (+0.85 .. +2.20)
    # Use prism loft along Y for sloped front hood: bottom rectangle at y=0.22, top narrower/shorter at y=0.84
    hood_bot = [(-0.92, 2.20), (0.92, 2.20), (0.94, 0.85), (-0.94, 0.85)]
    hood_top = [(-0.82, 2.12), (0.82, 2.12), (0.90, 0.85), (-0.90, 0.85)]
    m.add_prism_loft(hood_bot, 0.22, hood_top, 0.82, tile_m=tile)

    # Upper tapered cabin greenhouse (y = 0.82..1.45 m)
    cab_bot = [(-0.84, 0.88), (0.84, 0.88), (0.84, -1.42), (-0.84, -1.42)]
    cab_top = [(-0.68, 0.28), (0.68, 0.28), (0.68, -0.92), (-0.68, -0.92)]
    m.add_prism_loft(cab_bot, 0.82, cab_top, 1.45, tile_m=tile)

    # Subtle front & rear light bars (+Z front, -Z rear)
    m.add_box(0.0, 0.56, 2.18, 1.56, 0.10, 0.06, tile_m=tile)
    m.add_box(0.0, 0.62, -2.18, 1.58, 0.10, 0.06, tile_m=tile)

    m.center_xz_and_ground()
    return m


def build_hero_prism_monument() -> MeshBuilder:
    """High-detail curved/beveled Central Plaza monument (~18x18 m, 34 m tall) for --clusters."""
    m = MeshBuilder("hero_prism_monument", use_vertex_colors=True)
    tile = 4.0
    obsidian = (0.24, 0.26, 0.30)
    brass = (0.88, 0.72, 0.42)
    crystal = (0.68, 0.88, 0.96)

    # 1. Stepped octagonal amphitheater plinth (6 concentric beveled steps, 0..3.6 m)
    for step in range(6):
        r_bot = 9.0 - step * 0.62
        r_top = r_bot - 0.12
        y0 = step * 0.60
        y1 = y0 + 0.60
        p0 = _regular_poly(r_bot, 16, rot_rad=math.pi / 16.0)
        p1 = _regular_poly(r_top, 16, rot_rad=math.pi / 16.0)
        m.add_prism_loft(p0, y0, p1, y1, tile_m=tile, smooth_sides=False, color=obsidian)

    # Pedestal drum (3.6..4.8 m) with brass cornice ring
    drum_p = _regular_poly(4.8, 24)
    m.add_prism_loft(drum_p, 3.6, drum_p, 4.5, tile_m=tile, smooth_sides=True, color=obsidian)
    ring_p = _regular_poly(5.05, 24)
    m.add_prism_loft(ring_p, 4.5, ring_p, 4.85, tile_m=tile, smooth_sides=True, color=brass)

    # 2. Four sweeping brushed-brass sculptural arch ribs (high-resolution curved sweeps)
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        rads = []
        n_arc = 28
        for i in range(n_arc + 1):
            t = i / n_arc
            # Smooth inward parabolic arch from r=6.8m at y=2.6m up to r=2.35m at y=23.5m
            rad = 6.8 * (1.0 - t) ** 1.25 + 2.35 * (1.0 - (1.0 - t) ** 1.25)
            y = 2.6 + 20.9 * (t ** 0.88)
            pts.append((rad * ca, y, rad * sa))
            w = 0.42 * (1.0 - 0.45 * t)
            rads.append((w, w * 0.72))
        m.add_swept_profile(pts, rads, segs=12, tile_m=tile, smooth=True, color=brass)

    # Elevated brass tension rings encircling the monument at y=14.5 m and y=23.3 m
    for ry, ring_r, tube_r in ((14.5, 4.15, 0.24), (23.3, 2.35, 0.22)):
        n_ring = 36
        pts = [(ring_r * math.cos(2.0 * math.pi * i / n_ring), ry, ring_r * math.sin(2.0 * math.pi * i / n_ring)) for i in range(n_ring + 1)]
        rads = [(tube_r, tube_r)] * (n_ring + 1)
        m.add_swept_profile(pts, rads, segs=10, tile_m=tile, cap_ends=False, smooth=True, color=brass)

    # 3. Faceted crystalline prism obelisk (y = 4.85..34.0 m) with beveled arris rings & subtle twist
    n_tiers = 32
    y_base, y_top = 4.85, 34.0
    # 16-sided alternating bevel profile (8 major facets + 8 narrow chamfer bevels)
    def prism_ring(r_maj: float, twist: float) -> list[tuple[float, float]]:
        pts = []
        for i in range(8):
            a0 = twist + 2.0 * math.pi * i / 8.0
            a_l = a0 - 0.10
            a_r = a0 + 0.10
            pts.append((r_maj * math.cos(a_l), -r_maj * math.sin(a_l)))
            pts.append((r_maj * math.cos(a_r), -r_maj * math.sin(a_r)))
        return pts

    for t_idx in range(n_tiers):
        f0 = t_idx / n_tiers
        f1 = (t_idx + 1) / n_tiers
        y0 = y_base + (y_top - y_base) * f0
        y1 = y_base + (y_top - y_base) * f1
        # Concave-then-tapered crystalline profile with fine facet steps
        r0 = max(0.06, 2.15 * ((1.0 - f0) ** 0.82) * (1.0 + 0.04 * math.sin(f0 * math.pi * 6.0)))
        r1 = max(0.02, 2.15 * ((1.0 - f1) ** 0.82) * (1.0 + 0.04 * math.sin(f1 * math.pi * 6.0)))
        tw0 = f0 * 0.45
        tw1 = f1 * 0.45
        m.add_prism_loft(
            prism_ring(r0, tw0),
            y0,
            prism_ring(r1, tw1),
            y1,
            tile_m=tile,
            cap_bottom=(t_idx == 0),
            cap_top=(t_idx == n_tiers - 1),
            smooth_sides=False,
            color=crystal,
        )

    # 4. Four secondary crystalline prism fins mounted around the pedestal (y=4.85..13.5 m)
    for k in range(4):
        ang = math.radians(k * 90.0)
        fx, fz = 3.25 * math.cos(ang), 3.25 * math.sin(ang)
        p_bot = _regular_poly(0.65, 6, rot_rad=ang, cx=fx, cz=fz)
        p_mid = _regular_poly(0.45, 6, rot_rad=ang, cx=fx * 0.92, cz=fz * 0.92)
        p_tip = _regular_poly(0.06, 6, rot_rad=ang, cx=fx * 0.82, cz=fz * 0.82)
        m.add_prism_loft(p_bot, 4.85, p_mid, 10.2, tile_m=tile, cap_top=False, color=crystal)
        m.add_prism_loft(p_mid, 10.2, p_tip, 13.5, tile_m=tile, cap_bottom=False, color=crystal)

    m.center_xz_and_ground()
    return m


# ---------------------------------------------------------------------------
# 4 Per-Block HLOD Proxy Builders (each 128x128 m block silhouette)
# ---------------------------------------------------------------------------

def _add_hlod_base(m: MeshBuilder) -> None:
    m.add_box(0.0, 0.0, 0.0, 128.0, 0.22, 128.0, tile_m=16.0)


def build_hlod_downtown() -> MeshBuilder:
    m = MeshBuilder("hlod_downtown")
    _add_hlod_base(m)
    # 4 tall towers at 4-quadrant lot centers (+-24, +-24), heights 90..145 m
    specs = [
        (-24.0, -24.0, 28.0, 28.0, 145.0, True),
        (24.0, -24.0, 26.0, 26.0, 118.0, False),
        (-24.0, 24.0, 26.0, 26.0, 104.0, False),
        (24.0, 24.0, 28.0, 26.0, 92.0, True),
    ]
    for cx, cz, w, d, h, has_spire in specs:
        # Podium + shaft + setback crown
        m.add_box(cx, 0.22, cz, w + 4.0, 9.0, d + 4.0, tile_m=12.0)
        shaft_h = h * (0.72 if has_spire else 0.82)
        m.add_box(cx, 9.22, cz, w, shaft_h - 9.22, d, tile_m=12.0)
        crown_h = h * (0.86 if has_spire else 1.0)
        m.add_box(cx, shaft_h, cz, w * 0.72, crown_h - shaft_h, d * 0.72, tile_m=12.0)
        if has_spire:
            m.add_cylinder(cx, crown_h, cz, 2.2, 0.3, h - crown_h, segs=6, tile_m=12.0, smooth=False)
    m.center_xz_and_ground()
    return m


def build_hlod_midtown() -> MeshBuilder:
    m = MeshBuilder("hlod_midtown")
    _add_hlod_base(m)
    # 4 mid-tall Art-Deco/brutalist towers at (+-24, +-24), heights 48..80 m
    specs = [
        (-24.0, -24.0, 24.0, 24.0, 80.0),
        (24.0, -24.0, 26.0, 22.0, 66.0),
        (-24.0, 24.0, 24.0, 24.0, 58.0),
        (24.0, 24.0, 26.0, 22.0, 48.0),
    ]
    for cx, cz, w, d, h in specs:
        m.add_box(cx, 0.22, cz, w + 2.0, 8.0, d + 2.0, tile_m=12.0)
        m.add_box(cx, 8.22, cz, w, h * 0.68 - 8.22, d, tile_m=12.0)
        m.add_box(cx, h * 0.68, cz, w * 0.76, h * 0.20, d * 0.76, tile_m=12.0)
        m.add_box(cx, h * 0.88, cz, w * 0.54, h * 0.12, d * 0.54, tile_m=12.0)
    m.center_xz_and_ground()
    return m


def build_hlod_residential() -> MeshBuilder:
    m = MeshBuilder("hlod_residential")
    _add_hlod_base(m)
    # 6 midrise perimeter buildings inside 96x96 m buildable lot, heights 20..34 m
    specs = [
        (-26.0, -32.0, 26.0, 16.0, 34.0),
        (16.0, -32.0, 36.0, 16.0, 24.0),
        (-34.0, 2.0, 16.0, 36.0, 26.0),
        (34.0, 2.0, 16.0, 36.0, 28.0),
        (-20.0, 32.0, 36.0, 16.0, 22.0),
        (24.0, 32.0, 28.0, 16.0, 20.0),
    ]
    for cx, cz, w, d, h in specs:
        m.add_box(cx, 0.22, cz, w, h - 2.22, d, tile_m=12.0)
        m.add_box(cx - w * 0.2, h - 2.0, cz, 5.5, 2.0, 4.5, tile_m=12.0)
    m.center_xz_and_ground()
    return m


def build_hlod_waterfront() -> MeshBuilder:
    m = MeshBuilder("hlod_waterfront")
    _add_hlod_base(m)
    # Terraced waterfront promenade & low coastal pavilions (heights 10..26 m)
    m.add_box(0.0, 0.22, -8.0, 92.0, 1.50, 72.0, tile_m=12.0)
    m.add_box(-6.0, 1.72, -14.0, 68.0, 1.48, 48.0, tile_m=12.0)
    # Low coastal pavilions
    m.add_box(-22.0, 3.20, -18.0, 28.0, 22.8, 20.0, tile_m=12.0)  # top 26.0 m
    m.add_box(18.0, 3.20, -16.0, 26.0, 14.8, 18.0, tile_m=12.0)   # top 18.0 m
    m.add_box(-16.0, 3.20, 18.0, 24.0, 10.8, 14.0, tile_m=12.0)   # top 14.0 m
    m.add_box(20.0, 3.20, 18.0, 22.0, 6.8, 14.0, tile_m=12.0)     # top 10.0 m
    m.center_xz_and_ground()
    return m


# ---------------------------------------------------------------------------
# Archetype Catalog + Manifest Metadata
# ---------------------------------------------------------------------------

ARCHETYPES: list[tuple[str, Callable[[], MeshBuilder], dict]] = [
    ("tower_deco", build_tower_deco, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.4, "window_scale_y": 3.8,
        "roughness": 0.62, "metallic": 0.08, "lod1": 190.0, "lod2": 360.0, "min_dist": 0.0, "max_dist": 490.0, "casts_shadows": True,
    }),
    ("tower_glass", build_tower_glass, {
        "tex": "glass", "window_mode": 1, "window_scale_x": 2.8, "window_scale_y": 3.6,
        "roughness": 0.88, "metallic": 0.90, "lod1": 210.0, "lod2": 390.0, "min_dist": 0.0, "max_dist": 520.0, "casts_shadows": True,
    }),
    ("tower_brutalist", build_tower_brutalist, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.6, "window_scale_y": 4.0,
        "roughness": 0.78, "metallic": 0.06, "lod1": 180.0, "lod2": 340.0, "min_dist": 0.0, "max_dist": 480.0, "casts_shadows": True,
    }),
    ("midrise_block", build_midrise_block, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.2, "window_scale_y": 3.4,
        "roughness": 0.72, "metallic": 0.06, "lod1": 150.0, "lod2": 290.0, "min_dist": 0.0, "max_dist": 420.0, "casts_shadows": True,
    }),
    ("podium_arcade", build_podium_arcade, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 4.0, "window_scale_y": 3.6,
        "roughness": 0.66, "metallic": 0.10, "lod1": 140.0, "lod2": 280.0, "min_dist": 0.0, "max_dist": 400.0, "casts_shadows": True,
    }),
    ("roof_spire", build_roof_spire, {
        "tex": "metal", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.85, "metallic": 0.95, "lod1": 180.0, "lod2": 340.0, "min_dist": 0.0, "max_dist": 480.0, "casts_shadows": True,
    }),
    ("roof_hvac", build_roof_hvac, {
        "tex": "metal", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.90, "metallic": 0.88, "lod1": 90.0, "lod2": 180.0, "min_dist": 0.0, "max_dist": 260.0, "casts_shadows": True,
    }),
    ("skybridge", build_skybridge, {
        "tex": "glass", "window_mode": 1, "window_scale_x": 2.4, "window_scale_y": 3.2,
        "roughness": 0.82, "metallic": 0.85, "lod1": 150.0, "lod2": 280.0, "min_dist": 0.0, "max_dist": 400.0, "casts_shadows": True,
    }),
    ("viaduct_span", build_viaduct_span, {
        "tex": "facade", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.80, "metallic": 0.06, "lod1": 160.0, "lod2": 320.0, "min_dist": 0.0, "max_dist": 450.0, "casts_shadows": True,
    }),
    ("road_block", build_road_block, {
        "tex": "road", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.92, "metallic": 0.04, "lod1": 240.0, "lod2": 450.0, "min_dist": 0.0, "max_dist": 650.0, "casts_shadows": False,
    }),
    ("streetlamp", build_streetlamp, {
        "tex": "metal", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.78, "metallic": 0.92, "lod1": 75.0, "lod2": 150.0, "min_dist": 0.0, "max_dist": 220.0, "casts_shadows": True,
    }),
    ("street_tree", build_street_tree, {
        "tex": "facade", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.85, "metallic": 0.02, "lod1": 85.0, "lod2": 170.0, "min_dist": 0.0, "max_dist": 250.0, "casts_shadows": True,
    }),
    ("plaza_kiosk", build_plaza_kiosk, {
        "tex": "glass", "window_mode": 1, "window_scale_x": 2.0, "window_scale_y": 2.8,
        "roughness": 0.84, "metallic": 0.86, "lod1": 80.0, "lod2": 160.0, "min_dist": 0.0, "max_dist": 240.0, "casts_shadows": True,
    }),
    ("city_car", build_city_car, {
        "tex": "metal", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.70, "metallic": 0.90, "lod1": 70.0, "lod2": 140.0, "min_dist": 0.0, "max_dist": 210.0, "casts_shadows": True,
    }),
    ("hero_prism_monument", build_hero_prism_monument, {
        "tex": "metal", "window_mode": 0, "window_scale_x": 1.0, "window_scale_y": 1.0,
        "roughness": 0.72, "metallic": 0.92, "lod1": 240.0, "lod2": 600.0, "min_dist": 0.0, "max_dist": 1800.0, "casts_shadows": True,
        "scene_hero": True,
    }),
    ("hlod_downtown", build_hlod_downtown, {
        "tex": "glass", "window_mode": 1, "window_scale_x": 3.4, "window_scale_y": 4.0,
        "roughness": 0.80, "metallic": 0.65, "lod1": 700.0, "lod2": 1400.0, "min_dist": 420.0, "max_dist": 2400.0, "casts_shadows": True,
    }),
    ("hlod_midtown", build_hlod_midtown, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.4, "window_scale_y": 3.8,
        "roughness": 0.72, "metallic": 0.10, "lod1": 700.0, "lod2": 1400.0, "min_dist": 420.0, "max_dist": 2400.0, "casts_shadows": True,
    }),
    ("hlod_residential", build_hlod_residential, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.2, "window_scale_y": 3.4,
        "roughness": 0.76, "metallic": 0.06, "lod1": 700.0, "lod2": 1400.0, "min_dist": 420.0, "max_dist": 2400.0, "casts_shadows": True,
    }),
    ("hlod_waterfront", build_hlod_waterfront, {
        "tex": "facade", "window_mode": 1, "window_scale_x": 3.8, "window_scale_y": 3.6,
        "roughness": 0.74, "metallic": 0.12, "lod1": 700.0, "lod2": 1400.0, "min_dist": 420.0, "max_dist": 2400.0, "casts_shadows": True,
    }),
]


def cook_all(cook_exe: Path) -> None:
    if not cook_exe.is_file():
        raise FileNotFoundError(f"PhasmaCook.exe not found at {cook_exe}")
    CITY_DIR.mkdir(parents=True, exist_ok=True)
    batch_manifest = SOURCE_DIR / "_cook_batch.txt"

    instanced_lines = []
    hero_pair = None
    for name, _, meta in ARCHETYPES:
        src = SOURCE_DIR / f"{name}.obj"
        out = CITY_DIR / f"{name}.pemesh"
        if meta.get("scene_hero"):
            hero_pair = (src, out)
        else:
            instanced_lines.append(f"{src}\t{out}")

    batch_manifest.write_text("\n".join(instanced_lines) + "\n", encoding="utf-8")
    print(f"[cook] batch cooking {len(instanced_lines)} meshes via {cook_exe}...")
    try:
        res = subprocess.run([str(cook_exe), "--batch", str(batch_manifest)], cwd=str(cook_exe.parent), check=False)
        if res.returncode != 0:
            raise RuntimeError(f"PhasmaCook --batch failed with exit code {res.returncode}")
    finally:
        if batch_manifest.exists():
            batch_manifest.unlink()

    if hero_pair is not None:
        src, out = hero_pair
        print(f"[cook] cooking hero mesh with --clusters: {src.name} -> {out.name}...")
        res_hero = subprocess.run(
            [str(cook_exe), str(src), str(out), "--clusters"],
            cwd=str(cook_exe.parent),
            check=False,
        )
        if res_hero.returncode != 0:
            raise RuntimeError(f"PhasmaCook --clusters failed with exit code {res_hero.returncode}")


def verify_outputs() -> None:
    """Verify all 12 PNG textures and all 19 cooked .pemesh files (header, streams, non-empty)."""
    import struct

    expected_tex = [
        f"{prefix}_{kind}.png"
        for prefix in ("facade", "glass", "road", "metal")
        for kind in ("albedo", "normal", "mr")
    ]
    print(f"[verify] checking {len(expected_tex)} PNG textures...")
    for fname in expected_tex:
        p = TEX_DIR / fname
        if not p.is_file():
            raise FileNotFoundError(f"Missing texture: {p}")
        with Image.open(p) as im:
            w, h = im.size
            assert (w, h) == (TEX_SIZE, TEX_SIZE), f"{fname} size {im.size} != {(TEX_SIZE, TEX_SIZE)}"
            assert im.mode in ("RGB", "RGBA"), f"{fname} unexpected mode {im.mode}"
        print(f"  {fname:20s} {w}x{h} {im.mode:4s} {p.stat().st_size:8d} bytes")

    print(f"[verify] checking {len(ARCHETYPES)} .pemesh files...")
    for name, _, _ in ARCHETYPES:
        p = CITY_DIR / f"{name}.pemesh"
        if not p.is_file():
            raise FileNotFoundError(f"Missing .pemesh: {p}")
        size = p.stat().st_size
        assert size > 64, f"{name}.pemesh too small: {size} bytes"
        with p.open("rb") as f:
            # Header: char[4] + 11 uint32
            hdr = f.read(4 + 11 * 4)
            magic, ver, flags, sv, sp, sa, stream_cnt, mesh_cnt, node_cnt, mat_cnt, bone_cnt, clip_cnt = struct.unpack(
                "<4s11I", hdr
            )
            assert magic == b"PEMS", f"{name}.pemesh bad magic {magic!r}"
            assert mesh_cnt >= 1, f"{name}.pemesh meshCount={mesh_cnt}"
            streams = [struct.unpack("<4I", f.read(16)) for _ in range(stream_cnt)]
            v_count = next(c for fmt, _, c, _ in streams if fmt == 0)
            i_count = next(c for fmt, _, c, _ in streams if fmt == 3)
        print(f"  {name:22s} ver={ver} meshes={mesh_cnt} verts={v_count:5d} tris={i_count // 3:5d} bytes={size:7d}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build NeonMetropolis city kit meshes, PBR textures, and manifest.")
    ap.add_argument("--cook", action="store_true", help="Cook all generated meshes to .pemesh using PhasmaCook.")
    ap.add_argument("--verify", action="store_true", help="Verify cooked .pemesh and .png outputs.")
    ap.add_argument("--cook-exe", type=Path, default=DEFAULT_COOK_EXE, help="Path to PhasmaCook.exe.")
    args = ap.parse_args()

    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    CITY_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    print("[textures] generating 12 seamless 1024x1024 PBR trim-sheet PNGs...")
    generate_textures()

    manifest = {
        "block_size": 128.0,
        "grid_size": 16,
        "archetypes": {},
    }

    print(f"[meshes] generating {len(ARCHETYPES)} .obj meshes...")
    for name, builder_fn, meta in ARCHETYPES:
        mesh = builder_fn()
        stats = mesh.validate()
        obj_path = SOURCE_DIR / f"{name}.obj"
        mesh.write_obj(obj_path)
        print(
            f"  {name:22s} tris={stats['triangles']:5d} verts={stats['vertices']:5d} "
            f"size=({stats['sx']:.2f}, {stats['sy']:.2f}, {stats['sz']:.2f})"
        )

        tex = meta["tex"]
        entry = {
            "pemesh": f"Models/City/{name}.pemesh",
            "albedo_tex": f"Textures/City/{tex}_albedo.png",
            "normal_tex": f"Textures/City/{tex}_normal.png",
            "mr_tex": f"Textures/City/{tex}_mr.png",
            "window_mode": meta["window_mode"],
            "window_scale_x": meta["window_scale_x"],
            "window_scale_y": meta["window_scale_y"],
            "roughness": meta["roughness"],
            "metallic": meta["metallic"],
            "lod1": meta["lod1"],
            "lod2": meta["lod2"],
            "min_dist": meta["min_dist"],
            "max_dist": meta["max_dist"],
            "casts_shadows": meta["casts_shadows"],
            "size": [stats["sx"], stats["sy"], stats["sz"]],
        }
        if meta.get("scene_hero"):
            entry["scene_hero"] = True
        manifest["archetypes"][name] = entry

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[manifest] wrote {MANIFEST_PATH}")

    if args.cook:
        cook_all(args.cook_exe)

    if args.verify or args.cook:
        verify_outputs()

    return 0


if __name__ == "__main__":
    sys.exit(main())
