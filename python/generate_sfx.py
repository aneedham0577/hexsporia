#!/usr/bin/env python3
"""
generate_sfx.py
Generates cohesive sound effects for Hexsporia using Stability AI's Stable Audio Open 1.0 via diffusers.
Outputs 44.1 kHz stereo audio directly into godot/assets/audio/sfx/

Cohesive Audio Aesthetic:
Subterranean fungal mycology, tactile chitin snaps, viscous slime physics,
bio-pneumatic spore discharges, and bioluminescent resonances.
"""

import sys
import torch
import torchaudio
from pathlib import Path

try:
    from diffusers import StableAudioPipeline
except ImportError:
    print("Error: 'diffusers' is not installed. Please run: pip install diffusers accelerate transformers torch torchaudio torchsde soundfile")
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

def normalize_peak(audio_tensor: torch.Tensor, target_peak: float = 0.90) -> torch.Tensor:
    """Normalizes peak amplitude for consistent game audio levels across all SFX."""
    peak = torch.max(torch.abs(audio_tensor))
    if peak > 1e-4:
        return audio_tensor * (target_peak / peak)
    return audio_tensor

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

    # Cohesive Sonic World for Hexsporia:
    # Everything shares a subterranean, organic fungal, bio-pneumatic, and chitinous language.
    # Format: filename: (prompt, duration_seconds)
    sfx_manifest = {
        # 1. Weapons & Combat (Bio-engineered Fungal Constructs)
        "sfx_turret_fire.wav": (
            "Crisp tactile spore dart launch, snapping chitin pod trigger, punchy organic needle release, pneumatic bio-compression puff and sharp chitin click, tactile game sound effect, close mic, punchy transient, no background noise",
            0.8
        ),
        "sfx_artillery_launch.wav": (
            "Deep subterranean fungal bulb launch, heavy organic spore mortar burst, visceral hollow thud, wet air compression release, bio-pod launch thump, punchy low-end impact, tactile game sound effect, no background noise",
            1.2
        ),
        "sfx_artillery_impact.wav": (
            "Heavy biological spore cluster detonation, visceral slime splatter explosion, dense wet subterranean shockwave, concussive organic burst, deep low-end rumble, impactful game sound effect, no background noise",
            1.8
        ),
        "sfx_pylon_beam.wav": (
            "Resonant bioluminescent beam pulse, warm bio-electric plasma hum, crystalline fungal resonance zap, vibrating organic energy conduit discharge, clean sci-fi game sound effect, no background noise",
            1.2
        ),

        # 2. Slime Bio-Audio & Impacts (Viscous Slime Biology)
        "sfx_slime_pop_acid.wav": (
            "Sharp acidic slime pop, caustic chemical bubble burst, wet corrosive sizzle splatter, squishy dissolving pop, crisp fluid transient, punchy creature death sound effect, no background noise",
            0.9
        ),
        "sfx_slime_pop_magma.wav": (
            "Thick boiling magma slime pop, molten visceral squelch, sizzling hot rock pop, dense muddy burble burst, deep organic heat sizzle, punchy creature death sound effect, no background noise",
            1.1
        ),
        "sfx_slime_pop_void.wav": (
            "Ethereal void slime pop, hollow glass-like membrane implosion, spatial resonant phase pop, deep subterranean vacuum suck, crystalline chime dissolve, punchy creature death sound effect, no background noise",
            1.0
        ),
        "sfx_core_hit.wav": (
            "Visceral subterranean heart damage thud, deep organic organism distress pulse, heavy wet core impact, low-frequency biological heartbeat alarm, concussive fleshy strike, high impact game sound effect, no background noise",
            1.4
        ),

        # 3. UI, Building & Economy (Tactile Chitin & Bioluminescence)
        "sfx_defense_place.wav": (
            "Crisp tactile chitin pod snap, organic root locking into place, snappy biological latch click, satisfying moist wooden tap, clean tactile UI confirm sound effect, no background noise",
            0.6
        ),
        "sfx_defense_sell.wav": (
            "Soft organic resorption whoosh, fungal spore dissolution whisper, gentle squishy retract, subtle bioluminescent reverse chime, clean tactile UI sound effect, no background noise",
            0.7
        ),
        "sfx_wave_start.wav": (
            "Ominous subterranean hive awakening surge, deep pulsing organism alarm hum, visceral bio-acoustic crescendo, subterranean hive alert, resonant biological warning drone, impactful game sound effect, no background noise",
            2.2
        ),
        "sfx_wave_clear.wav": (
            "Harmonic bioluminescent spore bloom, lush organic glass chime resonance, warm subterranean victory swell, shimmering fungal revival chime, uplifting positive bio pulse, clean game sound effect, no background noise",
            2.0
        ),
        "sfx_error_deny.wav": (
            "Dull organic refusal thud, low hollow cartilage knock, soft rubbery reject tap, muted biological deny click, clean tactile UI error sound effect, no background noise",
            0.5
        ),
    }

    # Strict negative prompt to block mechanical sci-fi, metallic clanks, human voices, and orchestras
    negative_prompt = (
        "mechanical, metallic, robotic, metal clanking, metal clash, industrial machinery, engine, "
        "gunpowder, brass instruments, orchestra, orchestral horns, human voice, speech, talking, "
        "vocal, singing, low quality, noisy, distorted, clipping, silence"
    )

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

        # Ensure correct shape [channels, samples]
        if audio_waveform.dim() == 1:
            audio_waveform = audio_waveform.unsqueeze(0)

        # Normalize peak amplitude to ensure uniform punchy mix across all game SFX
        audio_waveform = normalize_peak(audio_waveform, target_peak=0.90)

        save_audio(target_path, audio_waveform, sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll SFX generation complete!")

if __name__ == "__main__":
    main()
