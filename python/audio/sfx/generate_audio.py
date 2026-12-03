"""Generate the approved UI, tile, wave, and defeat SFX directly into godot/assets/audio/."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100
PROJECT_ROOT = Path(__file__).resolve().parents[3]
SFX_OUT = PROJECT_ROOT / "godot" / "assets" / "audio" / "sfx"


def _env(n: int, attack: float = 0.004, decay: float = 0.08) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / SR
    env = np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / max(decay, 1e-4))
    fade_n = min(n, int(SR * 0.04))
    env[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    return env


def _sine(freq: float | np.ndarray, dur: float) -> np.ndarray:
    n = int(SR * dur)
    phase = 2.0 * np.pi * (float(freq) * (np.arange(n, dtype=np.float64) / SR) if np.ndim(freq) == 0 else np.cumsum(freq) / SR)
    return np.sin(phase)


def _pulse(freq: float | np.ndarray, dur: float, duty: float = 0.5) -> np.ndarray:
    n = int(SR * dur)
    phase = (float(freq) * (np.arange(n, dtype=np.float64) / SR)) % 1.0 if np.ndim(freq) == 0 else (np.cumsum(freq) / SR) % 1.0
    return np.where(phase < duty, 1.0, -1.0)


def _bp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    sos = signal.butter(2, [lo, min(hi, SR * 0.45)], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def _saw(freq: float, dur: float) -> np.ndarray:
    n = int(SR * dur)
    phase = (float(freq) * (np.arange(n, dtype=np.float64) / SR)) % 1.0
    return 2.0 * phase - 1.0


def _lp(x: np.ndarray, cutoff: float) -> np.ndarray:
    sos = signal.butter(2, min(cutoff, SR * 0.45), btype="lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def _two_sq(f1: float, f2: float, d1: float, d2: float, cutoff: float, gap: float = 0.01) -> np.ndarray:
    p1 = _lp(_pulse(f1, d1, 0.50), cutoff) * _env(int(SR * d1), 0.002, d1 * 0.45)
    p2 = _lp(_pulse(f2, d2, 0.50), cutoff * 1.1) * _env(int(SR * d2), 0.002, d2 * 0.45)
    return np.concatenate([p1, np.zeros(int(SR * gap)), p2])


def _detuned_chord(freqs: tuple[float, ...], dur: float, cutoff: float, attack: float = 0.04, decay: float = 0.85) -> np.ndarray:
    sig = sum(_saw(f * (1.0 + det), dur) for f in freqs for det in (-0.004, 0.004)) / (len(freqs) * 2.0)
    return _lp(sig, cutoff) * _env(int(SR * dur), attack, decay) * 0.8


def _save(out_path: Path, audio: np.ndarray) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(audio)))
    if peak > 0.9:
        audio = audio * (0.88 / peak)
    sf.write(out_path, audio.astype(np.float32), SR)


def main() -> None:
    # Low warm square-wave 5ths for UI & tile SFX
    _save(SFX_OUT / "tile_hover.wav", _lp(_pulse(420, 0.035, 0.50), 1000) * _env(int(SR * 0.035), 0.002, 0.009) * 0.22)
    _save(SFX_OUT / "ui_nav.wav", _lp(_pulse(660, 0.032, 0.50), 1500) * _env(int(SR * 0.032), 0.001, 0.008) * 0.22)
    _save(SFX_OUT / "tile_select.wav", _two_sq(293.66, 440.0, 0.045, 0.085, 1300) * 0.36)
    _save(SFX_OUT / "ui_select.wav", _two_sq(392.0, 587.33, 0.04, 0.08, 1600) * 0.35)
    _save(SFX_OUT / "ui_confirm.wav", _two_sq(392.0, 587.33, 0.065, 0.18, 1900) * 0.42)
    _save(SFX_OUT / "ui_back.wav", _two_sq(440.0, 293.66, 0.055, 0.13, 1300) * 0.36)
    _save(SFX_OUT / "error_deny.wav", _two_sq(165.0, 110.0, 0.065, 0.13, 700, 0.02) * 0.45)

    # Detuned saw stingers
    _save(SFX_OUT / "wave_start.wav", _detuned_chord((110.0, 164.81, 220.0), 2.0, 1800, 0.08, 0.85))
    _save(SFX_OUT / "wave_clear.wav", _detuned_chord((196.0, 233.08, 293.66, 392.0), 2.0, 1800, 0.04, 0.85))
    _save(SFX_OUT / "defeat.wav", _detuned_chord((110.0, 130.81, 164.81), 3.0, 1100, 0.08, 1.2))

    # Defense, enemy, resource, and building SFX
    rng = np.random.default_rng(23)
    n_tur = int(SR * 0.11)
    _save(SFX_OUT / "turret_fire.wav", _lp(_pulse(np.linspace(520, 140, n_tur), 0.11, 0.35), 2200) * _env(n_tur, 0.001, 0.025) * 0.45)
    n_art = int(SR * 0.42)
    _save(SFX_OUT / "artillery_fire.wav", (np.tanh(2.4 * _lp(rng.normal(0, 1, n_art), 650)) * 0.85 + _sine(np.linspace(95, 28, n_art), 0.42) * 0.6) * _env(n_art, 0.002, 0.14) * 0.85)
    n_exp = int(SR * 0.50)
    _save(SFX_OUT / "artillery_hit.wav", (np.tanh(2.8 * _lp(rng.normal(0, 1, n_exp), 520)) * 0.9 + _sine(np.linspace(80, 24, n_exp), 0.50) * 0.65) * _env(n_exp, 0.003, 0.18) * 0.88)
    n_py = int(SR * 0.20)
    _save(SFX_OUT / "pylon_fire.wav", (_sine(np.linspace(680, 520, n_py), 0.20) * 0.7 + _sine(1040, 0.20) * 0.25) * _env(n_py, 0.004, 0.065) * 0.45)
    n_tf = int(SR * 0.16)
    _save(SFX_OUT / "tesla_fire.wav", _bp(_pulse(rng.choice([180, 420, 950, 1600], size=n_tf), 0.16, 0.25) * 0.6 + rng.normal(0, 0.6, n_tf), 800, 6200) * _env(n_tf, 0.001, 0.045) * 0.6)
    n_tc = int(SR * 0.11)
    _save(SFX_OUT / "tesla_chain.wav", _bp(_pulse(rng.choice([240, 620, 1300, 2100], size=n_tc), 0.11, 0.2) * 0.6 + rng.normal(0, 0.55, n_tc), 1100, 6500) * _env(n_tc, 0.001, 0.032) * 0.55)
    n_fl = int(SR * 0.15)
    spikes = rng.normal(0, 1, n_fl) * (rng.random(n_fl) > 0.65)
    _save(SFX_OUT / "flak_fire.wav", (_bp(spikes, 900, 5800) * 1.1 + _bp(_pulse(np.linspace(420, 120, n_fl), 0.15, 0.2), 300, 2600) * 0.5) * _env(n_fl, 0.001, 0.032) * 0.75)
    n_ch = int(SR * 0.38)
    _save(SFX_OUT / "core_hit.wav", (_sine(np.linspace(120, 36, n_ch), 0.38) * 0.75 + _lp(_pulse(220, 0.38, 0.4), 900) * 0.45) * _env(n_ch, 0.002, 0.14) * 0.75)
    n_res = int(SR * 0.14)
    _save(SFX_OUT / "resource_harvest.wav", _sine(np.linspace(440, 880, n_res), 0.14) * _env(n_res, 0.003, 0.045) * 0.45)

    n_pop = int(SR * 0.14)
    _save(SFX_OUT / "enemy_pop_acid.wav", _sine(np.linspace(260, 760, n_pop), 0.14) * _env(n_pop, 0.002, 0.035) * 0.55)
    _save(SFX_OUT / "enemy_pop.wav", _sine(np.linspace(260, 760, n_pop), 0.14) * _env(n_pop, 0.002, 0.035) * 0.55)
    _save(SFX_OUT / "enemy_pop_magma.wav", _sine(np.linspace(190, 480, n_pop), 0.14) * _env(n_pop, 0.003, 0.042) * 0.60)
    _save(SFX_OUT / "enemy_pop_void.wav", _sine(np.linspace(380, 140, n_pop), 0.14) * _env(n_pop, 0.002, 0.045) * 0.55)
    _save(SFX_OUT / "enemy_pop_crystal.wav", (_sine(np.linspace(620, 1240, n_pop), 0.14) + 0.4 * _sine(1860, 0.14)) * _env(n_pop, 0.001, 0.04) * 0.45)
    _save(SFX_OUT / "enemy_pop_spore.wav", _sine(np.linspace(220, 560, n_pop), 0.14) * _env(n_pop, 0.003, 0.04) * 0.55)

    _save(SFX_OUT / "defense_place.wav", _two_sq(180.0, 270.0, 0.05, 0.10, 1100) * 0.45)
    _save(SFX_OUT / "defense_merge.wav", _two_sq(293.66, 440.0, 0.06, 0.14, 1600) * 0.45)
    _save(SFX_OUT / "defense_sell.wav", _two_sq(440.0, 293.66, 0.05, 0.11, 1400) * 0.40)
    print("Generated full SFX library into godot/assets/audio/sfx/.")


if __name__ == "__main__":
    main()
