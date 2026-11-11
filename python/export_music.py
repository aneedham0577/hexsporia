#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
export_music.py
Helper tool to convert MIDI compositions from midi-agent-skill directly into Godot music assets.

Legacy WAV exporter. The game's current Ogg soundtrack is built with
compose_soundtrack.py; this utility retains the previous WAV export workflow.

Usage:
    # Export Build Phase (default uses FluidR3_GM_GS.sf2 or GeneralUser-GS.sf2)
    python python/export_music.py --target build

    # Export Combat Phase
    python python/export_music.py --target combat

    # Export a specific MIDI file
    python python/export_music.py --midi external/midi-agent-skill/output/bgm_build_phase_composed.mid --target build

    # Choose a specific SoundFont
    python python/export_music.py --target build --soundfont GeneralUser-GS.sf2
"""

import sys
import shutil
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "external" / "midi-agent-skill"
GODOT_MUSIC_DIR = ROOT / "godot" / "assets" / "audio" / "music"
SOUNDFONTS_DIR = SKILL_DIR / "soundfonts"
OUTPUT_DIR = SKILL_DIR / "output"

sys.path.insert(0, str(SKILL_DIR))
from skills.convert_to_wav import convert_to_wav, ConvertOptions


def export_track(midi_path: Path, target_type: str, soundfont_name: str = None, gain: float = 0.6) -> None:
    if not midi_path.exists():
        print(f"Error: MIDI file not found: {midi_path}")
        sys.exit(1)

    sf_path = None
    if soundfont_name:
        candidate = SOUNDFONTS_DIR / soundfont_name
        if candidate.exists():
            sf_path = str(candidate)
        else:
            print(f"Warning: SoundFont '{soundfont_name}' not found, using default.")

    print("=" * 65)
    print(f"Rendering: {midi_path.name}")
    print(f"SoundFont: {sf_path if sf_path else 'Default (FluidR3 / GeneralUser)'}")
    print("=" * 65)

    opts = ConvertOptions(soundfont_path=sf_path, gain=gain)
    wav_path = Path(convert_to_wav(str(midi_path), opts))
    print(f"-> Generated SoundFont WAV: {wav_path.name}")

    GODOT_MUSIC_DIR.mkdir(parents=True, exist_ok=True)

    if target_type == "build":
        loop_dst = GODOT_MUSIC_DIR / "bgm_build_phase_loop.wav"
        intro_dst = GODOT_MUSIC_DIR / "bgm_build_phase_intro.wav"
    elif target_type == "combat":
        loop_dst = GODOT_MUSIC_DIR / "bgm_wave_combat_loop.wav"
        intro_dst = GODOT_MUSIC_DIR / "bgm_wave_combat_intro.wav"
    else:
        loop_dst = GODOT_MUSIC_DIR / f"bgm_{target_type}_loop.wav"
        intro_dst = GODOT_MUSIC_DIR / f"bgm_{target_type}_intro.wav"

    shutil.copy2(wav_path, loop_dst)
    shutil.copy2(wav_path, intro_dst)

    print(f"-> Successfully installed into Godot:")
    print(f"   1. {loop_dst.relative_to(ROOT)}")
    print(f"   2. {intro_dst.relative_to(ROOT)}")
    print("=" * 65)


def main():
    parser = argparse.ArgumentParser(description="Render and install MIDI tracks into Godot")
    parser.add_argument("--target", choices=["build", "combat"], default="build", help="Target game phase (build or combat)")
    parser.add_argument("--midi", type=str, default=None, help="Path to specific MIDI file (defaults to matching target composition)")
    parser.add_argument("--soundfont", type=str, default=None, help="Name of soundfont in external/midi-agent-skill/soundfonts/")
    parser.add_argument("--gain", type=float, default=0.6, help="Output audio gain (default: 0.6)")

    args = parser.parse_args()

    if args.midi:
        midi_path = Path(args.midi)
    else:
        # Default mapping
        if args.target == "build":
            midi_path = OUTPUT_DIR / "bgm_build_phase_composed.mid"
        else:
            midi_path = OUTPUT_DIR / "bgm_wave_combat_composed.mid"

    export_track(midi_path, args.target, args.soundfont, args.gain)


if __name__ == "__main__":
    main()
