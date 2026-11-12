"""Bespoke SFX Library Generator for Hexsporia (Kenney-Free).
Generates full 4-variant anti-machine-gunning banks for all sound events
using procedural synthesis, physical modeling, and FM/DSP audio shaping.
"""
from pathlib import Path
import json
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "godot/assets/audio/sfx"
DOC = ROOT / "docs/audio/sfx"
SR = 44100

def bandpass(x, lo, hi):
    lo = max(10, lo)
    hi = min(SR // 2 - 100, hi)
    sos = signal.butter(3, [lo, hi], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x).astype(np.float32)

def lowpass(x, cutoff):
    cutoff = min(SR // 2 - 100, cutoff)
    sos = signal.butter(3, cutoff, btype='lowpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x).astype(np.float32)

def highpass(x, cutoff):
    sos = signal.butter(3, cutoff, btype='highpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x).astype(np.float32)

def normalize(x, target_peak=0.85):
    m = np.max(np.abs(x))
    if m > 1e-6:
        return (x / m) * target_peak
    return x

# --- SOUND RECIPES WITH VARIANT PARAMETERS ---

def gen_turret_fire(rng):
    dur = rng.uniform(0.13, 0.16)
    t = np.arange(int(dur * SR)) / SR
    noise = rng.normal(0, 1, len(t))
    transient = highpass(noise, rng.uniform(2000, 2400)) * np.exp(-rng.uniform(65, 75) * t)
    
    sweep_start = rng.uniform(350, 410)
    freq = sweep_start * np.exp(-rng.uniform(30, 40) * t) + rng.uniform(80, 100)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-rng.uniform(20, 25) * t)
    
    mech = np.zeros_like(t)
    click_pos = int(rng.uniform(0.012, 0.018) * SR)
    if click_pos < len(mech):
        mech[click_pos:] = rng.normal(0, 1, len(mech) - click_pos) * np.exp(-60 * t[:-click_pos])
    mech = bandpass(mech, 1200, 4800) * 0.4
    
    out = np.tanh(transient * 1.25 + body * 0.95 + mech)
    return normalize(out, 0.85)

def gen_bullet_hit(rng):
    # Organic/kinetic bullet impact: wet flesh/gel penetration slap + subtle fluid squish (no metallic ping)
    dur = rng.uniform(0.06, 0.08)
    t = np.arange(int(dur * SR)) / SR
    noise = rng.normal(0, 1, len(t))
    # Low-mid visceral thud
    thud_f = rng.uniform(220, 280) * np.exp(-rng.uniform(35, 45) * t) + rng.uniform(70, 90)
    thud = np.sin(2 * np.pi * np.cumsum(thud_f) / SR) * np.exp(-rng.uniform(35, 45) * t)
    # Wet gel / flesh impact slap
    slap = bandpass(noise, 700, 3200) * np.exp(-rng.uniform(65, 80) * t)
    # Subtle liquid rupture micro-transient
    micro_squelch = bandpass(noise, 1100, 2400) * np.exp(-rng.uniform(40, 55) * t) * 0.4
    out = thud * 0.9 + slap * 0.85 + micro_squelch
    return normalize(out, 0.75)

def gen_artillery_launch(rng):
    dur = rng.uniform(0.42, 0.48)
    t = np.arange(int(dur * SR)) / SR
    sub_f = rng.uniform(130, 150) * np.exp(-rng.uniform(11, 13) * t) + rng.uniform(32, 38)
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-rng.uniform(6.5, 7.5) * t)
    noise = rng.normal(0, 1, len(t))
    rush = bandpass(noise, 220, 2300) * np.exp(-rng.uniform(13, 15) * t)
    clank_t = np.maximum(0, t - rng.uniform(0.018, 0.024))
    clank = np.sin(2 * np.pi * rng.uniform(600, 700) * clank_t) * np.exp(-35 * clank_t) * 0.4
    out = np.tanh(sub * 1.5 + rush * 0.9 + clank * 0.5)
    return normalize(out, 0.88)

def gen_artillery_impact(rng):
    dur = rng.uniform(0.80, 0.90)
    t = np.arange(int(dur * SR)) / SR
    sub_f = rng.uniform(90, 105) * np.exp(-rng.uniform(6.5, 7.5) * t) + rng.uniform(26, 30)
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-rng.uniform(4.2, 4.8) * t)
    noise = rng.normal(0, 1, len(t))
    blast_low = lowpass(noise, rng.uniform(350, 420)) * np.exp(-3.5 * t)
    blast_crack = bandpass(noise, 550, 3400) * np.exp(-rng.uniform(8.5, 10) * t)
    crunch_env = np.exp(-5 * t) * (1 - np.exp(-25 * t))
    crunch = bandpass(noise, 1100, 4600) * crunch_env * 0.55
    out = np.tanh(sub * 1.6 + blast_low * 1.3 + blast_crack * 0.9 + crunch)
    return normalize(out, 0.92)

def gen_pylon_beam(rng):
    dur = rng.uniform(0.20, 0.24)
    t = np.arange(int(dur * SR)) / SR
    carrier_f = rng.uniform(2200, 2600) * np.exp(-rng.uniform(20, 24) * t) + rng.uniform(300, 350)
    mod_f = rng.uniform(160, 200)
    mod_index = rng.uniform(3.2, 3.8) * np.exp(-15 * t)
    mod = np.sin(2 * np.pi * mod_f * t) * mod_index
    phase = 2 * np.pi * np.cumsum(carrier_f) / SR + mod
    laser = np.sin(phase) * np.exp(-rng.uniform(11, 13) * t)
    noise = rng.normal(0, 1, len(t))
    sizzle = bandpass(noise, 2800, 7800) * np.exp(-20 * t) * 0.32
    out = np.tanh(laser * 1.25 + sizzle)
    return normalize(out, 0.80)

def gen_tesla_fire(rng):
    dur = rng.uniform(0.18, 0.22)
    t = np.arange(int(dur * SR)) / SR
    spark = highpass(rng.normal(0, 1, len(t)), rng.uniform(2600, 3100)) * np.exp(-rng.uniform(60, 70) * t)
    t_mod = t + rng.uniform(-0.0006, 0.0006, len(t))
    f1 = rng.uniform(500, 580)
    f2 = rng.uniform(780, 860)
    fm1 = np.sin(2 * np.pi * f1 * t_mod + 5 * np.sin(2 * np.pi * 137 * t_mod))
    fm2 = np.sin(2 * np.pi * f2 * t_mod + 7 * np.sin(2 * np.pi * 211 * t_mod))
    arc = (fm1 * 0.6 + fm2 * 0.5) * np.exp(-rng.uniform(15, 17) * t)
    jitter = bandpass(rng.normal(0, 1, len(t)), 1700, 5400) * np.exp(-18 * t) * 0.4
    out = np.tanh(spark * 1.5 + arc * 1.1 + jitter)
    return normalize(out, 0.82)

def gen_flak_fire(rng):
    dur = rng.uniform(0.18, 0.22)
    t = np.arange(int(dur * SR)) / SR
    # Scatter canister pneumatic launch
    sub = np.sin(2 * np.pi * rng.uniform(180, 220) * np.exp(-25 * t) * t) * np.exp(-18 * t)
    noise = rng.normal(0, 1, len(t))
    scatter = bandpass(noise, 600, 3800) * np.exp(-20 * t)
    click = bandpass(noise, 2500, 6500) * np.exp(-80 * t) * 0.7
    out = np.tanh(sub * 0.8 + scatter * 1.1 + click)
    return normalize(out, 0.82)

def gen_flak_land(rng):
    dur = rng.uniform(0.08, 0.11)
    t = np.arange(int(dur * SR)) / SR
    # Metallic canister bounce/arm
    bounce_f = rng.uniform(1200, 1700)
    bounce = np.sin(2 * np.pi * bounce_f * t) * np.exp(-rng.uniform(45, 60) * t)
    noise = rng.normal(0, 1, len(t))
    tap = bandpass(noise, 1500, 5000) * np.exp(-90 * t) * 0.6
    out = bounce * 0.8 + tap * 0.7
    return normalize(out, 0.70)

def gen_flak_trigger(rng):
    dur = rng.uniform(0.25, 0.32)
    t = np.arange(int(dur * SR)) / SR
    # Proximity mine snap & shrapnel burst
    snap = highpass(rng.normal(0, 1, len(t)), 2200) * np.exp(-75 * t)
    sub = np.sin(2 * np.pi * 120 * np.exp(-15 * t) * t) * np.exp(-12 * t)
    shrapnel = bandpass(rng.normal(0, 1, len(t)), 800, 4800) * np.exp(-14 * t)
    out = np.tanh(snap * 1.2 + sub * 1.1 + shrapnel * 0.9)
    return normalize(out, 0.85)

def gen_mod_arc(rng):
    dur = rng.uniform(0.12, 0.16)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(1200, 1600)
    chirp = np.sin(2 * np.pi * f * np.exp(-20 * t) * t) * np.exp(-25 * t)
    sizzle = bandpass(rng.normal(0, 1, len(t)), 3000, 7000) * np.exp(-30 * t) * 0.5
    out = chirp * 0.8 + sizzle * 0.6
    return normalize(out, 0.75)

def gen_mod_pierce(rng):
    dur = rng.uniform(0.10, 0.13)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(2200, 2800)
    whistle = np.sin(2 * np.pi * f * np.exp(-35 * t) * t) * np.exp(-30 * t)
    click = highpass(rng.normal(0, 1, len(t)), 4000) * np.exp(-90 * t) * 0.4
    out = whistle * 0.8 + click * 0.6
    return normalize(out, 0.75)

def gen_mod_explosive(rng):
    dur = rng.uniform(0.20, 0.25)
    t = np.arange(int(dur * SR)) / SR
    sub = np.sin(2 * np.pi * 85 * np.exp(-15 * t) * t) * np.exp(-12 * t)
    pop = bandpass(rng.normal(0, 1, len(t)), 300, 1800) * np.exp(-16 * t)
    out = np.tanh(sub * 1.1 + pop * 0.9)
    return normalize(out, 0.78)

def gen_mod_corrosive(rng):
    dur = rng.uniform(0.15, 0.19)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(800, 1100) * np.exp(-15 * t)
    bubble = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-18 * t)
    hiss = bandpass(rng.normal(0, 1, len(t)), 2400, 6000) * np.exp(-15 * t) * 0.5
    out = bubble * 0.8 + hiss * 0.6
    return normalize(out, 0.75)

def gen_slime_pop_acid(rng):
    dur = rng.uniform(0.28, 0.35)
    t = np.arange(int(dur * SR)) / SR
    freq = rng.uniform(600, 700) * np.exp(-rng.uniform(14, 18) * t) + rng.uniform(95, 120)
    squelch = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-rng.uniform(8, 10) * t)
    noise = rng.normal(0, 1, len(t))
    wet = bandpass(noise, 750, 3800) * np.exp(-rng.uniform(10, 13) * t)
    splat = lowpass(noise, 360) * np.exp(-15 * t) * 0.8
    out = np.tanh(squelch * 1.1 + wet * 1.2 + splat * 0.9)
    return normalize(out, 0.80)

def gen_slime_pop_magma(rng):
    dur = rng.uniform(0.40, 0.48)
    t = np.arange(int(dur * SR)) / SR
    thud_f = rng.uniform(150, 175) * np.exp(-rng.uniform(16, 20) * t) + rng.uniform(40, 50)
    thud = np.sin(2 * np.pi * np.cumsum(thud_f) / SR) * np.exp(-rng.uniform(7.5, 8.5) * t)
    noise = rng.normal(0, 1, len(t))
    sizzle = bandpass(noise, 2000, 7000) * np.exp(-rng.uniform(5.5, 7) * t) * 0.75
    rock = bandpass(noise, 200, 900) * np.exp(-rng.uniform(6.5, 8) * t) * 1.1
    out = np.tanh(thud * 1.2 + sizzle + rock)
    return normalize(out, 0.82)

def gen_slime_pop_void(rng):
    dur = rng.uniform(0.35, 0.42)
    t = np.arange(int(dur * SR)) / SR
    f_warp = rng.uniform(160, 200) + rng.uniform(850, 1050) * np.sin(np.pi * np.clip(t / 0.25, 0, 1))
    warp = np.sin(2 * np.pi * np.cumsum(f_warp) / SR) * (t / 0.15) * np.exp(-10 * t)
    f_ring = rng.uniform(1750, 1950)
    ring = np.sin(2 * np.pi * f_ring * t) * np.exp(-14 * t) * 0.5 + \
           np.sin(2 * np.pi * (f_ring * 1.7) * t) * np.exp(-22 * t) * 0.3
    noise = rng.normal(0, 1, len(t))
    collapse = bandpass(noise, 320, 2500) * np.exp(-8 * t) * 0.65
    out = np.tanh(warp * 1.3 + ring + collapse)
    return normalize(out, 0.80)

def gen_enemy_move_acid(rng):
    dur = rng.uniform(0.18, 0.24)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(300, 450) * np.exp(-12 * t)
    slither = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-15 * t)
    wet = bandpass(rng.normal(0, 1, len(t)), 600, 2500) * np.exp(-18 * t) * 0.6
    out = slither * 0.7 + wet * 0.5
    return normalize(out, 0.65)

def gen_enemy_move_magma(rng):
    dur = rng.uniform(0.20, 0.26)
    t = np.arange(int(dur * SR)) / SR
    grit = bandpass(rng.normal(0, 1, len(t)), 250, 1400) * np.exp(-12 * t)
    crackle = bandpass(rng.normal(0, 1, len(t)), 2500, 6000) * np.exp(-16 * t) * 0.4
    out = grit * 0.8 + crackle * 0.5
    return normalize(out, 0.65)

def gen_enemy_move_void(rng):
    dur = rng.uniform(0.16, 0.22)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(400, 600) + 150 * np.sin(2 * np.pi * 8 * t)
    phase = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-14 * t)
    air = bandpass(rng.normal(0, 1, len(t)), 800, 3200) * np.exp(-16 * t) * 0.5
    out = phase * 0.7 + air * 0.5
    return normalize(out, 0.65)

def gen_void_arrive(rng):
    dur = rng.uniform(0.14, 0.18)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(800, 1200) * np.exp(-25 * t) + 180
    pulse = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-22 * t)
    glimmer = bandpass(rng.normal(0, 1, len(t)), 1800, 5000) * np.exp(-26 * t) * 0.5
    out = pulse * 0.8 + glimmer * 0.6
    return normalize(out, 0.70)

def gen_enemy_spawn(rng):
    dur = rng.uniform(0.22, 0.28)
    t = np.arange(int(dur * SR)) / SR
    f = 120 + 400 * np.sin(np.pi * np.clip(t / 0.18, 0, 1))
    swell = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-10 * t)
    rupture = bandpass(rng.normal(0, 1, len(t)), 400, 2200) * np.exp(-14 * t) * 0.6
    out = np.tanh(swell * 0.9 + rupture * 0.7)
    return normalize(out, 0.75)

def gen_ui_click(rng):
    dur = 0.05
    t = np.arange(int(dur * SR)) / SR
    click_f = 1450 * np.exp(-60 * t) + 400
    click = np.sin(2 * np.pi * np.cumsum(click_f) / SR) * np.exp(-95 * t)
    tap = np.sin(2 * np.pi * 180 * t) * np.exp(-65 * t) * 0.5
    snap = highpass(rng.normal(0, 1, len(t)), 3500) * np.exp(-180 * t) * 0.4
    out = click * 0.9 + tap + snap
    return normalize(out, 0.70)

def gen_defense_place(rng):
    dur = 0.16
    t = np.arange(int(dur * SR)) / SR
    thump = np.sin(2 * np.pi * 140 * np.exp(-18 * t) * t) * np.exp(-22 * t)
    click = bandpass(rng.normal(0, 1, len(t)), 1500, 4500) * np.exp(-50 * t) * 0.6
    out = thump * 1.1 + click * 0.8
    return normalize(out, 0.75)

def gen_defense_merge(rng):
    dur = 0.25
    t = np.arange(int(dur * SR)) / SR
    f1 = 440; f2 = 660; f3 = 880
    chord = (np.sin(2 * np.pi * f1 * t) + np.sin(2 * np.pi * f2 * t) * 0.8 + np.sin(2 * np.pi * f3 * t) * 0.6) * np.exp(-14 * t)
    chime = bandpass(rng.normal(0, 1, len(t)), 2000, 6000) * np.exp(-20 * t) * 0.5
    out = chord * 0.85 + chime * 0.6
    return normalize(out, 0.78)

def gen_defense_sell(rng):
    dur = 0.18
    t = np.arange(int(dur * SR)) / SR
    f = 600 * np.exp(-15 * t) + 200
    down = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-16 * t)
    clink = bandpass(rng.normal(0, 1, len(t)), 1800, 5200) * np.exp(-35 * t) * 0.7
    out = down * 0.8 + clink * 0.7
    return normalize(out, 0.75)

def gen_defense_destroy(rng):
    dur = 0.35
    t = np.arange(int(dur * SR)) / SR
    sub = np.sin(2 * np.pi * 95 * np.exp(-12 * t) * t) * np.exp(-9 * t)
    crunch = bandpass(rng.normal(0, 1, len(t)), 500, 3200) * np.exp(-12 * t)
    out = np.tanh(sub * 1.3 + crunch * 1.1)
    return normalize(out, 0.85)

def gen_error_deny(rng):
    dur = 0.14
    t = np.arange(int(dur * SR)) / SR
    # Double muted knock
    knock1 = np.sin(2 * np.pi * 180 * t) * np.exp(-60 * t)
    t2 = np.maximum(0, t - 0.05)
    knock2 = np.sin(2 * np.pi * 160 * t2) * np.exp(-60 * t2) * 0.85
    out = knock1 + knock2
    return normalize(out, 0.75)

def gen_core_hit(rng):
    dur = 0.65
    t = np.arange(int(dur * SR)) / SR
    sub_f = 110 * np.exp(-6 * t) + 38
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-4 * t)
    warn1 = np.sin(2 * np.pi * 440 * t) * np.exp(-8 * t) * 0.6
    warn2 = np.sin(2 * np.pi * 466 * t) * np.exp(-8 * t) * 0.6
    clang = bandpass(rng.normal(0, 1, len(t)), 800, 2600) * np.exp(-10 * t) * 0.7
    out = np.tanh(sub * 1.4 + (warn1 + warn2) * 0.7 + clang)
    return normalize(out, 0.88)

def gen_resource_hit(rng):
    dur = rng.uniform(0.08, 0.12)
    t = np.arange(int(dur * SR)) / SR
    f = rng.uniform(850, 1150)
    crystal = np.sin(2 * np.pi * f * t) * np.exp(-rng.uniform(40, 55) * t)
    tap = bandpass(rng.normal(0, 1, len(t)), 1200, 4500) * np.exp(-70 * t) * 0.6
    out = crystal * 0.8 + tap * 0.6
    return normalize(out, 0.75)

def gen_resource_harvest(rng):
    dur = 0.25
    t = np.arange(int(dur * SR)) / SR
    f1 = 523.25; f2 = 659.25; f3 = 783.99 # C Major sparkle
    c = np.sin(2 * np.pi * f1 * t) * np.exp(-18 * t)
    e = np.sin(2 * np.pi * f2 * np.maximum(0, t - 0.04)) * np.exp(-18 * np.maximum(0, t - 0.04))
    g = np.sin(2 * np.pi * f3 * np.maximum(0, t - 0.08)) * np.exp(-18 * np.maximum(0, t - 0.08))
    shimmer = bandpass(rng.normal(0, 1, len(t)), 3000, 8000) * np.exp(-14 * t) * 0.4
    out = (c + e + g) * 0.6 + shimmer
    return normalize(out, 0.80)

# MAPPING OF EVENTS & POLICIES
GENERATORS = {
    'turret_fire': gen_turret_fire,
    'bullet_hit': gen_bullet_hit,
    'artillery_launch': gen_artillery_launch,
    'artillery_impact': gen_artillery_impact,
    'pylon_beam': gen_pylon_beam,
    'tesla_fire': gen_tesla_fire,
    'flak_fire': gen_flak_fire,
    'flak_land': gen_flak_land,
    'flak_trigger': gen_flak_trigger,
    'mod_arc': gen_mod_arc,
    'mod_pierce': gen_mod_pierce,
    'mod_explosive': gen_mod_explosive,
    'mod_corrosive': gen_mod_corrosive,
    'slime_pop_acid': gen_slime_pop_acid,
    'slime_pop_magma': gen_slime_pop_magma,
    'slime_pop_void': gen_slime_pop_void,
    'enemy_move_acid': gen_enemy_move_acid,
    'enemy_move_magma': gen_enemy_move_magma,
    'enemy_move_void': gen_enemy_move_void,
    'void_arrive': gen_void_arrive,
    'enemy_spawn': gen_enemy_spawn,
    'ui_click': gen_ui_click,
    'defense_place': gen_defense_place,
    'defense_merge': gen_defense_merge,
    'defense_sell': gen_defense_sell,
    'defense_destroy': gen_defense_destroy,
    'error_deny': gen_error_deny,
    'core_hit': gen_core_hit,
    'resource_hit': gen_resource_hit,
    'resource_harvest': gen_resource_harvest,
}

SINGLE_EVENTS = {
    'ui_click', 'defense_place', 'defense_merge', 'defense_sell',
    'defense_destroy', 'error_deny', 'core_hit', 'resource_harvest'
}

def get_policy(key):
    group = 'Weapons'; gain = 0.0; priority = 4; cooldown = 0.055; voices = 3
    if key in ['bullet_hit', 'flak_land', 'flak_trigger', 'artillery_impact', 'resource_hit']:
        group = 'Impacts'; gain = -3.0; priority = 3; cooldown = 0.08; voices = 2
    if key.startswith('slime_pop') or key == 'enemy_spawn':
        group = 'Enemies'; gain = -3.0; priority = 2; cooldown = 0.10; voices = 2
    if key.startswith('enemy_move') or key == 'void_arrive':
        group = 'Movement'; gain = -10.0; priority = 0; cooldown = 0.25; voices = 1
    if key.startswith('mod_'):
        group = 'Weapons'; gain = -9.0; priority = 1; cooldown = 0.10; voices = 2
    if key in ['ui_click', 'defense_place', 'defense_merge', 'defense_sell', 'error_deny']:
        group = 'UI'; gain = -2.0; priority = 6; cooldown = 0.06; voices = 3
    if key in ['core_hit', 'defense_destroy', 'resource_harvest']:
        group = 'Actions'; gain = -1.0; priority = 5; cooldown = 0.14; voices = 2
    if key == 'core_hit':
        priority = 7; gain = 0.0
    if key in ['artillery_launch', 'artillery_impact']:
        voices = 2; cooldown = 0.12
    if key == 'turret_fire':
        voices = 4
    return dict(group=group, gain_db=gain, priority=priority, cooldown=cooldown, voices=voices)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DOC.mkdir(parents=True, exist_ok=True)
    
    registry = {}
    total_files = 0
    
    rng = np.random.default_rng(20261112)
    
    for key, gen_fn in GENERATORS.items():
        variants_count = 1 if key in SINGLE_EVENTS else 4
        base_name = f"sfx_{key}.wav"
        policy_info = get_policy(key)
        registry[key] = dict(file=base_name, variants=variants_count, **policy_info)
        
        for v in range(variants_count):
            audio = gen_fn(rng)
            file_name = f"sfx_{key}.wav" if v == 0 else f"sfx_{key}_{v+1}.wav"
            out_path = OUT / file_name
            sf.write(out_path, audio, SR, subtype='PCM_16')
            total_files += 1

    # Preserve events.json and sound_events.gd
    (OUT / 'events.json').write_text(json.dumps(registry, indent=2))
    (OUT / 'sound_events.gd').write_text(
        'extends RefCounted\n# Generated by generate_bespoke_sfx.py; keep in sync via the generator.\nconst EVENTS = '
        + json.dumps(registry, indent=2) + '\n'
    )
    print(f"Successfully generated {len(registry)} bespoke SFX events ({total_files} WAV files) into {OUT}")

if __name__ == "__main__":
    main()
