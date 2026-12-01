"""Legacy ambience and defeat exporters, retained alongside the new score."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
GODOT_MUSIC_DIR = Path(__file__).resolve().parents[1] / "godot/assets/audio/music"

def compose_defeat():
    sr = 44100
    dur = 3.0
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)

    f_sweep = 45.0 + (900.0 - 45.0) * np.exp(-t * 2.8)
    phase_sweep = 2.0 * np.pi * np.cumsum(f_sweep) / sr
    synth_swing = np.sin(phase_sweep) + 0.5 * np.sin(2.0 * phase_sweep) + 0.25 * np.sin(3.0 * phase_sweep)
    synth_swing = np.tanh(2.5 * synth_swing) * np.exp(-t * 1.2)

    f_sub = 25.0 + (80.0 - 25.0) * np.exp(-t * 3.5)
    phase_sub = 2.0 * np.pi * np.cumsum(f_sub) / sr
    sub_impact = np.sin(phase_sub) * np.exp(-t * 1.5) * 1.2

    noise = np.random.randn(len(t)) * np.exp(-t * 3.5) * 0.15
    mix = synth_swing * 0.65 + sub_impact * 0.70 + noise

    fade_samples = int(0.3 * sr)
    fade = np.linspace(1.0, 0.0, fade_samples)
    mix[-fade_samples:] *= fade

    stereo = np.zeros((len(mix), 2), dtype=np.float32)
    stereo[:, 0] = mix
    stereo[:, 1] = np.roll(mix, int(0.015 * sr))

    peak = np.max(np.abs(stereo))
    stereo = (stereo / peak) * 0.95

    out_path = GODOT_MUSIC_DIR / "bgm_defeat.wav"
    sf.write(str(out_path), stereo, sr, subtype="PCM_16")
    print(f"Installed 3.0s Pitch-Swing Defeat Stinger: {out_path.name}")


# ------------------------------------------------------------------------------
# 4. DEEP LOW-PITCHED AMBIENT BACKGROUND DRONE (39.4s seamless loop)
# ------------------------------------------------------------------------------
def render_ambient_drone():
    sr = 44100
    dur = 40.0
    n_samples = int(dur * sr)
    t = np.linspace(0, dur, n_samples, endpoint=False)

    white = np.random.randn(n_samples)
    sos = signal.butter(3, [35, 320], btype='bandpass', fs=sr, output='sos')
    deep_rumble = signal.sosfilt(sos, white)
    deep_rumble = deep_rumble / (np.max(np.abs(deep_rumble)) + 1e-6)

    drone1 = np.sin(2.0 * np.pi * 43.65 * t)
    drone2 = np.sin(2.0 * np.pi * 44.10 * t)
    sub_hum = (drone1 + drone2) * 0.35

    lfo = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.04 * t)
    ambient_bed = (deep_rumble * 0.75 + sub_hum) * lfo * 0.35

    stereo = np.zeros((n_samples, 2), dtype=np.float32)
    stereo[:, 0] = ambient_bed
    stereo[:, 1] = np.roll(ambient_bed, int(0.04 * sr))

    fade_len = int(0.6 * sr)
    fade_in = np.linspace(0.0, 1.0, fade_len)
    fade_out = 1.0 - fade_in
    stereo[:fade_len, :] = stereo[:fade_len, :] * fade_in[:, None] + stereo[-fade_len:, :] * fade_out[:, None]
    stereo = stereo[:-fade_len, :]

    peak = np.max(np.abs(stereo))
    stereo = (stereo / peak) * 0.88

    out_path = GODOT_MUSIC_DIR / "bgm_ambient_spores.wav"
    sf.write(str(out_path), stereo, sr, subtype="PCM_16")
    print(f"Installed Deep Ambient Drone: {out_path.name} ({len(stereo)/sr:.2f}s)")

