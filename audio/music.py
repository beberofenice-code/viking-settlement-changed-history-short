#!/usr/bin/env python3
"""Procedural Nordic Saga & Historical Discovery score for 'The Viking Settlement That Changed History'."""
import numpy as np
from dsp import SR, ns, rng, pan, place, make_ir, convolve_st, lp, fades
from instruments import m2f, pad, pluck, musicbox, vibes, timpani, brush, glock, brass

MUSIC_TARGET = {
    "hook": -10.4,
    "landing_halls": -10.4,
    "forge_clash": -10.0,
    "mystery_1960": -10.8,
    "payoff": -9.8,
}


def build_sections(tl):
    fps = tl["fps"]
    shots = {s["id"]: s for s in tl["shots"]}
    dur = float(tl["duration_s"])
    t_s2 = shots[2]["a"] / fps
    t_s4 = shots[4]["a"] / fps
    t_s6 = shots[6]["a"] / fps
    t_s7 = shots[7]["a"] / fps
    return [
        ("hook", 0.0, t_s2),
        ("landing_halls", t_s2, t_s4),
        ("forge_clash", t_s4, t_s6),
        ("mystery_1960", t_s6, t_s7),
        ("payoff", t_s7, dur),
    ]


def render_music(tl):
    r = rng(1000)
    dur = float(tl["duration_s"])
    fps = tl["fps"]
    ev = tl.get("events", {})
    N = ns(dur)
    dry = np.zeros((2, N))
    wet = np.zeros((2, N))

    def add(sig, t_s, gain=1.0, p=0.0, rev=0.28):
        if t_s < 0 or t_s >= dur - 0.02:
            return
        st_sig = pan(sig, p) if sig.ndim == 1 else sig
        place(dry, st_sig, t_s, gain)
        if rev > 0:
            place(wet, st_sig, t_s, gain * rev)

    secs = dict((name, (a, b)) for name, a, b in build_sections(tl))

    # 1) Hook (0..5.13s): Atmospheric D-minor Nordic drone + deep heartbeat timpani + lyre ostinato
    ha, hb = secs["hook"]
    add(pad([m2f(38), m2f(45), m2f(50), m2f(57)], max(0.5, hb - ha), 0.50, r, att=0.25, rel=0.4, warm=680), ha, 0.42, 0.0, 0.35)
    t = ha
    i = 0
    hook_notes = [50, 57, 62, 57, 53, 57, 60, 57]
    while t < hb - 0.1:
        add(pluck(m2f(hook_notes[i % len(hook_notes)]), 0.55, r, dur=0.55, bright=0.45), t, 0.36, -0.2 if i % 2 == 0 else 0.2, 0.32)
        if i % 2 == 0:
            add(timpani(m2f(38), 0.55, r, dur=0.7), t, 0.35, 0.0, 0.25)
        t += 0.42
        i += 1

    # 2) Landing & Longhouses (5.13..13.20s): Adventurous Viking voyage & settlement building pulse
    la, lb = secs["landing_halls"]
    add(pad([m2f(50), m2f(57), m2f(62), m2f(65)], max(0.5, lb - la), 0.42, r, att=0.3, rel=0.4, warm=900), la, 0.34, 0.0, 0.30)
    prog_l = [62, 65, 69, 65, 60, 64, 67, 64, 58, 62, 65, 62, 60, 64, 67, 69]
    t = la
    i = 0
    while t < lb - 0.1:
        note = prog_l[i % len(prog_l)]
        add(pluck(m2f(note), 0.65, r, dur=0.45, bright=0.6), t, 0.44, -0.18 if i % 2 == 0 else 0.18, 0.26)
        if i % 4 == 0:
            add(timpani(m2f(38 if (i // 4) % 2 == 0 else 43), 0.60, r, dur=0.65), t, 0.38, 0.0, 0.24)
            add(vibes(m2f(note + 12), 0.45, r, dur=0.9), t, 0.24, 0.22, 0.42)
        elif i % 2 == 1:
            add(brush(0.35, r, dur=0.14), t, 0.24, 0.12, 0.16)
        t += 0.32
        i += 1

    # 3) Forge & Dusk Abandonment (13.20..22.67s): Heavy horn swells + dramatic tension -> solemn sunset
    fa, fb = secs["forge_clash"]
    t_clash = ev.get("F_CLASH", 518) / fps
    add(pad([m2f(38), m2f(46), m2f(50), m2f(57)], max(0.5, t_clash - fa), 0.52, r, att=0.25, rel=0.4, warm=720), fa, 0.40, 0.0, 0.35)
    add(pad([m2f(38), m2f(45), m2f(52), m2f(55)], max(0.5, fb - t_clash), 0.46, r, att=0.35, rel=0.6, warm=640), t_clash, 0.38, 0.0, 0.42)
    add(brass(m2f(38), 1.6, vel=0.55, r=r, kind="soft"), fa + 0.1, 0.34, -0.15, 0.35)
    add(brass(m2f(46), 2.2, vel=0.58, r=r, kind="soft"), t_clash + 0.05, 0.36, 0.15, 0.38)
    t = fa
    i = 0
    while t < fb - 0.1:
        if t < t_clash:
            add(timpani(m2f(38), 0.65, r, dur=0.5), t, 0.42 if i % 2 == 0 else 0.28, -0.08 if i % 2 else 0.08, 0.22)
            add(pluck(m2f(50 if i % 2 == 0 else 53), 0.5, r, dur=0.35), t, 0.32, 0.2, 0.24)
        else:
            # Slower solemn dusk motif
            if i % 2 == 0:
                add(vibes(m2f([69, 67, 65, 64][(i // 2) % 4]), 0.42, r, dur=1.2), t, 0.28, -0.15, 0.45)
                add(timpani(m2f(38), 0.42, r, dur=0.8), t, 0.26, 0.0, 0.28)
        t += 0.38
        i += 1

    # 4) 1960 Mystery & Discovery Pivot (22.67..30.00s): Curious ticking pluck -> 1960 surprise lift
    ma, mb = secs["mystery_1960"]
    t_1960 = ev.get("F_1960", 810) / fps
    add(pad([m2f(48), m2f(55), m2f(60)], max(0.5, mb - ma), 0.36, r, att=0.3, rel=0.4, warm=850), ma, 0.30, 0.0, 0.32)
    t = ma
    i = 0
    mys_notes = [60, 64, 67, 64, 59, 62, 67, 62]
    while t < mb - 0.1:
        note = mys_notes[i % len(mys_notes)]
        add(pluck(m2f(note), 0.52, r, dur=0.32, bright=0.65), t, 0.38, -0.14 if i % 2 == 0 else 0.14, 0.22)
        if t >= t_1960 and i % 2 == 0:
            add(vibes(m2f(note + 12), 0.50, r, dur=0.8), t, 0.32, 0.18, 0.40)
        t += 0.30
        i += 1

    # 5) 1960 Proof Payoff (30.00..35.00s): Triumphant bright historical revelation!
    pa, pb = secs["payoff"]
    add(pad([m2f(50), m2f(57), m2f(62), m2f(66), m2f(69)], max(0.5, pb - pa), 0.55, r, att=0.25, rel=0.6, warm=1150), pa, 0.45, 0.0, 0.38)
    add(brass(m2f(50), 2.5, vel=0.56, r=r, kind="soft"), pa + 0.05, 0.34, 0.0, 0.36)
    pay_arp = [62, 66, 69, 74, 69, 74, 78, 81]
    t = pa
    i = 0
    while t < pb - 0.25:
        note = pay_arp[min(i, len(pay_arp) - 1)]
        add(glock(m2f(note), 0.45, r, dur=1.1), t, 0.28, -0.2 + 0.05 * (i % 5), 0.46)
        add(pluck(m2f(note - 12), 0.62, r, dur=0.55, bright=0.7), t, 0.40, 0.1, 0.28)
        if i % 2 == 0:
            add(timpani(m2f(38), 0.58, r, dur=0.65), t, 0.36, 0.0, 0.25)
        t += 0.36
        i += 1
    add(musicbox(m2f(86), 0.60, r, dur=1.6), max(pa, pb - 1.5), 0.38, 0.0, 0.50)

    ir = make_ir(1.05, seed=101, pre=0.012, hf=1.0, density_lp=5400)
    out = dry + convolve_st(wet, ir) * 0.34
    return fades(lp(out, 14500), 0.01, 0.18)
