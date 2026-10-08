#!/usr/bin/env python3
"""
generate_sfx.py
Generates cohesive sound effects for Hexsporia using Stability AI's Stable Audio Open 1.0 via diffusers.
Integrates:
  1. Prompt Scaffolding (Acoustic fingerprint + strict dry negative prompt)
  2. Procedural Micro-Transient Layering (Chitin snap, slime burst, sub impact, laser spark)
  3. Master DSP Post-Processing Rack (HPF 75 Hz, LPF 16 kHz, Peak EQ 2.5 kHz, Glue Comp, True-Peak Normalization)
Outputs 44.1 kHz stereo audio directly into godot/assets/audio/sfx/
"""

import sys
import torch
import torchaudio
import numpy as np
from pathlib import Path

try:
    from diffusers import StableAudioPipeline
except ImportError:
    print("Error: 'diffusers' is not installed. Please run: pip install diffusers accelerate transformers torch torchaudio torchsde soundfile")
    sys.exit(1)

# Import unified audio processor & exporter
try:
    from audio_processor import process_sfx_dsp, save_audio
except ImportError:
    sys.path.append(str(Path(__file__).resolve().parent))
    from audio_processor import process_sfx_dsp, save_audio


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

    # Common theme scaffolding
    SFX_THEME = "Hexsporia game audio, subterranean bio-organic slime-mold soundscape, tactile chitin and viscous fluid textures, clean punchy sound effect, completely dry, zero reverb"

    # Cohesive Sonic World Manifest with Layering and Target Peak Levels
    sfx_manifest = {
        # 1. Weapons & Combat (Bio-engineered Fungal Constructs)
        "sfx_turret_fire.wav": {
            "prompt": "Crisp tactile spore dart launch, snapping chitin pod trigger, punchy organic needle release, pneumatic bio-compression puff, sharp chitin click, tactile game sound effect, close mic, punchy transient, no background noise",
            "duration": 0.8,
            "transient": "chitin_snap",
            "transient_gain_db": -2.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_artillery_launch.wav": {
            "prompt": "Deep subterranean fungal bulb launch, heavy organic spore mortar burst, visceral hollow thud, wet air compression release, bio-pod launch thump, punchy low-end impact, tactile game sound effect, no background noise",
            "duration": 1.2,
            "transient": "sub_impact",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_artillery_impact.wav": {
            "prompt": "Heavy biological spore cluster detonation, visceral slime splatter explosion, dense wet subterranean shockwave, concussive organic burst, deep low-end rumble, impactful game sound effect, no background noise",
            "duration": 1.8,
            "transient": "sub_impact",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -0.5,
        },
        "sfx_pylon_beam.wav": {
            "prompt": "High-pitched focused energy laser beam zap, bright piercing plasma laser shot, snappy futuristic laser discharge, clean high frequency laser pew, crisp sharp attack transient, arcade sci-fi laser sound effect, isolated laser beam, no low bass rumble, high pitched",
            "duration": 0.7,
            "transient": "laser_spark",
            "transient_gain_db": -2.0,
            "target_peak_dbfs": -1.0,
        },

        # 2. Slime Bio-Audio & Impacts (Viscous Slime Biology)
        "sfx_slime_pop_acid.wav": {
            "prompt": "Sharp acidic slime pop, caustic chemical bubble burst, wet corrosive sizzle splatter, squishy dissolving pop, crisp fluid transient, punchy creature death sound effect, no background noise",
            "duration": 0.9,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_slime_pop_magma.wav": {
            "prompt": "Thick boiling magma slime pop, molten visceral squelch, sizzling hot rock pop, dense muddy burble burst, deep organic heat sizzle, punchy creature death sound effect, no background noise",
            "duration": 1.1,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_slime_pop_void.wav": {
            "prompt": "Viscous void slime bursting, wet squishy dark bubble pop with hollow phase flange, gooey subterranean bio splatter, eerie cosmic slime pop, punchy wet transient, satisfying creature pop sound effect, no background noise",
            "duration": 0.9,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_core_hit.wav": {
            "prompt": "Visceral subterranean heart damage thud, deep organic organism distress pulse, heavy wet core impact, low-frequency biological heartbeat alarm, concussive fleshy strike, high impact game sound effect, no background noise",
            "duration": 1.4,
            "transient": "sub_impact",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -0.5,
        },

        # 3. UI, Building & Economy (Tactile Chitin & Bioluminescence)
        "sfx_defense_place.wav": {
            "prompt": "Crisp tactile chitin pod snap, organic root locking into place, snappy biological latch click, satisfying moist wooden tap, clean tactile UI confirm sound effect, no background noise",
            "duration": 0.6,
            "transient": "chitin_snap",
            "transient_gain_db": -2.0,
            "target_peak_dbfs": -1.5,
        },
        "sfx_defense_sell.wav": {
            "prompt": "Soft organic resorption whoosh, fungal spore dissolution whisper, gentle squishy retract, subtle bioluminescent reverse chime, clean tactile UI sound effect, no background noise",
            "duration": 0.7,
            "transient": "chitin_snap",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -2.0,
        },
        "sfx_wave_start.wav": {
            "prompt": "Ominous subterranean hive awakening surge, deep pulsing organism alarm hum, visceral bio-acoustic crescendo, subterranean hive alert, resonant biological warning drone, impactful game sound effect, no background noise",
            "duration": 2.2,
            "transient": None,
            "target_peak_dbfs": -1.0,
        },
        "sfx_wave_clear.wav": {
            "prompt": "Harmonic bioluminescent spore bloom, lush organic glass chime resonance, warm subterranean victory swell, shimmering fungal revival chime, uplifting positive bio pulse, clean game sound effect, no background noise",
            "duration": 2.0,
            "transient": None,
            "target_peak_dbfs": -1.0,
        },
        "sfx_error_deny.wav": {
            "prompt": "Dull organic refusal thud, low hollow cartilage knock, soft rubbery reject tap, muted biological deny click, clean tactile UI error sound effect, no background noise",
            "duration": 0.5,
            "transient": "chitin_snap",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -2.0,
        },
    }

    # Global Negative Prompt: Ban reverb tails, room echo, sub-rumble, and voice artifacts
    negative_prompt = (
        "reverb tail, wet reverb, room echo, delay, cavern reverberation, "
        "muffled, muddy low-end, sub rumble, harsh digital clipping, "
        "mechanical, metallic, robotic, metal clanking, industrial machinery, engine, "
        "gunpowder, brass instruments, orchestra, human voice, speech, talking, "
        "vocal, singing, background hiss, noisy, silence"
    )

    total = len(sfx_manifest)
    for idx, (filename, sound_info) in enumerate(sfx_manifest.items(), 1):
        target_path = output_dir / filename
        prompt = sound_info["prompt"]
        duration = sound_info["duration"]
        full_prompt = f"{SFX_THEME}: {prompt}"

        print(f"\n[{idx}/{total}] Generating: {filename} ({duration}s)")
        print(f"  Prompt: '{full_prompt}'")

        generator = torch.Generator(device).manual_seed(42 + idx)
        result = pipe(
            prompt=full_prompt,
            negative_prompt=negative_prompt,
            num_inference_steps=100,
            audio_end_in_s=duration,
            num_waveforms_per_prompt=1,
            generator=generator
        )

        audio_waveform = result.audios[0] # Tensor [channels, samples]
        sample_rate = pipe.vae.sampling_rate

        audio_np = audio_waveform.cpu().float().numpy()
        transient_name = sound_info.get("transient")
        t_gain = sound_info.get("transient_gain_db", 0.0)
        target_peak = sound_info.get("target_peak_dbfs", -1.0)

        if transient_name:
            print(f"  --> Layering micro-transient '{transient_name}' ({t_gain:+.1f} dB)...")
        print(f"  --> Running DSP rack (HPF 75Hz, LPF 16kHz, EQ 2.5kHz, Glue Comp, Target: {target_peak} dBFS)...")

        mastered = process_sfx_dsp(
            audio_np,
            sample_rate=sample_rate,
            target_peak_dbfs=target_peak,
            transient_type=transient_name,
            transient_gain_db=t_gain,
        )

        save_audio(target_path, mastered, sample_rate)
        print(f"  Saved -> {target_path}")

    print("\nAll SFX generation, layering, and DSP mastering complete!")

if __name__ == "__main__":
    main()
