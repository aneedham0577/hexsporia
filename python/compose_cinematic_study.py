"""Spacious, mysterious game-score study with a moving industrial undercurrent.

All MIDI is written by the bundled skill through audition_themes.render_synth.
Only broad arrangement principles are taken from the archived Menu/Launch
references; the notes, harmony, sounds and audio here are original.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import audition_themes as synth
from compose_reactor_full import lead_room, pad_filter
from audio_palette import SR, add, tone, noise, write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/cinematic_study"
BPM=118
BEAT=60/BPM
BAR=4*BEAT
DM=("D1","A1",["F2","A2","E3","D4"])
BB=("Bb1","F2",["F2","A2","D3","Bb3"])
GM=("G1","D2",["G2","Bb2","D3","F3"])
CS=("C2","G2",["G2","C3","D3","G3"])
FM=("F1","C2",["F2","A2","C3","G3"])
MAIN=[DM,BB,GM,CS]
OPEN=[BB,FM,DM,CS]
ENDING=[DM,BB,DM,DM]
FORM=[("Atmosphere and gradual pulse",0), ("Spacious main motif",8),
      ("Open harmony and answering voice",16),("Expanded return",24),
      ("Dissolving outro",32)]


def stems(name,chords):
    voices=[[],[],[],[]]
    bass=[]
    pulse=[]
    for root,fifth,chord in chords:
        for i,pitch in enumerate(chord):
            voices[i].append((pitch,"0.5"))
        bass += [(root,"8"),(root,"8"),(root,"4"),(fifth,"8"),(root,"d4")]*2
        pulse += [(chord[i],"8") for i in [0,1,2,1,0,2,1,2]]*2
    pad=sum(synth.render_synth(name+f"_pad{i}",seq,BPM,"pad")*.17 for i,seq in enumerate(voices))
    pad=lead_room(pad_filter(pad))
    pad=.72*pad+.28*synth.lowpass(np.tanh(pad*4),1700)
    low=synth.render_synth(name+"_bass",bass,BPM,"reese",.62)
    low=.72*low+.28*synth.lowpass(np.tanh(low*3),1700)
    movement=synth.render_synth(name+"_pulse",pulse,BPM,"analog",.30)
    return dict(pad=pad,bass=low,pulse=synth.space(movement))


def phrase(name,pitches,gate=.66):
    # One note per two-bar slot; its gate deliberately leaves silence before
    # the next note. Reverb carries the transition rather than continuous lead.
    seq=[(pitch,"0.5") for pitch in pitches]
    return lead_room(synth.render_synth(name,seq,BPM,"gentle_triangle",gate))


def rhythm(mix,start,bars,level):
    kick=tone(.35,125,42,13,.12)
    tick=synth.lowpass(noise(.16,620,700,6000,25),2400)
    hat=noise(.055,621,4500,10500,65)
    for bar in range(bars):
        base=(start+bar)*BAR
        for step in ([0,1.75,2.5] if bar%2==0 else [0,1.5,3]):
            add(mix,kick,base+step*BEAT,.25*level)
        for step in [1.5,3.5]:
            add(mix,tick,base+step*BEAT,.055*level,.25)
        for step in range(8):
            add(mix,hat,base+step*.5*BEAT,(.013 if step%2 else .02)*level,-.3)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/cinematic_study"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio/music").glob("*.ogg"))
    protected+=list((ROOT/"docs/audio/reactor_signal").glob("*.ogg"))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    parts={}
    for name,chords in [("main",MAIN),("open",OPEN),("ending",ENDING)]:
        parts[name]=stems("cinematic_"+name,chords)
        print("Rendered "+name+" textures",flush=True)
    lead=phrase("cinematic_main_motif",["D4","F4","G4","D4"])
    returning=phrase("cinematic_expanded_motif",["D4","F4","A4","G4"],.72)
    answers=phrase("cinematic_main_answers",["A3","D4","Bb3","G3"],.35)
    open_voice=phrase("cinematic_open_voice",["D4","C4","A3","G3"],.65)
    hints=phrase("cinematic_intro_hints",["D4","F4","D4","D4"],.18)
    mix=np.zeros((round((40*BAR+3)*SR),2),dtype=np.float32)
    def place(name,start,pad,bass,pulse,beat):
        for key,gain in dict(pad=pad,bass=bass,pulse=pulse).items():
            add(mix,parts[name][key],start*BAR,gain)
        if beat:
            rhythm(mix,start,8,beat)
    add(mix,synth.lowpass(parts["main"]["pad"],950),0,.9)
    for key,gain in [("bass",.25),("pulse",.028)]:
        layer=parts["main"][key].copy()
        layer*=np.clip((np.arange(len(layer))/SR-2*BAR)/(4*BAR),0,1)[:,None]
        add(mix,layer,0,gain)
    # Only the last two hints appear in the introduction, matching Gm and C.
    add(mix,hints[round(4*BAR*SR):],4*BAR,.18)
    rhythm(mix,4,4,.35)
    place("main",8,.9,.37,.03,.75)
    add(mix,lead,8*BAR,.48)
    # Harmony answers arrive in the second bar of each chord, with brief overlap
    # and then space alone. They do not constantly shadow the main motif.
    add(mix,answers,(8*BAR)+4*BEAT,.32)
    place("open",16,.85,.31,.025,.55)
    add(mix,open_voice,16*BAR,.40)
    place("main",24,1,.40,.04,.90)
    add(mix,returning,24*BAR,.48)
    add(mix,answers,(24*BAR)+4*BEAT,.34)
    place("ending",32,.85,.19,.012,.2)
    # Fewer attacks and slower harmonic motion; filter and density carry the arc.
    mix*=np.minimum(np.arange(len(mix))/SR/1.6,1)[:,None]
    fade=np.clip((40*BAR+1.5-np.arange(len(mix))/SR)/(4*BAR),0,1)
    mix*=fade[:,None]
    mix=np.tanh(mix*.85)
    mix*=.145/max(float(np.sqrt(np.mean(mix**2))),.001)
    if np.max(np.abs(mix))>.88:
        mix*=.88/float(np.max(np.abs(mix)))
    path=OUT/"mysterious_horizon.ogg"
    write_ogg(path,mix)
    sf.write(path.with_suffix(".wav"),mix,SR,subtype="PCM_16")
    preview=mix[round(8*BAR*SR):round(24*BAR*SR)].copy()
    n=round(.04*SR)
    preview[:n]*=np.linspace(0,1,n)[:,None]
    preview[-n:]*=np.linspace(1,0,n)[:,None]
    write_ogg(OUT/"mysterious_horizon_preview.ogg",preview)
    metadata=dict(title="Mysterious Horizon",bpm=BPM,seconds=len(mix)/SR,
                  main_lead_notes_per_eight_bars=4,lead_note_slot_beats=8,
                  lead_gate=.66,sections=[dict(name=name,start_seconds=start*BAR) for name,start in FORM],
                  rms=float(np.sqrt(np.mean(mix**2))),peak=float(np.max(np.abs(mix))))
    path.with_suffix(".json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported cinematic study: {len(mix)/SR:.1f}s; existing tracks preserved",flush=True)


if __name__=="__main__":
    main()
