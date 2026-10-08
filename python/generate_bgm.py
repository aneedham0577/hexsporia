#!/usr/bin/env python3
"""
generate_bgm.py
Generates cohesive background music for Hexsporia using Meta's MusicGen via Hugging Face transformers.
Includes equal-power seamless loop crossfading so tracks loop indefinitely without clicks or gaps.
Outputs 32 kHz WAV audio directly into godot/assets/audio/music/
"""

import sys
import torch
import torchaudio
from pathlib import Path
import numpy as np

try:
    from transformers import AutoProcessor, MusicgenForConditionalGeneration
except ImportError:
    print("Error: 'transformers' is not installed. Please run: pip install transformers accelerate torch torchaudio soundfile")
    sys.exit(1)

# Import unified audio processor & exporter
try:
    from audio_processor import make_seamless_loop, process_bgm_dsp, save_audio
except ImportError:
    sys.path.append(str(Path(__file__).resolve().parent))
    from audio_processor import make_seamless_loop, process_bgm_dsp, save_audio


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    print(f"=== MusicGen BGM Generator ===")
    print(f"Target Device: {device} ({torch_dtype})")

    # Output path
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    output_dir = repo_root / "godot" / "assets" / "audio" / "music"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Saving Music to: {output_dir}")

    model_id = "facebook/musicgen-medium"
    print(f"Loading model '{model_id}'...")
    processor = AutoProcessor.from_pretrained(model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(
        model_id, 
        torch_dtype=torch_dtype
    ).to(device)

    sample_rate = model.config.audio_encoder.sampling_rate # 32000 Hz
    # Common theme string prepended to all BGM prompts to anchor the sonic landscape
    BGM_THEME = "Hexsporia video game soundtrack, subterranean slime-mold bio-organic soundscape, warm modular analog synth with rhythmic chitin percussion"

    # Unified Hexsporia BGM Manifest:
    # Bar-aligned loops: 80 BPM has 3.0s bars; 120 BPM has 2.0s bars.
    # Crossfading by exactly 1 bar preserves the musical meter with 0 rhythm stumble.
    bgm_manifest = {
        "bgm_build_phase.wav": {
            "prompt": "Hypnotic bio-organic ambient groove, 80 bpm, 4/4 time signature, steady metronome timing, seamless loop, continuous subterranean fungal pulse, tactile chitin clicks, deep modular synth sub-bass, subtle bioluminescent marimba arpeggio, peaceful strategic slime mold exploration, steady cyclic rhythm, unbroken loop, no intro, no outro, constant tempo, cyclic progression",
            "target_duration": 30.0,
            "crossfade_sec": 3.0,  # Exactly 1 measure at 80 BPM
            "is_loop": True,
        },
        "bgm_wave_combat.wav": {
            "prompt": "Driving bio-organic modular techno, 120 bpm, 4/4 time signature, steady metronome timing, seamless loop, continuous rolling subterranean bassline, urgent biological tribal percussion, snappy chitin percussion drums, dark pulsating bioluminescent synth, tense slime mold defense battle, unbroken hypnotic groove, no intro, no outro, constant tempo, cyclic rhythm",
            "target_duration": 30.0,
            "crossfade_sec": 2.0,  # Exactly 1 measure at 120 BPM
            "is_loop": True,
        },
        "bgm_defeat.wav": {
            "prompt": "Dramatic game over jingle, tragic descending minor melody, sad roguelite defeat stinger, somber acoustic and synth chords, poignant final musical phrase resolving into sadness, arcade game over musical cue, clean melodic resolution, no drone",
            "target_duration": 5.0,
            "crossfade_sec": 0.0,
            "is_loop": False,
        }
    }

    total = len(bgm_manifest)
    for idx, (filename, track_info) in enumerate(bgm_manifest.items(), 1):
        target_path = output_dir / filename
        prompt = track_info["prompt"]
        target_dur = track_info["target_duration"]
        is_loop = track_info["is_loop"]
        crossfade_duration = track_info.get("crossfade_sec", 0.0)

        # Generate extra duration if looping, so resulting post-crossfade length matches target_duration exactly
        gen_duration = (target_dur + crossfade_duration) if is_loop else target_dur
        full_prompt = f"{BGM_THEME}, {prompt}"

        print(f"\n[{idx}/{total}] Generating BGM: {filename} (Target: {target_dur}s, Loop: {is_loop})")
        print(f"  Prompt: '{full_prompt}'")

        # MusicGen generates 50 tokens per second of EnCodec audio (50 Hz frame rate)
        max_tokens = int(gen_duration * 50)

        inputs = processor(
            text=[full_prompt],
            padding=True,
            return_tensors="pt"
        ).to(device)

        with torch.no_grad():
            audio_values = model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=True,
                guidance_scale=3.0
            )

        # audio_values shape: [batch, channels, samples]
        audio_np = audio_values[0].cpu().float().numpy()

        # Apply seamless loop algorithm if applicable
        if is_loop:
            print(f"  Applying {crossfade_duration}s seamless equal-power crossfade loop...")
            audio_np = make_seamless_loop(audio_np, sample_rate, crossfade_sec=crossfade_duration)

        # Master track via Pedalboard (35Hz HPF, 2.5kHz carve-out, -1.5 dBFS peak)
        print("  Running Pedalboard BGM mastering rack (HPF 35Hz, 2.5kHz dip, Peak -1.5 dBFS)...")
        mastered = process_bgm_dsp(audio_np, sample_rate, target_peak_dbfs=-1.5)

        actual_sec = mastered.shape[-1] / sample_rate
        print(f"  Final duration: {actual_sec:.2f}s")

        save_audio(target_path, mastered, sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll BGM generation complete!")

if __name__ == "__main__":
    main()
