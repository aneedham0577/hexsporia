"""Flowing chord bed plus a separate rhythmic synth over the approved triangle lead."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import audition_themes as synth
from compose_cinematic_study import rhythm,phrase
from compose_reactor_full import lead_room,pad_filter
from audio_palette import SR,add,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/cinematic_study/flowing"
BPM=118
BEAT=60/BPM
BAR=4*BEAT
# Chord, duration in beats, root, fifth, four voices. Common tones stay in place.
PROGRESSION=[
    ("Dm",8,"D1","A1",["F2","A2","D3","A3"]),
    ("F",4,"F1","C2",["F2","A2","C3","A3"]),
    ("C",4,"C2","G2",["E2","G2","C3","G3"]),
    ("Gm",4,"G1","D2",["D2","G2","Bb2","G3"]),
    ("Bb",4,"Bb1","F2",["D2","F2","Bb2","F3"]),
    ("Asus4",4,"A1","E2",["D2","E2","A2","E3"]),
    ("A",2,"A1","E2",["C#2","E2","A2","E3"]),
    ("Dm",2,"D1","A1",["D2","F2","A2","D3"]),
]


def legato_voice(name,sequence,pan):
    # The provided skill writes the MIDI. Its note events drive a continuous
    # oscillator: no new attack/phase reset at chord boundaries or common tones.
    events=synth.events(synth.make_midi(name,sequence,BPM))
    length=max(start+duration for start,duration,_ in events)
    frequencies=np.zeros(round((length+1)*SR))
    previous=None
    for start,duration,note in events:
        a=round(start*SR)
        b=round((start+duration)*SR)
        target=440*2**((note-69)/12)
        frequencies[a:b]=target
        if previous is not None and previous!=target:
            n=min(round(.12*SR),b-a)
            curve=np.linspace(0,1,n)
            curve=curve*curve*(3-2*curve)
            frequencies[a:a+n]=np.exp(np.log(previous)*(1-curve)+np.log(target)*curve)
        previous=target
    frequencies[round(length*SR):]=previous
    t=np.arange(len(frequencies))/SR
    wave=np.zeros(len(t))
    for detune in [-6,6]:
        phase=2*np.pi*np.cumsum(frequencies*2**(detune/1200))/SR
        for harmonic in range(1,17):
            wave+=np.sin(harmonic*phase)*(-1)**(harmonic+1)/harmonic**1.5*.28
    wave=synth.lowpass(wave,1800)
    envelope=np.minimum(t/.8,1)*np.exp(-np.maximum(t-length,0)*6)
    wave*=envelope
    result=np.zeros((len(wave),2))
    add(result,wave,0,1,pan)
    return result


def backing(name,fast=False):
    voices=[[],[],[],[]]
    bass=[]
    sequence=[]
    for chord,beats,root,fifth,pitches in PROGRESSION:
        duration=str(4/beats)
        for i,pitch in enumerate(pitches):
            voices[i].append((pitch,duration))
        for step in range(round(beats*2)):
            bass.append((fifth if step%8==6 else root,"8"))
        steps=round(beats*(4 if fast else 2))
        for step in range(steps):
            pitch=pitches[[1,2,1,3,1,2,0,2][step%8]]
            sequence.append((pitch[:-1]+str(int(pitch[-1])+1),"16" if fast else "8"))
    pad=sum(legato_voice(name+f"_voice{i}",voice,p) for i,(voice,p) in enumerate(zip(voices,[-.65,-.2,.2,.65])))
    pad=lead_room(pad_filter(pad))
    pad=.72*pad+.28*synth.lowpass(np.tanh(pad*3.3),1700)
    low=synth.render_synth(name+"_bass",bass,BPM,"reese",.62)
    pulse=synth.render_synth(name+"_sequence",sequence,BPM,"silk",.24)
    pulse=synth.lowpass(pulse,2600)
    return dict(pad=pad,bass=low,pulse=synth.space(pulse))


def main():
    global OUT
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--balanced",action="store_true",help="Lift quiet sections and clarify the rhythmic synth")
    parser.add_argument("--output-dir",type=Path,help="Write renders to this directory")
    args=parser.parse_args()
    if args.output_dir:
        OUT=args.output_dir.resolve()
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/flowing_study"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"docs/audio/cinematic_study").glob("*.ogg"))
    protected+=list((ROOT/"godot/assets/audio/music").glob("*.ogg"))
    if args.balanced:
        protected += [OUT/name for name in ["flowing_horizon.ogg","flowing_horizon_preview.ogg","chords_and_sequence.ogg"] if (OUT/name).exists()]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    normal=backing("flowing_main")
    print("Rendered continuous chords and rhythmic synth",flush=True)
    fast=backing("flowing_return",True)
    lead=phrase("flowing_triangle_motif",["D4","A3","D4","E4"],.60)
    answer=phrase("flowing_triangle_answer",["F4","C4","D4","E4"],.60)
    mix=np.zeros((round((32*BAR+3)*SR),2),dtype=np.float32)
    def place(parts,start,pad,bass,pulse,beat):
        for key,gain in dict(pad=pad,bass=bass,pulse=pulse).items():
            add(mix,parts[key],start*BAR,gain)
        if beat:
            rhythm(mix,start,8,beat)
    place(normal,0,.95 if args.balanced else .85,.26 if args.balanced else .18,.055 if args.balanced else .025,.30 if args.balanced else .20)
    place(normal,8,.9,.34,.14 if args.balanced else .10,.70)
    add(mix,lead,8*BAR,.48)
    place(fast,16,1,.38,.14 if args.balanced else .105,.85)
    add(mix,answer,16*BAR,.46)
    place(normal,24,.95 if args.balanced else .85,.24 if args.balanced else .18,.055 if args.balanced else .03,.28 if args.balanced else .20)
    mix*=np.minimum(np.arange(len(mix))/SR/(.7 if args.balanced else 1.5),1)[:,None]
    mix*=np.clip((32*BAR+1.5-np.arange(len(mix))/SR)/((2 if args.balanced else 4)*BAR),0,1)[:,None]
    mix=np.tanh(mix*.85)
    target=.16 if args.balanced else .145
    mix*=target/max(float(np.sqrt(np.mean(mix**2))),.001)
    if np.max(np.abs(mix))>.88:
        mix*=.88/float(np.max(np.abs(mix)))
    suffix="_balanced" if args.balanced else ""
    path=OUT/("flowing_horizon"+suffix+".ogg")
    write_ogg(path,mix)
    sf.write(path.with_suffix(".wav"),mix,SR,subtype="PCM_16")
    preview=mix[round(8*BAR*SR):round(24*BAR*SR)].copy()
    n=round(.04*SR)
    preview[:n]*=np.linspace(0,1,n)[:,None]
    preview[-n:]*=np.linspace(1,0,n)[:,None]
    write_ogg(OUT/("flowing_horizon_preview"+suffix+".ogg"),preview)
    # Expose the requested two layers alone for a direct transition/rhythm check.
    layers=np.zeros((round((8*BAR+3)*SR),2))
    add(layers,normal["pad"],0,.9)
    add(layers,normal["pulse"],0,.14 if args.balanced else .10)
    layers*=.145/max(float(np.sqrt(np.mean(layers**2))),.001)
    layers[-SR:]*=np.linspace(1,0,SR)[:,None]
    write_ogg(OUT/("chords_and_sequence"+suffix+".ogg"),layers)
    meta=dict(bpm=BPM,seconds=len(mix)/SR,chords=[dict(chord=c,beats=b) for c,b,*_ in PROGRESSION],
              pad_transition_ms=120,pad_retrigger=False,mix_revision="balanced" if args.balanced else "original",
              peak=float(np.max(np.abs(mix))),rms=float(np.sqrt(np.mean(mix**2))))
    path.with_suffix(".json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported flowing study: {len(mix)/SR:.1f}s; previous tracks preserved",flush=True)


if __name__=="__main__":
    main()
