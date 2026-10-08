#!/usr/bin/env python3
"""
generate_bgm.py
Generates cohesive, high-quality background music loops for Hexsporia.

Default backend: Stable Audio Open 1.0 (44.1 kHz stereo diffusion for maximum acoustic fidelity)
Alternative backend: Meta's MusicGen via --backend musicgen (32 kHz autoregressive)

Features:
  - Extended 60-Second Loop Architecture:
      Chains 2 complementary sections generated with the EXACT SAME prompt (using seed offsets)
      across bar-aligned transitions, evolving the melody while retaining 100% identical sound design.
  - Multi-Take Variation Exports:
      Exports individual 30s phrases (_v1.wav, _v2.wav) AND the chained 60s master track (.wav).
  - Metric-aligned equal-power crossfading that preserves natural song intros at t=0.
  - Spotify Pedalboard mastering rack (35 Hz HPF + 2.5 kHz presence carve-out for SFX headroom).
  - Outputs WAV audio directly into godot/assets/audio/music/
"""

import sys
import argparse
from pathlib import Path
import numpy as np
try:
    import torch
except ImportError:
    torch = None

# Import unified audio processor & exporter
try:
    from audio_processor import (
        create_intro_and_loop_pair,
        process_bgm_dsp,
        save_audio,
    )
except ImportError:
    sys.path.append(str(Path(__file__).resolve().parent))
    from audio_processor import (
        create_intro_and_loop_pair,
        process_bgm_dsp,
        save_audio,
    )


# Unified Hexsporia BGM Manifest:
# Generates 3 independent 30s seamless looping takes per track to pick from.
# Each variation features distinct chord progressions and melodies while maintaining
# consistent tempo, instrumentation, key, and subterranean/cyberpunk atmosphere.
BGM_MANIFEST = {
    # Build Phase: Contemplative, subterranean atmospheric strategy in D minor (30s seamless loops)
    # At 80 BPM, 1 measure (4 beats) = 3.0s. 10 bars = 30.0s.
    "bgm_build_phase.wav": {
        "prompt": (
            "Atmospheric strategic game soundtrack, 80 bpm in D minor, 10-bar continuous chord progression, "
            "shifting warm analog synthesizer pads with expressive filter sweeps, melodic bassline that moves between chord roots, "
            "modular synthesizer arpeggios that develop dynamically across bars, crisp organic electronic percussion, subterranean biome ambience, "
            "continuous uninterrupted momentum throughout all 10 bars, no resolution, no ending, no outro, clean studio mix, stereo"
        ),
        "take_prompts": [
            # Take 1: Classic atmospheric progression cycling continuously across 10 bars (Dm - Bb - F - C - Dm...)
            (
                "Atmospheric strategic game soundtrack, 80 bpm in D minor, Variation 1 with 10-bar continuous chord progression "
                "cycling through Dm, Bb, F, and C chords across all 10 bars. Shifting warm analog synth pads, melodic bassline following chord roots, "
                "modular synth arpeggios developing across bars, crisp organic electronic percussion, subterranean cave ambience, "
                "continuous groove and uninterrupted momentum across all 10 bars, no resolution, no ending, clean studio mix, stereo"
            ),
            # Take 2: Melodic minor harmonic development across 10 bars (Dm - Gm - Bb - C - Dm...)
            (
                "Atmospheric strategic game soundtrack, 80 bpm in D minor, Variation 2 with 10-bar continuous chord progression "
                "cycling through Dm, Gm, Bb, and C chords across all 10 bars. Shifting warm analog synth pads, expressive melodic bassline, "
                "developing modular synth countermelody, crisp organic electronic percussion, subterranean biome ambience, "
                "continuous groove and uninterrupted momentum across all 10 bars, no resolution, no ending, clean studio mix, stereo"
            ),
            # Take 3: Deep mysterious focus groove across 10 bars (Dm - F - C - Gm - Dm...)
            (
                "Atmospheric strategic game soundtrack, 80 bpm in D minor, Variation 3 with 10-bar continuous chord progression "
                "cycling through Dm, F, C, and Gm chords across all 10 bars. Lush analog synth textures, resonant bass pulses following chord roots, "
                "hypnotic modular arpeggio sequences, crisp organic electronic drums, subterranean fungal cave ambience, "
                "continuous groove and uninterrupted momentum across all 10 bars, no resolution, no ending, clean studio mix, stereo"
            ),
        ],
        "target_duration": 30.0,
        "crossfade_sec": 2.5,
        "base_seed": 101,
        "num_takes": 3,
    },
    # Combat Phase: Tactical drive, rolling bassline, cyberpunk tower defense in F minor (30s seamless loops)
    "bgm_wave_combat.wav": {
        "prompt": (
            "Driving tactical defense combat soundtrack, 120 bpm in F minor, energetic chord progression, "
            "dynamic rolling synth bassline that shifts pitch with the harmonic progression, soaring melodic synth lead "
            "with developing musical phrases, punchy kick drum, crisp snare and driving hi-hats, dark futuristic cyberpunk "
            "battle anthem, continuous driving momentum, full energy throughout without fade out or outro, clean punchy mix, stereo"
        ),
        "take_prompts": [
            # Take 1: Heavy driving tactical progression (Fm - Db - Ab - Eb)
            (
                "Driving tactical defense combat soundtrack, 120 bpm in F minor, Variation 1 with energetic chord progression "
                "cycling through Fm, Db, Ab, and Eb chords. Dynamic rolling synth bassline shifting notes with the chords, "
                "soaring melodic synth lead, punchy kick drum, crisp snare and driving hi-hats, dark cyberpunk battle anthem, "
                "rich harmonic progression, continuous energy without fade out or outro, clean punchy mix, stereo"
            ),
            # Take 2: Intense tactical combat progression (Fm - Bbm - Db - C)
            (
                "Driving tactical defense combat soundtrack, 120 bpm in F minor, Variation 2 with intense chord progression "
                "cycling through Fm, Bbm, Db, and C chords. Driving synth bassline following chord changes, soaring melodic synth "
                "counter-phrases, punchy kick drum, crisp snare and driving hi-hats, dark cyberpunk battle anthem, "
                "rich harmonic progression, continuous energy without fade out or outro, clean punchy mix, stereo"
            ),
            # Take 3: Melodic cyberpunk battle anthem (Fm - Ab - Eb - Bbm)
            (
                "Driving tactical defense combat soundtrack, 120 bpm in F minor, Variation 3 with melodic chord progression "
                "cycling through Fm, Ab, Eb, and Bbm chords. Rolling analog bassline with shifting root notes, energetic "
                "arpeggiated synth leads, punchy electronic drums, dark futuristic tower defense battle music, "
                "continuous momentum throughout without fade out or outro, clean punchy mix, stereo"
            ),
        ],
        "target_duration": 30.0,
        "crossfade_sec": 2.0,
        "base_seed": 201,
        "num_takes": 3,
    },
}


def generate_with_stable_audio(manifest, output_dir, device, torch_dtype, pipe=None):
    """Generates 44.1 kHz high-fidelity stereo BGM using Stable Audio Open 1.0."""
    import shutil
    if pipe is None:
        try:
            from diffusers import StableAudioPipeline
        except ImportError:
            print("Error: 'diffusers' is required. Run: pip install diffusers accelerate torch")
            sys.exit(1)

        model_id = "stabilityai/stable-audio-open-1.0"
        print(f"Loading Stable Audio pipeline '{model_id}'...")
        pipe = StableAudioPipeline.from_pretrained(model_id, torch_dtype=torch_dtype).to(device)

    sample_rate = pipe.vae.sampling_rate  # 44100 Hz

    negative_prompt = (
        "fade out, early fade, outro, decay, ending, silence, quiet tail, sudden drop, "
        "awkward drop, volume drop, monotonous repetitive loop, repetitive one-bar loop, "
        "static single chord drone, repetitive unchanging melody, unchanging ostinato, "
        "speech, human voice, singing, vocal, talking, distorted, low bitrate, "
        "harsh digital clipping, silence, sudden stop, muddy, muffled"
    )

    total = len(manifest)
    for idx, (filename, track_info) in enumerate(manifest.items(), 1):
        target_path = output_dir / filename
        stem = Path(filename).stem
        target_dur = track_info["target_duration"]
        crossfade = track_info.get("crossfade_sec", 2.0)
        num_takes = track_info.get("num_takes", 3)
        base_seed = track_info.get("base_seed", 100 + idx * 10)
        gen_duration = target_dur + crossfade

        print(f"\n[{idx}/{total}] Generating BGM with Stable Audio: {filename}")
        print(f"  Generating {num_takes} independent {target_dur:.0f}s looping variations to pick from...")

        v1_path = None
        for t_idx in range(1, num_takes + 1):
            seed = base_seed + (t_idx - 1)
            take_prompt = (
                track_info["take_prompts"][t_idx - 1]
                if "take_prompts" in track_info and t_idx - 1 < len(track_info["take_prompts"])
                else track_info["prompt"]
            )
            v_filename = f"{stem}_v{t_idx}.wav"
            v_path = output_dir / v_filename

            print(f"  --> Rendering Take {t_idx}/{num_takes}: {v_filename} (Seed: {seed}, Duration: {gen_duration:.1f}s)...")
            print(f"      Prompt: '{take_prompt}'")

            generator = torch.Generator(device).manual_seed(seed)
            result = pipe(
                prompt=take_prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=100,
                audio_end_in_s=gen_duration,
                num_waveforms_per_prompt=1,
                generator=generator
            )

            audio_np = result.audios[0].cpu().float().numpy()

            # 1. Export pristine uncrossfaded intro and seamless loop body pair
            intro_raw, loop_raw = create_intro_and_loop_pair(audio_np, sample_rate, crossfade_sec=crossfade)
            intro_mastered = process_bgm_dsp(intro_raw, sample_rate, target_peak_dbfs=-1.5)
            loop_mastered = process_bgm_dsp(loop_raw, sample_rate, target_peak_dbfs=-1.5)

            intro_path = output_dir / f"{stem}_intro_v{t_idx}.wav"
            loop_path = output_dir / f"{stem}_loop_v{t_idx}.wav"

            save_audio(intro_path, intro_mastered, sample_rate)
            save_audio(loop_path, loop_mastered, sample_rate)

            # Also save the active default intro and loop for Version 1
            if t_idx == 1:
                active_intro_path = output_dir / f"{stem}_intro.wav"
                active_loop_path = output_dir / f"{stem}_loop.wav"
                shutil.copyfile(intro_path, active_intro_path)
                shutil.copyfile(loop_path, active_loop_path)

            print(f"      Saved intro -> {intro_path.name} ({intro_mastered.shape[-1] / sample_rate:.2f}s)")
            print(f"      Saved loop  -> {loop_path.name} ({loop_mastered.shape[-1] / sample_rate:.2f}s)")


def generate_with_musicgen(manifest, output_dir, device, torch_dtype):
    """Generates BGM using Meta's MusicGen."""
    import shutil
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

    sample_rate = model.config.audio_encoder.sampling_rate  # 32000 Hz

    total = len(manifest)
    for idx, (filename, track_info) in enumerate(manifest.items(), 1):
        target_path = output_dir / filename
        stem = Path(filename).stem
        target_dur = track_info["target_duration"]
        crossfade = track_info.get("crossfade_sec", 2.0)
        num_takes = track_info.get("num_takes", 3)
        gen_duration = target_dur + crossfade

        print(f"\n[{idx}/{total}] Generating BGM with MusicGen: {filename}")
        print(f"  Generating {num_takes} independent {target_dur:.0f}s looping variations to pick from...")

        v1_path = None
        max_tokens = int(gen_duration * 50)
        for t_idx in range(1, num_takes + 1):
            take_prompt = (
                track_info["take_prompts"][t_idx - 1]
                if "take_prompts" in track_info and t_idx - 1 < len(track_info["take_prompts"])
                else track_info["prompt"]
            )
            v_filename = f"{stem}_v{t_idx}.wav"
            v_path = output_dir / v_filename

            print(f"  --> Rendering Take {t_idx}/{num_takes}: {v_filename} ({gen_duration:.1f}s)...")
            print(f"      Prompt: '{take_prompt}'")
            inputs = processor(text=[take_prompt], padding=True, return_tensors="pt").to(device)
            with torch.no_grad():
                audio_values = model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    do_sample=True,
                    temperature=0.8,
                    guidance_scale=3.8
                )
            audio_np = audio_values[0].cpu().float().numpy()

            # 1. Export pristine uncrossfaded intro and seamless loop body pair
            intro_raw, loop_raw = create_intro_and_loop_pair(audio_np, sample_rate, crossfade_sec=crossfade)
            intro_mastered = process_bgm_dsp(intro_raw, sample_rate, target_peak_dbfs=-1.5)
            loop_mastered = process_bgm_dsp(loop_raw, sample_rate, target_peak_dbfs=-1.5)

            intro_path = output_dir / f"{stem}_intro_v{t_idx}.wav"
            loop_path = output_dir / f"{stem}_loop_v{t_idx}.wav"

            save_audio(intro_path, intro_mastered, sample_rate)
            save_audio(loop_path, loop_mastered, sample_rate)

            # Also save the active default intro and loop for Version 1
            if t_idx == 1:
                active_intro_path = output_dir / f"{stem}_intro.wav"
                active_loop_path = output_dir / f"{stem}_loop.wav"
                shutil.copyfile(intro_path, active_intro_path)
                shutil.copyfile(loop_path, active_loop_path)

            print(f"      Saved intro -> {intro_path.name} ({intro_mastered.shape[-1] / sample_rate:.2f}s)")
            print(f"      Saved loop  -> {loop_path.name} ({loop_mastered.shape[-1] / sample_rate:.2f}s)")


def generate_all_bgm(filter_str=None, pipe=None, output_dir=None, device=None, torch_dtype=None, backend="stable-audio"):
    """
    Renders BGM according to BGM_MANIFEST.
    Can reuse an existing pipe instance to avoid reloading models in GPU memory.
    """
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if torch_dtype is None:
        torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent
    if output_dir is None:
        output_dir = repo_root / "godot" / "assets" / "audio" / "music"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== Hexsporia BGM Generator ===")
    print(f"Backend:       {backend}")
    print(f"Target Device: {device} ({torch_dtype})")
    print(f"Saving Music to: {output_dir}")
    if filter_str:
        print(f"Filtering to:  '{filter_str}'")

    manifest = BGM_MANIFEST
    if filter_str and filter_str.lower() != "all" and filter_str.lower() != "bgm":
        terms = [t.strip().lower() for t in filter_str.split(",") if t.strip()]
        manifest = {
            k: v for k, v in manifest.items()
            if any(term in k.lower() for term in terms)
        }
        if not manifest:
            print(f"No BGM matched filter '{filter_str}'. Available tracks: build, combat")
            return

    if backend == "stable-audio":
        generate_with_stable_audio(manifest, output_dir, device, torch_dtype, pipe=pipe)
    else:
        generate_with_musicgen(manifest, output_dir, device, torch_dtype)

    print("\nAll BGM generation complete!")


def select_bgm_version(track_keyword: str, version_num: int, output_dir=None):
    """
    Selects a specific variation (e.g. version 2) as the active in-game track.
    Copies {stem}_v{version}.wav to {stem}.wav in godot/assets/audio/music/
    """
    import shutil
    if output_dir is None:
        repo_root = Path(__file__).resolve().parent.parent
        output_dir = repo_root / "godot" / "assets" / "audio" / "music"

    keyword = track_keyword.lower().strip()
    target_stem = None
    if "build" in keyword:
        target_stem = "bgm_build_phase"
    elif "combat" in keyword:
        target_stem = "bgm_wave_combat"
    else:
        for f in BGM_MANIFEST:
            if keyword in f.lower():
                target_stem = Path(f).stem
                break

    if not target_stem:
        print(f"Error: Unknown track keyword '{track_keyword}'. Available: 'build', 'combat'")
        return False

    source_intro = output_dir / f"{target_stem}_intro_v{version_num}.wav"
    source_loop = output_dir / f"{target_stem}_loop_v{version_num}.wav"
    target_intro = output_dir / f"{target_stem}_intro.wav"
    target_loop = output_dir / f"{target_stem}_loop.wav"

    if not source_intro.exists() or not source_loop.exists():
        print(f"Error: Variation intro/loop files '{source_intro.name}' / '{source_loop.name}' not found in {output_dir}")
        return False

    shutil.copyfile(source_intro, target_intro)
    shutil.copyfile(source_loop, target_loop)
    print(f"\n[OK] Selected Version {version_num} for '{target_stem}':")
    print(f"     Active Intro: {source_intro.name} -> {target_intro.name}")
    print(f"     Active Loop:  {source_loop.name} -> {target_loop.name}")
    print(f"     Godot will now play this version pair in-game!\n")
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate Hexsporia BGM tracks.")
    parser.add_argument(
        "--backend", 
        choices=["stable-audio", "musicgen"], 
        default="stable-audio",
        help="Audio generation model backend (default: stable-audio for 44.1kHz studio stereo)"
    )
    parser.add_argument(
        "--select",
        nargs=2,
        metavar=("TRACK", "VERSION"),
        help="Activate a specific version as the in-game music (e.g. --select build 2)"
    )
    parser.add_argument(
        "filter", 
        nargs="?", 
        default=None, 
        help="Optional filter to generate only specific tracks (e.g. 'build', 'combat')"
    )
    args = parser.parse_args()

    if args.select:
        track, ver = args.select
        select_bgm_version(track, int(ver))
        return

    generate_all_bgm(filter_str=args.filter, backend=args.backend)


if __name__ == "__main__":
    main()
