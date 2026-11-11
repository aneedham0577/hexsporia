"""Rebuild and install the selected build theme and its dedicated combat companion."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from audio_palette import SR,write_ogg

ROOT=Path(__file__).resolve().parents[1]
FINAL=ROOT/"docs/audio/final"
GAME=ROOT/"godot/assets/audio/music"
CACHE=ROOT/"temp/audio/final"
APPROVED=ROOT/"docs/audio/cinematic_study/flowing/flowing_horizon_balanced.ogg"
PHASES={"build":dict(bpm=118,intro_bars=8,end_bar=24,file="bgm_build_phase.ogg"),
        "combat":dict(bpm=140,intro_bars=4,end_bar=36,file="bgm_wave_combat.ogg")}


def make_loop(source,destination,settings):
    data,sr=sf.read(source,always_2d=True,dtype="float32")
    if sr!=SR:
        raise ValueError("Soundtrack must be 44.1 kHz")
    bar=4*60/settings["bpm"]
    start=round(settings["intro_bars"]*bar*sr)
    end=round(settings["end_bar"]*bar*sr)
    if len(data)<end+round(.12*sr):
        raise ValueError("Full track has no post-loop tail")
    body=data[:end].copy()
    # Continue the original ending waveform across the seam, then crossfade to
    # the loop head. Musical length and the first beat are not skipped/shortened.
    count=round(.12*sr)
    ramp=np.linspace(0,1,count)[:,None]
    body[start:start+count]=data[end:end+count]*(1-ramp)+body[start:start+count]*ramp
    write_ogg(destination,body)
    return dict(**settings,loop_offset=start/sr,seconds=len(body)/sr,
                loop_seconds=(end-start)/sr,crossfade_ms=120,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-rendered",action="store_true",help="Install existing approved/rendered files without recomposing")
    args=parser.parse_args()
    FINAL.mkdir(parents=True,exist_ok=True)
    GAME.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    build=FINAL/"build_theme.ogg"
    if not args.reuse_rendered:
        subprocess.run([sys.executable,str(ROOT/"python/compose_flowing_study.py"),"--balanced","--output-dir",str(CACHE/"build")],check=True)
        shutil.copy2(CACHE/"build/flowing_horizon_balanced.ogg",build)
        shutil.copy2(CACHE/"build/flowing_horizon_preview_balanced.ogg",FINAL/"build_preview.ogg")
    elif not build.exists():
        if not APPROVED.exists():
            raise FileNotFoundError("No selected build render; rebuild without --reuse-rendered")
        shutil.copy2(APPROVED,build)
        shutil.copy2(APPROVED.with_name("flowing_horizon_preview_balanced.ogg"),FINAL/"build_preview.ogg")
    if not args.reuse_rendered:
        subprocess.run([sys.executable,str(ROOT/"python/compose_combat_theme.py")],check=True)
    combat=CACHE/"combat/combat_theme.ogg"
    if combat.exists():
        shutil.copy2(combat,FINAL/"combat_theme.ogg")
        shutil.copy2(CACHE/"combat/combat_preview.ogg",FINAL/"combat_preview.ogg")
    elif not (FINAL/"combat_theme.ogg").exists():
        raise FileNotFoundError("No combat render; rebuild without --reuse-rendered")
    manifest={}
    for phase,settings in PHASES.items():
        manifest[phase]=make_loop(FINAL/(phase+"_theme.ogg"),GAME/settings["file"],settings)
    text=json.dumps(manifest,indent=2)
    (GAME/"soundtrack_manifest.json").write_text(text,encoding="utf-8")
    (FINAL/"soundtrack_manifest.json").write_text(text,encoding="utf-8")
    print("Installed selected build and combat tracks with native intro/loop offsets",flush=True)


if __name__=="__main__":
    main()
