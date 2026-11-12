"""Rebuild or install the approved full-length softened-accent soundtrack."""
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
SOURCE=ROOT/'docs/audio/full_length/softened_accents'
FINAL=ROOT/'docs/audio/final'
GAME=ROOT/'godot/assets/audio/music'
FILES={'build':'bgm_build_phase.ogg','combat':'bgm_wave_combat.ogg'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-rendered',action='store_true',help='Install approved full-length exports without recomposing')
    args=parser.parse_args()
    if not args.reuse_rendered:
        subprocess.run([sys.executable,str(ROOT/'python/compose_full_length.py')],check=True)
    versions=json.loads((SOURCE/'manifest.json').read_text())['versions']
    # Validate both phases before replacing installed assets.
    for v in versions:
        x,sr=sf.read(SOURCE/(v['phase']+'.ogg'),always_2d=True,dtype='float32')
        assert sr==SR and x.shape[1]==2 and np.isfinite(x).all() and abs(x).max()<1
        assert abs(len(x)/sr-v['seconds'])<1/SR and v['bars']==80 and v['loop']
    assert {v['phase'] for v in versions}==set(FILES)
    FINAL.mkdir(parents=True,exist_ok=True);GAME.mkdir(parents=True,exist_ok=True)
    manifest={}
    for v in versions:
        phase=v['phase'];source=SOURCE/(phase+'.ogg')
        for destination in [GAME/FILES[phase],FINAL/(phase+'_theme.ogg')]:
            shutil.copy2(source,destination)
        x,sr=sf.read(source,always_2d=True,dtype='float32')
        preview=x[:40*SR].copy()
        preview[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]
        write_ogg(FINAL/(phase+'_preview.ogg'),preview)
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        manifest[phase]=dict(v,file=FILES[phase],intro_bars=8,end_bar=80,loop_offset=0.0,
                             loop_seconds=v['seconds'],crossfade_ms=12,
                             seam_treatment='release tails wrapped into opening; 12 ms endpoint smoothing in master',
                             source=source.relative_to(ROOT).as_posix(),source_sha256=digest,
                             installed_sha256=hashlib.sha256((GAME/FILES[phase]).read_bytes()).hexdigest())
    text=json.dumps(manifest,indent=2)
    for folder in [GAME,FINAL]:(folder/'soundtrack_manifest.json').write_text(text,encoding='utf-8')
    print('Installed approved 80-bar build and combat tracks unchanged from listening exports',flush=True)


if __name__=='__main__':main()
