"""Master Blender 4.2+ EEVEE Next story timeline & 3D scene driver:
"The Viking Settlement That Changed History" (L'Anse aux Meadows, c. 1000 AD -> 1960 AD).

Locked Delivery Specs:
  - 720x1280 (9:16 vertical), 35.0s (1050 frames), 30 fps CFR, 16 EEVEE Next samples
  - Strict shot variety across ALL 6 canonical angles (zero consecutive repeats)
  - All 4 named EEVEE Next lighting presets (rain_overcast, daylight_vivid, night_warm_spill, dusk_purple_gold)
  - Continuous creeping push-in camera motion (push_k >= 0.0020/f) so zero frames freeze
  - Strict visual split: 2.5D outlined StickmanRig25D characters in realistic CC0 PBR 3D worlds
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from blender.config import DEFAULT_EEVEE_SAMPLES, FPS, HEIGHT, TOTAL_FRAMES, WIDTH

SLUG = "vinland_viking"
TOTAL = TOTAL_FRAMES  # 1050 frames = 35.00 s @ 30 fps CFR
EEVEE_SAMPLES = DEFAULT_EEVEE_SAMPLES

# Beat markers anchored 2-3 frames ahead of voice/words.json word onsets
F_HOOK = 64       # "Vikings" (2.24s)
F_LANDING = 200   # "Norse sailors" (6.78s)
F_HALLS = 333     # "massive turf-roofed halls" (11.19s)
F_FORGE = 440     # "smelting" hammer strike impact (14.71s)
F_CLASH = 518     # "fierce clashes" (17.38s)
F_ABANDON = 642   # "Vikings vanished" (21.50s)
F_1960 = 810      # "Until nineteen sixty" (27.08s)
F_PIN = 904       # "one tiny bronze pin" (30.21s)
F_REWRITE = 985   # "rewriting world history" (32.96s)

SHOTS: list[dict[str, Any]] = [
    {"id": 1, "a": 0,   "b": 154, "light": "rain_overcast",    "set": "fjord_arrival",      "angle": "high_angle",               "sun_az": 145, "sun_el": 34},
    {"id": 2, "a": 154, "b": 318, "light": "daylight_vivid",   "set": "vinland_coast",      "angle": "low_wheel_bumper",         "xfade": 6, "sun_az": 125, "sun_el": 42},
    {"id": 3, "a": 318, "b": 396, "light": "daylight_vivid",   "set": "vinland_village",    "angle": "dashboard_pov",            "sun_az": 138, "sun_el": 44},
    {"id": 4, "a": 396, "b": 514, "light": "night_warm_spill", "set": "viking_smithy",      "angle": "interior_ots",             "xfade": 4},
    {"id": 5, "a": 514, "b": 680, "light": "dusk_purple_gold", "set": "vinland_dusk_leave", "angle": "high_angle",               "xfade": 6, "sun_az": 186, "sun_el": 7.0},
    {"id": 6, "a": 680, "b": 900, "light": "rain_overcast",    "set": "dig_site_1960",      "angle": "through_windshield_quarter", "wet_road": True, "xfade": 6,
     "hud": {"mode": "dashcam", "mph": 16, "timestamp": "1960/08/19  09:14:", "label": "NFLD · SITE-01"}},
    {"id": 7, "a": 900, "b": TOTAL, "light": "night_warm_spill", "set": "lab_1960",         "angle": "micro_prop_closeup",       "xfade": 6},
]

FLASHES = [
    {"f": F_FORGE, "curve": [0.78, 0.48, 0.22, 0.08], "color": "#ffdf9e"},
    {"f": 678,     "curve": [0.85, 0.55, 0.28, 0.10], "color": "#e6f0ff"},
]

KICKS = [
    [F_FORGE, 0.24],
    [F_FORGE + 38, 0.16],
    [F_CLASH, 0.16],
    [F_1960, 0.12],
]


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _glide(u: float) -> float:
    x = _clamp01(u)
    return x * x * x * (x * (6.0 * x - 15.0) + 10.0)


def _push_k(f: int, f0: int, rate: float) -> float:
    return math.exp(-rate * max(0, f - f0))


def _dolly(pos, look, k: float, fov: float = 42.0, roll: float = 0.0) -> dict[str, Any]:
    return {
        "pos": (
            look[0] + (pos[0] - look[0]) * k,
            look[1] + (pos[1] - look[1]) * k,
            look[2] + (pos[2] - look[2]) * k,
        ),
        "look": look,
        "fov": fov,
        "roll": roll,
    }


def _mix_cam(a: dict[str, Any], b: dict[str, Any], k: float) -> dict[str, Any]:
    return {
        "pos": tuple(a["pos"][i] + (b["pos"][i] - a["pos"][i]) * k for i in range(3)),
        "look": tuple(a["look"][i] + (b["look"][i] - a["look"][i]) * k for i in range(3)),
        "fov": a["fov"] + (b["fov"] - a["fov"]) * k,
        "roll": a["roll"] + (b["roll"] - a["roll"]) * k,
    }


def cam_at(shot_id: int, f: int) -> dict[str, Any]:
    if shot_id == 1:
        # Shot 1: High cliffside crane watching full longship (dragon prow + striped sail) glide into foggy cove
        c0 = _dolly((-6.8, 6.0, 4.3), (0.0, -4.8, 2.0), _push_k(f, 0, 0.0022), fov=54.0, roll=-0.9)
        if f >= 68:
            c1 = _dolly((-5.2, 5.4, 4.2), (0.0, -2.8, 1.9), _push_k(f, 68, 0.0026), fov=48.0, roll=0.6)
            c = _mix_cam(c0, c1, _glide((f - 68) / 36.0))
        else:
            c = c0
    elif shot_id == 2:
        # Shot 2: Low-slung shoreline prow & supply cart wheel chase
        c0 = _dolly((1.48, 6.8, 0.90), (-0.15, 12.8, 1.14), _push_k(f, 154, 0.0024), fov=50.0, roll=1.0)
        if f >= 232:
            c1 = _dolly((1.00, 7.6, 0.96), (-0.05, 12.8, 1.14), _push_k(f, 232, 0.0026), fov=46.0, roll=-0.7)
            c = _mix_cam(c0, c1, _glide((f - 232) / 30.0))
        else:
            c = c0
    elif shot_id == 3:
        # Shot 3: Builder/helmsman dashboard POV behind carved Vinland workbench looking at turf halls
        c = _dolly((0.0, 0.25, 1.46), (0.0, 11.5, 1.18), _push_k(f, 318, 0.0026), fov=56.0, roll=0.5)
    elif shot_id == 4:
        # Shot 4: Interior OTS framing blacksmith on left third alongside iron anvil, hot bar & blazing hearth
        c0 = _dolly((0.36, -1.75, 1.45), (-0.12, 1.80, 0.95), _push_k(f, 396, 0.0022), fov=58.0, roll=-1.0)
        if f >= 434:
            c1 = _dolly((0.20, -1.35, 1.38), (-0.16, 1.65, 0.92), _push_k(f, 434, 0.0030), fov=54.0, roll=0.8)
            c = _mix_cam(c0, c1, _glide((f - 434) / 22.0))
        else:
            c = c0
    elif shot_id == 5:
        # Shot 5: High sunset crane over turf halls watching longship depart into blazing horizon
        c0 = _dolly((4.6, 23.5, 5.3), (-0.4, -5.0, 1.4), _push_k(f, 514, 0.0022), fov=46.0, roll=0.8)
        if f >= 594:
            c1 = _dolly((3.4, 21.0, 4.6), (0.0, -11.0, 1.3), _push_k(f, 594, 0.0024), fov=42.0, roll=-0.7)
            c = _mix_cam(c0, c1, _glide((f - 594) / 34.0))
        else:
            c = c0
    elif shot_id == 6:
        # Shot 6: 1960 through-windshield quarter of coastal archaeologist SUV by buried mounds
        c0 = _dolly((3.25, 4.25, 1.44), (-0.25, -0.35, 0.96), _push_k(f, 680, 0.0020), fov=42.0, roll=-0.8)
        if f >= 808:
            c1 = _dolly((2.32, 3.12, 1.36), (-0.28, -0.22, 0.98), _push_k(f, 808, 0.0026), fov=38.0, roll=0.7)
            c = _mix_cam(c0, c1, _glide((f - 808) / 28.0))
        else:
            c = c0
    else:
        # Shot 7: Micro-prop closeup on 3D Norse bronze cloak pin & 1960 field ledger -> reveal archaeologist
        c0 = _dolly((0.04, -0.44, 1.48), (0.00, 0.90, 0.98), _push_k(f, 900, 0.0020), fov=42.0, roll=-0.6)
        if f >= 950:
            c1 = _dolly((0.14, -1.26, 1.44), (-0.01, 1.34, 1.22), _push_k(f, 950, 0.0024), fov=46.0, roll=0.5)
            c = _mix_cam(c0, c1, _glide((f - 950) / 34.0))
        else:
            c = c0

    # 7-frame sign-alternating impact kicks
    for kf, amp in KICKS:
        k = f - kf
        if 0 <= k < 7:
            s = (-1 if k % 2 else 1) * amp * math.exp(-k * 0.42)
            dx = s * 0.22
            dz = s * 0.14
            c["pos"] = (c["pos"][0] + dx, c["pos"][1], c["pos"][2] + dz)
            c["look"] = (c["look"][0] + dx * 0.3, c["look"][1], c["look"][2] + dz * 0.3)
            c["roll"] += s * 2.4
    return c


def _blink_at(f: int, swaps: list[int], offset: int = 0) -> float:
    for sw in swaps:
        k = f - (sw - 2)
        if 0 <= k < 4:
            return 1.0 if k in (1, 2) else 0.5
    pos = (f + offset) % 72
    if pos in (68, 71):
        return 0.5
    if pos in (69, 70):
        return 1.0
    return 0.0


def build_production_sets(root_col, samples: int = EEVEE_SAMPLES) -> dict[str, Any]:
    import bpy  # type: ignore

    from blender.config import ensure_collection, link_object
    from blender.environments import (
        build_highway_road,
        build_instanced_grass,
        build_rain_streaks,
    )
    from blender.materials import import_cached_model, make_emissive_material, make_pbr_material
    from blender.rig_stickman import StickmanRig25D
    from blender.vehicles import build_detailed_car
    from viking_world import (
        _box,
        _cyl,
        add_nordic_pines,
        build_1960_lab_desk,
        build_fjord_coast,
        build_viking_longhouse,
        build_viking_longship,
        build_viking_smithy,
        build_wooden_signpost,
        dress_viking,
    )

    cols = {
        "fjord_arrival": ensure_collection("Set_FjordArrival"),
        "vinland_coast": ensure_collection("Set_VinlandCoast"),
        "vinland_village": ensure_collection("Set_VinlandVillage"),
        "viking_smithy": ensure_collection("Set_VikingSmithy"),
        "vinland_dusk_leave": ensure_collection("Set_VinlandDuskLeave"),
        "dig_site_1960": ensure_collection("Set_DigSite1960"),
        "lab_1960": ensure_collection("Set_Lab1960"),
    }

    # ---------------- 1) fjord_arrival (Shot 1: rain_overcast, high_angle) ----------------
    c1 = cols["fjord_arrival"]
    build_fjord_coast("S1_Coast", collection=c1, shore_y=8.0, dusk=False, seed=11)
    build_instanced_grass("S1_Grass", collection=c1, x_inner=1.5, x_outer=14.0, y_min=16.5, y_max=34.0, distance_min=0.58, density_max=3.4, seed=101)
    add_nordic_pines(c1, [(-9.5, 22.0, 1.3), (-5.5, 28.0, 1.45), (7.5, 24.0, 1.35), (12.0, 29.0, 1.5)], preset="rain_overcast")
    ship1 = build_viking_longship("S1_Longship", collection=c1, include_sail=True)
    ship1.root.location = (0.0, -10.0, 0.0)

    s1_capt = StickmanRig25D("S1_Capt", collection=c1, parent=ship1.root, outfit="#9e2a2b", belt="#2b1e16", scale=0.68, outline_scale=1.18)
    dress_viking(s1_capt, helmet_style="nasal", beard_color="#8f4a22", cloak_color="#3a281e", shield_colors=("#9e2a2b", "#f0e6d2"), hand_tool="axe")
    s1_row1 = StickmanRig25D("S1_Row1", collection=c1, parent=ship1.root, outfit="#2d5a4c", belt="#2b1e16", scale=0.62, outline_scale=1.12)
    dress_viking(s1_row1, helmet_style="nasal", beard_color="#4a3122", cloak_color="#2a2420")
    s1_row2 = StickmanRig25D("S1_Row2", collection=c1, parent=ship1.root, outfit="#3a527a", belt="#2b1e16", scale=0.62, outline_scale=1.12)
    dress_viking(s1_row2, helmet_style="none", beard_color="#b87638", cloak_color="#382c22")

    # ---------------- 2) vinland_coast (Shot 2: daylight_vivid, low_wheel_bumper) ----------------
    c2 = cols["vinland_coast"]
    build_fjord_coast("S2_Coast", collection=c2, shore_y=0.0, dusk=False, seed=22)
    build_instanced_grass("S2_Grass", collection=c2, x_inner=1.4, x_outer=14.0, y_min=8.4, y_max=28.0, distance_min=0.55, density_max=3.8, seed=202)
    add_nordic_pines(c2, [(-10.2, 16.0, 1.28), (-12.5, 24.0, 1.45), (9.5, 17.5, 1.35), (12.0, 26.0, 1.50)], preset="daylight_vivid")
    build_viking_longhouse("S2_BackHall", collection=c2, location=(-4.2, 22.0, 0.0), rotation_z=math.radians(-14), scale=0.95)
    ship2 = build_viking_longship("S2_Longship", collection=c2, include_sail=True)
    ship2.root.location = (-3.2, 6.2, -0.05)
    ship2.root.rotation_euler = (math.radians(-3), math.radians(4), math.radians(-22))

    # Wooden supply cart with prominent spoke-wheel foreground for low_wheel_bumper
    mat_cart_w = make_pbr_material("S2_CartWood", "wood_grain", uv_scale=(1.0, 1.0, 1.0), tint_hex="#684226")
    cart = bpy.data.objects.new("S2_SupplyCart", None)
    link_object(cart, c2)
    cart.location = (1.85, 10.6, 0.0)
    cart.rotation_euler = (0.0, 0.0, math.radians(30))
    bed = _box("S2_CartBed", 1.15, 1.75, 0.16, bevel=0.02)
    bed.data.materials.append(mat_cart_w)
    link_object(bed, c2)
    bed.parent = cart
    bed.location = (0.0, 0.0, 0.56)
    cart_wheels = []
    for sx in (-0.64, 0.64):
        wh = _cyl(f"S2_CartWheel_{sx:.2f}", 0.44, 0.44, 0.10, segs=20)
        wh.data.materials.append(mat_cart_w)
        link_object(wh, c2)
        wh.parent = cart
        wh.location = (sx, 0.0, 0.44)
        wh.rotation_euler = (0.0, math.radians(90), 0.0)
        cart_wheels.append(wh)
    try:
        barrels = import_cached_model("wood_barrels", "S2_Barrels", collection=c2, location=(2.9, 12.6, 0.0), scale=0.95)
        bucket = import_cached_model("wood_bucket", "S2_Bucket", collection=c2, location=(2.05, 11.1, 0.64), scale=0.95)
    except Exception:
        pass
    build_wooden_signpost(
        "S2_RuneSign", collection=c2,
        tex_spec={"kind": "rune_marker", "header": "NORSE LANDING", "main": "VINLAND", "sub": "c. 1000 AD • NEWFOUNDLAND"},
        width=1.8, height=0.88, post_h=1.65,
        location=(-0.30, 15.8, 0.0), rotation_z=math.radians(14),
    )

    s2_walker = StickmanRig25D("S2_Walker", collection=c2, outfit="#b23a2e", belt="#241c18", scale=0.84, outline_scale=1.15)
    dress_viking(s2_walker, helmet_style="nasal", beard_color="#7c3e1e", cloak_color="#3e2d22", shield_colors=("#1d4e89", "#e9c46a"), hand_tool="axe")
    s2_leader = StickmanRig25D("S2_Leader", collection=c2, outfit="#235789", belt="#241c18", scale=0.86, outline_scale=1.15)
    dress_viking(s2_leader, helmet_style="horned", beard_color="#b87638", cloak_color="#4a2e22", shield_colors=("#a82424", "#ede4cf"))

    # ---------------- 3) vinland_village (Shot 3: daylight_vivid, dashboard_pov) ----------------
    c3 = cols["vinland_village"]
    build_fjord_coast("S3_Coast", collection=c3, shore_y=-14.0, dusk=False, seed=33)
    build_instanced_grass("S3_Grass", collection=c3, x_inner=1.8, x_outer=15.0, y_min=3.0, y_max=28.0, distance_min=0.58, density_max=3.6, seed=303)
    add_nordic_pines(c3, [(-11.0, 14.0, 1.35), (-13.5, 25.0, 1.55), (10.5, 13.5, 1.30), (13.0, 24.0, 1.50), (-3.5, 32.0, 1.60), (4.5, 31.0, 1.55)], preset="daylight_vivid")
    build_viking_longhouse("S3_MainHall", collection=c3, location=(0.0, 15.8, 0.0), rotation_z=0.0, scale=1.0)
    build_viking_longhouse("S3_WestHall", collection=c3, location=(-7.2, 21.5, 0.0), rotation_z=math.radians(16), scale=0.92)
    build_viking_longhouse("S3_EastHall", collection=c3, location=(7.2, 22.0, 0.0), rotation_z=math.radians(-16), scale=0.92)

    # Foreground dashboard_pov builder workbench + readable VINLAND marker
    mat_bench_w = make_pbr_material("S3_BenchWood", "wood_grain", uv_scale=(1.2, 1.2, 1.2), tint_hex="#6e472b")
    bench_top = _box("S3_DashBench", 1.95, 0.58, 0.08, bevel=0.015)
    bench_top.data.materials.append(mat_bench_w)
    link_object(bench_top, c3)
    bench_top.location = (0.0, 2.85, 0.72)
    build_wooden_signpost(
        "S3_DashPlaque", collection=c3,
        tex_spec={"kind": "rune_marker", "header": "LEIFSBÚÐIR HALL", "main": "VINLAND", "sub": "TURF HALLS • 1000 AD"},
        width=0.68, height=0.34, post_h=0.94,
        location=(-0.08, 2.95, 0.0), rotation_z=math.radians(4),
    )
    try:
        bkt3 = import_cached_model("wood_bucket", "S3_BenchBucket", collection=c3, location=(0.36, 2.85, 0.76), scale=0.60)
    except Exception:
        pass

    s3_b1 = StickmanRig25D("S3_Builder1", collection=c3, outfit="#c44536", belt="#241c18", scale=0.84, outline_scale=1.15)
    dress_viking(s3_b1, helmet_style="nasal", beard_color="#5c331c", cloak_color="#3d2c22", hand_tool="hammer")
    s3_b2 = StickmanRig25D("S3_Builder2", collection=c3, outfit="#3c6e47", belt="#241c18", scale=0.84, outline_scale=1.15)
    dress_viking(s3_b2, helmet_style="none", beard_color="#9c622b", cloak_color="#352b24", hand_tool="axe")
    s3_b3 = StickmanRig25D("S3_Builder3", collection=c3, outfit="#2d5a88", belt="#241c18", scale=0.84, outline_scale=1.15)
    dress_viking(s3_b3, helmet_style="nasal", beard_color="#36241b", cloak_color="#402b20", shield_colors=("#2a6f4e", "#ede4cf"))

    # ---------------- 4) viking_smithy (Shot 4: night_warm_spill, interior_ots) ----------------
    c4 = cols["viking_smithy"]
    smithy = build_viking_smithy("S4_Smithy", collection=c4)
    s4_smith = StickmanRig25D("S4_Blacksmith", collection=c4, outfit="#523625", belt="#201815", buckle_color="#d49b38", hair_style="spiky", scale=0.92, outline_scale=1.16)
    dress_viking(s4_smith, helmet_style="none", beard_color="#7c381a", cloak_color="#2a211d", hand_tool="hammer")

    # ---------------- 5) vinland_dusk_leave (Shot 5: dusk_purple_gold, high_angle) ----------------
    c5 = cols["vinland_dusk_leave"]
    build_fjord_coast("S5_Coast", collection=c5, shore_y=6.0, dusk=True, seed=55)
    build_instanced_grass("S5_Grass", collection=c5, x_inner=1.5, x_outer=14.0, y_min=14.5, y_max=28.0, color_a="#233d33", color_b="#4b5e39", distance_min=0.60, density_max=3.4, seed=505)
    add_nordic_pines(c5, [(-10.5, 16.0, 1.35), (10.5, 17.0, 1.40), (-12.5, 24.0, 1.50), (12.5, 25.0, 1.52)], preset="dusk_purple_gold")
    build_viking_longhouse("S5_Hall1", collection=c5, location=(-5.8, 17.5, 0.0), rotation_z=math.radians(162), scale=0.96, smoke_glow=True)
    build_viking_longhouse("S5_Hall2", collection=c5, location=(5.4, 15.0, 0.0), rotation_z=math.radians(-162), scale=0.92, smoke_glow=False)

    # Low-intensity sculpted multi-lobe shoreline campfire braziers
    mat_braz_wood = make_pbr_material("S5_BrazWood", "wood_grain", tint_hex="#3e281a")
    mat_braz_iron = make_pbr_material("S5_BrazBowl", "mud_rocks", tint_hex="#1c1917", roughness_scale=0.8)
    mat_braz_fire = make_emissive_material("S5_BrazFire", "#ff6818", strength=9.5)
    for bx, by in [(-2.4, 11.2), (2.4, 11.5)]:
        post = _cyl(f"S5_TorchPost_{bx:.1f}", 0.08, 0.06, 1.35, segs=10)
        post.data.materials.append(mat_braz_wood)
        link_object(post, c5)
        post.location = (bx, by, 0.68)
        bowl = _cyl(f"S5_TorchBowl_{bx:.1f}", 0.14, 0.24, 0.14, segs=12)
        bowl.data.materials.append(mat_braz_iron)
        link_object(bowl, c5)
        bowl.location = (bx, by, 1.38)
        for fi, (fx, fy, fz, fw, fh) in enumerate([
            (0.0, 0.0, 1.50, 0.11, 0.16),
            (-0.07, 0.04, 1.47, 0.08, 0.12),
            (0.06, -0.05, 1.48, 0.09, 0.13),
        ]):
            lobe = _cyl(f"S5_TorchFlame_{bx:.1f}_{fi}", fw, fw * 0.25, fh, segs=8)
            lobe.data.materials.append(mat_braz_fire)
            link_object(lobe, c5)
            lobe.location = (bx + fx, by + fy, fz)

    ship5 = build_viking_longship("S5_DepartShip", collection=c5, include_sail=True)
    ship5.root.location = (-0.3, -4.0, 0.0)
    ship5.root.rotation_euler = (0.0, 0.0, math.radians(180))  # sailing away toward -Y sunset
    s5_crew = StickmanRig25D("S5_CrewLookBack", collection=c5, parent=ship5.root, outfit="#9e2a2b", belt="#2b1e16", scale=0.68, outline_scale=1.18)
    dress_viking(s5_crew, helmet_style="nasal", beard_color="#7c3e1e", cloak_color="#382820", shield_colors=("#9e2a2b", "#f0e6d2"))

    # ---------------- 6) dig_site_1960 (Shot 6: rain_overcast, through_windshield_quarter, wet_road) ----------------
    c6 = cols["dig_site_1960"]
    build_highway_road("S6_CoastalRoad", collection=c6, width=9.6, length=120.0, y_start=-35.0, wet_road=True, guardrails=False, streetlamps=False)
    build_instanced_grass("S6_Grass", collection=c6, x_inner=5.4, x_outer=18.0, y_min=-22.0, y_max=16.0, color_a="#2b4e30", color_b="#466e3c", distance_min=0.55, density_max=3.8, seed=606)
    add_nordic_pines(c6, [(-11.5, -18.0, 1.4), (-13.0, -6.0, 1.5), (10.5, -16.0, 1.35), (12.5, -4.0, 1.45)], preset="rain_overcast")

    # Grassy buried turf-wall mounds visible in background left of coastal road
    mat_mound = make_pbr_material("S6_TurfMoundMat", "grass_ground", uv_scale=(0.4, 0.4, 0.4), tint_hex="#4d6e44")
    for mx, my, sx, sy, sz in [(-9.5, -12.0, 4.8, 8.6, 1.35), (-10.2, -20.0, 5.2, 7.2, 1.45)]:
        mound = _box(f"S6_BuriedMound_{mx:.1f}_{my:.1f}", sx, sy, sz, bevel=0.45, subsurf=1)
        mound.data.materials.append(mat_mound)
        link_object(mound, c6)
        mound.location = (mx, my, sz * 0.25)

    # Heritage archaeological site marker facing camera above SUV roof
    build_wooden_signpost(
        "S6_HeritageSign", collection=c6,
        tex_spec={"kind": "heritage_sign"},
        width=2.6, height=1.15, post_h=2.85,
        location=(-7.2, -12.0, 0.0), rotation_z=math.radians(147),
    )

    # 1960 Rugged Dark-Green Archaeologist SUV
    suv = build_detailed_car(
        "S6_ArchSUV", collection=c6, color="#1b4d34", body_style="suv",
        rim_color="#d9e0e8", caliper_color="#b84a32", plate_text="NFLD-60",
        headlights_on=True, headlight_power=16.0, taillight_power=12.0, glass_alpha=0.09, mph=16.0,
    )
    suv.root.location = (0.35, 0.0, 0.0)
    suv.root.rotation_euler = (0.0, 0.0, math.radians(-14))
    suv.set_front_steer(math.radians(-16))

    s6_arch = StickmanRig25D(
        "S6_ArchDriver", collection=c6, parent=suv.root,
        outfit="#6b4e35", collar="#f0e8d6", tie="#8b2e24", seatbelt=True,
        hair_style="parted", hair_color="#3b2c24", glasses=True,
        hand_prop={"side": "R", "kind": "clipboard"}, scale=0.66, outline_scale=1.24,
    )
    # Rain strictly behind the SUV (y in [-20..-6]) so it never passes through windshield or near camera
    build_rain_streaks("S6_Rain", collection=c6, count=320, center=(-1.5, -13.0, 3.8), span=(16.0, 14.0, 8.0), opacity=0.12)

    # ---------------- 7) lab_1960 (Shot 7: night_warm_spill, micro_prop_closeup) ----------------
    c7 = cols["lab_1960"]
    build_1960_lab_desk("S7_LabDesk", collection=c7)
    s7_arch = StickmanRig25D(
        "S7_ArchTriumph", collection=c7,
        outfit="#6b4e35", collar="#f0e8d6", suit=True, tie="#8b2e24",
        hair_style="parted", hair_color="#3b2c24", glasses=True,
        hand_prop={"side": "R", "kind": "coffee"}, scale=1.04, outline_scale=1.18,
    )

    # Main Production Camera
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens_unit = "FOV"
    cam_data.clip_start = 0.1
    cam_data.clip_end = 1000.0
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    return {
        "cols": cols,
        "cam": cam_obj,
        "last_light": None,
        "ship1": ship1, "s1_capt": s1_capt, "s1_row1": s1_row1, "s1_row2": s1_row2,
        "ship2": ship2, "s2_wheels": cart_wheels, "s2_walker": s2_walker, "s2_leader": s2_leader,
        "s3_b1": s3_b1, "s3_b2": s3_b2, "s3_b3": s3_b3,
        "smithy": smithy, "s4_smith": s4_smith,
        "ship5": ship5, "s5_crew": s5_crew,
        "suv": suv, "s6_arch": s6_arch,
        "s7_arch": s7_arch,
    }


def update_production_frame(state: dict[str, Any], shot: dict[str, Any], f: int, samples: int = EEVEE_SAMPLES) -> None:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore

    from blender.lighting_presets import apply_lighting_preset

    set_id = shot["set"]
    for k, col in state["cols"].items():
        col.hide_render = (k != set_id)
        col.hide_viewport = (k != set_id)

    light = shot["light"]
    shot_key = f"{shot['id']}_{light}"
    if state["last_light"] != shot_key:
        if set_id == "viking_smithy":
            warm_pos = (0.35, 1.95, 1.48)
            warm_e = 360.0
        elif set_id == "lab_1960":
            warm_pos = (0.0, 0.72, 1.95)
            warm_e = 260.0
        else:
            warm_pos = None
            warm_e = 0.0

        apply_lighting_preset(
            bpy.context.scene,
            light,
            samples=samples,
            sun_az_override_deg=shot.get("sun_az"),
            sun_el_override_deg=shot.get("sun_el"),
            warm_spill_pos=warm_pos,
            warm_spill_energy=warm_e,
        )
        state["last_light"] = shot_key

    c = cam_at(int(shot["id"]), f)
    cam = state["cam"]
    cam.data.angle = math.radians(c["fov"])
    cam.location = c["pos"]
    direction = (Vector(c["look"]) - Vector(c["pos"])).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if abs(c["roll"]) > 1e-4:
        cam.rotation_euler.rotate_axis("Z", math.radians(c["roll"]))

    # ---------------- Per-Set Character & World Animation ----------------
    if set_id == "fjord_arrival":
        sh = state["ship1"]
        u = _clamp01(f / 153.0)
        sh.root.location = (0.0, -10.5 + 8.5 * u, 0.0)
        sh.animate(f, row_speed=0.22, bob_amp=0.07)

        b0 = _blink_at(f, [F_HOOK], 3)
        state["s1_capt"].pose(
            pos=(0.0, 3.35, 0.30),
            yaw=math.radians(32),
            mode="stand",
            lean=0.08,
            expr="stern" if f >= F_HOOK - 2 else "focused",
            blink=b0,
            mouth_open=0.22 if 64 <= f <= 125 else 0.0,
            hand_l=(-0.28, 0.14, 0.14),
            hand_r=(0.24, 0.38, 0.42 if f >= F_HOOK - 2 else 0.18),
        )
        row_lean = 0.18 * math.sin(f * 0.22)
        state["s1_row1"].pose(pos=(-0.55, 0.3, 0.56), yaw=math.radians(170), mode="seated", lean=row_lean, expr="stern", blink=_blink_at(f, [], 19))
        state["s1_row2"].pose(pos=(0.55, -0.9, 0.56), yaw=math.radians(-165), mode="seated", lean=row_lean, expr="focused", blink=_blink_at(f, [], 37))

    elif set_id == "vinland_coast":
        state["ship2"].animate(f, row_speed=0.04, bob_amp=0.025)
        for wh in state["s2_wheels"]:
            wh.rotation_euler[0] = f * 0.035

        u = _clamp01((f - 154) / 160.0)
        walk_y = 9.6 + u * 2.8
        state["s2_walker"].pose(
            pos=(0.05, walk_y, 0.0),
            yaw=math.radians(164),
            mode="walk",
            walk_phase=(f * 0.045) % 1.0,
            expr="grin" if f >= F_LANDING - 2 else "smile",
            blink=_blink_at(f, [F_LANDING], 9),
            hand_l=(-0.28, 0.16, 0.16),
            hand_r=(0.26, 0.24, 0.30),
        )
        state["s2_leader"].pose(
            pos=(-0.75, 13.4, 0.0),
            yaw=math.radians(-156),
            mode="stand",
            lean=0.04,
            expr="smug",
            blink=_blink_at(f, [], 28),
            hand_l=(-0.24, 0.18, 0.14),
            hand_r=(0.30, 0.28, 0.38 + math.sin(f * 0.08) * 0.04),
        )

    elif set_id == "vinland_village":
        b1_bob = math.sin(f * 0.28) * 0.14
        state["s3_b1"].pose(
            pos=(-1.8, 9.5, 0.0), yaw=math.radians(158), mode="stand",
            expr="grin", blink=_blink_at(f, [F_HALLS], 5),
            hand_r=(0.24, 0.28, 0.28 + b1_bob),
        )
        state["s3_b2"].pose(
            pos=(1.55, 10.2, 0.0), yaw=math.radians(-155), mode="walk",
            walk_phase=(f * 0.04) % 1.0, expr="focused", blink=_blink_at(f, [], 22),
            hand_r=(0.22, 0.24, 0.26),
        )
        state["s3_b3"].pose(
            pos=(0.15, 11.4, 0.0), yaw=math.radians(176), mode="stand",
            expr="smile", blink=_blink_at(f, [], 44),
            hand_l=(-0.26, 0.14, 0.14),
            hand_r=(0.26, 0.22, 0.36 + math.sin(f * 0.10) * 0.05),
        )

    elif set_id == "viking_smithy":
        # Held wind-up -> 1-frame strike timing on F_FORGE (440) and secondary hit (478)
        hammer_z = 0.26
        expr = "focused"
        lean = 0.10
        for hit_f in (F_FORGE, F_FORGE + 38):
            dt = f - hit_f
            if -12 <= dt < -6:
                u = (dt + 12) / 6.0
                hammer_z = 0.26 + 0.42 * _glide(u)
                lean = 0.10 - 0.14 * _glide(u)
            elif -6 <= dt < 0:
                hammer_z = 0.68
                lean = -0.04
                expr = "stern"
            elif 0 <= dt < 10:
                hammer_z = 0.18 + 0.08 * min(1.0, dt / 6.0)
                lean = 0.22
                expr = "grin" if hit_f == F_FORGE + 38 else "stern"

        state["s4_smith"].pose(
            pos=(-0.50, 0.88, 0.0),
            yaw=math.radians(-98),
            mode="stand",
            lean=lean,
            head_yaw=math.radians(-14),
            expr=expr,
            sweat=True,
            blink=_blink_at(f, [F_FORGE], 11),
            hand_l=(0.20, 0.26, 0.20),
            hand_r=(0.22, 0.24, hammer_z),
        )

        # Animate glowing forging sparks on strikes
        sp_root = state["smithy"]["sparks_root"]
        sparks = state["smithy"]["sparks"]
        active_hit = None
        for hit_f in (F_FORGE, F_FORGE + 38):
            if hit_f <= f < hit_f + 22:
                active_hit = f - hit_f
                break
        if active_hit is not None:
            sp_root.hide_render = False
            t = active_hit / float(FPS)
            for sp in sparks:
                sp.hide_render = False
                sp.location = (
                    float(sp["vx"]) * t,
                    float(sp["vy"]) * t,
                    max(0.0, float(sp["vz"]) * t - 2.4 * t * t),
                )
                sc = max(0.2, 1.0 - active_hit / 22.0)
                sp.scale = (sc, sc, sc)
        else:
            sp_root.hide_render = True
            for sp in sparks:
                sp.hide_render = True

    elif set_id == "vinland_dusk_leave":
        sh = state["ship5"]
        u = _clamp01((f - 514) / 165.0)
        sh.root.location = (-0.3 - u * 1.4, -3.5 - u * 14.0, 0.0)
        sh.animate(f, row_speed=0.16, bob_amp=0.06)
        state["s5_crew"].pose(
            pos=(0.0, -3.1, 0.38),
            yaw=math.radians(172),  # looking back toward Vinland & camera
            mode="stand",
            lean=0.06,
            expr="nervous" if f >= F_ABANDON - 2 else "stern",
            blink=_blink_at(f, [F_ABANDON], 14),
            hand_l=(-0.26, 0.14, 0.14),
        )

    elif set_id == "dig_site_1960":
        suv = state["suv"]
        suv.set_wheel_spin(f * 0.18)
        suv.set_wiper_phase((f * 0.025) % 1.0)
        ds = suv.driver_seat_pos
        sc = 0.66
        dy = ds[2] + 0.03 + math.sin(f * 0.45) * 0.005
        expr = "shock" if f >= F_1960 - 2 else "suspicious"
        state["s6_arch"].pose(
            pos=(ds[0], ds[1], dy),
            mode="seated",
            lean=0.05,
            head_yaw=math.radians(-22 + math.sin(f * 0.05) * 4.0),
            expr=expr,
            look_x=-0.28,
            sweat=(f >= F_1960 - 2),
            blink=_blink_at(f, [F_1960], 21),
            hand_l=((suv.wheel_grip_l[0] - ds[0]) / sc, (suv.wheel_grip_l[1] - ds[1]) / sc, (suv.wheel_grip_l[2] - dy) / sc),
            hand_r=(0.24, 0.30, 0.30),
        )

    elif set_id == "lab_1960":
        state["s7_arch"].pose(
            pos=(-0.04, 1.66, 0.0),
            yaw=math.radians(180),
            mode="stand",
            lean=0.04,
            head_pitch=math.radians(-8 if f < 972 else 2),
            expr="grin" if f >= F_REWRITE - 2 else "smile",
            blink=_blink_at(f, [F_REWRITE], 31),
            mouth_open=0.22 if 980 <= f <= 1040 else 0.0,
            hand_l=(-0.22, 0.16, 0.14),
            hand_r=(0.24, 0.28, 0.38 + math.sin(f * 0.08) * 0.02),
        )
