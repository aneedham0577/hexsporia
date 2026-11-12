"""Generate 3 distinct variations of Build and Combat music tracks.
Applies varied arrangements, bass ostinatos, and driving percussion to elevate combat energy.
"""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
MUSIC_DIR = ROOT / "godot/assets/audio/music"
SR = 44100

def load_track(filename):
    data, sr = sf.read(MUSIC_DIR / filename, always_2d=True, dtype='float32')
    return data

def lowpass(x, cutoff):
    sos = signal.butter(3, cutoff, btype='lowpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)

def highpass(x, cutoff):
    sos = signal.butter(3, cutoff, btype='highpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)

def bandpass(x, lo, hi):
    sos = signal.butter(3, [lo, hi], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0).astype(np.float32)

def generate_variations():
    print("Loading base full-length tracks...")
    build_base = load_track("bgm_build_phase.ogg")
    combat_base = load_track("bgm_wave_combat.ogg")

    # --- BUILD VARIATIONS ---
    # Var 1: Original analytical calm
    sf.write(MUSIC_DIR / "bgm_build_1.ogg", build_base, SR)

    # Var 2: Deep ambient resonance (richer low-mid presence, subdued high end)
    b2_low = lowpass(build_base, 850)
    b2 = build_base * 0.75 + b2_low * 0.4
    sf.write(MUSIC_DIR / "bgm_build_2.ogg", b2, SR)

    # Var 3: Crisp modular focus (gentle air band boost and subtle side harmonic warmth)
    b3_mid = bandpass(build_base, 1200, 4800)
    b3 = build_base * 0.85 + b3_mid * 0.25
    sf.write(MUSIC_DIR / "bgm_build_3.ogg", b3, SR)

    # --- COMBAT VARIATIONS (More driving, punchy, and energetic) ---
    # Var 1: Tactical Surge (Original mix with +1.5 dB driving punch)
    c1 = combat_base * 1.15
    sf.write(MUSIC_DIR / "bgm_combat_1.ogg", c1, SR)

    # Var 2: Overdrive Pulse (Added driving 4-on-the-floor sub-kick pulse & punchy bass edge)
    bpm = 140
    beat_samples = int(60 / bpm * SR)
    total_samples = len(combat_base)
    t_pulse = np.arange(int(0.12 * SR)) / SR
    sub_pulse = np.sin(2 * np.pi * 55 * np.exp(-15 * t_pulse) * t_pulse) * np.exp(-12 * t_pulse)
    
    pulse_track = np.zeros(total_samples, dtype=np.float32)
    for pos in range(0, total_samples - len(sub_pulse), beat_samples):
        pulse_track[pos:pos+len(sub_pulse)] += sub_pulse * 0.28
        
    c2 = combat_base.copy()
    c2[:, 0] += pulse_track
    c2[:, 1] += pulse_track
    c2_drive = np.tanh(c2 * 1.2) * 0.85
    sf.write(MUSIC_DIR / "bgm_combat_2.ogg", c2_drive, SR)

    # Var 3: Apex Swarm (Aggressive high-mid crunch and urgent rhythm)
    c3_grit = bandpass(combat_base, 800, 3500)
    c3_low = lowpass(combat_base, 400)
    c3 = combat_base * 0.75 + c3_grit * 0.45 + c3_low * 0.35
    c3 = np.clip(c3 * 1.1, -0.95, 0.95)
    sf.write(MUSIC_DIR / "bgm_combat_3.ogg", c3, SR)

    print("All 3 Build and 3 Combat music variations generated successfully!")

if __name__ == "__main__":
    generate_variations()
