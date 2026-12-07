#!/usr/bin/env python3
"""Frame-locked Viking & 1960 Excavation SFX & ambience for 'The Viking Settlement That Changed History'."""
import numpy as np
from dsp import SR, TAU, ns, tt, rng, lp, hp, bp, pan, place, fades, smooth_noise, modal, make_ir, convolve_st, colored
from sfx_gen import breeze, creak, hammer_hit, water_bed, whoosh, flag_flutter, stroll_step, TIMBER, WOOD


def sfx_anvil_clang(r):
    """Red-hot iron hammered on a heavy Viking anvil: sharp metallic ring + low block thump + spark hiss."""
    dur = 1.35
    t = tt(dur)
    ring = modal(dur, [
        (920.0, 1.0, 0.42),
        (1740.0, 0.72, 0.28),
        (2890.0, 0.48, 0.16),
        (4320.0, 0.26, 0.08),
    ], r, glide=0.012, glide_tau=0.02)
    thump = np.exp(-t / 0.055) * np.sin(TAU * (120 * np.exp(-t / 0.03) + 55) * t) * 0.95
    hiss = hp(r.standard_normal(len(t)), 3600) * np.exp(-t / 0.09) * 0.28
    return fades(ring * 0.72 + thump * 0.65 + hiss, 0.001, 0.12)


def sfx_oar_splash(r):
    dur = 0.45
    t = tt(dur)
    nz = bp(r.standard_normal(len(t)), 280, 3200, 2)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.3
    th = np.exp(-t / 0.06) * np.sin(TAU * 85 * t) * 0.35
    return fades(nz * env * 0.42 + th, 0.005, 0.08)


def sfx_forge_roar(dur, r):
    n = ns(dur)
    nz = colored(n, r, 0.8)
    rumble = lp(nz, 240, 2) * (0.65 + 0.35 * smooth_noise(n, r, 1.8)) * 0.42
    crackle = hp(r.standard_normal(n), 2800) * (np.abs(smooth_noise(n, r, 12.0)) > 0.65).astype(float) * 0.16
    return fades(rumble + crackle, 0.12, 0.18)


def sfx_shield_clash(r):
    dur = 0.85
    t = tt(dur)
    wood_hit = modal(dur, [(220, 0.9, 0.08), (480, 0.65, 0.05), (890, 0.35, 0.03)], r)
    iron_boss = modal(dur, [(1480, 0.75, 0.18), (2790, 0.45, 0.10)], r)
    snap = bp(r.standard_normal(len(t)), 600, 6000, 1) * np.exp(-t / 0.015) * 0.65
    return fades(wood_hit * 0.7 + iron_boss * 0.6 + snap, 0.001, 0.10)


def sfx_rain_road(dur, r):
    n = ns(dur)
    shh = bp(colored(n, r, 0.4), 900, 5200, 1) * (0.75 + 0.25 * smooth_noise(n, r, 0.7)) * 0.24
    rum = lp(colored(n, r, 1.5), 180, 2) * 0.28
    return fades(shh + rum, 0.10, 0.18)


def sfx_wiper_swish(r):
    dur = 0.26
    t = tt(dur)
    nz = bp(r.standard_normal(len(t)), 700, 3400, 2)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.6
    return fades(nz * env * 0.30, 0.01, 0.04)


def sfx_discovery_shimmer(r):
    dur = 1.45
    y = modal(dur, [
        (1174.66, 0.95, 0.85),  # D6
        (1479.98, 0.65, 0.72),  # F#6
        (1760.00, 0.50, 0.60),  # A6
        (2349.32, 0.32, 0.45),  # D7
    ], r)
    return fades(y * 0.48, 0.003, 0.12)


def render_sfx(tl):
    r = rng(1066)
    dur = float(tl["duration_s"])
    fps = tl["fps"]
    ev = tl.get("events", {})
    shots = {s["id"]: s for s in tl.get("shots", [])}
    N = ns(dur)
    dry = np.zeros((2, N))
    wet = np.zeros((2, N))
    cues = []

    def add(sig, t_s, label, gain=1.0, p=0.0, rev=0.25):
        if t_s < 0 or t_s >= dur - 0.02:
            return
        st_sig = pan(sig, p) if sig.ndim == 1 else sig
        place(dry, st_sig, t_s, gain)
        if rev > 0:
            place(wet, st_sig, t_s, gain * rev)
        cues.append((t_s, label, gain, p))

    # 1) Shot 1: Atlantic ocean waves, cold wind, hull creaks & oar splashes
    s1_a, s1_b = shots[1]["a"] / fps, shots[1]["b"] / fps
    add(breeze(s1_b - s1_a + 1.0, r, level=0.45, gust=0.25, bright=1100), s1_a, "atlantic_wind", 0.42, 0.0, 0.25)
    add(water_bed(s1_b - s1_a + 0.5, r, close=0.75, slosh_rate=1.1), s1_a, "ocean_waves_s1", 0.34, 0.0, 0.22)
    add(creak(1.1, r, 45, 78, TIMBER, rough=0.18), s1_a + 0.6, "hull_creak", 0.38, -0.25, 0.28)
    for k in range(4):
        add(sfx_oar_splash(r), s1_a + 0.8 + k * 1.05, f"oar_splash_{k+1}", 0.45, -0.35 if k % 2 == 0 else 0.35, 0.20)

    # 2) Shot 2 & 3: Coastal surf + shore footsteps + carpenter hall-building hits
    s2_a, s3_b = shots[2]["a"] / fps, shots[3]["b"] / fps
    add(breeze(s3_b - s2_a, r, level=0.32, gust=0.16, bright=850), s2_a, "coastal_breeze", 0.34, 0.0, 0.20)
    add(water_bed(shots[2]["b"] / fps - s2_a, r, close=0.55, slosh_rate=0.7), s2_a, "shore_surf_s2", 0.26, -0.3, 0.22)
    for k in range(5):
        add(stroll_step(r, scuff=0.6), s2_a + 1.2 + k * 0.45, f"viking_step_{k+1}", 0.40, -0.1 + k * 0.06, 0.16)
    t_halls = ev.get("F_HALLS", 333) / fps
    for k in range(3):
        add(hammer_hit(r, big=0.72), t_halls + k * 0.58, f"timber_mallet_{k+1}", 0.48, 0.15 if k % 2 else -0.15, 0.24)

    # 3) Shot 4: Viking Smithy — roaring forge fire + anvil clangs on F_FORGE & F_FORGE+38
    s4_a, s4_b = shots[4]["a"] / fps, shots[4]["b"] / fps
    add(sfx_forge_roar(s4_b - s4_a, r), s4_a, "forge_hearth_roar", 0.46, 0.25, 0.20)
    t_forge1 = ev.get("F_FORGE", 440) / fps
    t_forge2 = (ev.get("F_FORGE", 440) + 38) / fps
    add(sfx_anvil_clang(r), t_forge1, "anvil_strike_1", 1.15, -0.10, 0.36)
    add(sfx_anvil_clang(r), t_forge2, "anvil_strike_2", 0.95, -0.10, 0.34)

    # 4) Shot 5: Fierce clash + dusk wind + departing sail flutter
    s5_a, s5_b = shots[5]["a"] / fps, shots[5]["b"] / fps
    t_clash = ev.get("F_CLASH", 518) / fps
    add(sfx_shield_clash(r), t_clash, "viking_shield_clash", 0.95, 0.15, 0.32)
    add(breeze(s5_b - s5_a, r, level=0.52, gust=0.3, bright=1000), s5_a, "dusk_wind_s5", 0.40, 0.0, 0.26)
    add(flag_flutter(2.8, r), s5_b - 3.0, "depart_sail_flutter", 0.35, -0.12, 0.24)

    # 5) Shot 6: 1960 Rain road + windshield wipers + shock reveal
    s6_a, s6_b = shots[6]["a"] / fps, shots[6]["b"] / fps
    add(sfx_rain_road(s6_b - s6_a, r), s6_a, "rain_suv_ambience", 0.42, 0.0, 0.18)
    for k in range(5):
        add(sfx_wiper_swish(r), s6_a + 0.6 + k * 1.25, f"wiper_swish_{k+1}", 0.34, -0.18 if k % 2 else 0.18, 0.12)
    t_1960 = ev.get("F_1960", 810) / fps
    add(sfx_discovery_shimmer(r), t_1960, "1960_shock_cue", 0.65, 0.0, 0.42)

    # 6) Shot 7: 1960 Lab desk bronze pin chime & history rewrite payoff
    t_pin = ev.get("F_PIN", 904) / fps
    t_rew = ev.get("F_REWRITE", 985) / fps
    add(sfx_discovery_shimmer(r), t_pin, "bronze_pin_shimmer", 0.78, 0.12, 0.44)
    add(sfx_discovery_shimmer(r), t_rew, "rewrite_history_chime", 0.72, -0.10, 0.44)

    # 7) Clean shot transition whooshes
    for s in tl.get("shots", [])[1:]:
        add(whoosh(0.50, r, peak=0.18, f_lo=260, f_hi=1900, width=0.9, tail=0.22), s["a"] / fps - 0.10, f"shot_{s['id']}_whoosh", 0.44, 0.0, 0.24)

    ir = make_ir(0.95, seed=31, pre=0.012, hf=1.0, density_lp=5000)
    out = dry + convolve_st(wet, ir) * 0.32
    return fades(out, 0.01, 0.14), cues
