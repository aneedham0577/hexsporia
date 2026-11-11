"""New chord-aligned combat melody over the clean, rapid rhythm section."""
import hashlib
import json
import numpy as np
import soundfile as sf
from scipy import signal
import compose_clear_phase_pair as pair
from compose_reactor_full import lead_room
from skills.generate_midi import parse_duration,parse_pitch

ROOT=pair.ROOT
OUT=ROOT/'docs/audio/workbench/combat_strike'
BPM=148
BAR=240/BPM
# Two related bars per chord: short repeated-note attacks and a clear landing.
RHYTHM=['16','16','8','8','8','16','16','8','4']
PITCHES=[
 ['D4','D4','A4','D4','F4','F4','E4','D4','A4'],
 ['D4','D4','A4','F4','D4','E4','F4','A4','D5'],
 ['Bb3','Bb3','F4','Bb3','D4','D4','F4','D4','Bb4'],
 ['Bb3','Bb3','F4','D4','Bb3','D4','F4','Bb4','F4'],
 ['F4','F4','C5','A4','F4','F4','G4','A4','C5'],
 ['F4','F4','C5','A4','G4','A4','G4','F4','A4'],
 ['C4','C4','G4','C4','E4','E4','D4','C4','G4'],
 ['C4','C4','G4','E4','C4','D4','E4','G4','D4']]


def sequence(answer=False,shift=0,home=False):
    bars=PITCHES if not home else PITCHES[:2]+PITCHES[2:3]+[
        ['D4','D4','A4','F4','E4','F4','E4','A3','D4']]
    notes=[]
    for index,pitches in enumerate(bars):
        pitches=list(pitches)
        if answer:
            # Same rhythmic identity, with a different contour and lower landing.
            pitches[2],pitches[4]=pitches[4],pitches[2]
            pitches[-1]=pitches[0]
        notes.extend((pair.music.figures.transpose(p,shift),d) for p,d in zip(pitches,RHYTHM))
    assert sum(parse_duration(d) for _,d in notes)==len(bars)*4
    classes=[parse_pitch(p)%12 for p,_ in notes]
    assert not any(classes[i:i+4]==[5,2,9,2] for i in range(len(classes)-3))
    assert all(a!=b for a,b in zip([tuple(notes[i:i+9]) for i in range(0,len(notes),9)],
                                    [tuple(notes[i:i+9]) for i in range(9,len(notes),9)]))
    return notes


def lead(name,notes):
    s=pair.synth
    dry=s.render_synth(name,notes,BPM,'motif_triangle',.9)
    edge=s.render_synth(name+'_edge',notes,BPM,'warm_saw',.85)
    edge=signal.sosfilt(signal.butter(2,[450,3000],btype='bandpass',fs=pair.SR,output='sos'),edge,axis=0)
    dry=.78*dry+.22*np.tanh(edge*3.2)
    wet=lead_room(dry)*.12
    pair.add(wet,dry,0,.88)
    return pair.music.level(wet,.15)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    pair.synth.CACHE=ROOT/'temp/audio/workbench/combat_strike'
    pair.synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=[ROOT/'godot/assets/scripts/audio_manager.gd']
    for folder in ['clear_chords','clear_phase_pair','clear_combat_revised']:
        protected+=list((ROOT/'docs/audio/workbench'/folder).glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    plan=[(0,pair.clear.MAIN,sequence()),(8,pair.clear.MAIN,sequence(answer=True)),
          (16,pair.clear.SHIFT,sequence(shift=2)),(24,pair.clear.RETURN,sequence(home=True))]
    mix=np.zeros((round((28*BAR+3)*pair.SR),2),dtype=np.float32)
    for start,chords,notes in plan:
        part=pair.section(f'strike_{start}',chords,None,BPM,True,
                          lead_factory=lambda name:lead(name,notes))
        pair.add(mix,part,start*BAR)
        print(f'Rendered combat section {start}',flush=True)
    mix=pair.music.level(mix,.17)
    if abs(mix).max()>.84:mix*=.84/float(abs(mix).max())
    n=round(.06*pair.SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.5*pair.SR):]*=np.linspace(1,0,round(1.5*pair.SR))[:,None]
    pair.write_ogg(OUT/'combat_strike_full.ogg',mix)
    sf.write(OUT/'combat_strike_full.wav',mix,pair.SR,subtype='PCM_16')
    preview=mix[:round(16*BAR*pair.SR)].copy()
    preview[-round(.15*pair.SR):]*=np.linspace(1,0,round(.15*pair.SR))[:,None]
    pair.write_ogg(OUT/'combat_strike_preview.ogg',preview)
    (OUT/'combat_strike.json').write_text(json.dumps(dict(bpm=BPM,seconds=len(mix)/pair.SR,
        clean_chords=True,master_saturation=False,sections=[dict(bar=b,notes=len(n)) for b,_,n in plan],
        lead_rhythm=RHYTHM,melody_bars=PITCHES,bass='sixteenths',hats='sixteenths with offset shakers'),indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print('Rendered new combat melody; build, earlier mixes and Godot unchanged',flush=True)


if __name__=='__main__':main()
