"""Viking Settlement ("Vinland / L'Anse aux Meadows") 3D PBR world & character gear builders.

Strict Visual Split enforced:
  - ZERO outlines, Freestyle, Line Art, or toon shaders on ships, buildings, terrain, water, props, or vehicles.
  - Inverted-hull outlines are applied ONLY to Viking StickmanRig25D gear/props (helmets, beards, shields, axes, hammers)
    and tagged with is_stickman_character / is_stickman_prop.
  - All world surfaces use Principled BSDF backed by cached Poly Haven / AmbientCG CC0 PBR textures & models.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import subprocess
from pathlib import Path
from typing import Any

import bmesh  # type: ignore
import bpy  # type: ignore
from mathutils import Euler, Vector  # type: ignore

from blender.config import ASSET_CACHE_DIR, hex_to_linear, link_object, set_smooth
from blender.materials import (
    import_cached_model,
    make_car_paint_material,
    make_emissive_material,
    make_leaf_canopy_material,
    make_metal_material,
    make_pbr_material,
    make_texture_card_material,
)
from blender.rig_stickman import (
    apply_inverted_hull,
    make_cel_material,
)

GEN_TEX_DIR = ASSET_CACHE_DIR / "generated_tex"


# ---------------- Custom Pillow Texture Generator (via system python3) ----------------

_VIKING_PIL_SCRIPT = r"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont

spec = json.loads(sys.argv[1])
kind = spec["kind"]
out = spec["out"]

def get_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for p in cands:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

if kind == "sail_stripes":
    im = Image.new("RGBA", (512, 512), (240, 232, 212, 255))
    d = ImageDraw.Draw(im)
    cols = 8
    sw = 512 // cols
    for i in range(cols):
        col = (168, 32, 30, 255) if i % 2 == 0 else (238, 228, 206, 255)
        d.rectangle([i * sw, 0, (i + 1) * sw, 512], fill=col)
    for y in range(0, 512, 64):
        d.line([(0, y), (512, y)], fill=(90, 55, 36, 90), width=4)
    im.save(out)

elif kind == "viking_shield":
    c1 = spec.get("c1", "#a82424")
    c2 = spec.get("c2", "#ede4cf")
    im = Image.new("RGBA", (512, 512), c1)
    d = ImageDraw.Draw(im)
    cx, cy = 256, 256
    for idx in range(8):
        a0 = idx * 45
        col = c1 if idx % 2 == 0 else c2
        d.pieslice([16, 16, 496, 496], a0, a0 + 45, fill=col)
    d.ellipse([16, 16, 496, 496], outline=(58, 62, 70, 255), width=22)
    d.ellipse([194, 194, 318, 318], fill=(135, 145, 158, 255), outline=(45, 48, 56, 255), width=8)
    im.save(out)

elif kind == "rune_marker":
    im = Image.new("RGBA", (1024, 512), (76, 52, 34, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([18, 18, 1006, 494], radius=16, outline=(196, 152, 92, 255), width=12)
    d.text((512, 118), spec.get("header", "NORSE OUTPOST"), fill=(238, 212, 164, 255), font=get_font(44), anchor="mm")
    d.text((512, 248), spec.get("main", "VINLAND"), fill=(255, 244, 214, 255), font=get_font(124), anchor="mm")
    d.text((512, 396), spec.get("sub", "c. 1000 AD • NEWFOUNDLAND"), fill=(224, 198, 150, 255), font=get_font(48), anchor="mm")
    im.save(out)

elif kind == "heritage_sign":
    im = Image.new("RGBA", (1024, 448), (44, 32, 22, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([14, 14, 1010, 434], radius=18, outline=(228, 198, 128, 255), width=12)
    d.text((512, 90), "ARCHAEOLOGICAL SURVEY • 1960", fill=(240, 214, 134, 255), font=get_font(38), anchor="mm")
    d.text((512, 212), "L'ANSE AUX MEADOWS", fill=(252, 248, 236, 255), font=get_font(74), anchor="mm")
    d.text((512, 340), "SITE 01 • NEWFOUNDLAND", fill=(214, 226, 210, 255), font=get_font(44), anchor="mm")
    im.save(out)

elif kind == "field_ledger":
    im = Image.new("RGBA", (1024, 768), (242, 233, 210, 255))
    d = ImageDraw.Draw(im)
    # Ruled notebook page
    for y in range(110, 720, 54):
        d.line([(56, y), (968, y)], fill=(176, 194, 214, 255), width=3)
    d.rectangle([0, 0, 1024, 92], fill=(42, 62, 90, 255))
    d.text((512, 46), "EXCAVATION LOG • AUGUST 1960", fill=(245, 246, 250, 255), font=get_font(36), anchor="mm")
    d.text((512, 200), "TIMELINE: 1492", fill=(95, 92, 88, 255), font=get_font(74), anchor="mm")
    # Bold red slash crossing out 1492
    d.line([(210, 240), (820, 160)], fill=(208, 36, 36, 255), width=18)
    d.line([(210, 160), (820, 240)], fill=(208, 36, 36, 255), width=18)
    # Verified stamp box
    d.rounded_rectangle([88, 320, 936, 680], radius=22, fill=(252, 248, 238, 255), outline=(178, 34, 34, 255), width=12)
    d.text((512, 420), "VIKINGS: c. 1000 AD", fill=(178, 28, 28, 255), font=get_font(78), anchor="mm")
    d.text((512, 526), "500 YEARS BEFORE COLUMBUS", fill=(24, 28, 38, 255), font=get_font(44), anchor="mm")
    d.text((512, 614), "IRON FORGE + TURF HALLS VERIFIED", fill=(42, 86, 56, 255), font=get_font(36), anchor="mm")
    im.save(out)

elif kind == "specimen_tag":
    im = Image.new("RGBA", (768, 384), (246, 240, 224, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 12, 756, 372], radius=18, outline=(36, 32, 28, 255), width=10)
    d.rectangle([12, 12, 756, 98], fill=(166, 42, 34, 255))
    d.text((384, 55), "ARTIFACT #01 • L'ANSE AUX MEADOWS", fill=(255, 248, 232, 255), font=get_font(30), anchor="mm")
    d.text((384, 184), "NORSE BRONZE PIN", fill=(22, 24, 30, 255), font=get_font(62), anchor="mm")
    d.text((384, 294), "STRATA: c. 1000 AD", fill=(142, 40, 32, 255), font=get_font(48), anchor="mm")
    im.save(out)
"""


def generate_viking_texture(spec: dict[str, Any]) -> Path:
    GEN_TEX_DIR.mkdir(parents=True, exist_ok=True)
    canon = json.dumps(spec, sort_keys=True)
    digest = hashlib.md5(canon.encode()).hexdigest()[:12]
    kind = spec["kind"]
    out_path = GEN_TEX_DIR / f"vk_{kind}_{digest}.png"
    if out_path.exists():
        return out_path
    payload = dict(spec)
    payload["out"] = str(out_path)
    subprocess.run(["python3", "-c", _VIKING_PIL_SCRIPT, json.dumps(payload)], check=True)
    return out_path


# ---------------- Geometry Primitives (NO Outlines on World) ----------------

def _box(name: str, sx: float, sy: float, sz: float, bevel: float = 0.0, subsurf: int = 0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    set_smooth(obj)
    if bevel > 0.0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
    if subsurf > 0:
        s = obj.modifiers.new("Subsurf", "SUBSURF")
        s.levels = subsurf
        s.render_levels = subsurf
    return obj


def _cyl(name: str, r1: float, r2: float, depth: float, segs: int = 20):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    set_smooth(obj)
    return obj


def _uv_plane(
    name: str,
    w: float = 1.0,
    h: float = 1.0,
    seg_x: int = 1,
    seg_y: int = 1,
    width: float | None = None,
    height: float | None = None,
    length: float | None = None,
):
    w = width if width is not None else w
    h = height if height is not None else (length if length is not None else h)
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    grid = []
    for j in range(seg_y + 1):
        vf = j / seg_y
        y = (vf - 0.5) * h
        row = [bm.verts.new(((i / seg_x - 0.5) * w, y, 0.0)) for i in range(seg_x + 1)]
        grid.append(row)
    for j in range(seg_y):
        for i in range(seg_x):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for loop, uv in zip(f.loops, [(i / seg_x, j / seg_y), ((i + 1) / seg_x, j / seg_y), ((i + 1) / seg_x, (j + 1) / seg_y), (i / seg_x, (j + 1) / seg_y)]):
                loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    set_smooth(obj)
    return obj


def _uv_card_vertical(name: str, w: float, h: float):
    """Vertical card in XZ plane facing -Y."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    v0 = bm.verts.new((-w * 0.5, 0.0, -h * 0.5))
    v1 = bm.verts.new((w * 0.5, 0.0, -h * 0.5))
    v2 = bm.verts.new((w * 0.5, 0.0, h * 0.5))
    v3 = bm.verts.new((-w * 0.5, 0.0, h * 0.5))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(name, mesh)


# ---------------- Fjord Ocean & Coastal Terrain ----------------

def make_ocean_material(name: str = "NordicOceanMat", dusk: bool = False):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (360, 0)
    bsdf.inputs["Base Color"].default_value = hex_to_linear("#0b2436" if dusk else "#0f3246")
    bsdf.inputs["Roughness"].default_value = 0.09 if dusk else 0.13
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.72
    bsdf.inputs["Coat Weight"].default_value = 0.55
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, -100)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.8
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.55
    n1.location = (-400, 40)
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 7.5
    n2.inputs["Detail"].default_value = 4.0
    n2.location = (-400, -220)
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    mix_h = nt.nodes.new("ShaderNodeMath")
    mix_h.operation = "ADD"
    mix_h.location = (-160, -80)
    nt.links.new(n1.outputs["Fac"], mix_h.inputs[0])
    nt.links.new(n2.outputs["Fac"], mix_h.inputs[1])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.12
    bump.location = (80, -120)
    nt.links.new(mix_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_fjord_coast(
    name: str = "FjordCoast",
    collection=None,
    shore_y: float = 0.0,
    dusk: bool = False,
    seed: int = 11,
    include_mounds: bool = False,
):
    """Build realistic PBR rocky coastline, Atlantic ocean waves, distant headland ridges, and CC0 rocks."""
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)

    # 1) Choppy North Atlantic Ocean plane (y < shore_y + 1.5, extending deep out to sea)
    ocean = _uv_plane(f"{name}_Ocean", width=180.0, length=180.0, seg_x=40, seg_y=40)
    bm = bmesh.new()
    bm.from_mesh(ocean.data)
    for v in bm.verts:
        wx, wy = v.co.x, v.co.y
        v.co.z = -0.18 + 0.12 * math.sin(wx * 0.45 + wy * 0.65) + 0.06 * math.cos(wx * 1.1 - wy * 0.9)
    bm.to_mesh(ocean.data)
    bm.free()
    ocean.data.materials.append(make_ocean_material(f"{name}_OceanMat_{'Dusk' if dusk else 'Day'}", dusk=dusk))
    set_smooth(ocean)
    link_object(ocean, collection)
    ocean.parent = root
    ocean.location = (0.0, shore_y - 78.0, 0.0)

    # 2) Sloping rocky/grassy Newfoundland coastline (flat terrace z=0.0 for y >= shore_y + 8.0, sloping into sea)
    coast = _uv_plane(f"{name}_ShoreTerrain", width=140.0, length=110.0, seg_x=40, seg_y=36)
    bm = bmesh.new()
    bm.from_mesh(coast.data)
    rng = random.Random(seed)
    for v in bm.verts:
        lx = v.co.x
        wy = v.co.y + shore_y + 46.0
        ly = wy - (shore_y - 4.0)  # 0 at sea edge, 12 at terrace start (shore_y + 8.0)
        if ly <= 12.0:
            t = max(0.0, ly / 12.0)
            z = -0.88 * (1.0 - t) + 0.08 * math.sin(lx * 0.35 + wy * 0.4) * (1.0 - t * 0.6)
        else:
            z = 0.0
            if include_mounds and shore_y + 10.0 <= wy <= shore_y + 28.0 and -9.5 <= lx <= 9.5:
                # 1960 buried turf-wall rectangular earth ridges!
                ridge_a = math.exp(-((wy - (shore_y + 14.0)) ** 2) / 2.8) * (1.0 if abs(lx) < 5.2 else 0.0)
                ridge_b = math.exp(-((wy - (shore_y + 21.0)) ** 2) / 2.8) * (1.0 if abs(lx + 1.2) < 4.4 else 0.0)
                z += 0.58 * (ridge_a + ridge_b)
        flank = max(0.0, (abs(lx) - 16.0) * 0.16)
        v.co.z = z + flank
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(coast.data)
    bm.free()

    mat_coast = make_pbr_material(
        f"{name}_CoastMat",
        "mud_rocks" if not include_mounds else "grass_ground",
        uv_scale=(18.0, 14.0, 1.0),
        box_mapping=False,
        tint_hex="#688255" if not dusk else "#4e5e46",
        roughness_scale=1.05,
    )
    coast.data.materials.append(mat_coast)
    link_object(coast, collection)
    coast.parent = root
    coast.location = (0.0, shore_y + 46.0, 0.0)

    # 3) Distant misty fjord cliffs / organic craggy sea stacks
    mat_cliff = make_pbr_material(f"{name}_CliffMat", "coastal_rocks", uv_scale=(0.25, 0.25, 0.25), tint_hex="#556069", roughness_scale=1.05)
    for idx, (cx, cy, rad, sz) in enumerate([
        (-28.0, shore_y - 36.0, 9.5, 11.5),
        (32.0, shore_y - 42.0, 11.0, 14.0),
        (-36.0, shore_y + 42.0, 12.0, 14.5),
        (38.0, shore_y + 48.0, 13.0, 16.5),
    ]):
        mesh_cl = bpy.data.meshes.new(f"{name}_SeaStackMesh_{idx}")
        bm_cl = bmesh.new()
        bmesh.ops.create_icosphere(bm_cl, subdivisions=3, radius=1.0)
        for v in bm_cl.verts:
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            ang = math.atan2(vy, vx)
            ridge = 0.78 + 0.28 * math.sin(ang * 3.0 + idx * 1.4 + vz * 2.1) + 0.16 * math.cos(vx * 5.2 - vy * 4.4)
            z_norm = (vz + 1.0) * 0.5
            taper = max(0.28, 1.25 - 0.85 * (z_norm ** 1.25))
            v.co.x = vx * rad * ridge * taper
            v.co.y = vy * rad * 0.82 * ridge * taper
            v.co.z = z_norm * sz * (0.85 + 0.22 * math.sin(vx * 3.1 + idx)) - 0.5
        bmesh.ops.recalc_face_normals(bm_cl, faces=bm_cl.faces)
        bm_cl.to_mesh(mesh_cl)
        bm_cl.free()
        cl = bpy.data.objects.new(f"{name}_SeaStack_{idx}", mesh_cl)
        cl.data.materials.append(mat_cliff)
        link_object(cl, collection)
        cl.parent = root
        cl.location = (cx, cy, 0.0)
        cl.rotation_euler = (0.0, 0.0, rng.uniform(-0.6, 0.6))

    # 4) CC0 Poly Haven coastal boulders (compact 1.2-2.6m rocks cleanly placed along outer cove edges)
    rock_placements = [
        ("boulder_moss", (-8.5, shore_y - 0.5, -0.05), 0.7, 1.25),
        ("coast_rock_b", (8.2, shore_y + 0.5, -0.10), 2.1, 0.65),
        ("boulder_moss", (-10.2, shore_y + 6.5, 0.0), 1.4, 1.35),
        ("coast_rock_b", (10.5, shore_y + 7.2, 0.0), 3.0, 0.70),
    ]
    for idx, (role, loc, rz, sc) in enumerate(rock_placements):
        try:
            proto_name = f"__ProtoRock_{role}"
            proto_parent = bpy.data.objects.get(proto_name)
            if proto_parent is None:
                proto_parent = import_cached_model(role, proto_name, collection=collection, location=loc, rotation_z=rz, scale=sc)
                proto_parent.parent = root
                for ch in list(bpy.data.objects):
                    if ch.parent == proto_parent and ch.type == "MESH":
                        dec = ch.modifiers.new("DecimateFast", "DECIMATE")
                        dec.ratio = 0.25
            else:
                r_inst = bpy.data.objects.new(f"{name}_Rock_{idx}", None)
                link_object(r_inst, collection)
                r_inst.parent = root
                r_inst.location = loc
                r_inst.rotation_euler = (0.0, 0.0, rz)
                r_inst.scale = (sc, sc, sc)
                for p_i, ch in enumerate(bpy.data.objects):
                    if ch.parent == proto_parent and ch.type == "MESH":
                        dup = ch.copy()
                        dup.name = f"{name}_Rock_{idx}_{p_i}"
                        link_object(dup, collection)
                        dup.parent = r_inst
        except Exception:
            pass

    return root


# ---------------- Nordic Pine / Spruce Trees (Zero Outlines) ----------------

def add_nordic_pines(collection, placements: list[tuple[float, float, float]], preset: str = "daylight_vivid", parent_obj=None):
    mat_bark = make_pbr_material(f"NordicBark_{preset}", "tree_bark", uv_scale=(2.0, 2.0, 2.0), roughness_scale=1.1)
    if preset == "dusk_purple_gold":
        ca, cb = "#1a3326", "#465e32"
    elif preset == "rain_overcast":
        ca, cb = "#172d22", "#2e4838"
    else:
        ca, cb = "#1b4624", "#377234"
    mat_needles = make_leaf_canopy_material(f"NordicNeedles_{preset}", ca, cb, subsurface=0.32)

    trees = []
    for idx, (tx, ty, sc) in enumerate(placements):
        tr = bpy.data.objects.new(f"NordicPine_{preset}_{idx}", None)
        link_object(tr, collection)
        tr.location = (tx, ty, 0.0)
        tr.scale = (sc, sc, sc)
        if parent_obj is not None:
            tr.parent = parent_obj

        trunk = _cyl(f"NordicPineTrunk_{idx}", 0.22, 0.07, 4.8, segs=12)
        trunk.data.materials.append(mat_bark)
        link_object(trunk, collection)
        trunk.parent = tr
        trunk.location = (0.0, 0.0, 2.4)

        # Tiered ruffled conical pine boughs
        bm = bmesh.new()
        rng = random.Random(700 + idx * 13)
        for tier in range(5):
            z_base = 1.45 + tier * 0.78
            rad = 1.65 * (1.0 - tier * 0.16)
            h_tier = 1.25 - tier * 0.08
            sub = bmesh.new()
            bmesh.ops.create_cone(sub, cap_ends=True, cap_tris=False, segments=14, radius1=rad, radius2=0.14, depth=h_tier)
            for v in sub.verts:
                ang = math.atan2(v.co.y, v.co.x)
                wob = 1.0 + 0.14 * math.sin(ang * 5.0 + tier * 1.4) + rng.uniform(-0.04, 0.04)
                v.co.x *= wob
                v.co.y *= wob
                v.co.z += z_base + h_tier * 0.45
            vmap = {v.index: bm.verts.new(v.co) for v in sub.verts}
            for f in sub.faces:
                bm.faces.new([vmap[v.index] for v in f.verts])
            sub.free()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        cmesh = bpy.data.meshes.new(f"NordicPineCanopyMesh_{idx}")
        bm.to_mesh(cmesh)
        bm.free()
        canopy = bpy.data.objects.new(f"NordicPineCanopy_{idx}", cmesh)
        canopy.data.materials.append(mat_needles)
        set_smooth(canopy)
        link_object(canopy, collection)
        canopy.parent = tr
        trees.append(tr)
    return trees


# ---------------- Detailed 3D Viking Longship (Zero Outlines) ----------------

class VikingLongship:
    def __init__(self, root, oars_l: list, oars_r: list, sail_obj):
        self.root = root
        self.oars_l = oars_l
        self.oars_r = oars_r
        self.sail = sail_obj

    def animate(self, f: int, row_speed: float = 0.18, bob_amp: float = 0.06) -> None:
        # Gentle pitch & heave on waves
        self.root.rotation_euler[0] = math.radians(math.sin(f * 0.09) * 1.8)
        self.root.rotation_euler[1] = math.radians(math.cos(f * 0.07) * 1.4)
        self.root.location[2] = math.sin(f * 0.11) * bob_amp
        for idx, oar in enumerate(self.oars_l):
            ph = f * row_speed + idx * 0.15
            oar.rotation_euler[0] = math.radians(math.sin(ph) * 14.0)
            oar.rotation_euler[2] = math.radians(-18.0 + math.cos(ph) * 16.0)
        for idx, oar in enumerate(self.oars_r):
            ph = f * row_speed + idx * 0.15
            oar.rotation_euler[0] = math.radians(math.sin(ph) * 14.0)
            oar.rotation_euler[2] = math.radians(18.0 - math.cos(ph) * 16.0)


def build_viking_longship(name: str = "VikingLongship", collection=None, include_sail: bool = True) -> VikingLongship:
    """Build a detailed clinker-planked Norse longship with dragon prow, striped sail, shields & oars."""
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)

    mat_wood = make_pbr_material(f"{name}_HullPlanks", "boat_planks", uv_scale=(0.8, 0.8, 0.8), roughness_scale=0.88)
    mat_dark_wood = make_pbr_material(f"{name}_DarkTimber", "tree_bark", uv_scale=(1.2, 1.2, 1.2), tint_hex="#5c3b24")
    mat_iron = make_metal_material(f"{name}_Iron", "#363b42", roughness=0.45, metallic=0.88)
    sail_png = generate_viking_texture({"kind": "sail_stripes"})
    mat_sail = make_texture_card_material(f"{name}_SailMat", sail_png, roughness=0.85, coat_weight=0.0)

    # 1) Lofted hollow clinker hull along Y (-5.2 stern .. +5.2 prow)
    stations = [
        (-5.2, 0.05, 0.06, 0.52, 1.25),
        (-4.0, 0.45, 0.72, 0.10, 0.95),
        (-2.2, 0.85, 1.26, -0.04, 0.82),
        (0.0, 1.00, 1.42, -0.08, 0.80),
        (2.2, 0.85, 1.26, -0.04, 0.84),
        (4.0, 0.45, 0.72, 0.12, 1.02),
        (5.2, 0.05, 0.06, 0.62, 1.45),
    ]
    mesh = bpy.data.meshes.new(f"{name}_HullMesh")
    bm = bmesh.new()
    rings = []
    for y, wb, wt, z_keel, z_gun in stations:
        z_mid = z_keel + (z_gun - z_keel) * 0.48
        wm = (wb + wt) * 0.56
        # Hollow tub ring (outer gunwale -> inner deck -> outer gunwale)
        pts = [
            (0.0, y, z_keel),
            (-wb, y, z_keel + 0.12),
            (-wm, y, z_mid),
            (-wt, y, z_gun),
            (-wt * 0.88, y, z_gun),
            (-wt * 0.74, y, max(0.18, z_keel + 0.24)),
            (wt * 0.74, y, max(0.18, z_keel + 0.24)),
            (wt * 0.88, y, z_gun),
            (wt, y, z_gun),
            (wm, y, z_mid),
            (wb, y, z_keel + 0.12),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    npts = len(rings[0])
    for s in range(len(rings) - 1):
        r0, r1 = rings[s], rings[s + 1]
        for i in range(npts):
            ni = (i + 1) % npts
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    hull = bpy.data.objects.new(f"{name}_Hull", mesh)
    hull.data.materials.append(mat_wood)
    set_smooth(hull)
    sub = hull.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    link_object(hull, collection)
    hull.parent = root

    # 2) Tapered wooden deck following inner hull stations + fitted rowing benches
    dmesh = bpy.data.meshes.new(f"{name}_DeckMesh")
    dbm = bmesh.new()
    duv = dbm.loops.layers.uv.new("UVMap")
    d_stations = [st for st in stations[1:-1]]
    drings = []
    for y, wb, wt, z_keel, _ in d_stations:
        hw = wt * 0.68
        z0 = max(0.20, z_keel + 0.22)
        z1 = z0 + 0.08
        drings.append([dbm.verts.new(p) for p in [(-hw, y, z0), (hw, y, z0), (hw, y, z1), (-hw, y, z1)]])
    for s in range(len(drings) - 1):
        r0, r1 = drings[s], drings[s + 1]
        for i in range(4):
            ni = (i + 1) % 4
            f = dbm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                lp[duv].uv = uv
    bmesh.ops.recalc_face_normals(dbm, faces=dbm.faces)
    dbm.to_mesh(dmesh)
    dbm.free()
    deck = bpy.data.objects.new(f"{name}_Deck", dmesh)
    deck.data.materials.append(mat_wood)
    set_smooth(deck)
    link_object(deck, collection)
    deck.parent = root

    for by, bw in [(-2.4, 1.85), (-1.2, 2.05), (0.0, 2.15), (1.2, 2.05), (2.4, 1.85)]:
        bench = _box(f"{name}_Bench_{by:.1f}", bw, 0.28, 0.08, bevel=0.015)
        bench.data.materials.append(mat_dark_wood)
        link_object(bench, collection)
        bench.parent = root
        bench.location = (0.0, by, 0.56)

    # 3) Carved sweeping dragon-head prow (+Y) and curled stern (-Y) anchored into hull
    prow_stem = _box(f"{name}_ProwStem", 0.18, 0.30, 1.55, bevel=0.04)
    prow_stem.data.materials.append(mat_dark_wood)
    link_object(prow_stem, collection)
    prow_stem.parent = root
    prow_stem.location = (0.0, 4.58, 1.65)
    prow_stem.rotation_euler = (math.radians(22), 0.0, 0.0)

    dragon_head = _box(f"{name}_DragonHead", 0.24, 0.56, 0.36, bevel=0.06)
    dragon_head.data.materials.append(mat_dark_wood)
    link_object(dragon_head, collection)
    dragon_head.parent = root
    dragon_head.location = (0.0, 4.92, 2.38)
    dragon_head.rotation_euler = (math.radians(-14), 0.0, 0.0)

    dragon_snout = _box(f"{name}_DragonSnout", 0.16, 0.34, 0.18, bevel=0.04)
    dragon_snout.data.materials.append(mat_dark_wood)
    link_object(dragon_snout, collection)
    dragon_snout.parent = root
    dragon_snout.location = (0.0, 5.22, 2.44)

    stern_post = _box(f"{name}_SternPost", 0.16, 0.28, 1.35, bevel=0.04)
    stern_post.data.materials.append(mat_dark_wood)
    link_object(stern_post, collection)
    stern_post.parent = root
    stern_post.location = (0.0, -4.52, 1.52)
    stern_post.rotation_euler = (math.radians(-20), 0.0, 0.0)

    # 4) Painted Viking round shields mounted along gunwales (with proper circular UV mapping!)
    shield_pairs = [("#a82424", "#ede4cf"), ("#1d4e89", "#e9c46a"), ("#2a6f4e", "#ede4cf")]
    for idx, sy in enumerate((-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)):
        c1, c2 = shield_pairs[idx % len(shield_pairs)]
        sh_png = generate_viking_texture({"kind": "viking_shield", "c1": c1, "c2": c2})
        mat_sh = make_texture_card_material(f"{name}_ShieldMat_{c1}_{c2}", sh_png, roughness=0.45, coat_weight=0.15)
        w_gun = 1.32 - 0.06 * abs(sy)
        for sx in (-w_gun, w_gun):
            sh = _cyl(f"{name}_GunShield_{sx:.1f}_{idx}", 0.40, 0.40, 0.05, segs=24)
            sbm = bmesh.new()
            sbm.from_mesh(sh.data)
            suv = sbm.loops.layers.uv.verify()
            for face in sbm.faces:
                for loop in face.loops:
                    co = loop.vert.co
                    loop[suv].uv = (0.5 + co.x / 0.82, 0.5 + co.y / 0.82)
            sbm.to_mesh(sh.data)
            sbm.free()
            sh.data.materials.append(mat_sh)
            link_object(sh, collection)
            sh.parent = root
            sh.location = (sx, sy, 0.86)
            sh.rotation_euler = (0.0, math.radians(90), 0.0)
            boss = _cyl(f"{name}_ShieldBoss_{sx:.1f}_{idx}", 0.10, 0.04, 0.08, segs=14)
            boss.data.materials.append(mat_iron)
            link_object(boss, collection)
            boss.parent = sh
            boss.location = (0.0, 0.0, math.copysign(0.04, sx))

    # 5) Mast & billowing striped wool square sail
    mast = _cyl(f"{name}_Mast", 0.12, 0.08, 6.4, segs=16)
    mast.data.materials.append(mat_dark_wood)
    link_object(mast, collection)
    mast.parent = root
    mast.location = (0.0, 0.25, 3.35)

    yard = _cyl(f"{name}_Yardarm", 0.075, 0.06, 4.4, segs=12)
    yard.data.materials.append(mat_dark_wood)
    link_object(yard, collection)
    yard.parent = root
    yard.location = (0.0, 0.40, 5.55)
    yard.rotation_euler = (0.0, math.radians(90), 0.0)

    sail_obj = None
    if include_sail:
        sail_obj = _uv_plane(f"{name}_Sail", width=4.0, height=3.6, seg_x=10, seg_y=10)
        bm = bmesh.new()
        bm.from_mesh(sail_obj.data)
        for v in bm.verts:
            ux = v.co.x / 2.0
            vy = v.co.y / 1.8
            bulge = 0.65 * (1.0 - ux * ux * 0.55) * (1.0 - vy * vy * 0.65)
            v.co.z += bulge
        bm.to_mesh(sail_obj.data)
        bm.free()
        sail_obj.data.materials.append(mat_sail)
        link_object(sail_obj, collection)
        sail_obj.parent = root
        sail_obj.location = (0.0, 0.45, 3.70)
        sail_obj.rotation_euler = (math.radians(90), 0.0, 0.0)

    # 6) Oars along left & right gunwales
    oars_l, oars_r = [], []
    for idx, oy in enumerate((-2.0, -0.8, 0.4, 1.6)):
        for side, lst in ((-1.0, oars_l), (1.0, oars_r)):
            opiv = bpy.data.objects.new(f"{name}_OarPivot_{side:.0f}_{idx}", None)
            link_object(opiv, collection)
            opiv.parent = root
            opiv.location = (side * 1.25, oy, 0.78)
            oar = _cyl(f"{name}_Oar_{side:.0f}_{idx}", 0.032, 0.025, 3.0, segs=8)
            oar.data.materials.append(mat_wood)
            link_object(oar, collection)
            oar.parent = opiv
            oar.location = (side * 1.15, 0.0, -0.45)
            oar.rotation_euler = (0.0, math.radians(side * 68.0), 0.0)
            lst.append(opiv)

    return VikingLongship(root, oars_l, oars_r, sail_obj)


# ---------------- Viking Turf-Roofed Timber Longhouse (Zero Outlines) ----------------

def build_viking_longhouse(
    name: str = "TurfLonghouse",
    collection=None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
    scale: float = 1.0,
    smoke_glow: bool = True,
):
    """Build a L'Anse aux Meadows style Norse turf-walled & reed-roofed timber hall."""
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)

    mat_logs = make_pbr_material(f"{name}_Logs", "log_wall", uv_scale=(0.55, 0.55, 0.55), roughness_scale=0.95)
    mat_turf = make_pbr_material(f"{name}_TurfRoof", "thatch_roof", uv_scale=(0.6, 0.6, 0.6), tint_hex="#929e74", roughness_scale=1.05)
    mat_stone = make_pbr_material(f"{name}_StoneBase", "stone_wall", uv_scale=(0.6, 0.6, 0.6), roughness_scale=1.0)
    mat_door = make_pbr_material(f"{name}_Door", "wood_grain", uv_scale=(0.8, 0.8, 0.8), tint_hex="#4e3422")
    mat_glow = make_emissive_material(f"{name}_HearthGlow", "#ff9238", strength=2.6 if smoke_glow else 0.0)

    # Stone/turf foundation dwarf wall (recessed behind front timber doorway frame)
    base = _box(f"{name}_Base", 5.8, 10.10, 1.35, bevel=0.08)
    base.data.materials.append(mat_stone)
    link_object(base, collection)
    base.parent = root
    base.location = (0.0, 0.10, 0.68)

    # Timber log cabin body
    body = _box(f"{name}_TimberBody", 5.1, 9.8, 2.35, bevel=0.05)
    body.data.materials.append(mat_logs)
    link_object(body, collection)
    body.parent = root
    body.location = (0.0, 0.0, 1.35)

    # Steep pitched turf/thatch gable roof
    rmesh = bpy.data.meshes.new(f"{name}_RoofMesh")
    bm = bmesh.new()
    hw, hd, z0, zp = 3.25, 5.45, 2.35, 4.45
    vfl, vfr = bm.verts.new((-hw, -hd, z0)), bm.verts.new((hw, -hd, z0))
    vbl, vbr = bm.verts.new((-hw, hd, z0)), bm.verts.new((hw, hd, z0))
    vpf, vpb = bm.verts.new((0.0, -hd, zp)), bm.verts.new((0.0, hd, zp))
    bm.faces.new((vfl, vpf, vpb, vbl))
    bm.faces.new((vfr, vbr, vpb, vpf))
    bm.faces.new((vfl, vfr, vpf))
    bm.faces.new((vbr, vbl, vpb))
    bm.faces.new((vfl, vbl, vbr, vfr))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(rmesh)
    bm.free()
    roof = bpy.data.objects.new(f"{name}_TurfRoof", rmesh)
    roof.data.materials.append(mat_turf)
    link_object(roof, collection)
    roof.parent = root

    # Front timber gable beams + warm doorway (flush outside stone base at y = -5.32)
    for sx in (-1.05, 1.05):
        post = _box(f"{name}_Post_{sx:.1f}", 0.24, 0.34, 2.35, bevel=0.02)
        post.data.materials.append(mat_door)
        link_object(post, collection)
        post.parent = root
        post.location = (sx, -5.25, 1.18)

    lintel = _box(f"{name}_Lintel", 2.45, 0.38, 0.28, bevel=0.02)
    lintel.data.materials.append(mat_door)
    link_object(lintel, collection)
    lintel.parent = root
    lintel.location = (0.0, -5.26, 2.22)

    mat_door_dark = make_pbr_material(f"{name}_DoorDark", "wood_grain", uv_scale=(0.9, 0.9, 0.9), tint_hex="#26180f", roughness_scale=1.05)
    mat_hearth_slit = make_emissive_material(f"{name}_HearthSlit", "#ff7e24", strength=1.4 if smoke_glow else 0.0)
    for side in (-1.0, 1.0):
        leaf = _box(f"{name}_DoorLeaf_{'L' if side < 0 else 'R'}", 0.72, 0.16, 2.00, bevel=0.015)
        leaf.data.materials.append(mat_door_dark)
        link_object(leaf, collection)
        leaf.parent = root
        leaf.location = (side * 0.52, -5.22, 1.00)
        leaf.rotation_euler = (0.0, 0.0, side * math.radians(8.0))
    door_slit = _box(f"{name}_DoorwaySlit", 0.34, 0.10, 1.94, bevel=0.01)
    door_slit.data.materials.append(mat_hearth_slit if smoke_glow else mat_door_dark)
    link_object(door_slit, collection)
    door_slit.parent = root
    door_slit.location = (0.0, -5.18, 0.98)

    # Carved ridge-end dragon crosses on roof peak
    for sy in (-5.45, 5.45):
        cross = _box(f"{name}_GableHorn_{sy:.1f}", 0.14, 0.18, 0.85, bevel=0.02)
        cross.data.materials.append(mat_door)
        link_object(cross, collection)
        cross.parent = root
        cross.location = (0.0, sy, 4.65)

    return root


# ---------------- Viking Iron Forge / Smithy Interior ----------------

def build_viking_smithy(name: str = "VikingSmithy", collection=None):
    """Build dark timber & stone Viking smithy with glowing forge hearth, anvil & embers."""
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)

    mat_floor = make_pbr_material(f"{name}_MudFloor", "mud_rocks", uv_scale=(0.5, 0.5, 0.5), roughness_scale=1.0)
    mat_stone = make_pbr_material(f"{name}_StoneWall", "stone_wall", uv_scale=(0.7, 0.7, 0.7))
    mat_logs = make_pbr_material(f"{name}_LogWalls", "log_wall", uv_scale=(0.6, 0.6, 0.6))
    mat_wood = make_pbr_material(f"{name}_Timber", "wood_grain", uv_scale=(1.0, 1.0, 1.0), tint_hex="#4b3220")
    mat_iron = make_metal_material(f"{name}_AnvilIron", "#2b3038", roughness=0.35, metallic=0.92)
    mat_coals = make_emissive_material(f"{name}_GlowingCoals", "#ff4408", strength=9.5)
    mat_ash = make_pbr_material(f"{name}_CharcoalAsh", "mud_rocks", uv_scale=(1.4, 1.4, 1.4), tint_hex="#181210", roughness_scale=1.1)
    mat_ingot = make_emissive_material(f"{name}_HotIngot", "#ff7a18", strength=16.0)

    floor = _box(f"{name}_Floor", 11.0, 11.0, 0.16)
    floor.data.materials.append(mat_floor)
    link_object(floor, collection)
    floor.parent = root
    floor.location = (0.0, 0.0, -0.08)

    for wx, wy, sx, sy in [(-3.6, 0.5, 0.4, 8.0), (3.6, 0.5, 0.4, 8.0), (0.0, 4.2, 7.6, 0.4)]:
        wall = _box(f"{name}_Wall_{wx:.1f}_{wy:.1f}", sx, sy, 3.6)
        wall.data.materials.append(mat_logs)
        link_object(wall, collection)
        wall.parent = root
        wall.location = (wx, wy, 1.8)

    roof = _box(f"{name}_Roof", 8.0, 8.6, 0.35)
    roof.data.materials.append(mat_logs)
    link_object(roof, collection)
    roof.parent = root
    roof.location = (0.0, 0.5, 3.65)

    # Stone hearth pit (back-center-right)
    hearth = _box(f"{name}_HearthStone", 1.85, 1.35, 0.92, bevel=0.05)
    hearth.data.materials.append(mat_stone)
    link_object(hearth, collection)
    hearth.parent = root
    hearth.location = (0.55, 2.35, 0.46)

    ash_bed = _box(f"{name}_AshBed", 1.15, 0.85, 0.10, bevel=0.02)
    ash_bed.data.materials.append(mat_ash)
    link_object(ash_bed, collection)
    ash_bed.parent = root
    ash_bed.location = (0.55, 2.30, 0.91)

    ember_rng = random.Random(77)
    for ei in range(14):
        ex = 0.55 + ember_rng.uniform(-0.38, 0.38)
        ey = 2.30 + ember_rng.uniform(-0.26, 0.24)
        ez = 0.96 + ember_rng.uniform(0.0, 0.05)
        ew = ember_rng.uniform(0.09, 0.17)
        lump = _box(f"{name}_Ember_{ei}", ew, ew * ember_rng.uniform(0.8, 1.3), ew * 0.68, bevel=0.02, subsurf=1)
        lump.data.materials.append(mat_coals if ei % 3 != 0 else mat_ash)
        link_object(lump, collection)
        lump.parent = root
        lump.location = (ex, ey, ez)
        lump.rotation_euler = (ember_rng.uniform(-0.4, 0.4), ember_rng.uniform(-0.4, 0.4), ember_rng.uniform(0.0, math.tau))

    # Heavy stump + iron anvil in center-front of hearth
    stump = _cyl(f"{name}_AnvilStump", 0.30, 0.28, 0.58, segs=16)
    stump.data.materials.append(mat_wood)
    link_object(stump, collection)
    stump.parent = root
    stump.location = (-0.35, 1.15, 0.29)

    anvil_base = _box(f"{name}_AnvilBase", 0.36, 0.56, 0.22, bevel=0.02)
    anvil_base.data.materials.append(mat_iron)
    link_object(anvil_base, collection)
    anvil_base.parent = root
    anvil_base.location = (-0.35, 1.15, 0.68)

    anvil_horn = _cyl(f"{name}_AnvilHorn", 0.09, 0.02, 0.32, segs=12)
    anvil_horn.data.materials.append(mat_iron)
    link_object(anvil_horn, collection)
    anvil_horn.parent = root
    anvil_horn.location = (-0.35, 1.54, 0.72)
    anvil_horn.rotation_euler = (math.radians(-90), 0.0, 0.0)

    hot_bar = _box(f"{name}_HotIronBar", 0.10, 0.28, 0.05, bevel=0.01)
    hot_bar.data.materials.append(mat_ingot)
    link_object(hot_bar, collection)
    hot_bar.parent = root
    hot_bar.location = (-0.35, 1.15, 0.81)

    # Flying glowing spark burst group (hidden except right at F_FORGE strike!)
    sparks_group = bpy.data.objects.new(f"{name}_SparksRoot", None)
    link_object(sparks_group, collection)
    sparks_group.parent = root
    sparks_group.location = (-0.35, 1.15, 0.83)
    mat_spark = make_emissive_material(f"{name}_SparkMat", "#ffcc44", strength=34.0)
    rng = random.Random(42)
    sparks = []
    for i in range(18):
        sp = _box(f"{name}_Spark_{i}", 0.022, 0.022, 0.09, bevel=0.004)
        sp.data.materials.append(mat_spark)
        link_object(sp, collection)
        sp.parent = sparks_group
        ang = rng.uniform(0, math.tau)
        vel = rng.uniform(0.6, 1.6)
        sp["vx"] = math.cos(ang) * vel
        sp["vy"] = math.sin(ang) * vel
        sp["vz"] = rng.uniform(0.7, 2.0)
        sp.rotation_euler = (rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), ang)
        sparks.append(sp)

    # CC0 barrels & bucket in corner
    for role, loc, sc in [("wood_barrels", (-2.1, 2.5, 0.0), 0.9), ("wood_bucket", (1.6, 1.4, 0.0), 1.0)]:
        try:
            prop = import_cached_model(role, f"{name}_{role}", collection=collection, location=loc, scale=sc)
            prop.parent = root
        except Exception:
            pass

    return {"root": root, "sparks_root": sparks_group, "sparks": sparks}


# ---------------- Readable Signs & 1960 Bronze Pin Desk ----------------

def build_wooden_signpost(
    name: str,
    collection,
    tex_spec: dict[str, Any],
    width: float = 2.2,
    height: float = 1.05,
    post_h: float = 1.65,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_z: float = 0.0,
):
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)
    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)

    mat_wood = make_pbr_material(f"{name}_PostWood", "wood_grain", uv_scale=(1.0, 1.0, 1.0), tint_hex="#4d3221")
    png = generate_viking_texture(tex_spec)
    mat_face = make_texture_card_material(f"{name}_FaceMat", png, roughness=0.45, emission_strength=0.12)

    board = _box(f"{name}_Board", width + 0.12, 0.10, height + 0.12, bevel=0.02)
    board.data.materials.append(mat_wood)
    link_object(board, collection)
    board.parent = root
    board.location = (0.0, 0.0, post_h)

    face = _uv_card_vertical(f"{name}_Face", width, height)
    face.data.materials.append(mat_face)
    link_object(face, collection)
    face.parent = root
    face.location = (0.0, -0.056, post_h)

    for sx in (-width * 0.36, width * 0.36):
        post = _box(f"{name}_Post_{sx:.2f}", 0.14, 0.12, post_h, bevel=0.015)
        post.data.materials.append(mat_wood)
        link_object(post, collection)
        post.parent = root
        post.location = (sx, 0.08, post_h * 0.5)
    return root


def build_1960_lab_desk(name: str = "Lab1960", collection=None):
    """Build warm tungsten-lit 1960 archaeological field desk with 3D bronze Viking pin, ledger & tag."""
    root = bpy.data.objects.new(name, None)
    link_object(root, collection)

    mat_floor = make_pbr_material(f"{name}_Floor", "wood_grain", uv_scale=(0.6, 0.6, 0.6), tint_hex="#4a382b")
    mat_wall = make_pbr_material(f"{name}_TentWall", "fabric", uv_scale=(0.8, 0.8, 0.8), tint_hex="#3a4236")
    mat_wood = make_pbr_material(f"{name}_WoodDesk", "wood_grain", uv_scale=(1.2, 1.2, 1.2), tint_hex="#68452a")
    mat_velvet = make_car_paint_material(f"{name}_Velvet", "#1a2844", metallic=0.0, roughness=0.88, coat_weight=0.0)
    mat_bronze = make_metal_material(f"{name}_BronzePin", "#cd9246", roughness=0.22, metallic=0.92)

    floor = _box(f"{name}_Floor", 10.0, 10.0, 0.1)
    floor.data.materials.append(mat_floor)
    link_object(floor, collection)
    floor.parent = root
    floor.location = (0.0, 0.0, -0.05)

    back = _box(f"{name}_BackWall", 9.0, 0.2, 4.2)
    back.data.materials.append(mat_wall)
    link_object(back, collection)
    back.parent = root
    back.location = (0.0, 2.2, 2.1)

    # Sturdy timber workbench top at z = 0.80m
    desk = _box(f"{name}_DeskTop", 2.6, 1.15, 0.09, bevel=0.02)
    desk.data.materials.append(mat_wood)
    link_object(desk, collection)
    desk.parent = root
    desk.location = (0.0, 0.95, 0.78)
    for lx, ly in [(-1.1, 0.5), (1.1, 0.5), (-1.1, 1.4), (1.1, 1.4)]:
        leg = _box(f"{name}_Leg_{lx:.1f}_{ly:.1f}", 0.10, 0.10, 0.78)
        leg.data.materials.append(mat_wood)
        link_object(leg, collection)
        leg.parent = root
        leg.location = (lx, ly, 0.39)

    try:
        lamp = import_cached_model("garage_lamp", f"{name}_Lamp", collection=collection, location=(0.0, 0.90, 2.70), scale=0.85)
        lamp.parent = root
        lantern = import_cached_model("wood_lantern", f"{name}_Lantern", collection=collection, location=(0.88, 1.05, 0.825), scale=0.85)
        lantern.parent = root
    except Exception:
        pass

    # Tilted Field Ledger ("1492 crossed out -> VIKINGS: c. 1000 AD") on dark oak easel
    ledger_png = generate_viking_texture({"kind": "field_ledger"})
    mat_ledger = make_texture_card_material(f"{name}_LedgerMat", ledger_png, roughness=0.55, emission_strength=0.05)
    ledger_easel = _box(f"{name}_LedgerEasel", 0.38, 0.16, 0.18, bevel=0.01)
    ledger_easel.data.materials.append(mat_wood)
    link_object(ledger_easel, collection)
    ledger_easel.parent = root
    ledger_easel.location = (-0.04, 1.22, 0.91)

    ledger_stand = _box(f"{name}_LedgerStand", 0.50, 0.38, 0.04, bevel=0.01)
    ledger_stand.data.materials.append(mat_wood)
    link_object(ledger_stand, collection)
    ledger_stand.parent = root
    ledger_stand.location = (-0.04, 1.18, 1.07)
    ledger_stand.rotation_euler = (math.radians(46), 0.0, math.radians(-4))

    ledger_face = _uv_plane(f"{name}_LedgerCard", w=0.46, h=0.34)
    ledger_face.data.materials.append(mat_ledger)
    link_object(ledger_face, collection)
    ledger_face.parent = ledger_stand
    ledger_face.location = (0.0, 0.0, 0.023)

    # Display tray with 3D Norse Bronze Ringed Cloak Pin + crisp Specimen Tag
    tray = _box(f"{name}_VelvetTray", 0.42, 0.34, 0.035, bevel=0.008)
    tray.data.materials.append(mat_velvet)
    link_object(tray, collection)
    tray.parent = root
    tray.location = (0.05, 0.78, 0.92)
    tray.rotation_euler = (math.radians(34), 0.0, math.radians(3))

    # Sculpted Bronze Ring-Headed Pin (ring torus + long tapered shaft)
    mesh_ring = bpy.data.meshes.new(f"{name}_PinRingMesh")
    bm = bmesh.new()
    R, r = 0.055, 0.012
    nu, nv = 28, 12
    grid = []
    for i in range(nu):
        u = (i / nu) * math.tau
        row = []
        for j in range(nv):
            v = (j / nv) * math.tau
            x = (R + r * math.cos(v)) * math.cos(u)
            y = (R + r * math.cos(v)) * math.sin(u)
            z = r * math.sin(v)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(nu):
        ni = (i + 1) % nu
        for j in range(nv):
            nj = (j + 1) % nv
            bm.faces.new((grid[i][j], grid[ni][j], grid[ni][nj], grid[i][nj]))
    bm.to_mesh(mesh_ring)
    bm.free()
    pin_ring = bpy.data.objects.new(f"{name}_BronzePinRing", mesh_ring)
    pin_ring.data.materials.append(mat_bronze)
    set_smooth(pin_ring)
    link_object(pin_ring, collection)
    pin_ring.parent = tray
    pin_ring.location = (-0.09, 0.085, 0.034)

    pin_shaft = _cyl(f"{name}_BronzePinShaft", 0.011, 0.002, 0.22, segs=14)
    pin_shaft.data.materials.append(mat_bronze)
    link_object(pin_shaft, collection)
    pin_shaft.parent = tray
    pin_shaft.location = (0.02, 0.075, 0.034)
    pin_shaft.rotation_euler = (0.0, math.radians(90), math.radians(-6))

    tag_png = generate_viking_texture({"kind": "specimen_tag"})
    mat_tag = make_texture_card_material(f"{name}_TagMat", tag_png, roughness=0.90, coat_weight=0.0, emission_strength=0.04)
    tag_card = _uv_plane(f"{name}_SpecimenTag", w=0.36, h=0.16)
    tag_card.data.materials.append(mat_tag)
    link_object(tag_card, collection)
    tag_card.parent = tray
    tag_card.location = (0.0, -0.085, 0.022)

    return root


# ---------------- Viking Gear for StickmanRig25D (Outlined Character Props!) ----------------

def dress_viking(
    rig,
    helmet_style: str = "nasal",
    beard_color: str = "#8f4a22",
    cloak_color: str = "#3d2a20",
    shield_colors: tuple[str, str] | None = None,
    hand_tool: str | None = None,
) -> None:
    """Attach outlined 2.5D Viking helmet, beard, cloak mantle, shield, and/or axe/hammer to StickmanRig25D."""
    col = rig.collection
    ow = rig.outline_w

    # 1) Viking Helmet (sits on crown above brows so 2D SDF eyes/brows stay 100% legible)
    if helmet_style != "none":
        mat_helm = make_cel_material(f"{rig.name}_HelmMat", "#6e7682", shade_factor=0.72, ambient_floor=0.55)
        mat_rim = make_cel_material(f"{rig.name}_HelmRimMat", "#b98a3c", shade_factor=0.78, ambient_floor=0.60)

        dome = bpy.data.meshes.new(f"{rig.name}_HelmDomeMesh")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
        for v in bm.verts:
            v.co.x *= rig.head_rx * 1.06
            v.co.y *= rig.head_ry * 1.06
            v.co.z = max(0.0, v.co.z) * rig.head_rz * 0.68
        bm.to_mesh(dome)
        bm.free()
        dome_obj = bpy.data.objects.new(f"{rig.name}_HelmDome", dome)
        dome_obj.data.materials.append(mat_helm)
        set_smooth(dome_obj)
        apply_inverted_hull(dome_obj, ow * 0.85, prop_tag=True)
        link_object(dome_obj, col)
        dome_obj.parent = rig.head
        dome_obj.location = (0.0, -0.01, 0.145)

        brow_band = _cyl(f"{rig.name}_HelmBand", rig.head_rx * 1.08, rig.head_rx * 1.08, 0.055, segs=24)
        brow_band.scale = (1.0, rig.head_ry / rig.head_rx, 1.0)
        brow_band.data.materials.append(mat_rim)
        apply_inverted_hull(brow_band, ow * 0.65, prop_tag=True)
        link_object(brow_band, col)
        brow_band.parent = rig.head
        brow_band.location = (0.0, -0.01, 0.155)

        if helmet_style == "nasal":
            nasal = _box(f"{rig.name}_HelmNasal", 0.042, 0.025, 0.11, bevel=0.006)
            nasal.data.materials.append(mat_helm)
            apply_inverted_hull(nasal, ow * 0.45, prop_tag=True)
            link_object(nasal, col)
            nasal.parent = rig.head
            nasal.location = (0.0, rig.head_ry * 1.06, 0.105)
        elif helmet_style == "horned":
            mat_horn = make_cel_material(f"{rig.name}_HornMat", "#ebe2cc", shade_factor=0.82, ambient_floor=0.65)
            for sx in (-1.0, 1.0):
                horn = _cyl(f"{rig.name}_Horn_{sx:.0f}", 0.048, 0.010, 0.22, segs=12)
                horn.data.materials.append(mat_horn)
                apply_inverted_hull(horn, ow * 0.55, prop_tag=True)
                link_object(horn, col)
                horn.parent = rig.head
                horn.location = (sx * 0.28, -0.01, 0.28)
                horn.rotation_euler = (0.0, math.radians(sx * 48.0), 0.0)

    # 2) Beard positioned cleanly under chin (never blocking 2D SDF mouth!)
    if beard_color:
        mat_beard = make_cel_material(f"{rig.name}_BeardMat", beard_color, shade_factor=0.72, ambient_floor=0.52)
        beard = _box(f"{rig.name}_Beard", 0.22, 0.11, 0.22, bevel=0.05, subsurf=1)
        beard.data.materials.append(mat_beard)
        apply_inverted_hull(beard, ow * 0.68, prop_tag=True)
        link_object(beard, col)
        beard.parent = rig.head
        beard.location = (0.0, 0.145, -0.265)
        beard.rotation_euler = (math.radians(-16), 0.0, 0.0)

    # 3) Fur-trimmed shoulder mantle
    if cloak_color:
        mat_cloak = make_cel_material(f"{rig.name}_CloakMat", cloak_color, shade_factor=0.72, ambient_floor=0.48)
        mantle = _cyl(f"{rig.name}_Mantle", 0.24, 0.20, 0.14, segs=20)
        mantle.scale = (1.0, 0.78, 1.0)
        mantle.data.materials.append(mat_cloak)
        apply_inverted_hull(mantle, ow * 0.72, prop_tag=True)
        link_object(mantle, col)
        mantle.parent = rig.torso_pivot
        mantle.location = (0.0, -0.01, 0.45)

    # 4) Held Viking Shield on left hand
    if shield_colors is not None:
        c1, c2 = shield_colors
        mat_sh = make_cel_material(f"{rig.name}_HandShieldMat", c1, shade_factor=0.75, ambient_floor=0.55)
        mat_boss = make_cel_material(f"{rig.name}_HandBossMat", c2, shade_factor=0.80, ambient_floor=0.62)
        sh = _cyl(f"{rig.name}_HandShield", 0.27, 0.27, 0.04, segs=20)
        sh.data.materials.append(mat_sh)
        apply_inverted_hull(sh, ow * 0.65, prop_tag=True)
        link_object(sh, col)
        sh.parent = rig.hand_l_mesh
        sh.location = (-0.04, 0.04, 0.0)
        sh.rotation_euler = (0.0, math.radians(90), 0.0)

        boss = _cyl(f"{rig.name}_HandShieldBoss", 0.075, 0.03, 0.06, segs=14)
        boss.data.materials.append(mat_boss)
        apply_inverted_hull(boss, ow * 0.40, prop_tag=True)
        link_object(boss, col)
        boss.parent = sh
        boss.location = (0.0, 0.0, -0.03)

    # 5) Held Viking Hammer or Axe on right hand
    if hand_tool in ("hammer", "axe"):
        mat_handle = make_cel_material(f"{rig.name}_ToolWood", "#6b4226", shade_factor=0.75, ambient_floor=0.55)
        mat_head = make_cel_material(f"{rig.name}_ToolIron", "#555d68", shade_factor=0.75, ambient_floor=0.60)
        shaft = _cyl(f"{rig.name}_ToolShaft", 0.022, 0.022, 0.56, segs=10)
        shaft.data.materials.append(mat_handle)
        apply_inverted_hull(shaft, ow * 0.42, prop_tag=True)
        link_object(shaft, col)
        shaft.parent = rig.hand_r_mesh
        shaft.location = (0.0, 0.16, 0.16)
        shaft.rotation_euler = (math.radians(52), 0.0, 0.0)

        head_sz = (0.09, 0.18, 0.09) if hand_tool == "hammer" else (0.04, 0.18, 0.16)
        head = _box(f"{rig.name}_ToolHead", *head_sz, bevel=0.015)
        head.data.materials.append(mat_head)
        apply_inverted_hull(head, ow * 0.48, prop_tag=True)
        link_object(head, col)
        head.parent = shaft
        head.location = (0.0, 0.04, 0.24)
