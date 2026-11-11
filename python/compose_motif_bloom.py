"""Brighter modal harmony and developing phrases for the standalone motif study."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import compose_motif_study as motif
import audition_themes as synth
import compose_combat_theme as combat
from compose_reactor_full import lead_room,pad_filter
from audio_palette import SR,add,tone,noise,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/motif_bloom"
BPM=motif.BPM
BAR=motif.BAR
DM=("Dm",8,"D1","A1",["F2","A2","D3","A3"])
G=("G",8,"G1","D2",["G2","B2","D3","G3"])
F=("F",8,"F1","C2",["F2","A2","C3","F3"])
C=("C",8,"C2","G2",["E2","G2","C3","G3"])
BB=("Bb",8,"Bb1","F2",["F2","Bb2","D3","F3"])
MAIN=[DM,G,F,C]
ANSWER=[BB,F,G,DM]


def cell(root,third=3):
    return [(motif.pitch(root+(third if interval==3 else interval)),duration) for interval,duration in motif.MOTIF]


# Statement -> familiar rhythm on a major chord -> descending extension -> answer.
MELODY=(cell(62)+cell(55,4)+
    [("A4","2"),("G4","4"),("F4","4"),("C4","d2"),("A3","4")]+
    [("G3","4"),("C4","4"),("E4","2"),("D4","4"),("E4","4"),("C4","2")])
B_MELODY=(
    [("F4","d2"),("D4","4"),("Bb3","2"),("D4","2")]+
    [("C4","4"),("F4","4"),("A4","2"),("G4","4"),("F4","4"),("C4","2")]+
    [("B3","2"),("D4","4"),("G4","4"),("D4","2"),("B3","2")]+
    [("A3","4"),("D4","4"),("F4","2"),("E4","4"),("D4","4"),("A3","2")])
RETURN=(cell(62)+
    [("G3","d4"),("B3","8"),("D4","2"),("B3","4"),("A3","4"),("G3","2")]+
    [("A4","d2"),("G4","4"),("F4","2"),("C4","2")]+
    [("E4","4"),("G4","4"),("E4","2"),("D4","2"),("C4","2")])


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/motif_bloom"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected+=[ROOT/"godot/assets/scripts/audio_manager.gd"]
    protected+=list((ROOT/"docs/audio/workbench/motif_study").glob("*.ogg"))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a,pad=motif.bed("bloom_main",chords=MAIN)
    b,_=motif.bed("bloom_answer",chords=ANSWER)
    print("Rendered brighter modal harmony",flush=True)
    lead=motif.lead("bloom_lead",sequence=MELODY)
    answer=motif.lead("bloom_answer_lead",sequence=B_MELODY)
    returning=motif.lead("bloom_return",sequence=RETURN)
    bridge=motif.lead("bloom_augmented_hook",[62],2)
    mix=np.zeros((round((36*BAR+3)*SR),2),dtype=np.float32)
    intro=pad[:round(4*BAR*SR)].copy()
    n=round(.2*SR)
    intro[-n:]*=np.linspace(1,0,n)[:,None]
    add(mix,synth.lowpass(intro,800),0,.6)
    combat.percussion(mix,0,4,.45,True)
    add(mix,a,4*BAR)
    add(mix,lead,4*BAR)
    add(mix,b,12*BAR)
    add(mix,answer,12*BAR)
    # A slower recollection over Dm -> F gives the motif breathing room.
    for i in range(4):
        seq=[(DM[4][i],"0.5"),(F[4][i],"0.5")]
        voice=synth.render_synth("bloom_bridge_pad"+str(i),seq,BPM,"pad")
        add(mix,lead_room(pad_filter(voice)),20*BAR,.13)
    add(mix,bridge,20*BAR,.9)
    combat.percussion(mix,20,4,.6,True)
    add(mix,a,24*BAR,1.03)
    add(mix,returning,24*BAR,1.03)
    add(mix,tone(.7,130,36.708,6,.3),24*BAR,.2)
    for note in [50,57,65]:
        voice=synth.render_synth("bloom_outro"+str(note),[(motif.pitch(note),"0.25")],BPM,"pad")
        add(mix,lead_room(voice),32*BAR,.13)
    rise=noise(BAR,1600,350,6500,.05)*np.linspace(0,1,round(BAR*SR))**2
    add(mix,rise,3*BAR,.13)
    add(mix,rise,23*BAR,.13)
    mix[:round(.6*SR)]*=np.linspace(0,1,round(.6*SR))[:,None]
    mix[-round(2.5*SR):]*=np.linspace(1,0,round(2.5*SR))[:,None]
    mix=motif.set_level(np.tanh(mix*.95),.16)
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    def save(name,data):
        clip=data.copy()
        n=round(.03*SR)
        clip[:n]*=np.linspace(0,1,n)[:,None]
        clip[-round(.6*SR):]*=np.linspace(1,0,round(.6*SR))[:,None]
        write_ogg(OUT/(name+".ogg"),clip)
    save("signal_bloom_full",mix)
    sf.write(OUT/"signal_bloom_full.wav",mix,SR,subtype="PCM_16")
    save("signal_bloom_theme",mix[round(4*BAR*SR):round(20*BAR*SR)])
    metadata=dict(bpm=BPM,seconds=len(mix)/SR,main_chords=[c[0] for c in MAIN],answer_chords=[c[0] for c in ANSWER],
                  minor_home="D minor",major_chords_per_cycle=3,lead_stem_rms=motif.rms(lead),backing_stem_rms=motif.rms(a),
                  peak=float(np.max(np.abs(mix))))
    (OUT/"signal_bloom.json").write_text(json.dumps(metadata,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported developing-motif variation: {len(mix)/SR:.1f}s; earlier tracks and Godot unchanged",flush=True)


if __name__=="__main__":
    main()
