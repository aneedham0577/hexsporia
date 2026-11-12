"""Bespoke SFX audition generator (No Kenney samples).
Procedural synthesis, physical modeling, and FM/DSP sound design.
"""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs/audio/sfx/auditions/bespoke_palette"
OUT_DIR.mkdir(parents=True, exist_ok=True)
SR = 44100

def envelope(n, attack=0.002, decay=0.1, curve=2.0):
    t = np.linspace(0, 1, n)
    att_samples = int(attack * SR)
    env = np.ones(n, dtype=np.float32)
    if att_samples > 0:
        env[:att_samples] = np.linspace(0, 1, att_samples)
    env[att_samples:] = np.exp(-curve * np.linspace(0, 1, n - att_samples) * 5)
    return env

def bandpass(x, lo, hi):
    sos = signal.butter(3, [lo, hi], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x).astype(np.float32)

def lowpass(x, cutoff):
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

# --- SOUND RECIPES ---

def gen_turret_shot(rng):
    # Kinetic crack: snappy high transient + rapid pitch sweep + mechanical body
    dur = 0.15
    t = np.arange(int(dur * SR)) / SR
    
    # Transient snap (highpassed noise impulse)
    noise = rng.normal(0, 1, len(t))
    transient = highpass(noise, 2200) * np.exp(-70 * t)
    
    # Kinetic body: pitched downward sweep
    freq = 380 * np.exp(-35 * t) + 90
    phase = 2 * np.pi * np.cumsum(freq) / SR
    body = np.sin(phase) * np.exp(-22 * t)
    
    # Mechanical bolt click: dual impulse
    mech = np.zeros_like(t)
    click_pos = int(0.015 * SR)
    if click_pos < len(mech):
        mech[click_pos:] = rng.normal(0, 1, len(mech) - click_pos) * np.exp(-60 * t[:-click_pos])
    mech = bandpass(mech, 1200, 4800) * 0.4
    
    # Soft saturation
    out = np.tanh(transient * 1.2 + body * 0.9 + mech)
    return normalize(out, 0.85)

def gen_bullet_hit(rng):
    # Snappy kinetic material impact with micro ricochet sparkle
    dur = 0.08
    t = np.arange(int(dur * SR)) / SR
    
    # Impact slap
    noise = rng.normal(0, 1, len(t))
    thud = lowpass(noise, 900) * np.exp(-45 * t)
    slap = bandpass(noise, 1500, 6000) * np.exp(-80 * t)
    
    # Subtle metallic resonance ping
    ping_f = rng.uniform(1600, 2400)
    ping = np.sin(2 * np.pi * ping_f * t) * np.exp(-50 * t) * 0.35
    
    out = thud * 0.7 + slap * 0.8 + ping
    return normalize(out, 0.75)

def gen_artillery_launch(rng):
    # Heavy pneumatic mortar blast & concussive sub recoil
    dur = 0.45
    t = np.arange(int(dur * SR)) / SR
    
    # Sub-bass punch (sine sweep from 140Hz down to 35Hz)
    sub_f = 140 * np.exp(-12 * t) + 35
    phase = 2 * np.pi * np.cumsum(sub_f) / SR
    sub = np.sin(phase) * np.exp(-7 * t)
    
    # Pneumatic high-pressure air rush
    noise = rng.normal(0, 1, len(t))
    rush = bandpass(noise, 250, 2200) * np.exp(-14 * t)
    
    # Breech clank
    clank_t = np.maximum(0, t - 0.02)
    clank = np.sin(2 * np.pi * 650 * clank_t) * np.exp(-35 * clank_t) * 0.4
    
    out = np.tanh(sub * 1.5 + rush * 0.9 + clank * 0.5)
    return normalize(out, 0.88)

def gen_artillery_impact(rng):
    # Massive concussive explosion: sub shockwave + roaring noise rumble + crunchy blast
    dur = 0.85
    t = np.arange(int(dur * SR)) / SR
    
    # Detonation shockwave (deep sub transient)
    sub_f = 95 * np.exp(-7 * t) + 28
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-4.5 * t)
    
    # Dense roaring explosion noise
    noise = rng.normal(0, 1, len(t))
    blast_low = lowpass(noise, 380) * np.exp(-3.5 * t)
    blast_crack = bandpass(noise, 600, 3200) * np.exp(-9 * t)
    
    # Debris crunch / fallout
    crunch_env = np.exp(-5 * t) * (1 - np.exp(-25 * t))
    crunch = bandpass(noise, 1200, 4500) * crunch_env * 0.5
    
    out = np.tanh(sub * 1.6 + blast_low * 1.3 + blast_crack * 0.9 + crunch)
    return normalize(out, 0.92)

def gen_pylon_laser(rng):
    # Pure sci-fi directed energy beam: fast pitch glide + FM shimmer + tight cutoff
    dur = 0.22
    t = np.arange(int(dur * SR)) / SR
    
    carrier_f = 2400 * np.exp(-22 * t) + 320
    mod_f = 180
    mod_index = 3.5 * np.exp(-15 * t)
    mod = np.sin(2 * np.pi * mod_f * t) * mod_index
    
    phase = 2 * np.pi * np.cumsum(carrier_f) / SR + mod
    laser = np.sin(phase) * np.exp(-12 * t)
    
    # Energy dissipation sizzle
    noise = rng.normal(0, 1, len(t))
    sizzle = bandpass(noise, 3000, 7500) * np.exp(-20 * t) * 0.3
    
    out = np.tanh(laser * 1.2 + sizzle)
    return normalize(out, 0.80)

def gen_tesla_zap(rng):
    # Violent electrical arc snap + high-voltage buzz & crackle
    dur = 0.20
    t = np.arange(int(dur * SR)) / SR
    
    # Initial spark impulse
    spark = rng.normal(0, 1, len(t))
    spark = highpass(spark, 2800) * np.exp(-65 * t)
    
    # Chaotic FM arc buzz
    t_mod = t + rng.uniform(-0.0005, 0.0005, len(t))
    fm1 = np.sin(2 * np.pi * 540 * t_mod + 5 * np.sin(2 * np.pi * 137 * t_mod))
    fm2 = np.sin(2 * np.pi * 820 * t_mod + 7 * np.sin(2 * np.pi * 211 * t_mod))
    arc = (fm1 * 0.6 + fm2 * 0.5) * np.exp(-16 * t)
    
    # Voltage jitter
    jitter = bandpass(rng.normal(0, 1, len(t)), 1800, 5200) * np.exp(-18 * t) * 0.4
    
    out = np.tanh(spark * 1.5 + arc * 1.1 + jitter)
    return normalize(out, 0.82)

def gen_acid_death(rng):
    # Visceral wet bubbling pop & acid rupture
    dur = 0.32
    t = np.arange(int(dur * SR)) / SR
    
    # Viscous liquid rupture (downward squelch sweep)
    freq = 650 * np.exp(-16 * t) + 110
    squelch = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-9 * t)
    
    # Wet bubbling bursts
    noise = rng.normal(0, 1, len(t))
    wet = bandpass(noise, 800, 3600) * np.exp(-11 * t)
    
    # Low organic splat
    splat = lowpass(noise, 350) * np.exp(-15 * t) * 0.8
    
    out = np.tanh(squelch * 1.1 + wet * 1.2 + splat * 0.9)
    return normalize(out, 0.80)

def gen_magma_death(rng):
    # Heavy crust fracture, low rumble & sizzling ember collapse
    dur = 0.45
    t = np.arange(int(dur * SR)) / SR
    
    # Heavy fracture thump
    thud_f = 160 * np.exp(-18 * t) + 45
    thud = np.sin(2 * np.pi * np.cumsum(thud_f) / SR) * np.exp(-8 * t)
    
    # Sizzling ember heat
    noise = rng.normal(0, 1, len(t))
    sizzle = bandpass(noise, 2200, 6800) * np.exp(-6 * t) * 0.7
    
    # Dense rocky rumble
    rock = bandpass(noise, 220, 850) * np.exp(-7 * t) * 1.1
    
    out = np.tanh(thud * 1.2 + sizzle + rock)
    return normalize(out, 0.82)

def gen_void_death(rng):
    # Ethereal collapse: reverse phase suction into glassy dimensional pop
    dur = 0.38
    t = np.arange(int(dur * SR)) / SR
    
    # Reverse suction / warp sweep (rising then sharp drop)
    f_warp = 180 + 950 * np.sin(np.pi * np.clip(t / 0.25, 0, 1))
    warp = np.sin(2 * np.pi * np.cumsum(f_warp) / SR) * (t / 0.15) * np.exp(-10 * t)
    
    # Glassy dimensional harmonic ring
    ring = np.sin(2 * np.pi * 1850 * t) * np.exp(-14 * t) * 0.5 + \
           np.sin(2 * np.pi * 3200 * t) * np.exp(-22 * t) * 0.3
           
    # Void collapse noise
    noise = rng.normal(0, 1, len(t))
    collapse = bandpass(noise, 350, 2400) * np.exp(-8 * t) * 0.6
    
    out = np.tanh(warp * 1.3 + ring + collapse)
    return normalize(out, 0.80)

def gen_ui_click(rng):
    # Crisp, satisfying tactile click (high clarity, no harsh ear fatigue)
    dur = 0.05
    t = np.arange(int(dur * SR)) / SR
    
    click_f = 1450 * np.exp(-60 * t) + 400
    click = np.sin(2 * np.pi * np.cumsum(click_f) / SR) * np.exp(-95 * t)
    
    # Gentle haptic tap
    tap = np.sin(2 * np.pi * 180 * t) * np.exp(-65 * t) * 0.5
    
    # Micro transient
    noise = rng.normal(0, 1, len(t))
    snap = highpass(noise, 3500) * np.exp(-180 * t) * 0.4
    
    out = click * 0.9 + tap + snap
    return normalize(out, 0.70)

def gen_core_hit(rng):
    # Urgent concussive alert: massive bass punch + metallic warning resonance
    dur = 0.65
    t = np.arange(int(dur * SR)) / SR
    
    # Massive sub alarm thud
    sub_f = 110 * np.exp(-6 * t) + 38
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-4 * t)
    
    # Dual discordant warning harmonics
    warn1 = np.sin(2 * np.pi * 440 * t) * np.exp(-8 * t) * 0.6
    warn2 = np.sin(2 * np.pi * 466 * t) * np.exp(-8 * t) * 0.6 # Minor 2nd dissonance
    
    # Metallic clang
    noise = rng.normal(0, 1, len(t))
    clang = bandpass(noise, 800, 2600) * np.exp(-10 * t) * 0.7
    
    out = np.tanh(sub * 1.4 + (warn1 + warn2) * 0.7 + clang)
    return normalize(out, 0.88)

def main():
    rng = np.random.default_rng(42)
    recipes = {
        "turret_shot": gen_turret_shot,
        "bullet_hit": gen_bullet_hit,
        "artillery_launch": gen_artillery_launch,
        "artillery_impact": gen_artillery_impact,
        "pylon_laser": gen_pylon_laser,
        "tesla_zap": gen_tesla_zap,
        "acid_death": gen_acid_death,
        "magma_death": gen_magma_death,
        "void_death": gen_void_death,
        "ui_click": gen_ui_click,
        "core_hit": gen_core_hit,
    }
    
    rendered = {}
    print(f"Generating bespoke SFX audition batch to {OUT_DIR}...")
    for name, fn in recipes.items():
        audio = fn(rng)
        out_path = OUT_DIR / f"{name}.wav"
        sf.write(out_path, audio, SR, subtype='PCM_16')
        rendered[name] = audio
        print(f"  [+] Rendered {name}.wav ({len(audio)/SR:.2f}s, peak: {np.max(np.abs(audio)):.2f})")
    
    # Render sequence preview
    spacing = 1.4
    seq_order = [
        "turret_shot", "bullet_hit", "artillery_launch", "artillery_impact",
        "pylon_laser", "tesla_zap", "acid_death", "magma_death", "void_death",
        "ui_click", "core_hit"
    ]
    total_len = int((len(seq_order) * spacing + 1.0) * SR)
    preview = np.zeros(total_len, dtype=np.float32)
    
    for i, name in enumerate(seq_order):
        start = int(i * spacing * SR)
        snd = rendered[name]
        preview[start:start+len(snd)] += snd
        
    preview = normalize(preview, 0.90)
    preview_stereo = np.column_stack([preview, preview])
    preview_path = OUT_DIR / "bespoke_sfx_preview.ogg"
    sf.write(preview_path, preview_stereo, SR)
    print(f"\nPreview timeline rendered to: {preview_path}")

if __name__ == "__main__":
    main()
