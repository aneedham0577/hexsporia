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
    import argparse
    parser = argparse.ArgumentParser(description="Generate Hexsporia SFX.")
    parser.add_argument("filter", nargs="?", default=None, help="Optional substring or filename to generate only specific SFX (e.g. 'wave_start', 'defeat')")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    print(f"=== Stable Audio Open SFX Generator ===")
    print(f"Target Device: {device} ({torch_dtype})")
    if args.filter:
        print(f"Filtering to:  '{args.filter}'")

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

    # Contextual theme scaffolding per category (No musical chimes or bells)
    THEME_DEFENSES = "Hexsporia defense weapon audio, tactile kinetic and energy combat sound effect, direct close mic, punchy transient, completely dry, zero reverb"
    THEME_SLIMES = "Hexsporia creature audio, subterranean bio-organic slime-mold entity, viscous fluid textures, clean punchy sound effect, completely dry, zero reverb"
    THEME_UI = "Hexsporia interface audio, clean tactile game sound effect, crisp immediate response, dry, centered"
    THEME_ALERT = "Hexsporia tactical combat alert, heavy incoming threat warning, direct clean game sound effect, completely dry, zero reverb"
    THEME_SYSTEM = "Hexsporia tactical system confirmation, sector secured interface audio, clean sci-fi tech sound effect, dry"
    THEME_FAILURE = "Hexsporia catastrophic core failure, heavy power grid collapse, dark atmospheric game over sound effect, completely dry"

    # Cohesive Sonic World Manifest with Layering and Target Peak Levels
    sfx_manifest = {
        # 1. Defenses & Combat (Tactical kinetic, mortar, and laser weapons)
        "sfx_turret_fire.wav": {
            "theme": THEME_DEFENSES,
            "prompt": "Punchy rapid-fire kinetic turret shot, crisp military rifle bullet gunshot, sharp supersonic bullet crack, mechanical bolt action cycle, clean dry turret gunfire sound effect, close mic, snappy attack transient, no background noise",
            "duration": 0.5,
            "transient": "bullet_crack",
            "transient_gain_db": -1.5,
            "target_peak_dbfs": -1.0,
        },
        "sfx_artillery_launch.wav": {
            "theme": THEME_DEFENSES,
            "prompt": "Heavy artillery mortar cannon launch, deep mechanical propellant thump, powerful resonant mortar tube firing blast, hollow concussive launch kick, impactful military weapon firing sound effect, completely dry, close mic",
            "duration": 1.0,
            "transient": "sub_impact",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_artillery_impact.wav": {
            "theme": THEME_DEFENSES,
            "prompt": "Heavy explosive artillery shell detonation, concussive ground impact shockwave, powerful dirt and shrapnel blast, deep concussive explosion thump, debris splatter, high impact explosion sound effect, dry, no background noise",
            "duration": 1.6,
            "transient": None, # Natural explosive body with no synthetic transient
            "target_peak_dbfs": -0.5,
        },
        "sfx_pylon_beam.wav": {
            "theme": THEME_DEFENSES,
            "prompt": "High-pitched focused energy laser beam zap, bright piercing plasma laser shot, snappy futuristic laser discharge, clean high frequency laser pew, crisp sharp attack transient, arcade sci-fi laser sound effect, isolated laser beam, no low bass rumble, high pitched",
            "duration": 0.7,
            "transient": "laser_spark",
            "transient_gain_db": -1.0,
            "target_peak_dbfs": -1.0,
        },

        # 2. Slime Bio-Audio & Impacts (Viscous Slime Biology)
        "sfx_slime_pop_acid.wav": {
            "theme": THEME_SLIMES,
            "prompt": "Sharp acidic slime pop, caustic chemical bubble burst, wet corrosive sizzle splatter, squishy dissolving pop, crisp fluid transient, punchy creature death sound effect, no background noise",
            "duration": 0.9,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_slime_pop_magma.wav": {
            "theme": THEME_SLIMES,
            "prompt": "Thick boiling magma slime pop, molten visceral squelch, sizzling hot rock pop, dense muddy burble burst, deep organic heat sizzle, punchy creature death sound effect, no background noise",
            "duration": 1.1,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_slime_pop_void.wav": {
            "theme": THEME_SLIMES,
            "prompt": "Viscous void slime bursting, wet squishy dark bubble pop with hollow phase flange, gooey subterranean bio splatter, eerie cosmic slime pop, punchy wet transient, satisfying creature pop sound effect, no background noise",
            "duration": 0.9,
            "transient": "slime_burst",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_core_hit.wav": {
            "theme": THEME_SLIMES,
            "prompt": "Visceral subterranean heart damage thud, deep organic organism distress pulse, heavy wet core impact, low-frequency biological heartbeat alarm, concussive fleshy strike, high impact game sound effect, no background noise",
            "duration": 1.4,
            "transient": "sub_impact",
            "transient_gain_db": 0.0,
            "target_peak_dbfs": -0.5,
        },

        # 3. UI, Building & Economy (Tactile clicks)
        "sfx_defense_place.wav": {
            "theme": THEME_UI,
            "prompt": "Tactile defense placement snap, firm industrial lock into place, crisp metallic mounting click, clean tactical UI confirm sound effect, dry, no background noise",
            "duration": 0.5,
            "transient": "chitin_snap",
            "transient_gain_db": -2.0,
            "target_peak_dbfs": -1.5,
        },
        "sfx_defense_sell.wav": {
            "theme": THEME_UI,
            "prompt": "Clean tactical interface deconstruct whoosh, smooth mechanical recall tone, subtle reverse click, clean UI sound effect, dry, no background noise",
            "duration": 0.6,
            "transient": "chitin_snap",
            "transient_gain_db": -4.0,
            "target_peak_dbfs": -2.0,
        },
        "sfx_wave_start.wav": {
            "theme": THEME_ALERT,
            "prompt": "Heavy tactical combat alert, deep concussive hazard alarm pulse, sharp electronic threat warning klaxon, aggressive sci-fi battle siren pulse, powerful low-end sub drop, urgent hostile breach alert, punchy immediate attack transient, completely dry, no chimes, no bells",
            "duration": 1.5,
            "transient": "sub_impact",
            "transient_gain_db": -2.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_wave_clear.wav": {
            "theme": THEME_SYSTEM,
            "prompt": "Satisfying tactical sector clear confirmation, clean electronic system power surge, crisp sci-fi tech notification swipe, deep resonant sigh of relief, pneumatic pressure release puff, energetic interface confirmation whoosh, rewarding tactical completion audio, completely dry, no chimes, no bells, no music",
            "duration": 1.6,
            "transient": "chitin_snap",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -1.0,
        },
        "sfx_error_deny.wav": {
            "theme": THEME_UI,
            "prompt": "Dull mechanical refusal click, low rejection tap, error buzzer click, clean tactile UI error sound effect, dry, no background noise",
            "duration": 0.4,
            "transient": "chitin_snap",
            "transient_gain_db": -3.0,
            "target_peak_dbfs": -2.0,
        },

        # 4. Catastrophic Core Failure & System Power-Down (No chimes/jingles)
        "sfx_defeat.wav": {
            "theme": THEME_FAILURE,
            "prompt": "Catastrophic core shutdown, heavy concussive implosion thud, pitch-falling electrical power grid collapse, deep generator power down whine descending into silence, vital core flatline pulse, dark solemn mechanical failure, visceral destructive shutdown, atmospheric final breath fading into dead silence, no music, no chimes, no melody",
            "duration": 4.5,
            "transient": "sub_impact",
            "transient_gain_db": -1.0,
            "target_peak_dbfs": -0.5,
            "extra_output": "music/bgm_defeat.wav",
        },
    }

    # Filter to specific sound(s) if requested (supports single names or comma-separated lists)
    if args.filter:
        terms = [t.strip().lower() for t in args.filter.split(",") if t.strip()]
        sfx_manifest = {
            k: v for k, v in sfx_manifest.items() 
            if any(term in k.lower() for term in terms)
        }
        if not sfx_manifest:
            print(f"No SFX matched filter '{args.filter}'.")
            return

    # Clean negative prompt: ban production defects, AND ban musical chimes/bells
    negative_prompt = (
        "reverb tail, wet reverb, room echo, delay, cavern echo, "
        "chimes, chime, bells, bell, church bell, glockenspiel, xylophone, music box, harp, orchestral fanfare, cheerful chime, jingle, brass melody, "
        "muffled, muddy low-end, sub rumble, harsh digital distortion, clipping, "
        "human voice, speech, talking, vocal, singing, background hiss, noisy, hum, silence"
    )


    total = len(sfx_manifest)
    for idx, (filename, sound_info) in enumerate(sfx_manifest.items(), 1):
        target_path = output_dir / filename
        prompt = sound_info["prompt"]
        duration = sound_info["duration"]
        theme = sound_info.get("theme", THEME_DEFENSES)
        full_prompt = f"{theme}: {prompt}"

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

        extra_out = sound_info.get("extra_output")
        if extra_out:
            extra_path = repo_root / "godot" / "assets" / "audio" / extra_out
            save_audio(extra_path, mastered, sample_rate)
            print(f"  Also saved -> {extra_path}")

    print("\nAll SFX generation, layering, and DSP mastering complete!")

if __name__ == "__main__":
    main()
