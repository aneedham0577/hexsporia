"""Install the approved A sound palette; optionally rebuild existing wave cues."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from audio_palette import SR,tone,noise,add,finish
from compose_sfx_library import main as install_palette

def cue(name):
    start = name != "wave_clear"
    x = np.zeros((round((1.35 if start else 2.2) * SR), 2))
    # A-D-F-A motif and F-E-D answer, matching the selected D-minor score.
    pitches = [57, 62, 65, 69] if start else [65, 64, 62]
    spacing = .15 if start else .26
    for i, note in enumerate(pitches):
        hz = 440 * 2**((note-69)/12)
        synth = tone(.95, hz, decay=3.8, grit=.18)
        synth *= np.minimum(np.arange(len(synth))/SR/.045,1.0)
        add(x, synth, .08+i*spacing, .35, (i-1)*.18)
    add(x, tone(.9, 146.832, 73.416, 7, .2), 0, .3)
    if start:
        add(x, noise(.2, 500, 900, 7500, 25), 0, .18)
        if name == "wave_major":
            add(x, tone(1.0, 95, 36.708, 5, .5), 0, .6)
    else:
        for note in [50, 53, 57]:
            add(x, tone(1.5, 440*2**((note-69)/12), decay=3), .6, .12)
    return finish(x, .78, .025)



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wave-cues',action='store_true',help='Also rebuild the retained musical wave cues')
    args=parser.parse_args()
    install_palette()
    if args.wave_cues:
        out=Path(__file__).resolve().parents[1]/'godot/assets/audio/sfx'
        for key in ['wave_start','wave_clear','wave_major']:
            sf.write(out/f'sfx_{key}.wav',cue(key),SR,subtype='PCM_16')


if __name__=='__main__':main()
