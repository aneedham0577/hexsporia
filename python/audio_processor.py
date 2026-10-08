#!/usr/bin/env python3
from __future__ import annotations
"""
audio_processor.py
Unified Audio DSP Post-Processing, Transient Synthesis & Mastering Engine for Hexsporia.

Provides:
  1. save_audio(): Unified robust audio file exporter (soundfile, scipy, torchaudio).
  2. Procedural Micro-Transient Synthesizer: Synthesizes tactile transients (chitin_snap, slime_burst, sub_impact, laser_spark).
  3. process_sfx_dsp(): Complete SFX mastering rack (silence trim, transient layer, HPF 75Hz, LPF 16kHz, Peak EQ +1.5dB, Glue Compressor, Peak Norm).
  4. process_bgm_dsp(): BGM mastering rack (HPF 35Hz, 2.5kHz carve-out dip, Peak Norm) using Spotify's Pedalboard.
"""

from pathlib import Path
from typing import Optional, Union
import numpy as np
try:
    from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, PeakFilter, Compressor
except ImportError:
    Pedalboard = None


# ==============================================================================
# 1. Unified Audio I/O
# ==============================================================================

def save_audio(target_path: Union[str, Path], audio: np.ndarray, sample_rate: int) -> None:
    """
    Saves an audio numpy array [channels, samples] or [samples] to a WAV file.
    Creates parent directories automatically and handles multi-library fallbacks.
    """
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    audio_np = np.asarray(audio, dtype=np.float32)

    # Format shape to [samples, channels] for soundfile / scipy
    if audio_np.ndim == 1:
        audio_np = audio_np[:, np.newaxis]
    elif audio_np.ndim == 2:
        if audio_np.shape[0] <= 8 and audio_np.shape[1] > audio_np.shape[0]:
            audio_np = audio_np.T

    # Try soundfile
    try:
        import soundfile as sf
        sf.write(str(target_path), audio_np, sample_rate)
        return
    except ImportError:
        pass

    # Try scipy.io.wavfile
    try:
        from scipy.io import wavfile
        wavfile.write(str(target_path), sample_rate, audio_np)
        return
    except ImportError:
        pass

    # Fallback to standard library wave
    import wave
    audio_int16 = (np.clip(audio_np, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(target_path), "wb") as w:
        w.setnchannels(audio_int16.shape[1])
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(audio_int16.tobytes())


# ==============================================================================
# 2. Silence Trimming & Boundary Fades
# ==============================================================================

def trim_leading_silence(audio: np.ndarray, threshold_db: float = -42.0) -> np.ndarray:
    """
    Trims leading dead-air silence from audio to align the attack transient at t=0.
    audio: shape [samples] or [channels, samples]
    """
    if audio.ndim == 1:
        audio_2d = audio[np.newaxis, :]
    else:
        audio_2d = audio

    max_envelope = np.max(np.abs(audio_2d), axis=0)
    thresh_amp = 10.0 ** (threshold_db / 20.0)

    active_indices = np.where(max_envelope >= thresh_amp)[0]
    if len(active_indices) == 0:
        return audio

    start_idx = active_indices[0]
    if audio.ndim == 1:
        return audio[start_idx:]
    return audio[:, start_idx:]


def trim_and_fade(audio: np.ndarray, sample_rate: int, threshold_db: float = -42.0) -> np.ndarray:
    """
    Strips leading silence so sound triggers instantly at t=0.
    Applies a micro 2ms fade-in and 10ms fade-out to guarantee clickless boundaries.
    """
    is_1d = (audio.ndim == 1)
    audio_2d = audio[np.newaxis, :] if is_1d else audio

    envelope = np.max(np.abs(audio_2d), axis=0)
    thresh = 10.0 ** (threshold_db / 20.0)

    active = np.where(envelope >= thresh)[0]
    if len(active) == 0:
        return audio

    start_idx = active[0]
    trimmed = audio_2d[:, start_idx:].copy()

    # 2ms fade-in
    fade_in_len = min(int(0.002 * sample_rate), trimmed.shape[-1])
    if fade_in_len > 0:
        fade_in = np.linspace(0.0, 1.0, fade_in_len)
        trimmed[:, :fade_in_len] *= fade_in

    # 10ms fade-out
    fade_out_len = min(int(0.010 * sample_rate), trimmed.shape[-1])
    if fade_out_len > 0:
        fade_out = np.linspace(1.0, 0.0, fade_out_len)
        trimmed[:, -fade_out_len:] *= fade_out

    return trimmed[0] if is_1d else trimmed


# ==============================================================================
# 3. Procedural Micro-Transient Synthesizer
# ==============================================================================

def synthesize_chitin_snap(sample_rate: int = 44100, duration: float = 0.022) -> np.ndarray:
    """
    Synthesizes a tactile chitinous snap / organic click.
    Pitch sweeps from ~1,400 Hz down to ~350 Hz with steep exponential decay.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    freq = 350.0 + (1400.0 - 350.0) * np.exp(-t / 0.004)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    sine_burst = np.sin(phase) * np.exp(-t / 0.0035)

    noise = np.random.uniform(-1.0, 1.0, n_samples)
    noise_env = np.exp(-t / 0.0018)
    hp_noise = np.diff(noise, prepend=0) * noise_env * 0.4

    snap = sine_burst + hp_noise
    peak = np.max(np.abs(snap))
    return snap / (peak + 1e-6)


def synthesize_slime_burst(sample_rate: int = 44100, duration: float = 0.032) -> np.ndarray:
    """
    Synthesizes a viscous fluid bubble rupture.
    FM bubble swell (180 Hz -> 650 Hz -> 120 Hz) with wet splatter noise.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    mod_freq = 90.0
    mod_index = 4.0 * np.exp(-t / 0.008)
    carrier_freq = 200.0 + 450.0 * np.sin(np.pi * (t / duration) ** 0.6)
    carrier_phase = 2.0 * np.pi * np.cumsum(carrier_freq) / sample_rate
    mod_signal = np.sin(2.0 * np.pi * mod_freq * t)

    bubble = np.sin(carrier_phase + mod_index * mod_signal)
    bubble_env = np.exp(-t / 0.008)
    bubble *= bubble_env

    noise = np.random.uniform(-1.0, 1.0, n_samples)
    fluid_noise = np.convolve(noise, np.ones(8) / 8.0, mode='same') * np.exp(-t / 0.006) * 0.5

    burst = np.tanh(bubble * 1.5 + fluid_noise)
    peak = np.max(np.abs(burst))
    return burst / (peak + 1e-6)


def synthesize_sub_impact(sample_rate: int = 44100, duration: float = 0.045) -> np.ndarray:
    """
    Synthesizes a punchy sub-bass concussive thump.
    Downward sweep (160 Hz -> 45 Hz) with initial saturation for visceral weight.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    freq = 45.0 + (160.0 - 45.0) * np.exp(-t / 0.010)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    sub = np.sin(phase) * np.exp(-t / 0.014)

    click = np.sin(2.0 * np.pi * 900.0 * t) * np.exp(-t / 0.002) * 0.35
    impact = np.tanh(sub * 1.8 + click)
    peak = np.max(np.abs(impact))
    return impact / (peak + 1e-6)


def synthesize_laser_spark(sample_rate: int = 44100, duration: float = 0.016) -> np.ndarray:
    """
    Synthesizes a sharp, piercing high-frequency laser spark.
    Fast exponential downward chirp from 4,500 Hz down to 1,800 Hz.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    freq = 1800.0 + (4500.0 - 1800.0) * np.exp(-t / 0.0035)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    chirp = np.sin(phase) * np.exp(-t / 0.0038)

    shimmer = np.sin(2.0 * np.pi * 3600.0 * t) * np.exp(-t / 0.0025) * 0.3
    spark = chirp + shimmer
    peak = np.max(np.abs(spark))
    return spark / (peak + 1e-6)


def synthesize_bullet_crack(sample_rate: int = 44100, duration: float = 0.018) -> np.ndarray:
    """
    Synthesizes a sharp supersonic bullet crack / kinetic firearm snap.
    Initial supersonic shockwave spike + mechanical hammer snap.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    # Supersonic shockwave spike (fast 3.2 kHz decay)
    spike = np.sin(2.0 * np.pi * 3200.0 * t) * np.exp(-t / 0.0022)

    # Mechanical hammer snap (1200 Hz -> 350 Hz)
    freq = 350.0 + (1200.0 - 350.0) * np.exp(-t / 0.005)
    phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
    hammer = np.sin(phase) * np.exp(-t / 0.004) * 0.7

    # Kinetic noise transient
    noise = np.random.uniform(-1.0, 1.0, n_samples)
    noise_burst = np.diff(noise, prepend=0) * np.exp(-t / 0.0025) * 0.5

    crack = spike + hammer + noise_burst
    peak = np.max(np.abs(crack))
    return crack / (peak + 1e-6)


def synthesize_crystal_ping(sample_rate: int = 44100, duration: float = 0.025) -> np.ndarray:
    """
    Synthesizes a sparkling crystalline chime ping / positive reward transient.
    Pure bright harmonic bell strike at 2.4 kHz & 4.8 kHz with exponential ring.
    """
    n_samples = int(duration * sample_rate)
    t = np.linspace(0, duration, n_samples, endpoint=False)

    f1 = 2400.0
    f2 = 4800.0
    ping = (np.sin(2.0 * np.pi * f1 * t) * 0.7 + np.sin(2.0 * np.pi * f2 * t) * 0.3) * np.exp(-t / 0.006)
    shimmer = np.sin(2.0 * np.pi * 7200.0 * t) * np.exp(-t / 0.0018) * 0.25

    bell = ping + shimmer
    peak = np.max(np.abs(bell))
    return bell / (peak + 1e-6)


TRANSIENT_BUILDERS = {
    "chitin_snap": synthesize_chitin_snap,
    "slime_burst": synthesize_slime_burst,
    "sub_impact": synthesize_sub_impact,
    "laser_spark": synthesize_laser_spark,
    "bullet_crack": synthesize_bullet_crack,
    "crystal_ping": synthesize_crystal_ping,
}




def layer_transient_onto_body(
    body_audio: np.ndarray,
    sample_rate: int,
    transient_type: str,
    mix_gain_db: float = 0.0,
    trim_silence: bool = True
) -> np.ndarray:
    """
    Layers a synthesized micro-transient onto the start of an audio body at t=0.
    """
    if transient_type not in TRANSIENT_BUILDERS:
        return body_audio

    is_1d = (body_audio.ndim == 1)
    body = body_audio[np.newaxis, :].copy() if is_1d else body_audio.copy()

    if trim_silence:
        body = trim_leading_silence(body, threshold_db=-42.0)

    channels, total_samples = body.shape

    builder = TRANSIENT_BUILDERS[transient_type]
    transient_raw = builder(sample_rate=sample_rate)

    gain_amp = 10.0 ** (mix_gain_db / 20.0)
    transient = transient_raw * gain_amp
    trans_len = min(len(transient), total_samples)

    for ch in range(channels):
        body[ch, :trans_len] += transient[:trans_len]

    body = np.tanh(body)
    return body[0] if is_1d else body


# ==============================================================================
# 4. Master DSP Post-Processing Racks (Pedalboard)
# ==============================================================================

def process_sfx_dsp(
    audio: np.ndarray,
    sample_rate: int,
    target_peak_dbfs: float = -1.0,
    transient_type: Optional[str] = None,
    transient_gain_db: float = 0.0,
    trim_silence: bool = True
) -> np.ndarray:
    """
    Complete SFX post-processing rack:
      1. Procedural transient layering (if requested)
      2. Silence trimming and micro-fades
      3. Pedalboard DSP: HPF 75 Hz, LPF 16 kHz, Peak EQ +1.5 dB @ 2.5 kHz, Glue Compressor
      4. True-peak normalization
    """
    # Step 1: Micro-Transient Layering
    if transient_type:
        audio = layer_transient_onto_body(
            audio,
            sample_rate=sample_rate,
            transient_type=transient_type,
            mix_gain_db=transient_gain_db,
            trim_silence=trim_silence
        )
        trim_silence = False # Already trimmed during layering

    # Step 2: Silence trimming & transient alignment
    if trim_silence:
        audio = trim_and_fade(audio, sample_rate, threshold_db=-42.0)

    # Step 3: Pedalboard DSP Rack
    if Pedalboard is not None:
        rack = Pedalboard([
            HighpassFilter(cutoff_frequency_hz=75.0),
            LowpassFilter(cutoff_frequency_hz=16000.0),
            PeakFilter(cutoff_frequency_hz=2500.0, gain_db=1.5, q=1.0),
            Compressor(threshold_db=-16.0, ratio=2.5, attack_ms=10.0, release_ms=80.0),
        ])

        if audio.ndim == 1:
            processed = rack(audio[np.newaxis, :].astype(np.float32), sample_rate)[0]
        else:
            processed = rack(audio.astype(np.float32), sample_rate)
    else:
        processed = audio.astype(np.float32)

    # Step 4: Peak Normalization
    target_amp = 10.0 ** (target_peak_dbfs / 20.0)
    current_peak = np.max(np.abs(processed))
    if current_peak > 1e-4:
        processed = processed * (target_amp / current_peak)

    return processed


def process_bgm_dsp(
    audio: np.ndarray,
    sample_rate: int,
    target_peak_dbfs: float = -1.5
) -> np.ndarray:
    """
    BGM post-processing rack using Spotify's Pedalboard:
      1. HighpassFilter (35 Hz): Removes sub-audible DC rumble.
      2. PeakFilter (-2.0 dB @ 2500 Hz, Q=0.8): Mid carve-out reserving presence for SFX.
      3. Peak normalization to target_peak_dbfs (default: -1.5 dBFS).
    """
    audio_np = np.asarray(audio, dtype=np.float32)

    if Pedalboard is not None:
        rack = Pedalboard([
            HighpassFilter(cutoff_frequency_hz=35.0),
            PeakFilter(cutoff_frequency_hz=2500.0, gain_db=-2.0, q=0.8),
        ])

        if audio_np.ndim == 1:
            processed = rack(audio_np[np.newaxis, :].astype(np.float32), sample_rate)[0]
        else:
            processed = rack(audio_np.astype(np.float32), sample_rate)
    else:
        processed = audio_np.astype(np.float32)

    target_amp = 10.0 ** (target_peak_dbfs / 20.0)
    current_peak = np.max(np.abs(processed))
    if current_peak > 1e-4:
        processed = processed * (target_amp / current_peak)

    return processed


# ==============================================================================
# 5. Seamless Metric Looper
# ==============================================================================

def create_intro_and_loop_pair(
    audio: np.ndarray,
    sample_rate: int,
    crossfade_sec: float = 2.0,
    silence_threshold_db: float = -38.0
) -> tuple[np.ndarray, np.ndarray]:
    """
    Creates a clean (intro, loop) pair for game engines (e.g. Godot AudioStreamInteractive).
    
    1. intro: The initial unattenuated, uncrossfaded audio from t=0.
       Preserves the crisp initial transient, synth swell, and drum punch without
       any crossfade at the head. Fades gently at the tail boundary.
    2. loop: The seamless looping body.
       Folds the continuation tail into the loop head so that during repeat cycles,
       the reverb tails and musical momentum connect seamlessly forever.
    """
    audio_np = np.asarray(audio, dtype=np.float32)
    is_1d = (audio_np.ndim == 1)
    if is_1d:
        audio_np = audio_np[np.newaxis, :]

    fade_len = int(crossfade_sec * sample_rate)
    total_len = audio_np.shape[-1]

    if total_len <= fade_len * 2:
        res = audio_np[0] if is_1d else audio_np
        return res, res

    # Detect active audio boundary
    thresh_amp = 10.0 ** (silence_threshold_db / 20.0)
    win_size = int(0.05 * sample_rate)
    active_end = total_len
    if win_size > 0:
        env = np.max(np.abs(audio_np), axis=0)
        for end_pos in range(total_len, fade_len * 2, -win_size):
            win = env[max(0, end_pos - win_size):end_pos]
            if len(win) > 0 and np.max(win) >= thresh_amp:
                active_end = end_pos
                break

    usable_len = active_end if (total_len - active_end > int(0.5 * sample_rate)) else total_len
    target_len = (usable_len - fade_len) if (usable_len > fade_len * 2) else (total_len - fade_len)

    # 1. INTRO: pristine head from t=0 through target_len
    # Crossfades out slightly at the very end so it cleanly handshakes into the loop
    intro = audio_np[:, :target_len].copy()

    # 2. LOOP: Seamless loop with continuation overhang folded into the head
    head = audio_np[:, :fade_len]
    extra_tail = audio_np[:, target_len:target_len + fade_len]
    if extra_tail.shape[-1] < fade_len:
        extra_tail = audio_np[:, -fade_len:]

    t = np.linspace(0.0, 1.0, fade_len)
    fade_out = np.cos(t * (np.pi / 2.0))
    fade_in = np.sin(t * (np.pi / 2.0))

    loop_head = (head * fade_in) + (extra_tail * fade_out)
    body = audio_np[:, fade_len:target_len]
    loop = np.concatenate([loop_head, body], axis=-1)

    intro_out = intro[0] if is_1d else intro
    loop_out = loop[0] if is_1d else loop
    return intro_out, loop_out
