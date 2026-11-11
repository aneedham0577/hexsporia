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
SOURCES={"build":ROOT/"docs/audio/workbench/clear_phase_pair/build_full.ogg",
         "combat":ROOT/"docs/audio/workbench/combat_strike/combat_strike_full.ogg"}
PHASES={"build":dict(bpm=108,intro_bars=0,end_bar=28,file="bgm_build_phase.ogg"),
        "combat":dict(bpm=148,intro_bars=0,end_bar=28,file="bgm_wave_combat.ogg")}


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
    if not args.reuse_rendered:
        subprocess.run([sys.executable,str(ROOT/"python/compose_clear_phase_pair.py"),"--build-only"],check=True)
        subprocess.run([sys.executable,str(ROOT/"python/compose_combat_strike.py")],check=True)
        for phase,source in SOURCES.items():
            shutil.copy2(source,FINAL/(phase+"_theme.ogg"))
            shutil.copy2(source.with_name(source.stem.replace("_full","_preview")+".ogg"),FINAL/(phase+"_preview.ogg"))
    else:
        for phase in PHASES:
            if not (FINAL/(phase+"_theme.ogg")).exists():
                raise FileNotFoundError("No retained selected master; rebuild without --reuse-rendered")
    manifest={}
    for phase,settings in PHASES.items():
        manifest[phase]=make_loop(FINAL/(phase+"_theme.ogg"),GAME/settings["file"],settings)
    text=json.dumps(manifest,indent=2)
    (GAME/"soundtrack_manifest.json").write_text(text,encoding="utf-8")
    (FINAL/"soundtrack_manifest.json").write_text(text,encoding="utf-8")
    print("Installed clean build and Combat Strike with native full-arrangement loops",flush=True)


if __name__=="__main__":
    main()
