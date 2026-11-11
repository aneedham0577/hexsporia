"""Original short figures, with at most two identical cycles before a change."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import audition_themes as synth
import compose_ostinato_study as base
from compose_reactor_full import lead_room
from audio_palette import SR,add,write_ogg
from skills.generate_midi import parse_pitch,parse_duration

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/evolving_ostinato"
EVEN=["8"]*4
TURN=["d8","16","8","8"]
# Each cell plays twice, then its ending, shape, rhythm or harmonic context changes.
CELLS=[
    (["D4","A4","G4","E4"],EVEN),
    (["D4","A4","G4","F4"],EVEN),
    (["F4","C5","A4","G4"],EVEN),
    (["F4","C5","A4","F4"],EVEN),
    (["A3","E4","D4","C4"],EVEN),
    (["A3","E4","D4","A3"],EVEN),
    (["C4","G4","F4","D4"],EVEN),
    (["C4","G4","E4","D4"],TURN),
]
RETURN=[CELLS[0],(["D4","A4","F4","D4"],EVEN),CELLS[2],(["D4","F4","E4","D4"],TURN)]
NAMES=["C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B"]


def transpose(pitch,semitones):
    n=parse_pitch(pitch)+semitones
    return NAMES[n%12]+str(n//12-1)


def cells_sequence(cells,semitones=0):
    return [(transpose(p,semitones),d) for notes,durations in cells for _ in range(2) for p,d in zip(notes,durations)]


def check(cells,semitones=0):
    for notes,durations in cells:
        assert len(notes)==len(durations)==4
        assert sum(parse_duration(d) for d in durations)==2
    sequence=cells_sequence(cells,semitones)
    blocks=[tuple(sequence[i:i+4]) for i in range(0,len(sequence),4)]
    run=1
    for a,b in zip(blocks,blocks[1:]):
        run=run+1 if a==b else 1
        assert run<=2,"More than two exact repeats"
    classes=[parse_pitch(p)%12 for p,_ in sequence]
    assert not any(classes[i:i+4]==[5,2,9,2] for i in range(len(classes)-3)),"Excluded F-D-A-D figure"
    return sequence


def lead(name,cells,semitones=0):
    sequence=check(cells,semitones)
    dry=synth.render_synth(name,sequence,base.BPM,"motif_triangle",.72)
    room=lead_room(dry)*.16
    add(room,dry,0,.84)
    room*=.14/max(float(np.sqrt(np.mean(room**2))),.001)
    return room


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/evolving_ostinato"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a=base.bed("evolving_main",base.MAIN,8)
    b=base.bed("evolving_shift",base.SHIFT,8)
    c=base.bed("evolving_return",base.RETURN,4)
    first=lead("evolving_original_figures",CELLS)
    shifted=lead("evolving_figures_shifted",CELLS,2)
    returning=lead("evolving_home_figures",RETURN)
    mix=np.zeros((round((20*base.BAR+3)*SR),2),dtype=np.float32)
    for start,back,melody in [(0,a,first),(8,b,shifted),(16,c,returning)]:
        add(mix,back,start*base.BAR)
        add(mix,melody,start*base.BAR)
    mix=np.tanh(mix*.9)
    mix*=.16/max(float(np.sqrt(np.mean(mix**2))),.001)
    n=round(.04*SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.3*SR):]*=np.linspace(1,0,round(1.3*SR))[:,None]
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    write_ogg(OUT/"evolving_figures.ogg",mix)
    sf.write(OUT/"evolving_figures.wav",mix,SR,subtype="PCM_16")
    metadata=dict(bpm=base.BPM,seconds=len(mix)/SR,max_identical_repeats=2,
                  excluded_figure="F-D-A-D",cells=[dict(notes=notes,durations=durations,repeats=2) for notes,durations in CELLS])
    (OUT/"evolving_figures.json").write_text(json.dumps(metadata,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported evolving original figures: {len(mix)/SR:.1f}s; Godot unchanged",flush=True)


if __name__=="__main__":
    main()
