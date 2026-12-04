"""Render auditions or explicitly install the approved six-track soundtrack."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf
from audio_palette import write_ogg
ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/'godot/assets/audio/music'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true')
    parser.add_argument('--refresh-manifest',action='store_true',help='Record WAV sources and existing runtime hashes without re-encoding')
    parser.add_argument('--audition-variants',type=int,choices=[1,2,3],default=3)
    parser.add_argument('--audition-dir',type=Path,default=ROOT/'temp/audio/auditions')
    args=parser.parse_args()
    if not args.install and not args.refresh_manifest:
        subprocess.run([sys.executable,str(ROOT/'python/compose_full_length.py'),'--variants',str(args.audition_variants),'--audition-dir',str(args.audition_dir)],check=True)
        return
    tracks=[]
    for phase,bpm in [('build',104),('combat',140)]:
        for variant in range(1,4):
            source=ROOT/'docs/audio/music'/f'{phase}_{variant}.wav'
            wave,sr=sf.read(source,always_2d=True,dtype='float32')
            if sr!=44100 or wave.shape[1]!=2 or not np.isfinite(wave).all() or abs(wave).max()>=1 or abs(len(wave)/sr-80*240/bpm)>.01:
                raise ValueError(f'Invalid full-length master: {source}')
            tracks.append(dict(phase=phase,variant=variant,source=source,file=f'bgm_{phase}_{variant}.ogg',bpm=bpm,bars=80,seconds=len(wave)/sr,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    # Validate all six masters before replacing runtime files.
    for track in tracks:
        if args.install:
            wave,_=sf.read(track['source'],always_2d=True,dtype='float32')
            write_ogg(GAME/track['file'],wave)
        track['sha256']=hashlib.sha256((GAME/track['file']).read_bytes()).hexdigest()
        track['source']=track['source'].relative_to(ROOT).as_posix()
    (GAME/'soundtrack_manifest.json').write_text(json.dumps(dict(tracks=tracks),indent=2)+'\n')
    (ROOT/'docs/audio/music/manifest.json').write_text(json.dumps(dict(tracks=tracks),indent=2)+'\n')
    print('Validated six WAV masters and updated manifests.' if args.refresh_manifest and not args.install else 'Exported six runtime OGG tracks from WAV masters.')

if __name__=='__main__':main()
