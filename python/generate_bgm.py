#!/usr/bin/env python3
"""
generate_bgm.py
Generates cohesive, high-quality background music loops for Hexsporia.

Default backend: Stable Audio Open 1.0 (44.1 kHz stereo diffusion for maximum acoustic fidelity)
Alternative backend: Meta's MusicGen via --backend musicgen (32 kHz autoregressive)

Features:
  - Metric-aligned equal-power crossfading that preserves natural song intros at t=0
  - Spotify Pedalboard mastering rack (35 Hz HPF + 2.5 kHz presence carve-out for SFX headroom)
  - Outputs WAV audio directly into godot/assets/audio/music/
"""

import sys
import argparse
from pathlib import Path
import numpy as np
import torch

# Import unified audio processor & exporter
try:
    from audio_processor import make_seamless_loop, process_bgm_dsp, save_audio
except ImportError:
    sys.path.append(str(Path(__file__).resolve().parent))
    from audio_processor import make_seamless_loop, process_bgm_dsp, save_audio


def generate_with_stable_audio(manifest, output_dir, device, torch_dtype):
    """Generates 44.1 kHz high-fidelity stereo BGM using Stable Audio Open 1.0."""
    try:
        from diffusers import StableAudioPipeline
    except ImportError:
        print("Error: 'diffusers' is required. Run: pip install diffusers accelerate torch")
        sys.exit(1)

    model_id = "stabilityai/stable-audio-open-1.0"
    print(f"Loading Stable Audio pipeline '{model_id}'...")
    pipe = StableAudioPipeline.from_pretrained(model_id, torch_dtype=torch_dtype).to(device)
    sample_rate = pipe.vae.sampling_rate # 44100 Hz

    negative_prompt = (
        "speech, human voice, singing, vocal, talking, distorted, low bitrate, "
        "harsh digital clipping, silence, sudden stop, awkward drop, muddy, muffled"
    )

    total = len(manifest)
    for idx, (filename, track_info) in enumerate(manifest.items(), 1):
        target_path = output_dir / filename
        prompt = track_info["prompt"]
        target_dur = track_info["target_duration"]
        crossfade = track_info.get("crossfade_sec", 2.0)
        gen_duration = target_dur + crossfade

        print(f"\n[{idx}/{total}] Generating BGM with Stable Audio: {filename} ({target_dur}s loop)")
        print(f"  Prompt: '{prompt}'")

        generator = torch.Generator(device).manual_seed(100 + idx)
        result = pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=100,
            audio_end_in_s=gen_duration,
            num_waveforms_per_prompt=1,
            generator=generator
        )

        audio_waveform = result.audios[0] # [channels, samples]
        audio_np = audio_waveform.cpu().float().numpy()

        # Seamless metric crossfade (preserves clean intro at t=0)
        print(f"  --> Applying {crossfade}s seamless equal-power crossfade (intro-preserving)...")
        audio_np = make_seamless_loop(audio_np, sample_rate, crossfade_sec=crossfade)

        # Pedalboard mastering rack (HPF 35Hz, 2.5kHz carve-out, -1.5 dBFS peak)
        print("  --> Running Pedalboard BGM mastering rack (HPF 35Hz, 2.5kHz dip, Peak -1.5 dBFS)...")
        mastered = process_bgm_dsp(audio_np, sample_rate, target_peak_dbfs=-1.5)

        actual_sec = mastered.shape[-1] / sample_rate
        print(f"  Final duration: {actual_sec:.2f}s ({sample_rate} Hz stereo)")

        save_audio(target_path, mastered, sample_rate)
        print(f"  Saved -> {target_path}")


def generate_with_musicgen(manifest, output_dir, device, torch_dtype):
    """Generates BGM using Meta's MusicGen."""
    try:
        from transformers import AutoProcessor, MusicgenForConditionalGeneration
    except ImportError:
        print("Error: 'transformers' is required. Run: pip install transformers accelerate torch")
        sys.exit(1)

    model_id = "facebook/musicgen-medium"
    print(f"Loading MusicGen model '{model_id}'...")
    processor = AutoProcessor.from_pretrained(model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(
        model_id, 
        torch_dtype=torch_dtype
    ).to(device)

    sample_rate = model.config.audio_encoder.sampling_rate # 32000 Hz

    total = len(manifest)
    for idx, (filename, track_info) in enumerate(manifest.items(), 1):
        target_path = output_dir / filename
        prompt = track_info["prompt"]
        target_dur = track_info["target_duration"]
        crossfade = track_info.get("crossfade_sec", 2.0)
        gen_duration = target_dur + crossfade

        print(f"\n[{idx}/{total}] Generating BGM with MusicGen: {filename} ({target_dur}s loop)")
        print(f"  Prompt: '{prompt}'")

        max_tokens = int(gen_duration * 50)
        inputs = processor(text=[prompt], padding=True, return_tensors="pt").to(device)

        with torch.no_grad():
            audio_values = model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=True,
                temperature=0.8,
                guidance_scale=3.8
            )

        audio_np = audio_values[0].cpu().float().numpy()

        # Seamless metric crossfade (preserves clean intro at t=0)
        print(f"  --> Applying {crossfade}s seamless equal-power crossfade (intro-preserving)...")
        audio_np = make_seamless_loop(audio_np, sample_rate, crossfade_sec=crossfade)

        # Pedalboard mastering rack
        print("  --> Running Pedalboard BGM mastering rack (HPF 35Hz, 2.5kHz dip, Peak -1.5 dBFS)...")
        mastered = process_bgm_dsp(audio_np, sample_rate, target_peak_dbfs=-1.5)

        actual_sec = mastered.shape[-1] / sample_rate
        print(f"  Final duration: {actual_sec:.2f}s ({sample_rate} Hz)")

        save_audio(target_path, mastered, sample_rate)
        print(f"  Saved -> {target_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate Hexsporia BGM tracks.")
    parser.add_argument(
        "--backend", 
        choices=["stable-audio", "musicgen"], 
        default="stable-audio",
        help="Audio generation model backend (default: stable-audio for 44.1kHz studio stereo)"
    )
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    print(f"=== Hexsporia BGM Generator ===")
    print(f"Backend:       {args.backend}")
    print(f"Target Device: {device} ({torch_dtype})")

    # Output path
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    output_dir = repo_root / "godot" / "assets" / "audio" / "music"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Saving Music to: {output_dir}")

    # Unified Hexsporia BGM Manifest (Defeat stinger moved to generate_sfx.py to prevent truncation)
    bgm_manifest = {
        "bgm_build_phase.wav": {
            "prompt": "Hypnotic strategic game loop, 80 bpm, steady rhythmic modular analog synthesizer groove, warm melodic bassline, crisp electronic percussion, ambient subterranean arpeggio, clean mix, seamless groove, stereo",
            "target_duration": 30.0,
            "crossfade_sec": 3.0,  # 1 measure at 80 BPM
        },
        "bgm_wave_combat.wav": {
            "prompt": "Driving tactical defense combat techno, 120 bpm, energetic rolling analog synth bassline, punchy kick and sharp snare, intense rhythmic synth sequence, dark futuristic cyberpunk groove, exciting tower defense action music, stereo",
            "target_duration": 30.0,
            "crossfade_sec": 2.0,  # 1 measure at 120 BPM
        },
    }

    if args.backend == "stable-audio":
        generate_with_stable_audio(bgm_manifest, output_dir, device, torch_dtype)
    else:
        generate_with_musicgen(bgm_manifest, output_dir, device, torch_dtype)

    print("\nAll BGM generation complete!")


if __name__ == "__main__":
    main()
