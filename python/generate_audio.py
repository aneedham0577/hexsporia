#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_audio.py
Unified CLI entry point and audio generation orchestrator for Hexsporia.

Routes generation requests to SFX (generate_sfx.py) and BGM (generate_bgm.py).
Pre-loads the Stable Audio Open 1.0 pipeline once into GPU memory so that running
both SFX and BGM in the same job reuses the exact same model instance.

Usage Examples:
  python generate_audio.py                   # Generate all SFX and all BGM
  python generate_audio.py all               # Generate all SFX and all BGM
  python generate_audio.py sfx               # Generate all SFX only
  python generate_audio.py bgm               # Generate all BGM only
  python generate_audio.py combat            # Generate combat BGM only
  python generate_audio.py build             # Generate build BGM only
  python generate_audio.py turret            # Generate turret fire SFX only
  python generate_audio.py "turret,combat"   # Generate turret SFX and combat BGM
  python generate_audio.py --list            # List all available SFX and BGM assets
"""

import sys
import argparse
from pathlib import Path
try:
    import torch
except ImportError:
    torch = None

# Ensure python directory is in path
script_dir = Path(__file__).resolve().parent
if str(script_dir) not in sys.path:
    sys.path.insert(0, str(script_dir))

from generate_sfx import SFX_MANIFEST, generate_all_sfx
from generate_bgm import BGM_MANIFEST, generate_all_bgm, select_bgm_version


def list_assets():
    """Prints a formatted summary table of all sound effects and music tracks."""
    print("\n" + "=" * 70)
    print("  HEXSPORIA AUDIO ASSETS MANIFEST")
    print("=" * 70)

    print("\n--- BACKGROUND MUSIC (BGM) ---")
    for filename, info in BGM_MANIFEST.items():
        dur = info["target_duration"]
        takes = info.get("num_takes", 3)
        stem = Path(filename).stem
        print(f"  • {stem:<25} [{dur:.0f}s Intro + Loop pair | {takes} takes (_intro_v1..v{takes}, _loop_v1..v{takes})]")
        print(f"    Prompt: \"{info['prompt'][:65]}...\"")

    print("\n--- SOUND EFFECTS (SFX) ---")
    for filename, info in SFX_MANIFEST.items():
        dur = info["duration"]
        trans = info.get("transient") or "None"
        peak = info.get("target_peak_dbfs", -1.0)
        extra = f" (+ {info['extra_output']})" if info.get("extra_output") else ""
        print(f"  • {filename:<25} [{dur:.1f}s | Transient: {trans:<12} | Peak: {peak:+.1f} dBFS]{extra}")

    print("\n" + "=" * 70)
    print("Run `python generate_audio.py <name>` to generate any single asset or group.")
    print("=" * 70 + "\n")


def resolve_targets(target_str):
    """
    Resolves a target string into (sfx_filter, bgm_filter).
    Returns (None, None) if no assets matched.
    """
    clean_target = target_str.strip().lower()

    if clean_target in ("all", "*"):
        return ("", "")

    if clean_target == "sfx":
        return ("", None)

    if clean_target == "bgm":
        return (None, "")

    terms = [t.strip().lower() for t in clean_target.split(",") if t.strip()]

    # Match against manifests
    matched_sfx = [term for term in terms if any(term in k.lower() for k in SFX_MANIFEST)]
    matched_bgm = [term for term in terms if any(term in k.lower() for k in BGM_MANIFEST)]

    sfx_filter = ",".join(matched_sfx) if matched_sfx else None
    bgm_filter = ",".join(matched_bgm) if matched_bgm else None

    return (sfx_filter, bgm_filter)


def load_shared_pipeline(device, torch_dtype):
    """Loads Stable Audio Open 1.0 once to share across SFX and BGM generators."""
    try:
        from diffusers import StableAudioPipeline
    except ImportError:
        print("Error: 'diffusers' is required. Run: pip install diffusers accelerate torch")
        sys.exit(1)

    model_id = "stabilityai/stable-audio-open-1.0"
    print(f"Loading shared pipeline '{model_id}' on {device} ({torch_dtype})...")
    pipe = StableAudioPipeline.from_pretrained(model_id, torch_dtype=torch_dtype).to(device)
    return pipe


def main():
    parser = argparse.ArgumentParser(
        description="Hexsporia Unified Audio Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate_audio.py all             Generate all SFX and all BGM
  python generate_audio.py sfx             Generate all sound effects
  python generate_audio.py bgm             Generate all music tracks
  python generate_audio.py combat          Generate combat phase BGM
  python generate_audio.py build           Generate build phase BGM
  python generate_audio.py turret          Generate turret gunfire SFX
  python generate_audio.py "turret,combat" Generate turret SFX and combat BGM
  python generate_audio.py --list          List all available audio assets
        """
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Target to generate ('all', 'sfx', 'bgm', or asset keyword/filename). Default: 'all'"
    )
    parser.add_argument(
        "--type",
        dest="type_opt",
        default=None,
        help="Alias for target ('all', 'sfx', 'bgm') for backward compatibility with scripts"
    )
    parser.add_argument(
        "--backend",
        choices=["stable-audio", "musicgen"],
        default="stable-audio",
        help="Audio generation backend for BGM (default: 'stable-audio')"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available sound effects and music tracks and exit"
    )
    parser.add_argument(
        "--select",
        nargs=2,
        metavar=("TRACK", "VERSION"),
        help="Activate a specific version as the in-game music (e.g. --select build 2)"
    )
    args = parser.parse_args()

    # Determine effective target: positional or --type (default to 'all')
    target = args.type_opt or args.target or "all"

    if args.list:
        list_assets()
        return

    if args.select:
        track, ver = args.select
        select_bgm_version(track, int(ver))
        return

    sfx_filter, bgm_filter = resolve_targets(target)

    if sfx_filter is None and bgm_filter is None:
        print(f"\nError: No audio asset matched target '{target}'.")
        print("Use `python generate_audio.py --list` to view all available assets.\n")
        sys.exit(1)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    print("\n" + "=" * 60)
    print("  HEXSPORIA UNIFIED AUDIO GENERATION")
    print(f"  Target:     '{args.target}'")
    print(f"  SFX Filter: {sfx_filter if sfx_filter is not None else '(Skipped)'}")
    print(f"  BGM Filter: {bgm_filter if bgm_filter is not None else '(Skipped)'}")
    print(f"  Device:     {device} ({torch_dtype})")
    print(f"  Backend:    {args.backend}")
    print("=" * 60)

    # Pre-load shared pipeline if using Stable Audio for both or either
    pipe = None
    if args.backend == "stable-audio":
        pipe = load_shared_pipeline(device, torch_dtype)

    # 1. Run SFX if matched
    if sfx_filter is not None:
        print("\n>>> Generating Sound Effects...")
        generate_all_sfx(
            filter_str=sfx_filter,
            pipe=pipe,
            device=device,
            torch_dtype=torch_dtype
        )

    # 2. Run BGM if matched
    if bgm_filter is not None:
        print("\n>>> Generating Background Music...")
        generate_all_bgm(
            filter_str=bgm_filter,
            pipe=pipe,
            device=device,
            torch_dtype=torch_dtype,
            backend=args.backend
        )

    print("\n" + "=" * 60)
    print("  ALL REQUESTED AUDIO GENERATION COMPLETE!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
