"""Generate approved UI, building, wave, and warm gameplay SFX into godot/assets/audio/sfx/."""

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




def _pulse(freq: float | np.ndarray, dur: float, duty: float = 0.5) -> np.ndarray:
    n = int(SR * dur)
    phase = (float(freq) * (np.arange(n, dtype=np.float64) / SR)) % 1.0 if np.ndim(freq) == 0 else (np.cumsum(freq) / SR) % 1.0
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


def _warm_filt(x, cutoff, kind='lowpass'):
    return signal.sosfilt(signal.butter(2, cutoff, btype=kind, fs=SR, output='sos'), x)

def _warm_env(t, decay, attack=0.001):
    return np.minimum(t / attack, 1) * np.exp(-t / decay)

def _warm_osc(t, start, end=None, fall=0.04, fm=0):
    f = start if end is None else end + (start - end) * np.exp(-t / fall)
    phase = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    return np.sin(phase + fm * np.sin(phase * 1.97) * np.exp(-t / 0.045))

def _warm_gameplay(name, seed):
    rng = np.random.default_rng(seed)
    duration = 0.65 if name == 'artillery_hit' else 0.38 if name in ('core_hit', 'artillery_fire') else 0.23
    t = np.arange(int(SR * duration)) / SR
    noise = rng.normal(size=len(t))
    k = 1.0
    body = lambda a, b, d, dec, amp=1: amp * _warm_osc(t, a * k, b * k, d) * _warm_env(t, dec)
    grit = lambda lo, hi, dec, amp=1: amp * _warm_filt(noise, [lo, hi], 'bandpass') * _warm_env(t, dec)
    if name == 'turret_fire':
        x = body(310, 115, 0.012, 0.028, 0.65) + grit(1300, 4200, 0.008, 0.35)
    elif name == 'artillery_fire':
        x = body(180, 48, 0.028, 0.085, 0.8) + grit(180, 1800, 0.035, 0.7)
        x += grit(1600, 4500, 0.005, 0.2)
    elif name == 'artillery_hit':
        x = body(130, 39, 0.05, 0.15, 0.8) + grit(100, 2200, 0.105, 0.85) + grit(2300, 6500, 0.016, 0.3)
        for delay, amp in [(0.055, 0.18), (0.105, 0.12), (0.17, 0.07)]:
            u = np.maximum(0, t - delay)
            x += (t >= delay) * _warm_filt(noise, 1800) * _warm_env(u, 0.024) * amp
    elif name == 'pylon_fire':
        f = 380 * k + 1050 * k * np.exp(-t / 0.035)
        phase = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(phase + (0.7 + 0 * 0.35) * np.sin(phase * 2) * np.exp(-t / 0.04)) * 0.65 + 0.15 * np.sin(phase * 1.5)) * _warm_env(t, 0.043)
        x += grit(2200, 5200, 0.006, 0.12)
    elif name in ('tesla_fire', 'tesla_chain'):
        chain = name == 'tesla_chain'
        x = np.zeros_like(t)
        for delay, amp in [(0, 1), (0.012, 0.55), (0.029, 0.28)]:
            u = np.maximum(0, t - delay)
            hz = (1050 if chain else 760) * k
            x += (t >= delay) * amp * (_warm_osc(u, hz, hz * 0.4, 0.012, fm=2.6) * 0.32 + _warm_filt(noise, [1700, 6500], 'bandpass') * 0.55) * _warm_env(u, 0.009 if chain else 0.014)
        x += body(200, 90, 0.018, 0.025, 0.18 if chain else 0.3)
    elif name == 'flak_fire':
        x = body(260, 85, 0.018, 0.032, 0.55) + grit(600, 5200, 0.016, 0.65)
        for delay in [0.009, 0.021]:
            u = np.maximum(0, t - delay)
            x += (t >= delay) * _warm_osc(u, 700 * k, 240 * k, 0.006) * _warm_env(u, 0.007) * 0.2
    elif name == 'core_hit':
        x = body(155, 52, 0.04, 0.12, 0.65) + body(247, 172, 0.08, 0.085, 0.27) + grit(220, 1200, 0.025, 0.25)
        x += _warm_osc(t, 92 * k, fm=1.2) * _warm_env(t, 0.11) * 0.2
    elif name == 'resource_harvest':
        x = np.zeros_like(t)
        for delay, hz, amp in [(0, 330, 0.42), (0.037, 495, 0.32), (0.075, 660, 0.28)]:
            u = np.maximum(0, t - delay)
            x += (t >= delay) * _warm_osc(u, hz * k, fm=0.55 + 0 * 0.25) * _warm_env(u, 0.034) * amp
        x += grit(800, 2200, 0.005, 0.08)
    else:
        material = name.removeprefix('enemy_pop_') if name != 'enemy_pop' else 'acid'
        hz = {'acid': 620, 'magma': 240, 'void': 190, 'crystal': 1250, 'spore': 440}[material]
        x = body(hz, hz * 0.28, 0.018, 0.035, 0.55)
        if material == 'acid':
            x += _warm_osc(t, 820 * k, 180 * k, 0.025, fm=1.6) * _warm_env(t, 0.026) * 0.23 + grit(900, 3400, 0.018, 0.18)
        elif material == 'magma':
            x += body(110, 45, 0.025, 0.065, 0.4) + grit(150, 1400, 0.026, 0.3)
        elif material == 'void':
            x += _warm_osc(t, 280 * k, 65 * k, 0.03, fm=2) * _warm_env(t, 0.05) * 0.32
        elif material == 'crystal':
            x = 0.3 * _warm_osc(t, hz * k) * _warm_env(t, 0.045) + 0.2 * _warm_osc(t, hz * k * 1.487) * _warm_env(t, 0.03) + grit(2500, 7200, 0.006, 0.22)
        elif material == 'spore':
            x += grit(400, 2400, 0.026, 0.28) + body(760, 350, 0.009, 0.019, 0.2)
    x -= np.mean(x)
    x *= np.minimum(t / 0.0007, 1) * np.minimum((duration - t) / 0.012, 1)
    peak = np.max(np.abs(x))
    x *= min(1, 0.82 / max(peak, 1e-12))
    return x



def _interaction_sfx(name: str, seed: int) -> np.ndarray:
    """Warm feedback layers; preserve quieter impacts beneath weapon shots."""
    rng = np.random.default_rng(seed)
    duration = {"board_expand": .48, "core_warning": .46, "defense_max_tier": .30,
                "tutorial_complete": .36, "fission_split": .24}.get(name, .16)
    t = np.arange(int(SR * duration)) / SR
    noise = rng.normal(size=t.size)
    def tone(start, end, decay, amp=1.0):
        return amp * _warm_osc(t, start, end, .018) * _warm_env(t, decay)
    def grit(lo, hi, decay, amp):
        return amp * _warm_filt(noise, [lo, hi], 'bandpass') * _warm_env(t, decay)
    if name == 'bullet_hit':
        x = tone(420, 170, .014, .23) + grit(900, 3300, .009, .18)
    elif name == 'resource_hit':
        x = tone(310, 180, .022, .24) + grit(400, 1500, .008, .10)
    elif name == 'flak_land':
        x = tone(1250, 740, .012, .22) + tone(1800, 1400, .007, .10)
    elif name == 'flak_trigger':
        x = tone(320, 95, .025, .38) + grit(650, 3800, .016, .38)
    elif name == 'mod_arc':
        x = _warm_osc(t, 680, 230, .018, fm=2) * _warm_env(t, .018) * .22
    elif name == 'mod_pierce':
        x = tone(950, 420, .018, .17) + grit(1600, 4200, .009, .10)
    elif name == 'mod_explosive':
        x = tone(160, 55, .035, .28) + grit(150, 1100, .025, .18)
    elif name == 'mod_corrosive':
        x = _warm_osc(t, 510, 160, .025, fm=1.4) * _warm_env(t, .028) * .20 + grit(700, 2200, .018, .12)
    elif name == 'void_arrive':
        x = _warm_osc(t, 330, 120, .03, fm=1.8) * _warm_env(t, .038) * .28
    elif name == 'fission_split':
        x = tone(520, 170, .026, .34)
        u = np.maximum(t - .045, 0)
        x += (t >= .045) * _warm_osc(u, 710, 230, .018, fm=.7) * _warm_env(u, .03) * .32
    elif name == 'board_expand':
        x = grit(250, 1900, .13, .30) * np.minimum(t / .035, 1)
        x += _warm_osc(t, 165, 330, .10, fm=.4) * _warm_env(t, .15, .025) * .20
    else:
        notes = {'core_warning': [(0, 165), (.16, 130.81)],
                 'defense_max_tier': [(0, 293.66), (.055, 440), (.11, 587.33)],
                 'tutorial_complete': [(0, 330), (.07, 440), (.14, 660)]}[name]
        x = np.zeros_like(t)
        for delay, freq in notes:
            u = np.maximum(t - delay, 0)
            x += (t >= delay) * _warm_osc(u, freq, fm=.35) * _warm_env(u, .065, .003) * .36
    x -= np.mean(x)
    x *= np.minimum(t / .0007, 1) * np.minimum((duration - t) / .012, 1)
    return x * min(1, .82 / max(float(np.max(np.abs(x))), 1e-12))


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

    # Approved warm gameplay set. Stable order preserves the audition seeds.
    gameplay_names = ('turret_fire', 'artillery_fire', 'artillery_hit', 'pylon_fire', 'tesla_fire', 'tesla_chain', 'flak_fire', 'core_hit', 'resource_harvest', 'enemy_pop', 'enemy_pop_acid', 'enemy_pop_magma', 'enemy_pop_void', 'enemy_pop_crystal', 'enemy_pop_spore')
    for index, name in enumerate(gameplay_names):
        sf.write(SFX_OUT / f"{name}.wav", _warm_gameplay(name, 2300 + index), SR, subtype="PCM_16")

    _save(SFX_OUT / "defense_place.wav", _two_sq(180.0, 270.0, 0.05, 0.10, 1100) * 0.45)
    _save(SFX_OUT / "defense_merge.wav", _two_sq(293.66, 440.0, 0.06, 0.14, 1600) * 0.45)
    _save(SFX_OUT / "defense_sell.wav", _two_sq(440.0, 293.66, 0.05, 0.11, 1400) * 0.40)
    interactions = ("bullet_hit", "resource_hit", "flak_land", "flak_trigger", "mod_arc", "mod_pierce",
                    "mod_explosive", "mod_corrosive", "void_arrive", "fission_split", "board_expand",
                    "core_warning", "defense_max_tier", "tutorial_complete")
    for index, name in enumerate(interactions):
        sf.write(SFX_OUT / f"{name}.wav", _interaction_sfx(name, 4300 + index), SR, subtype="PCM_16")
    print("Generated full SFX library into godot/assets/audio/sfx/.")


if __name__ == "__main__":
    main()
