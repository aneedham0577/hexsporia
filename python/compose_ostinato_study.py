"""Fixed F-D-A-D identity over moving chords; one later whole-pattern shift."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import audition_themes as synth
import compose_flowing_study as flow
import compose_combat_theme as combat
from compose_reactor_full import lead_room
from audio_palette import SR,add,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/ostinato_study"
BPM=136
BAR=4*60/BPM
PATTERN=["F4","D4","A3","D4"]
MAIN=[("Dm",8,"D1","A1",["F2","A2","D3","A3"]),
      ("Bb",8,"Bb1","F2",["F2","Bb2","D3","F3"]),
      ("F",8,"F1","C2",["F2","A2","C3","F3"]),
      ("Csus2",8,"C2","G2",["G2","C3","D3","G3"])]
SHIFT=[("Em",8,"E1","B1",["G2","B2","E3","B3"]),
       ("C",8,"C2","G2",["G2","C3","E3","G3"]),
       ("G",8,"G1","D2",["G2","B2","D3","G3"]),
       ("Dsus2",8,"D2","A2",["A2","D3","E3","A3"])]
RETURN=[MAIN[0],("Bb",4,*MAIN[1][2:]),("Dm",4,*MAIN[0][2:])]


def bed(name,chords,bars):
    flow.BPM=BPM
    flow.BEAT=60/BPM
    flow.BAR=BAR
    flow.PROGRESSION=chords
    parts=flow.backing(name,False)
    pad=parts["pad"]
    pad=.60*pad+.40*synth.lowpass(np.tanh(pad*5),1800)
    band=signal.sosfilt(signal.butter(2,[250,1200],btype="bandpass",fs=SR,output="sos"),pad,axis=0)
    pad-=band*.42
    mix=np.zeros((round((bars*BAR+3)*SR),2))
    add(mix,pad,0,.7)
    add(mix,parts["bass"],0,.44)
    combat.BPM=BPM
    combat.BEAT=60/BPM
    combat.BAR=BAR
    combat.percussion(mix,0,bars,.85)
    # The ostinato itself provides the upper movement; omit the old sequencer.
    mix*=.12/max(float(np.sqrt(np.mean(mix**2))),.001)
    return mix


def pattern(name,pitches,bars):
    sequence=[(p,"8") for _ in range(bars*2) for p in pitches]
    dry=synth.render_synth(name,sequence,BPM,"motif_triangle",.72)
    room=lead_room(dry)*.16
    add(room,dry,0,.84)
    room*=.14/max(float(np.sqrt(np.mean(room**2))),.001)
    return room


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/ostinato_study"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a=bed("ostinato_main",MAIN,8)
    b=bed("ostinato_shift",SHIFT,8)
    c=bed("ostinato_return",RETURN,4)
    first=pattern("ostinato_f_d_a_d",PATTERN,8)
    shifted=pattern("ostinato_g_e_b_e",["G4","E4","B3","E4"],8)
    returning=pattern("ostinato_home",PATTERN,4)
    mix=np.zeros((round((20*BAR+3)*SR),2),dtype=np.float32)
    for start,back,lead in [(0,a,first),(8,b,shifted),(16,c,returning)]:
        add(mix,back,start*BAR)
        add(mix,lead,start*BAR)
    mix=np.tanh(mix*.9)
    mix*=.16/max(float(np.sqrt(np.mean(mix**2))),.001)
    n=round(.04*SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.3*SR):]*=np.linspace(1,0,round(1.3*SR))[:,None]
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    write_ogg(OUT/"fixed_pattern_demo.ogg",mix)
    sf.write(OUT/"fixed_pattern_demo.wav",mix,SR,subtype="PCM_16")
    meta=dict(bpm=BPM,seconds=len(mix)/SR,pattern=PATTERN,shifted_pattern=["G4","E4","B3","E4"],
              sections=[dict(name="Fixed figure, changing chords",seconds=0),dict(name="Whole figure shifted up",seconds=8*BAR),
                        dict(name="Original figure returns",seconds=16*BAR)])
    (OUT/"fixed_pattern_demo.json").write_text(json.dumps(meta,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported fixed-pattern example: {len(mix)/SR:.1f}s; Godot unchanged",flush=True)


if __name__=="__main__":
    main()
