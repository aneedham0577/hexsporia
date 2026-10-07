#!/usr/bin/env python3
"""
generate_sfx.py
Generates sound effects for Hexsporia using Stability AI's Stable Audio Open 1.0 via diffusers.
Outputs 44.1 kHz stereo audio directly into godot/assets/audio/sfx/
"""

import sys
import torch
import torchaudio
from pathlib import Path

try:
    from diffusers import StableAudioPipeline
except ImportError:
    print("Error: 'diffusers' is not installed. Please run: pip install diffusers accelerate transformers torch torchaudio")
    sys.exit(1)

def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    print(f"=== Stable Audio Open SFX Generator ===")
    print(f"Target Device: {device} ({torch_dtype})")

    # Output path
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    output_dir = repo_root / "godot" / "assets" / "audio" / "sfx"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"Saving SFX to: {output_dir}")

    # Load Pipeline
    model_id = "stabilityai/stable-audio-open-1.0"
    print(f"Loading pipeline from '{model_id}'...")
    pipe = StableAudioPipeline.from_pretrained(model_id, torch_dtype=torch_dtype)
    pipe = pipe.to(device)

    # Manifest of sound effects to generate
    # Format: filename: (prompt, duration_seconds)
    sfx_manifest = {
        # 1. Weapons & Combat
        "sfx_turret_fire.wav": (
            "Short punchy suppressed kinetic railgun shot, snappy mechanical click, clean sci-fi rifle bullet release, transient punch",
            1.0
        ),
        "sfx_artillery_launch.wav": (
            "Heavy pneumatic mortar thump, subterranean cannon launch, deep muffled bass thud, blast valve release",
            1.5
        ),
        "sfx_artillery_impact.wav": (
            "Massive subterranean shockwave explosion, heavy bass rumble, concussive visceral blast, debris scattering",
            2.0
        ),
        "sfx_pylon_beam.wav": (
            "High-energy electric arc hum, sharp plasma zap, crackling Tesla coil pulse, resonant beam discharge",
            1.2
        ),

        # 2. Slime Bio-Audio & Impacts
        "sfx_slime_pop_acid.wav": (
            "Squishy slime burst, wet liquid splatter, fizzing acid pop, bubbly chemical release, bio pop",
            1.0
        ),
        "sfx_slime_pop_magma.wav": (
            "Sizzling molten pop, hot rock fissure cracking, boiling heavy lava burst, steaming volcanic squelch",
            1.2
        ),
        "sfx_slime_pop_void.wav": (
            "Hollow ethereal implosion, glass-like resonant shatter, spatial phase dispersion, cosmic chime dissolving",
            1.0
        ),
        "sfx_core_hit.wav": (
            "Heavy biological core distress thud, resonant alarm chime, visceral biomechanical heart damage thump",
            1.5
        ),

        # 3. UI, Building & Economy
        "sfx_defense_place.wav": (
            "Snappy futuristic mechanical deployment, magnetic clamp lock, pneumatic latch click, clean tech click",
            0.8
        ),
        "sfx_defense_sell.wav": (
            "Reverse pneumatic deconstruct, mechanical unlock whirr, energy reclamation chime, clean sci-fi click",
            0.8
        ),
        "sfx_wave_start.wav": (
            "Low resonant war gong, ominous subterranean horn, wave warning surge, dark electronic alert",
            2.5
        ),
        "sfx_wave_clear.wav": (
            "Lush melodic ascending synth chime, bioluminescent revitalization pulse, positive victory sweep",
            2.0
        ),
        "sfx_error_deny.wav": (
            "Dull metallic error thud, low negative buzz, locked mechanical refusal click",
            0.5
        ),
    }

    negative_prompt = "low quality, noisy, distorted, speech, human voice, talking, vocal, watermark, clipping"

    total = len(sfx_manifest)
    for idx, (filename, (prompt, duration)) in enumerate(sfx_manifest.items(), 1):
        target_path = output_dir / filename
        print(f"\n[{idx}/{total}] Generating: {filename} ({duration}s)")
        print(f"  Prompt: '{prompt}'")

        # Stable Audio Open generates fixed steps
        generator = torch.Generator(device).manual_seed(42 + idx)
        result = pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=100,
            audio_end_in_s=duration,
            num_waveforms_per_prompt=1,
            generator=generator
        )

        audio_waveform = result.audios[0] # Tensor [channels, samples]
        sample_rate = pipe.vae.sampling_rate

        # Ensure correct shape [channels, samples] for torchaudio
        if audio_waveform.dim() == 1:
            audio_waveform = audio_waveform.unsqueeze(0)

        torchaudio.save(str(target_path), audio_waveform.cpu().float(), sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll SFX generation complete!")

if __name__ == "__main__":
    main()
