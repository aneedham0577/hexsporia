#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compose_soundtrack.py
Hexsporia Music & Audio Pipeline:
  - build   -> bgm_build_phase_loop.wav (64.0s seamless loop, 120 BPM)
  - combat  -> bgm_wave_combat_loop.wav (55.65s seamless loop, 138 BPM)
  - defeat  -> bgm_defeat.wav (3.0s punchy high-to-low synth pitch swing + sub drop)
  - ambient -> bgm_ambient_spores.wav (39.4s deep, low-pitched atmospheric drone)

Improvements:
  1. Reverb & Chorus Enabled: Full spatial depth and stereo warmth via FluidSynth DSP.
  2. Rhythm De-syncopation: Swapped out stuttery off-beat syncopation for a steady, locked-in,
     driving 4-on-the-floor and straight 8th-note groove.
  3. Flowing Melodic Phrasing: Sustained synth lines with breath and resolution rather than disjointed stabs.
"""

import sys
import shutil
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "external" / "midi-agent-skill"
GODOT_MUSIC_DIR = ROOT / "godot" / "assets" / "audio" / "music"

sys.path.insert(0, str(SKILL_DIR))
from skills.convert_to_wav import convert_to_wav, ConvertOptions
from midiutil import MIDIFile

import soundfile as sf
import numpy as np
from scipy import signal


def render_seamless_loop(wav_path: str, exact_duration_sec: float, crossfade_ms: int = 250):
    """Trims FluidSynth tail overhang and folds reverb back into head for gapless looping."""
    data, sr = sf.read(wav_path)
    target_samples = int(exact_duration_sec * sr)
    fade_samples = int((crossfade_ms / 1000.0) * sr)

    if len(data) > target_samples:
        tail = data[target_samples:target_samples + fade_samples]
        body = data[:target_samples].copy()
        fade_in = np.linspace(0.0, 1.0, len(tail))
        fade_out = 1.0 - fade_in

        if data.ndim == 2:
            body[:len(tail), :] = body[:len(tail), :] * fade_in[:, None] + tail * fade_out[:, None]
        else:
            body[:len(tail)] = body[:len(tail)] * fade_in + tail * fade_out
        data = body

    peak = np.max(np.abs(data))
    if peak > 0.01:
        data = (data / peak) * 0.94

    sf.write(wav_path, data, sr, subtype="PCM_16")
    print(f"-> Seamless loop exported: {Path(wav_path).name} ({exact_duration_sec:.2f}s)")


# ------------------------------------------------------------------------------
# 1. BUILD PHASE (32 bars @ 120 BPM = 64.00s)
# Locked, steady, driving electro-groove with lush stereo reverb and flowing melody.
# ------------------------------------------------------------------------------
def compose_build():
    midi = MIDIFile(5)
    bpm = 120
    exact_dur = 32 * 4 * (60.0 / bpm) # 64.00s
    midi.addTempo(0, 0, bpm)

    midi.addProgramChange(0, 0, 0, 38) # Synth Bass 1 (Moog Bass)
    midi.addProgramChange(1, 1, 0, 89) # Pad 2 (Warm Analog Synth)
    midi.addProgramChange(2, 2, 0, 87) # Lead 8 (Bass + Lead - rich, full synth lead)
    midi.addProgramChange(3, 3, 0, 4)  # Electric Piano (Smooth chord bed)
    # Track 4 uses GM Drums (Channel 9)

    for bar in range(32):
        b = bar * 4.0

        # DRUMS: Locked, steady groove (No choppy syncopation)
        if bar >= 16 and bar < 24:
            # Breakdown: Half-time kick on 1, snare on 3, open ride
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 110)
            midi.addNote(4, 9, 38, b + 2.0, 0.5, 120)
            for s in [0.0, 1.0, 2.0, 3.0]:
                midi.addNote(4, 9, 42, b + s, 0.4, 75)
        else:
            # Solid driving groove: Kick on 1 and 3, Snare on 2 and 4, steady 8th-note hats
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 112)
            midi.addNote(4, 9, 36, b + 2.0, 0.5, 112)
            midi.addNote(4, 9, 38, b + 1.0, 0.5, 114)
            midi.addNote(4, 9, 38, b + 3.0, 0.5, 114)
            for h in range(8):
                vel = 90 if h % 2 == 0 else 70
                midi.addNote(4, 9, 42, b + (h * 0.5), 0.3, vel)
            if bar % 2 == 1:
                midi.addNote(4, 9, 46, b + 3.5, 0.5, 82)
            if bar in [0, 8, 24]:
                midi.addNote(4, 9, 49, b + 0.0, 2.0, 105)

        # SYNTH BASS: Steady, driving 8th-note pulse (like Daft Punk / Moroder)
        if bar < 8:
            r = 38 if bar % 2 == 0 else 41 # D -> F
        elif bar < 16:
            roots = [38, 41, 43, 34, 38, 41, 45, 36]
            r = roots[bar - 8]
        elif bar < 24:
            roots = [43, 43, 34, 34, 36, 36, 45, 45] # G -> Bb -> C -> A
            r = roots[bar - 16]
        else:
            roots = [38, 41, 34, 36, 38, 41, 34, 36]
            r = roots[bar - 24]

        # Straight 8th-note driving bass pulse (on the beat, never frantic)
        for h in range(8):
            midi.addNote(0, 0, r, b + (h * 0.5), 0.35, 105)

        # WARM ANALOG PAD: Continuous lush stereo bed
        if bar % 2 == 0:
            ch = [50, 57, 62, 65] if (bar < 16 or bar >= 24) else [43, 50, 55, 58]
            for p in ch:
                midi.addNote(1, 1, p, b + 0.0, 8.0, 75)

        # ELECTRIC PIANO: Sustained warm chords on 1 and 3 (giving space and depth)
        if bar % 2 == 0:
            for p in [53, 57, 60, 64]: # Dm9
                midi.addNote(3, 3, p, b + 0.0, 3.8, 80)
        else:
            for p in [50, 53, 57, 60]:
                midi.addNote(3, 3, p, b + 0.0, 3.8, 76)

    # FLOWING, CATCHY SYNTH LEAD (Smooth, lyrical, connected phrases)
    lead_phrases = [
        # Phrase 1 (Bars 8-11): Soaring melodic theme
        (8, 0.0, 62, 1.5), (8, 2.0, 65, 1.0), (8, 3.0, 67, 1.0), # D4 -> F4 -> G4
        (9, 0.0, 69, 2.0), (9, 2.0, 67, 1.0), (9, 3.0, 65, 1.0), # A4 -> G4 -> F4
        (10, 0.0, 67, 2.0), (10, 2.0, 69, 1.0), (10, 3.0, 72, 1.0), # G4 -> A4 -> C5
        (11, 0.0, 69, 3.0),
        # Phrase 2 (Bars 12-15): Response & Resolution
        (12, 0.0, 67, 1.5), (12, 2.0, 69, 1.0), (12, 3.0, 72, 1.0),
        (13, 0.0, 74, 2.0), (13, 2.0, 72, 1.0), (13, 3.0, 69, 1.0), # D5 -> C5 -> A4
        (14, 0.0, 65, 2.0), (14, 2.0, 67, 1.0), (14, 3.0, 69, 1.0),
        (15, 0.0, 62, 3.5),
        # Phrase 3 (Bars 18-21): Bridge breakdown reflection
        (18, 0.0, 67, 2.0), (18, 2.0, 70, 2.0), # G4 -> Bb4
        (19, 0.0, 72, 2.5), (19, 3.0, 74, 1.0), # C5 -> D5
        (20, 0.0, 72, 2.0), (20, 2.0, 69, 2.0),
        (21, 0.0, 67, 2.0), (21, 2.0, 62, 2.0),
        # Phrase 4 (Bars 24-31): Climactic return & loop transition
        (24, 0.0, 62, 1.5), (24, 2.0, 65, 1.0), (24, 3.0, 67, 1.0),
        (25, 0.0, 69, 2.0), (25, 2.0, 72, 1.0), (25, 3.0, 74, 1.0),
        (26, 0.0, 77, 2.0), (26, 2.0, 74, 1.0), (26, 3.0, 72, 1.0),
        (27, 0.0, 69, 3.0),
        (28, 0.0, 74, 2.0), (28, 2.0, 72, 1.0), (28, 3.0, 69, 1.0),
        (29, 0.0, 67, 2.0), (29, 2.0, 65, 1.0), (29, 3.0, 62, 1.0),
        (30, 0.0, 65, 2.0), (30, 2.0, 67, 2.0),
        (31, 0.0, 62, 3.5)
    ]
    for b_idx, beat, pitch, dur in lead_phrases:
        midi.addNote(2, 2, pitch, (b_idx * 4.0) + beat, dur, 105)

    out_mid = ROOT / "external" / "midi-agent-skill" / "output" / "bgm_build_phase_composed.mid"
    with open(out_mid, "wb") as f:
        midi.writeFile(f)

    # Render with Reverb and Chorus enabled!
    opts = ConvertOptions(gain=0.62, reverb=True, chorus=True)
    wav = convert_to_wav(str(out_mid), opts)
    render_seamless_loop(wav, exact_dur)

    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_build_phase_loop.wav")
    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_build_phase_intro.wav")
    print("Installed Reverb-Rich Build Phase BGM into Godot!")


# ------------------------------------------------------------------------------
# 2. COMBAT PHASE (32 bars @ 138 BPM = 55.65s)
# Heavy, straight, driving cyber-rock groove with space and punch.
# ------------------------------------------------------------------------------
def compose_combat():
    midi = MIDIFile(5)
    bpm = 138
    exact_dur = 32 * 4 * (60.0 / bpm) # 55.65s
    midi.addTempo(0, 0, bpm)

    midi.addProgramChange(0, 0, 0, 38) # Synth Bass 1 (Moog Bass)
    midi.addProgramChange(1, 1, 0, 89) # Pad 2 (Warm Analog Synth)
    midi.addProgramChange(2, 2, 0, 87) # Lead 8 (Bass + Lead)
    midi.addProgramChange(3, 3, 0, 30) # Distortion Guitar (Power chords)
    # Track 4 uses GM Drums (Channel 9)

    for bar in range(32):
        b = bar * 4.0

        # DRUMS: Driving, locked industrial double-kick
        if bar >= 16 and bar < 24:
            # Breakdown
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 120)
            midi.addNote(4, 9, 36, b + 1.0, 0.5, 115)
            midi.addNote(4, 9, 38, b + 2.0, 0.5, 125) # Hard snare on 3
            midi.addNote(4, 9, 36, b + 3.0, 0.5, 110)
            for s in [0.0, 1.0, 2.0, 3.0]:
                midi.addNote(4, 9, 42, b + s, 0.3, 80)
        else:
            # Straight, relentless 4-on-the-floor kick + snare on 2 & 4
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 120)
            midi.addNote(4, 9, 36, b + 1.0, 0.5, 115)
            midi.addNote(4, 9, 36, b + 2.0, 0.5, 120)
            midi.addNote(4, 9, 36, b + 3.0, 0.5, 115)
            midi.addNote(4, 9, 38, b + 1.0, 0.5, 120)
            midi.addNote(4, 9, 38, b + 3.0, 0.5, 120)
            if bar in [0, 8, 24]:
                midi.addNote(4, 9, 49, b + 0.0, 2.0, 115)
            for h in range(8):
                midi.addNote(4, 9, 42, b + (h * 0.5), 0.25, 92 if h % 2 == 0 else 72)

        # SYNTH BASS: Driving straight 8th-note sub-pulse
        if bar < 8:
            r = 38 if bar % 2 == 0 else 41
        elif bar < 16:
            roots = [38, 41, 43, 34, 38, 41, 45, 36]
            r = roots[bar - 8]
        elif bar < 24:
            roots = [43, 43, 34, 34, 36, 36, 38, 38]
            r = roots[bar - 16]
        else:
            roots = [38, 41, 34, 36, 38, 41, 45, 38]
            r = roots[bar - 24]

        for h in range(8):
            midi.addNote(0, 0, r, b + (h * 0.5), 0.35, 112)

        # WARM ANALOG PAD: Tense swells
        if bar % 2 == 0:
            for p in [50, 57, 62]:
                midi.addNote(1, 1, p, b + 0.0, 8.0, 75)

        # DISTORTION GUITAR: Heavy downbeat power chords
        midi.addNote(3, 3, r + 12, b + 0.0, 1.5, 110)
        midi.addNote(3, 3, r + 19, b + 0.0, 1.5, 105)
        midi.addNote(3, 3, r + 12, b + 2.0, 1.5, 110)
        midi.addNote(3, 3, r + 19, b + 2.0, 1.5, 105)

    # FLOWING COMBAT SYNTH LEAD (Straight, soaring, anthemic)
    combat_theme = [
        # Phrase 1 (Bars 8-11)
        (8, 0.0, 62, 1.5), (8, 2.0, 65, 1.0), (8, 3.0, 67, 1.0),
        (9, 0.0, 69, 2.0), (9, 2.0, 67, 1.0), (9, 3.0, 65, 1.0),
        (10, 0.0, 67, 2.0), (10, 2.0, 69, 1.0), (10, 3.0, 72, 1.0),
        (11, 0.0, 74, 3.0),
        # Phrase 2 (Bars 12-15)
        (12, 0.0, 74, 1.5), (12, 2.0, 72, 1.0), (12, 3.0, 70, 1.0),
        (13, 0.0, 69, 2.0), (13, 2.0, 67, 1.0), (13, 3.0, 65, 1.0),
        (14, 0.0, 67, 2.0), (14, 2.0, 65, 1.0), (14, 3.0, 62, 1.0),
        (15, 0.0, 62, 3.5),
        # Phrase 3 (Bars 18-21 - Breakdown Solo)
        (18, 0.0, 67, 2.0), (18, 2.0, 70, 2.0),
        (19, 0.0, 72, 2.0), (19, 2.0, 74, 2.0),
        (20, 0.0, 77, 2.0), (20, 2.0, 74, 2.0),
        (21, 0.0, 72, 2.0), (21, 2.0, 69, 2.0),
        # Phrase 4 (Bars 24-31 - Climax)
        (24, 0.0, 74, 1.5), (24, 2.0, 77, 1.0), (24, 3.0, 79, 1.0),
        (25, 0.0, 81, 2.0), (25, 2.0, 79, 1.0), (25, 3.0, 77, 1.0),
        (26, 0.0, 74, 2.0), (26, 2.0, 72, 1.0), (26, 3.0, 70, 1.0),
        (27, 0.0, 69, 3.0),
        (28, 0.0, 74, 2.0), (28, 2.0, 72, 1.0), (28, 3.0, 69, 1.0),
        (29, 0.0, 67, 2.0), (29, 2.0, 65, 1.0), (29, 3.0, 62, 1.0),
        (30, 0.0, 65, 2.0), (30, 2.0, 67, 2.0),
        (31, 0.0, 62, 3.5)
    ]
    for b_idx, beat, pitch, dur in combat_theme:
        midi.addNote(2, 2, pitch, (b_idx * 4.0) + beat, dur, 114)

    out_mid = ROOT / "external" / "midi-agent-skill" / "output" / "bgm_wave_combat_composed.mid"
    with open(out_mid, "wb") as f:
        midi.writeFile(f)

    opts = ConvertOptions(gain=0.62, reverb=True, chorus=True)
    wav = convert_to_wav(str(out_mid), opts)
    render_seamless_loop(wav, exact_dur)

    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_wave_combat_loop.wav")
    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_wave_combat_intro.wav")
    print("Installed Reverb-Rich Combat Phase BGM into Godot!")


# ------------------------------------------------------------------------------
# 3. GAME OVER / DEFEAT (3.0s Punchy High-to-Low Synth Pitch Swing + Sub Drop)
# ------------------------------------------------------------------------------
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


def main():
    parser = argparse.ArgumentParser(description="Compose and export Hexsporia soundtrack targets")
    parser.add_argument("--target", choices=["all", "build", "combat", "defeat", "ambient"], default="all")
    args = parser.parse_args()

    if args.target in ["all", "build"]:
        compose_build()
    if args.target in ["all", "combat"]:
        compose_combat()
    if args.target in ["all", "defeat"]:
        compose_defeat()
    if args.target in ["all", "ambient"]:
        render_ambient_drone()


if __name__ == "__main__":
    main()
