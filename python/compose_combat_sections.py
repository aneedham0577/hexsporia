"""Standalone combat revision with clearly contrasting sections; never installs."""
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
from audio_palette import SR,add,tone,noise,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/combat_sections"
BPM=140
BEAT=60/BPM
BAR=4*BEAT
B_CHORDS=[
    ("F",8,"F1","C2",["F2","A2","C3","F3"]),
    ("Bb",8,"Bb1","F2",["F2","Bb2","D3","F3"]),
    ("Gm",8,"G1","D2",["D2","G2","Bb2","G3"]),
    ("Asus4",4,"A1","E2",["D2","E2","A2","E3"]),
    ("A",4,"A1","E2",["C#2","E2","A2","E3"]),
]
BREAK_CHORDS=[
    ("Dm",16,"D1","A1",["F2","A2","D3","F3"]),
    ("Gm",8,"G1","D2",["D2","G2","Bb2","G3"]),
    ("Bb",4,"Bb1","F2",["D2","F2","Bb2","F3"]),
    ("Asus4",2,"A1","E2",["D2","E2","A2","E3"]),
    ("A",2,"A1","E2",["C#2","E2","A2","E3"]),
]
B_THEME=[
    [("A3","2"),("C4","2")],[("F4","2"),("E4","4"),("C4","4")],
    [("D4","2"),("F4","2")],[("D4","4"),("C4","4"),("Bb3","2")],
    [("Bb3","2"),("D4","2")],[("G4","2"),("F4","4"),("D4","4")],
    [("E4","1")],[("C#4","2"),("E4","2")],
]


def backing(name,chords,fast):
    flow.BPM=BPM
    flow.BEAT=BEAT
    flow.BAR=BAR
    flow.PROGRESSION=chords
    return flow.backing(name,fast)


def melodic(name,bars):
    seq=[n for bar in bars for n in bar]
    dry=synth.render_synth(name,seq,BPM,"gentle_triangle",.87)
    room=lead_room(dry)*.78
    add(room,dry,0,.22)
    return room


def melody_space(parts):
    result=dict(parts)
    for key,amount in [("pad",.32),("pulse",.22)]:
        band=signal.sosfilt(signal.butter(2,[250,1050],btype="bandpass",fs=SR,output="sos"),parts[key],axis=0)
        result[key]=parts[key]-band*amount
    return result


def balance(section,bars,target):
    section=np.tanh(section*.85)
    rms=np.sqrt(np.mean(section[:round(bars*BAR*SR)]**2))
    return section*target/max(float(rms),.001)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/combat_sections"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a=backing("sections_a",combat.PROGRESSION,True)
    b=backing("sections_b",B_CHORDS,False)
    quiet=backing("sections_break",BREAK_CHORDS,False)
    a_front=melody_space(a)
    b_front=melody_space(b)
    print("Rendered three distinct harmonic/rhythm beds",flush=True)
    lead_a=melodic("sections_a_theme",combat.THEME)
    lead_b=melodic("sections_b_theme",B_THEME)
    break_line=melodic("sections_break_voice",[[(p,"1")] for p in ["A3","D4","F4","D4","Bb3","D4","F4","E4"]])
    def empty(bars):
        return np.zeros((round((bars*BAR+3)*SR),2),dtype=np.float32)
    sections=[]
    intro=empty(4)
    intro_pad=synth.lowpass(a["pad"][:round((4*BAR+1)*SR)],700).copy()
    intro_pad[round(4*BAR*SR):]*=np.linspace(1,0,len(intro_pad)-round(4*BAR*SR))[:,None]
    add(intro,intro_pad,0,.95)
    for step in [0,2]:
        add(intro,tone(.6,100,40,6,.2),step*BAR,.20)
    rise=noise(BAR,1201,400,5000,.05)
    rise*=np.linspace(0,1,len(rise))**2
    add(intro,rise,3*BAR,.16)
    sections.append(("01_intro","Atmospheric intro",4,balance(intro,4,.12)))
    theme=empty(8)
    for key,gain in dict(pad=.90,bass=.44,pulse=.15).items(): add(theme,a_front[key],0,gain)
    add(theme,lead_a,0,.62)
    combat.percussion(theme,0,8,.95)
    sections.append(("02_theme_a","Driving theme A",8,balance(theme,8,.16)))
    response=empty(8)
    for key,gain in dict(pad=1,bass=.34,pulse=.035).items(): add(response,b_front[key],0,gain)
    add(response,lead_b,0,.62)
    combat.percussion(response,0,8,.85,True)
    sections.append(("03_theme_b","Half-time theme B",8,balance(response,8,.15)))
    breakdown=empty(8)
    add(breakdown,synth.lowpass(quiet["pad"],1100),0,.9)
    held=[(root,str(4/beats)) for _,beats,root,_,_ in BREAK_CHORDS]
    drone=synth.render_synth("sections_break_sub",held,BPM,"round",.95)
    add(breakdown,drone,0,.25)
    add(breakdown,break_line,0,.46)
    # No running bass, sequence, snare or hats here: a real change of texture.
    for bar in [0,4,6]: add(breakdown,tone(.5,110,42,7,.1),bar*BAR,.09)
    add(breakdown,rise,7*BAR,.12)
    sections.append(("04_breakdown","Ambient breakdown",8,balance(breakdown,8,.12)))
    returning=empty(8)
    for key,gain in dict(pad=.95,bass=.46,pulse=.15).items(): add(returning,a_front[key],0,gain)
    add(returning,lead_a,0,.64)
    combat.percussion(returning,0,8,1)
    add(returning,tone(.8,110,36.708,5,.3),0,.22)
    sections.append(("05_return","Full theme return",8,balance(returning,8,.17)))
    outro=empty(4)
    held_chord=[("D2","0.25"),("A2","0.25"),("F3","0.25")]
    for i,(p,d) in enumerate(held_chord):
        layer=synth.render_synth(f"sections_outro{i}",[(p,d)],BPM,"pad")
        add(outro,lead_room(layer),0,.25)
    sections.append(("06_outro","D-minor outro",4,balance(outro,4,.11)))
    total_bars=sum(bars for _,_,bars,_ in sections)
    mix=empty(total_bars)
    cursor=0
    metadata=[]
    for filename,label,bars,audio in sections:
        add(mix,audio,cursor*BAR)
        clip=audio.copy()
        n=round(.03*SR)
        clip[:n]*=np.linspace(0,1,n)[:,None]
        clip[-SR:]*=np.linspace(1,0,SR)[:,None]
        write_ogg(OUT/(filename+".ogg"),clip)
        metadata.append(dict(name=label,start_seconds=cursor*BAR,bars=bars))
        cursor+=bars
    mix[:SR]*=np.linspace(0,1,SR)[:,None]
    fade=round(2.5*SR)
    mix[-fade:]*=np.linspace(1,0,fade)[:,None]
    if np.max(np.abs(mix))>.88: mix*=.88/float(np.max(np.abs(mix)))
    write_ogg(OUT/"combat_sections_v2.ogg",mix)
    sf.write(OUT/"combat_sections_v2.wav",mix,SR,subtype="PCM_16")
    (OUT/"sections.json").write_text(json.dumps(dict(bpm=BPM,seconds=len(mix)/SR,sections=metadata),indent=2))
    assert hashes=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported {len(sections)} separate sections and full {len(mix)/SR:.1f}s track; Godot unchanged",flush=True)


if __name__=="__main__":
    main()
