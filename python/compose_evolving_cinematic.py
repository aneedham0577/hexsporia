"""Standalone evolving figures with longer-note sections, bold chords and lead edge."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import audition_themes as synth
import compose_evolving_ostinato as figures
import compose_ostinato_study as base
import compose_flowing_study as flow
import compose_combat_theme as combat
from compose_reactor_full import lead_room
from audio_palette import SR,add,write_ogg
from skills.generate_midi import parse_duration,parse_pitch

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/evolving_cinematic"
BPM=base.BPM
BAR=base.BAR
MAIN=[("Dm(add9)",8,"D1","A1",["F2","A2","E3","D4"]),
      ("Bbmaj7",8,"Bb1","F2",["F2","A2","D3","F3"]),
      ("F(add9)",8,"F1","C2",["F2","A2","C3","G3"]),
      ("Csus2",8,"C2","G2",["G2","C3","D3","G3"])]
SHIFT=[("Em(add9)",8,"E1","B1",["G2","B2","F#3","E4"]),
       ("Cmaj7",8,"C2","G2",["G2","B2","E3","G3"]),
       ("G(add9)",8,"G1","D2",["G2","B2","D3","A3"]),
       ("Dsus2",8,"D2","A2",["A2","D3","E3","A3"])]
RETURN=[MAIN[0],("Bbmaj7",4,*MAIN[1][2:]),("Dm(add9)",4,*MAIN[0][2:])]
LONG_CELLS=[figures.CELLS[i] for i in [0,2,4,6]]


def level(wave,target):
    return wave*target/max(float(np.sqrt(np.mean(wave**2))),.000001)


def bed(name,chords,bars,half=False):
    flow.BPM=BPM
    flow.BEAT=60/BPM
    flow.BAR=BAR
    flow.PROGRESSION=chords
    parts=flow.backing(name,False)
    pad=parts["pad"]
    pad=.55*pad+.45*synth.lowpass(np.tanh(pad*5.2),2200)
    # A smaller notch than the preceding mix retains the chord body's presence.
    band=signal.sosfilt(signal.butter(2,[300,900],btype="bandpass",fs=SR,output="sos"),pad,axis=0)
    pad-=band*.22
    pad=level(pad,.14)
    bass=level(parts["bass"],.062)
    drums=np.zeros((round((bars*BAR+3)*SR),2))
    combat.BPM=BPM
    combat.BEAT=60/BPM
    combat.BAR=BAR
    combat.percussion(drums,0,bars,.85,half)
    drums=level(drums,.045)
    mix=drums.copy()
    add(mix,pad)
    add(mix,bass)
    return mix,pad


def sequence(cells,semitones=0,stretch=1):
    checked=figures.check(cells,semitones)
    if stretch==1:
        return checked
    return [(p,str(4/(parse_duration(d)*stretch))) for p,d in checked]


def lead(name,cells,semitones=0,stretch=1):
    notes=sequence(cells,semitones,stretch)
    dry=synth.render_synth(name,notes,BPM,"motif_triangle",.88 if stretch==2 else .74)
    edge=synth.render_synth(name+"_edge",notes,BPM,"warm_saw",.88 if stretch==2 else .74)
    edge=signal.sosfilt(signal.butter(2,[450,3000],btype="bandpass",fs=SR,output="sos"),edge,axis=0)
    dry=.78*dry+.22*np.tanh(edge*3.2)
    result=lead_room(dry)*.18
    add(result,dry,0,.82)
    return level(result,.15)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/evolving_cinematic"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    protected += list((ROOT/"docs/audio/workbench/evolving_ostinato").glob("*.ogg"))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a,pad=bed("cinematic_figures_main",MAIN,8)
    held,_=bed("cinematic_figures_held",MAIN,8,True)
    b,_=bed("cinematic_figures_shift",SHIFT,8)
    c,_=bed("cinematic_figures_return",RETURN,4)
    print("Rendered prominent cinematic chords and contrasting percussion",flush=True)
    first=lead("cinematic_figures_lead",figures.CELLS)
    longer=lead("cinematic_figures_long_notes",LONG_CELLS,stretch=2)
    shifted=lead("cinematic_figures_shifted_lead",figures.CELLS,2)
    returning=lead("cinematic_figures_home",figures.RETURN)
    mix=np.zeros((round((28*BAR+3)*SR),2),dtype=np.float32)
    for start,back,melody in [(0,a,first),(8,held,longer),(16,b,shifted),(24,c,returning)]:
        add(mix,back,start*BAR)
        add(mix,melody,start*BAR)
    mix=np.tanh(mix*.85)
    mix=level(mix,.17)
    n=round(.04*SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.4*SR):]*=np.linspace(1,0,round(1.4*SR))[:,None]
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    write_ogg(OUT/"cinematic_figures.ogg",mix)
    sf.write(OUT/"cinematic_figures.wav",mix,SR,subtype="PCM_16")
    # Chord-only excerpt makes the revised backing progression easy to inspect.
    chord_preview=pad.copy()
    chord_preview[:n]*=np.linspace(0,1,n)[:,None]
    chord_preview[-SR:]*=np.linspace(1,0,SR)[:,None]
    write_ogg(OUT/"cinematic_chords.ogg",chord_preview)
    metadata=dict(bpm=BPM,seconds=len(mix)/SR,max_identical_repeats=2,
        chords=[chord[0] for chord in MAIN],pad_stem_rms=.14,lead_stem_rms=.15,
        sections=[dict(name="Evolving figures",seconds=0),dict(name="Double-length notes and half-time percussion",seconds=8*BAR),
                  dict(name="Shifted figures",seconds=16*BAR),dict(name="Developed return",seconds=24*BAR)])
    (OUT/"cinematic_figures.json").write_text(json.dumps(metadata,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported cinematic variation: {len(mix)/SR:.1f}s; Godot and earlier version unchanged",flush=True)


if __name__=="__main__":
    main()
