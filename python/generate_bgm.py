#!/usr/bin/env python3
"""
generate_bgm.py
Generates background music loops for Hexsporia using Meta's MusicGen via Hugging Face transformers.
Outputs 32 kHz WAV audio directly into godot/assets/audio/music/
"""

import sys
import torch
import torchaudio
from pathlib import Path

try:
    from transformers import AutoProcessor, MusicgenForConditionalGeneration
except ImportError:
    print("Error: 'transformers' is not installed. Please run: pip install transformers accelerate torch torchaudio")
    sys.exit(1)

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

    bgm_manifest = {
        "bgm_build_phase.wav": (
            "Chill ambient synthwave, biological pulse, slow hypnotic beat 85 bpm, subterranean organism humming, subtle rhythmic clicks, peaceful exploration, clean lo-fi electronic synth",
            30.0
        ),
        "bgm_wave_combat.wav": (
            "Driving electronic techno, aggressive modular synth bassline 125 bpm, tense cinematic percussion, bio-organic industrial drums, urgent tower defense battle, dark sci-fi synthesizer",
            30.0
        ),
        "bgm_defeat.wav": (
            "Dark droning sci-fi brass, descending tragic chord, fading bioluminescent power-down, melancholic sub bass, ambient sorrow",
            8.0
        )
    }

    total = len(bgm_manifest)
    for idx, (filename, (prompt, duration)) in enumerate(bgm_manifest.items(), 1):
        target_path = output_dir / filename
        print(f"\n[{idx}/{total}] Generating BGM: {filename} ({duration}s)")
        print(f"  Prompt: '{prompt}'")

        # MusicGen generates 50 tokens per second of EnCodec audio (50 Hz frame rate)
        max_tokens = int(duration * 50)

        inputs = processor(
            text=[prompt],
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
        audio_tensor = audio_values[0].cpu().float()

        torchaudio.save(str(target_path), audio_tensor, sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll BGM generation complete!")

if __name__ == "__main__":
    main()
