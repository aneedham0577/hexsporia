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


def _pulse(freq: float, dur: float, duty: float = 0.5) -> np.ndarray:
    n = int(SR * dur)
    phase = (float(freq) * (np.arange(n, dtype=np.float64) / SR)) % 1.0
    return np.where(phase < duty, 1.0, -1.0)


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
    print("Generated all 10 approved UI/tile/wave/defeat audio files.")


if __name__ == "__main__":
    main()
