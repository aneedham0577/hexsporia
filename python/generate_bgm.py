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

try:
    from transformers import AutoProcessor, MusicgenForConditionalGeneration
except ImportError:
    print("Error: 'transformers' is not installed. Please run: pip install transformers accelerate torch torchaudio soundfile")
    sys.exit(1)

def save_audio(target_path: Path, audio_tensor: torch.Tensor, sample_rate: int):
    """Saves audio tensor [channels, samples] to WAV using soundfile, scipy, or torchaudio."""
    if audio_tensor.dim() == 1:
        audio_tensor = audio_tensor.unsqueeze(0)
    audio_np = audio_tensor.cpu().float().numpy()
    if audio_np.ndim == 2:
        audio_np = audio_np.T # shape to [samples, channels]

    try:
        import soundfile as sf
        sf.write(str(target_path), audio_np, sample_rate)
        return
    except ImportError:
        pass

    try:
        from scipy.io import wavfile
        wavfile.write(str(target_path), sample_rate, audio_np)
        return
    except ImportError:
        pass

    torchaudio.save(str(target_path), audio_tensor.cpu().float(), sample_rate)

def make_seamless_loop(audio_tensor: torch.Tensor, sample_rate: int, crossfade_sec: float = 3.0) -> torch.Tensor:
    """
    Creates an equal-power seamless loop by blending the tail into the head.
    The resulting audio seamlessly connects its end back into its beginning with zero pop/seam.
    """
    if audio_tensor.dim() == 1:
        audio_tensor = audio_tensor.unsqueeze(0)

    fade_len = int(crossfade_sec * sample_rate)
    total_len = audio_tensor.shape[-1]

    if total_len <= fade_len * 2:
        return audio_tensor

    head = audio_tensor[:, :fade_len]
    body = audio_tensor[:, fade_len:total_len - fade_len]
    tail = audio_tensor[:, total_len - fade_len:]

    # Equal-power sine/cosine curve for smooth psychoacoustic crossfade
    t = torch.linspace(0.0, 1.0, fade_len, device=audio_tensor.device)
    fade_in = torch.sin(t * (torch.pi / 2.0))
    fade_out = torch.cos(t * (torch.pi / 2.0))

    blended_transition = (tail * fade_out) + (head * fade_in)

    # Reassemble: [blended_transition, body]
    # End of body connects to start of blended_transition (which equals original tail).
    # End of blended_transition (which equals original head) connects to start of body.
    return torch.cat([blended_transition, body], dim=-1)

def normalize_peak(audio_tensor: torch.Tensor, target_peak: float = 0.89) -> torch.Tensor:
    """Normalizes peak amplitude to prevent clipping and ensure consistent mastering."""
    peak = torch.max(torch.abs(audio_tensor))
    if peak > 1e-4:
        return audio_tensor * (target_peak / peak)
    return audio_tensor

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
    crossfade_duration = 3.0 # seconds of seamless crossfade overlap

    # Unified Hexsporia BGM Manifest:
    # Bio-organic subterranean world: chitin percussion, warm modular synth drones,
    # biological pulses, bioluminescent arpeggios, mycelial texture.
    bgm_manifest = {
        "bgm_build_phase.wav": {
            "prompt": "Hypnotic bio-organic ambient groove 80 bpm, seamless loop, continuous subterranean fungal pulse, tactile chitin clicks, deep modular synth sub-bass, subtle bioluminescent marimba arpeggio, peaceful strategic slime mold exploration, steady cyclic rhythm, unbroken loop, no intro, no outro, constant tempo",
            "target_duration": 30.0,
            "is_loop": True,
        },
        "bgm_wave_combat.wav": {
            "prompt": "Driving bio-organic modular techno 120 bpm, seamless loop, continuous rolling subterranean bassline, urgent biological tribal percussion, snappy chitin percussion drums, dark pulsating bioluminescent synth, tense slime mold defense battle, unbroken hypnotic groove, no intro, no outro, constant tempo",
            "target_duration": 32.0,
            "is_loop": True,
        },
        "bgm_defeat.wav": {
            "prompt": "Dark subterranean organism power-down stinger, descending biological drone, fading bioluminescent heart pulse, dark melancholic sub bass dissolution, sorrowful slime mold defeat, dying bio-circuit resonance",
            "target_duration": 8.0,
            "is_loop": False,
        }
    }

    total = len(bgm_manifest)
    for idx, (filename, track_info) in enumerate(bgm_manifest.items(), 1):
        target_path = output_dir / filename
        prompt = track_info["prompt"]
        target_dur = track_info["target_duration"]
        is_loop = track_info["is_loop"]

        # Generate extra duration if looping, so resulting post-crossfade length matches target_duration exactly
        gen_duration = (target_dur + crossfade_duration) if is_loop else target_dur

        print(f"\n[{idx}/{total}] Generating BGM: {filename} (Target: {target_dur}s, Loop: {is_loop})")
        print(f"  Prompt: '{prompt}'")

        # MusicGen generates 50 tokens per second of EnCodec audio (50 Hz frame rate)
        max_tokens = int(gen_duration * 50)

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

        # Apply seamless loop algorithm if applicable
        if is_loop:
            print(f"  Applying {crossfade_duration}s seamless equal-power crossfade loop...")
            audio_tensor = make_seamless_loop(audio_tensor, sample_rate, crossfade_sec=crossfade_duration)

        # Master & peak normalize
        audio_tensor = normalize_peak(audio_tensor, target_peak=0.89)

        actual_sec = audio_tensor.shape[-1] / sample_rate
        print(f"  Final duration: {actual_sec:.2f}s")

        save_audio(target_path, audio_tensor, sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll BGM generation complete!")

if __name__ == "__main__":
    main()
