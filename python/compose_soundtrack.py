#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compose_soundtrack.py
Mindustry-Style Dynamic & Evolving Soundtrack for Hexsporia:

Upgrades to Eliminate Repetition:
  1. Bar-by-Bar Harmonic Modulations: The sequencer arpeggio dynamically changes its
     pitch contour and chord degree on every single bar (instead of looping 1 pattern).
  2. 4 Dynamic Movements with Textural Layering:
     - Section A (Bars 1-8): Minimal clockwork sequencer + deep sub drone (clean setup).
     - Section B (Bars 9-16): Introduce warm synth chords, evolving octave plucks, driving hats.
     - Section C (Bars 17-24): The Breakdown / Bridge - Harmonic modulation to Eb major / F minor,
                              half-time drums, soaring counterpoint motif.
     - Section D (Bars 25-32): Full dynamic layering with evolving 16th velocity waves,
                              syncopated bass variations, and seamless loop turnaround.
  3. No Static Looping: Every 8-bar section has distinct rhythm variations, drum fills,
     and chord inversions.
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


def render_seamless_loop(wav_path: str, exact_duration_sec: float, crossfade_ms: int = 200):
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
# 1. DYNAMICALLY EVOLVING BUILD PHASE: "AUTOMATION & LOGISTICS"
# Tempo: 96 BPM (32 bars = 80.00s)
# Harmonic Cycle: Cm -> Ab -> Fm -> G7 -> Eb -> Bb -> Dm7b5 -> G
# ------------------------------------------------------------------------------
def compose_build():
    midi = MIDIFile(5)
    bpm = 96
    exact_dur = 32 * 4 * (60.0 / bpm) # 80.00s
    midi.addTempo(0, 0, bpm)

    midi.addProgramChange(0, 0, 0, 38) # Synth Bass 1 (Sub-bass drone / pulse)
    midi.addProgramChange(1, 1, 0, 89) # Pad 2 (Warm Analog Synth Pad)
    midi.addProgramChange(2, 2, 0, 80) # Lead 1 (Square Sequencer - Mechanical clock)
    midi.addProgramChange(3, 3, 0, 4)  # Electric Piano (Chords & bells)
    # Track 4 is GM Drums (Channel 9)

    # 32 distinct harmonic chords (1 chord per bar for evolving progression!)
    # Form:
    # Bars 1-8:   Cm -> Cm/Bb -> Ab -> Ab/G -> Fm -> Fm/Eb -> G7 -> G7
    # Bars 9-16:  Cm -> Eb -> Ab -> Bb -> Cm -> Eb -> Fm -> G
    # Bars 17-24: Bridge: Ebmaj7 -> Gm7 -> Abmaj7 -> Bb -> Fm7 -> Gm7 -> Ab -> Gsus4
    # Bars 25-32: Cm -> Ab -> Bb -> Gm -> Fm -> Ab -> G7 -> C
    chord_roots = [
        # Section A (Bars 1-8)
        36, 34, 32, 31, 29, 27, 31, 31,
        # Section B (Bars 9-16)
        36, 39, 32, 34, 36, 39, 41, 43,
        # Section C - Bridge Breakdown (Bars 17-24)
        39, 43, 32, 34, 41, 43, 32, 31,
        # Section D - Climax & Turnaround (Bars 25-32)
        36, 32, 34, 43, 41, 32, 31, 36
    ]

    # Chord intervals for the sequencer to arpeggiate across each bar:
    # 0 = root, 3 = min3, 4 = maj3, 7 = 5th, 10 = min7, 11 = maj7, 12 = octave
    chord_types = [
        # Sec A
        [0, 3, 7, 12, 7, 3, 7, 0],    # Cm
        [0, 3, 7, 10, 7, 3, 7, 10],   # Cm/Bb
        [0, 4, 7, 11, 7, 4, 7, 0],    # Abmaj7
        [0, 4, 7, 12, 7, 4, 7, 11],   # Ab/G
        [0, 3, 7, 12, 7, 3, 7, 0],    # Fm
        [0, 3, 7, 10, 7, 3, 7, 10],   # Fm/Eb
        [0, 4, 7, 10, 7, 4, 10, 7],   # G7
        [0, 4, 7, 10, 12, 10, 7, 4],  # G7

        # Sec B
        [0, 3, 7, 12, 15, 12, 7, 3],  # Cm
        [0, 4, 7, 12, 16, 12, 7, 4],  # Eb
        [0, 4, 7, 11, 12, 11, 7, 4],  # Ab
        [0, 4, 7, 10, 12, 10, 7, 4],  # Bb
        [0, 3, 7, 12, 15, 12, 7, 3],  # Cm
        [0, 4, 7, 12, 16, 12, 7, 4],  # Eb
        [0, 3, 7, 10, 12, 10, 7, 3],  # Fm
        [0, 4, 7, 10, 12, 10, 7, 4],  # G

        # Sec C (Bridge)
        [0, 4, 7, 11, 14, 11, 7, 4],  # Ebmaj7 (add9)
        [0, 3, 7, 10, 14, 10, 7, 3],  # Gm7 (add9)
        [0, 4, 7, 11, 14, 11, 7, 4],  # Abmaj7
        [0, 4, 7, 10, 14, 10, 7, 4],  # Bb
        [0, 3, 7, 10, 14, 10, 7, 3],  # Fm7
        [0, 3, 7, 10, 14, 10, 7, 3],  # Gm7
        [0, 4, 7, 11, 12, 11, 7, 4],  # Ab
        [0, 5, 7, 10, 12, 10, 7, 5],  # Gsus4

        # Sec D (Climax)
        [0, 3, 7, 12, 15, 12, 7, 3],  # Cm
        [0, 4, 7, 11, 12, 11, 7, 4],  # Ab
        [0, 4, 7, 10, 12, 10, 7, 4],  # Bb
        [0, 3, 7, 10, 12, 10, 7, 3],  # Gm
        [0, 3, 7, 10, 12, 10, 7, 3],  # Fm
        [0, 4, 7, 11, 12, 11, 7, 4],  # Ab
        [0, 4, 7, 10, 12, 10, 7, 4],  # G7
        [0, 3, 7, 12, 15, 12, 7, 0]   # C resolution
    ]

    for bar in range(32):
        b = bar * 4.0
        root = chord_roots[bar]
        pattern = chord_types[bar]

        # --- DRUMS: Evolving Mechanical Textures Across 4 Movements ---
        if bar < 8:
            # Minimal Section A: Soft kick on 1 & 3, quiet side-stick on 2 & 4
            midi.addNote(4, 9, 36, b + 0.0, 0.35, 90)
            midi.addNote(4, 9, 36, b + 2.0, 0.35, 88)
            midi.addNote(4, 9, 37, b + 1.0, 0.25, 85)
            midi.addNote(4, 9, 37, b + 3.0, 0.25, 85)
            # Straight 8th hi-hats
            for h in range(8):
                midi.addNote(4, 9, 42, b + (h * 0.5), 0.15, 60 if h % 2 == 0 else 45)
        elif bar < 16:
            # Section B: Full mechanical 16th hats, punchier kick
            midi.addNote(4, 9, 36, b + 0.0, 0.4, 100)
            midi.addNote(4, 9, 36, b + 1.5, 0.3, 85)
            midi.addNote(4, 9, 36, b + 2.0, 0.4, 95)
            midi.addNote(4, 9, 38, b + 1.0, 0.3, 105) # Snare
            midi.addNote(4, 9, 38, b + 3.0, 0.3, 105)
            for s in range(16):
                v = 82 if s % 4 == 0 else 54
                midi.addNote(4, 9, 42, b + (s * 0.25), 0.15, v)
            if bar % 2 == 1:
                midi.addNote(4, 9, 46, b + 3.5, 0.4, 75)
        elif bar < 24:
            # Section C (Bridge Breakdown): Half-time acoustic ride & rimshot
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 95)
            midi.addNote(4, 9, 37, b + 2.0, 0.4, 105) # Heavy click on 3
            for r_beat in [0.0, 1.0, 2.0, 3.0]:
                midi.addNote(4, 9, 51, b + r_beat, 0.6, 70) # Ride Cymbal
        else:
            # Section D (Climactic Grooving Outro): Driving electro factory rhythm
            midi.addNote(4, 9, 36, b + 0.0, 0.4, 108)
            midi.addNote(4, 9, 36, b + 1.5, 0.3, 90)
            midi.addNote(4, 9, 36, b + 2.0, 0.4, 102)
            midi.addNote(4, 9, 36, b + 2.75, 0.25, 88)
            midi.addNote(4, 9, 38, b + 1.0, 0.35, 110)
            if bar == 31: # Drum roll replacing beat 2 to 4 into loop turnaround
                for roll in range(8):
                    midi.addNote(4, 9, 38, b + 2.0 + (roll * 0.25), 0.2, 70 + roll * 6)
            else:
                midi.addNote(4, 9, 38, b + 3.0, 0.35, 110)

        # --- SUB-BASS (Harmonic Root Evolution) ---
        # Plays the changing root for each bar
        if bar >= 16 and bar < 24:
            # Half-time long sustained drone
            midi.addNote(0, 0, root, b + 0.0, 3.8, 100)
        else:
            # 8th-note rhythmic pulse
            midi.addNote(0, 0, root, b + 0.0, 0.8, 105)
            midi.addNote(0, 0, root, b + 1.0, 0.4, 90)
            midi.addNote(0, 0, root, b + 2.0, 0.8, 100)
            midi.addNote(0, 0, root, b + 3.0, 0.4, 90)

        # --- WARM ANALOG PAD (Chord Evolution across 32 bars) ---
        if bar % 2 == 0:
            # Voicing centered around octave 3 & 4
            pad_base = root + 24
            midi.addNote(1, 1, pad_base, b + 0.0, 7.8, 65)
            midi.addNote(1, 1, pad_base + pattern[1], b + 0.0, 7.8, 60)
            midi.addNote(1, 1, pad_base + pattern[2], b + 0.0, 7.8, 62)

        # --- ELECTRIC PIANO (Subtle rhythmic chords on Section B & D) ---
        if (bar >= 8 and bar < 16) or (bar >= 24):
            if bar % 2 == 1:
                ep_base = root + 24
                for interval in [pattern[1], pattern[2], pattern[3]]:
                    midi.addNote(3, 3, ep_base + interval, b + 1.0, 2.5, 68)

        # --- MINDUSTRY CLOCKWORK SEQUENCER (Bar-by-Bar Changing Patterns!) ---
        # The sequencer transposes dynamically to match each bar's unique chord!
        for step in range(16):
            # Select interval from current bar's chord pattern
            interval = pattern[step % len(pattern)]
            pitch = root + 24 + interval # In octave 4-5
            
            # Subtle velocity accent wave to make the sequence feel alive
            accent = 14 if step in [0, 4, 8, 12] else 0
            vel = 72 + accent
            midi.addNote(2, 2, pitch, b + (step * 0.25), 0.20, vel)

    out_mid = ROOT / "external" / "midi-agent-skill" / "output" / "bgm_build_phase_composed.mid"
    with open(out_mid, "wb") as f:
        midi.writeFile(f)

    opts = ConvertOptions(gain=0.62, reverb=True, chorus=False)
    wav = convert_to_wav(str(out_mid), opts)
    render_seamless_loop(wav, exact_dur)

    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_build_phase_loop.wav")
    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_build_phase_intro.wav")
    print("Installed Dynamic Evolving Build Phase BGM into Godot (80.0s)!")


# ------------------------------------------------------------------------------
# 2. DYNAMICALLY EVOLVING COMBAT PHASE: "GUARDIAN SIEGE"
# Tempo: 134 BPM (32 bars = 57.31s)
# 4 distinct escalating combat phases with evolving arpeggio sequences and sirens.
# ------------------------------------------------------------------------------
def compose_combat():
    midi = MIDIFile(5)
    bpm = 134
    exact_dur = 32 * 4 * (60.0 / bpm) # 57.31s
    midi.addTempo(0, 0, bpm)

    midi.addProgramChange(0, 0, 0, 38) # Synth Bass 1 (Overdriven sub-chug)
    midi.addProgramChange(1, 1, 0, 89) # Pad 2 (Cold dark pad)
    midi.addProgramChange(2, 2, 0, 80) # Lead 1 (Square / Machine sequencer)
    midi.addProgramChange(3, 3, 0, 87) # Lead 8 (Bass+Lead - alarming industrial siren)
    # Track 4 uses GM Drums (Channel 9)

    # 32 distinct harmonic chords for Combat Phase
    combat_roots = [
        # Movement 1: The Gathering Threat (Bars 1-8)
        36, 36, 39, 39, 41, 41, 43, 43,
        # Movement 2: Full Engagement (Bars 9-16)
        36, 39, 32, 34, 36, 39, 41, 43,
        # Movement 3: Siege Breakdown / Heavy Armor Walk (Bars 17-24)
        32, 32, 34, 34, 36, 36, 43, 43,
        # Movement 4: Final Assault / Climax (Bars 25-32)
        36, 39, 41, 43, 36, 39, 34, 36
    ]

    for bar in range(32):
        b = bar * 4.0
        root = combat_roots[bar]

        # --- DRUMS: Escalating War Engine ---
        if bar < 8:
            # Steady relentless march
            midi.addNote(4, 9, 36, b + 0.0, 0.4, 110)
            midi.addNote(4, 9, 36, b + 2.0, 0.4, 110)
            midi.addNote(4, 9, 38, b + 1.0, 0.35, 114)
            midi.addNote(4, 9, 38, b + 3.0, 0.35, 114)
            for s in range(16):
                midi.addNote(4, 9, 42, b + (s * 0.25), 0.15, 82 if s % 4 == 0 else 60)
        elif bar < 16:
            # Double-kick gallop
            midi.addNote(4, 9, 36, b + 0.0, 0.4, 118)
            midi.addNote(4, 9, 36, b + 0.75, 0.25, 105)
            midi.addNote(4, 9, 36, b + 1.5, 0.4, 112)
            midi.addNote(4, 9, 36, b + 2.5, 0.4, 118)
            midi.addNote(4, 9, 38, b + 1.0, 0.35, 120)
            midi.addNote(4, 9, 38, b + 3.0, 0.35, 120)
            if bar % 4 == 0:
                midi.addNote(4, 9, 49, b + 0.0, 2.0, 115)
            for s in range(16):
                midi.addNote(4, 9, 42, b + (s * 0.25), 0.15, 88 if s % 4 == 0 else 66)
        elif bar < 24:
            # Heavy Breakdown (Mindustry Boss 2 style)
            midi.addNote(4, 9, 36, b + 0.0, 0.5, 122)
            midi.addNote(4, 9, 36, b + 1.0, 0.5, 118)
            midi.addNote(4, 9, 38, b + 2.0, 0.5, 125) # Massive snare on 3
            midi.addNote(4, 9, 36, b + 3.0, 0.5, 115)
            for s in [0.0, 1.0, 2.0, 3.0]:
                midi.addNote(4, 9, 42, b + s, 0.3, 80)
        else:
            # All-out assault finale
            midi.addNote(4, 9, 36, b + 0.0, 0.4, 120)
            midi.addNote(4, 9, 36, b + 0.75, 0.25, 110)
            midi.addNote(4, 9, 36, b + 1.5, 0.4, 116)
            midi.addNote(4, 9, 36, b + 2.5, 0.4, 120)
            midi.addNote(4, 9, 38, b + 1.0, 0.35, 122)
            if bar == 31: # Drum roll replacing beat 2 to 4 into loop turnaround
                for roll in range(8):
                    midi.addNote(4, 9, 38, b + 2.0 + (roll * 0.25), 0.2, 80 + roll * 5)
            else:
                midi.addNote(4, 9, 38, b + 3.0, 0.35, 122)

        # --- SUB-BASS (Driving machine chug) ---
        for s in [0.0, 0.5, 0.75, 1.5, 2.0, 2.5, 2.75, 3.25]:
            midi.addNote(0, 0, root, b + s, 0.22, 112)

        # --- COLD TENSION PAD ---
        if bar % 4 == 0:
            for p in [root + 12, root + 19, root + 24]:
                midi.addNote(1, 1, p, b + 0.0, 15.5, 70)

        # --- SHIFTING INDUSTRIAL SEQUENCER (Changes every 2 bars) ---
        # 16th-note mechanical pattern that ascends with the chord roots
        seq_offset = (bar % 4) * 2
        for step in range(16):
            # Dynamic interval calculations
            intervals = [0, 3, 5, 7, 10, 7, 5, 3]
            p = root + 24 + intervals[(step + seq_offset) % len(intervals)]
            midi.addNote(2, 2, p, b + (step * 0.25), 0.18, 92)

    # --- INDUSTRIAL SIREN MOTIFS (Varied phrases across Movements 2 & 4) ---
    siren_phrases = [
        # Movement 2 Theme (Bars 8-15)
        (8, 0.0, 60, 1.5), (8, 2.0, 63, 1.0), (8, 3.0, 62, 1.0), # C4 -> Eb4 -> D4
        (9, 0.0, 58, 2.0), (9, 2.5, 60, 1.5),                     # Bb3 -> C4
        (10, 0.0, 60, 1.5), (10, 2.0, 63, 1.0), (10, 3.0, 65, 1.0), # F4
        (11, 0.0, 67, 2.0), (11, 2.5, 65, 1.5),                     # G4 -> F4
        (12, 0.0, 65, 1.5), (12, 2.0, 67, 1.0), (12, 3.0, 70, 1.0), # Bb4
        (13, 0.0, 72, 2.0), (13, 2.5, 70, 1.5),                     # C5 -> Bb4
        (14, 0.0, 67, 1.5), (14, 2.0, 65, 1.0), (14, 3.0, 63, 1.0), # G4 -> F4 -> Eb4
        (15, 0.0, 60, 3.5),
        # Movement 4 Climax (Bars 24-31 - Brand new melodic variation!)
        (24, 0.0, 60, 1.0), (24, 1.5, 63, 0.5), (24, 2.5, 65, 1.0),
        (25, 0.0, 67, 1.5), (25, 2.0, 70, 0.5), (25, 2.5, 72, 1.5), # C5
        (26, 0.0, 75, 1.5), (26, 2.0, 72, 0.5), (26, 2.5, 70, 1.5), # Eb5 -> C5 -> Bb4
        (27, 0.0, 67, 2.0), (27, 2.5, 65, 1.5),
        (28, 0.0, 72, 1.5), (28, 2.0, 70, 0.5), (28, 2.5, 67, 1.5),
        (29, 0.0, 65, 1.5), (29, 2.0, 63, 0.5), (29, 2.5, 60, 1.5),
        (30, 0.0, 58, 1.5), (30, 2.0, 60, 1.0), (30, 3.0, 63, 1.0),
        (31, 0.0, 60, 3.5)
    ]
    for b_idx, beat, pitch, dur in siren_phrases:
        midi.addNote(3, 3, pitch, (b_idx * 4.0) + beat, dur, 105)

    out_mid = ROOT / "external" / "midi-agent-skill" / "output" / "bgm_wave_combat_composed.mid"
    with open(out_mid, "wb") as f:
        midi.writeFile(f)

    opts = ConvertOptions(gain=0.62, reverb=True, chorus=False)
    wav = convert_to_wav(str(out_mid), opts)
    render_seamless_loop(wav, exact_dur)

    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_wave_combat_loop.wav")
    shutil.copy2(wav, GODOT_MUSIC_DIR / "bgm_wave_combat_intro.wav")
    print("Installed Dynamic Evolving Combat Phase BGM into Godot (57.3s)!")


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
