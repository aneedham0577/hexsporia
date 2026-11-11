"""140 BPM combat companion to Flowing Horizon, with its own melodic themes."""
from pathlib import Path
import json
import numpy as np
import soundfile as sf
import audition_themes as synth
import compose_flowing_study as flow
from compose_reactor_full import lead_room
from audio_palette import SR,add,tone,noise,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"temp/audio/final/combat"
BPM=140
BEAT=60/BPM
BAR=4*BEAT
PROGRESSION=[
    ("Dm",4,"D1","A1",["F2","A2","D3","A3"]),
    ("Dm",4,"D1","A1",["F2","A2","D3","F3"]),
    ("Bb",4,"Bb1","F2",["F2","Bb2","D3","F3"]),
    ("C",4,"C2","G2",["E2","G2","C3","G3"]),
    ("Gm",4,"G1","D2",["D2","G2","Bb2","G3"]),
    ("Bb",4,"Bb1","F2",["D2","F2","Bb2","F3"]),
    ("Asus4",2,"A1","E2",["D2","E2","A2","E3"]),
    ("A",2,"A1","E2",["C#2","E2","A2","E3"]),
    ("Dm",4,"D1","A1",["D2","F2","A2","D3"]),
]
THEME=[
    [("D4","d4"),("A3","8"),("D4","4"),("F4","4")],
    [("E4","4"),("D4","4"),("A3","2")],
    [("F4","d4"),("D4","8"),("F4","4"),("Bb4","4")],
    [("G4","2"),("E4","4"),("D4","4")],
    [("D4","d4"),("F4","8"),("G4","2")],
    [("F4","4"),("D4","4"),("Bb3","4"),("D4","4")],
    [("E4","2"),("C#4","4"),("E4","4")],
    [("D4","d2"),("A3","4")],
]
ANSWER=[
    [("A3","4"),("D4","4"),("F4","2")],
    [("G4","4"),("F4","4"),("E4","4"),("D4","4")],
    [("D4","d4"),("F4","8"),("Bb4","2")],
    [("G4","4"),("E4","4"),("C4","2")],
    [("Bb3","4"),("D4","4"),("G4","2")],
    [("F4","2"),("D4","4"),("Bb3","4")],
    [("E4","2"),("C#4","2")],
    [("D4","2"),("F4","4"),("D4","4")],
]


def melodic(name,bars,gate=.87):
    seq=[note for bar in bars for note in bar]
    return lead_room(synth.render_synth(name,seq,BPM,"gentle_triangle",gate))


def percussion(mix,start,bars,intensity=1,half=False):
    kick=tone(.27,165,43,18,.25)
    snare=noise(.2,910,800,8000,24)+tone(.2,190,145,25,.25)*.4
    hat=noise(.055,911,5500,12500,70)
    tom=tone(.25,145,72,15,.28)
    metal=synth.lowpass(noise(.16,912,2200,13000,18),6500)
    for bar in range(bars):
        base=(start+bar)*BAR
        for step in ([0,2.5] if half else [0,.75,1.5,2,2.75,3.5]):
            add(mix,kick,base+step*BEAT,.30*intensity)
        for step in ([2] if half else [1,3]):
            add(mix,snare,base+step*BEAT,.23*intensity,.08)
        steps=4 if half else 16
        for step in range(steps):
            add(mix,hat,base+step*(4/steps)*BEAT,(.032 if step%4==0 else .017)*intensity,-.28)
        if not half:
            add(mix,metal,base+3.5*BEAT,.045*intensity,.35)
        if bar%4==3:
            for step in range(4):
                add(mix,tom,base+(3+step*.25)*BEAT,(.06+.025*step)*intensity,(step-1.5)*.15)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/final/combat/scores"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    flow.BPM=BPM
    flow.BEAT=BEAT
    flow.BAR=BAR
    flow.PROGRESSION=PROGRESSION
    normal=flow.backing("combat_motion")
    print("Rendered combat pads, bass and sequence",flush=True)
    fast=flow.backing("combat_drive",True)
    for part in [normal,fast]:
        part["bass"] = .7*part["bass"]+.3*synth.lowpass(np.tanh(part["bass"]*4),1600)
    lead=melodic("combat_theme",THEME)
    answer=melodic("combat_answer",ANSWER)
    counter=melodic("combat_counter",[
        [("A3","1")],[("F3","1")],[("D4","1")],[("G3","1")],
        [("Bb3","1")],[("F3","1")],[("E3","1")],[("A3","1")]],.6)
    mix=np.zeros((round((44*BAR+3)*SR),2),dtype=np.float32)
    def place(parts,start,pad=.9,bass=.42,pulse=.13):
        for key,gain in dict(pad=pad,bass=bass,pulse=pulse).items():
            add(mix,parts[key],start*BAR,gain)
    # Four-bar intro: percussion enters immediately, theme arrives at bar five.
    intro_samples=round(4*BAR*SR)
    for key,gain in dict(pad=.85,bass=.36,pulse=.10).items():
        part=normal[key][:intro_samples].copy()
        part[-round(.1*SR):]*=np.linspace(1,0,round(.1*SR))[:,None]
        add(mix,part,0,gain)
    percussion(mix,0,4,.75)
    place(fast,4)
    add(mix,lead,4*BAR,.46)
    percussion(mix,4,8,.95)
    place(fast,12,pad=.9,bass=.44,pulse=.14)
    add(mix,answer,12*BAR,.46)
    add(mix,counter,12*BAR,.18)
    percussion(mix,12,8,1)
    place(normal,20,pad=.95,bass=.34,pulse=.09)
    add(mix,counter,20*BAR,.30)
    percussion(mix,20,8,.65,True)
    place(fast,28,pad=1,bass=.46,pulse=.15)
    add(mix,lead,28*BAR,.48)
    add(mix,counter,28*BAR,.17)
    percussion(mix,28,8,1)
    place(normal,36,pad=.85,bass=.28,pulse=.065)
    percussion(mix,36,4,.55,True)
    for start in [3*BAR,27*BAR]:
        rise=noise(BAR,913,400,6000,.05)
        rise*=np.linspace(0,1,len(rise))**2
        add(mix,rise,start,.12)
    mix*=np.minimum(np.arange(len(mix))/SR/.12,1)[:,None]
    mix*=np.clip((44*BAR+1.5-np.arange(len(mix))/SR)/(3*BAR),0,1)[:,None]
    mix=np.tanh(mix*.85)
    mix*=.16/max(float(np.sqrt(np.mean(mix**2))),.001)
    if np.max(np.abs(mix))>.88:
        mix*=.88/float(np.max(np.abs(mix)))
    path=OUT/"combat_theme.ogg"
    write_ogg(path,mix)
    sf.write(path.with_suffix(".wav"),mix,SR,subtype="PCM_16")
    preview=mix[round(4*BAR*SR):round(20*BAR*SR)].copy()
    n=round(.04*SR)
    preview[:n]*=np.linspace(0,1,n)[:,None]
    preview[-n:]*=np.linspace(1,0,n)[:,None]
    write_ogg(OUT/"combat_preview.ogg",preview)
    path.with_suffix(".json").write_text(json.dumps(dict(bpm=BPM,seconds=len(mix)/SR,
        intro_bars=4,loop_end_bar=36,peak=float(np.max(np.abs(mix))),
        rms=float(np.sqrt(np.mean(mix**2)))),indent=2))
    print(f"Exported combat theme: {len(mix)/SR:.1f}s at {BPM} BPM",flush=True)


if __name__=="__main__":
    main()
