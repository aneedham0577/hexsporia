"""Reactor Signal full arrangement, using the bundled skill for all MIDI writing."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import audition_themes as synth
from audition_variations import harmonic_signal
from audio_palette import SR, add, tone, noise, write_ogg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"docs/audio/reactor_signal"
BPM = 118
BEAT = 60/BPM
BAR = 4*BEAT
FORM = [("Atmospheric intro",0,8),("Main theme",8,8),("Harmony answer",16,8),
        ("Contrasting section",24,8),("Ambient breakdown",32,8),
        ("Rebuild",40,8),("Final return",48,16),("Outro",64,8)]


def pan(wave,position):
    """Separate melodic parts without hard-panning either voice."""
    mid=wave.mean(axis=1)
    side=(wave[:,0]-wave[:,1])*.2
    return np.column_stack((mid*np.sqrt(1-position)+side,mid*np.sqrt(1+position)-side))


def pad_filter(wave):
    return signal.sosfilt(signal.butter(2,140,btype="highpass",fs=SR,output="sos"),wave,axis=0)


def delay_filter(wave,delay,numerator,denominator):
    """Apply a sparse delay filter by filtering its interleaved delay lanes."""
    rows=(len(wave)+delay-1)//delay
    padded=np.pad(wave,((0,rows*delay-len(wave)),(0,0)))
    lanes=padded.reshape(rows,delay,2)
    return signal.lfilter(numerator,denominator,lanes,axis=0).reshape(-1,2)[:len(wave)]


def lead_room(dry):
    """Diffuse stereo reverb with a 2.1-second decay and filtered low end."""
    length=len(dry)+round(2.6*SR)
    source=np.zeros((length,2))
    filtered=signal.sosfilt(signal.butter(2,[280,3400],btype="bandpass",fs=SR,output="sos"),dry,axis=0)
    add(source,filtered,.026)
    wet=np.zeros_like(source)
    for index,seconds in enumerate([.0297,.0371,.0411,.0437]):
        delay=round(seconds*SR)
        feedback=10**(-3*seconds/2.1)
        reflection=delay_filter(source,delay,[1],[1,-feedback])
        # Offset the right channel to avoid a mono reverb image.
        right=round((.003+index*.0011)*SR)
        wet[delay:,0]+=reflection[:-delay,0]*.25
        wet[delay+right:,1]+=reflection[:-delay-right,1]*.25
    for seconds in [.0051,.0017]:
        wet=delay_filter(wet,round(seconds*SR),[-.6,1],[1,-.6])
    dry_rms=np.sqrt(np.mean(dry**2))
    wet*=dry_rms/max(float(np.sqrt(np.mean(wet**2))),.000001)
    result=wet*.25
    add(result,dry,0,.8)
    return result


def lead_stem(name,sequence,gate=.72,sustained=False):
    reference=synth.space(synth.render_synth(name+"_reference" if sustained else name,sequence,BPM,"warm_saw",gate))
    if not sustained:
        return pan(reference,-.10)
    dry=synth.render_synth(name,sequence,BPM,"sustained_saw",.98 if gate>.5 else .45)
    spacious=lead_room(dry)
    # Sustain and reverb should change articulation, not overpower the harmony.
    spacious*=np.sqrt(np.mean(reference**2))/max(float(np.sqrt(np.mean(spacious**2))),.000001)
    return pan(spacious,-.10)


def prepare(name,idea,sustained=False):
    voices=[[] for _ in range(4)]
    bass=[]
    pulse=[]
    for root,fifth,chord in idea["chords"]:
        for index,pitch in enumerate(chord):
            voices[index].append((pitch,"1"))
        bass += [(root,"8"),(root,"8"),(fifth,"8"),(root,"8"),
                 (root,"8"),(root,"8"),(fifth,"8"),(root,"8")]
        pulse += [(chord[i],"8") for i in [0,2,1,2,0,1,2,1]]
    pad=None
    for index,sequence in enumerate(voices):
        layer=synth.render_synth(name+f"_pad{index}",sequence,BPM,"pad")*.18
        pad=layer if pad is None else pad+layer
    pad=synth.space(pad_filter(pad))
    # Retain the distorted atmosphere, but reduce low-mid masking of the harmony.
    pad=.7*pad+.3*synth.lowpass(np.tanh(pad*4),1600)
    band=signal.sosfilt(signal.butter(2,[400,1250],btype="bandpass",fs=SR,output="sos"),pad,axis=0)
    pad-=band*.22
    low=synth.render_synth(name+"_bass",bass,BPM,"reese",.82)
    low=.65*low+.35*synth.lowpass(np.tanh(low*3.2),1800)
    movement=synth.render_synth(name+"_pulse",pulse,BPM,"analog",.38)
    melody=[note for bar in idea["melody"] for note in bar]
    harmony=[note for bar in idea["harmony"] for note in bar]
    lead=lead_stem(name+"_lead",melody,sustained=sustained)
    answer=pan(synth.space(synth.render_synth(name+"_harmony",harmony,BPM,"triangle_edge",.94)),.32)
    return dict(pad=pad,bass=low,pulse=synth.space(movement),lead=lead,harmony=answer)


def drums(mix,start,bars,intensity,fill=True):
    if intensity<=0:
        return
    kick=tone(.36,155,44,14,.2)
    snare=noise(.23,230,800,7500,20)+tone(.23,190,160,22,.15)*.4
    hat=noise(.08,231,5500,12500,52)
    for bar in range(bars):
        base=(start+bar)*BAR
        kicks=[0,1,2,3] if intensity>.65 else [0,2,3.5]
        for step in kicks:
            add(mix,kick,base+step*BEAT,.27*intensity)
        for step in [1,3]:
            add(mix,snare,base+step*BEAT,.21*intensity,.1)
        for step in range(8):
            add(mix,hat,base+step*.5*BEAT,(.023 if step%2 else .033)*intensity,-.35)
        if fill and bar==bars-1:
            for step in range(4):
                add(mix,snare,base+(3+step*.25)*BEAT,(.025+.015*step)*intensity,step*.12-.2)


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sustained",action="store_true",help="Soft attack, longer sustain and diffuse lead reverb")
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/reactor_signal_full"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    files=list((ROOT/"godot/assets/audio/music").glob("*"))
    before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.suffix in (".ogg",".wav")}
    _,main_idea=harmonic_signal()
    alternate=deepcopy(main_idea)
    alternate["melody"][2]=[("A4","2"),("G4","4"),("F4","4")]
    alternate["melody"][3]=[("E4","2"),("D4","4"),("C4","4")]
    alternate["melody"][5]=[("F4","4"),("D4","4"),("C4","2")]
    contrast=deepcopy(main_idea)
    contrast["chords"]=[main_idea["chords"][i] for i in [1,2,4,0,5,3,6,7]]
    contrast["melody"]=[
        [("F4","2"),("D4","4"),("Bb3","4")],
        [("C4","2"),("F4","2")],
        [("D4","d2"),("Bb3","4")],
        [("A3","4"),("D4","4"),("F4","2")],
        [("F4","2"),("D4","4"),("C4","4")],
        [("G4","2"),("E4","4"),("D4","4")],
        [("E4","4"),("G4","4"),("A4","2")],
        [("G4","2"),("E4","4"),("C4","4")],
    ]
    contrast["harmony"]=[
        [("D4","2"),("F3","2")],[("A3","2"),("C4","2")],
        [("G3","2"),("D4","2")],[("A3","2"),("F4","2")],
        [("Bb3","2"),("Bb3","2")],[("C4","2"),("G3","2")],
        [("G3","2"),("D4","2")],[("E4","2"),("A3","2")],
    ]
    ending=deepcopy(main_idea)
    ending["chords"][-2:]=[main_idea["chords"][0]]*2
    stems={}
    for name,idea in [("main",main_idea),("answer",alternate),("contrast",contrast),("ending",ending)]:
        stems[name]=prepare("reactor_full_"+name,idea,sustained=args.sustained)
        print("Rendered "+name+" section",flush=True)
    mix=np.zeros((round((72*BAR+3)*SR),2),dtype=np.float32)
    def section(name,start,pad=1,bass=.4,pulse=.035,lead=.54,harmony=.42,beat=1):
        gains=dict(pad=pad,bass=bass,pulse=pulse,lead=lead,harmony=harmony)
        for key,gain in gains.items():
            if gain:
                add(mix,stems[name][key],start*BAR,gain)
        drums(mix,start,8,beat)
    # Intro opens with the warm chord bed, then reveals rhythm and a small motif.
    add(mix,synth.lowpass(stems["main"]["pad"],850),0,.95)
    bass=stems["main"]["bass"].copy()
    bass*=np.clip((np.arange(len(bass))/SR-2*BAR)/(4*BAR),0,1)[:,None]
    add(mix,bass,0,.27)
    pulse=stems["main"]["pulse"].copy()
    pulse*=np.clip((np.arange(len(pulse))/SR-2*BAR)/(3*BAR),0,1)[:,None]
    add(mix,pulse,0,.025)
    hint=lead_stem("reactor_full_intro_hint",[("D4","1"),("F4","1"),("E4","1"),("A3","1")],.18,args.sustained)
    add(mix,hint,4*BAR,.24)
    drums(mix,4,4,.35)
    section("main",8,lead=.54,harmony=.44,beat=.85)
    section("answer",16,lead=.46,harmony=.53,beat=1)
    section("contrast",24,lead=.48,harmony=.46,beat=.9)
    # Give the harmony the foreground rather than burying it under the lead.
    section("contrast",32,pad=.8,bass=.20,pulse=.015,lead=0,harmony=.60,beat=.18)
    section("main",40,pad=.9,bass=.34,pulse=.03,lead=.32,harmony=.48,beat=.55)
    section("main",48,pad=1,bass=.43,pulse=.04,lead=.54,harmony=.47,beat=1)
    section("answer",56,pad=1,bass=.45,pulse=.045,lead=.55,harmony=.51,beat=1)
    section("ending",64,pad=.85,bass=.20,pulse=.015,lead=0,harmony=0,beat=0)
    # End by stripping the rhythm away and resolving into D minor.
    drums(mix,64,4,.35,False)
    for start in [6*BAR,46*BAR]:
        rise=noise(2*BAR,888,300,5000,.05)
        rise*=np.linspace(0,1,len(rise))**2
        add(mix,rise,start,.10)
    intro=np.minimum(np.arange(len(mix))/SR/1.5,1)
    fade=np.clip((72*BAR+1.5-np.arange(len(mix))/SR)/(4*BAR),0,1)
    mix*=np.minimum(intro,fade)[:,None]
    mix=np.tanh(mix*.85)
    rms=float(np.sqrt(np.mean(mix**2)))
    mix*=.145/max(rms,.001)
    peak=float(np.max(np.abs(mix)))
    if peak>.88:
        mix*=.88/peak
    path=OUT/("reactor_signal_full_sustained.ogg" if args.sustained else "reactor_signal_full.ogg")
    write_ogg(path,mix)
    sf.write(path.with_suffix(".wav"),mix,SR,subtype="PCM_16")
    # A quick excerpt exposes the revised balance without skipping the full intro.
    preview=mix[round(8*BAR*SR):round(24*BAR*SR)].copy()
    n=round(.04*SR)
    preview[:n]*=np.linspace(0,1,n)[:,None]
    preview[-n:]*=np.linspace(1,0,n)[:,None]
    write_ogg(OUT/("reactor_signal_sustained_preview.ogg" if args.sustained else "reactor_signal_balance_preview.ogg"),preview)
    metadata={"title":"Reactor Signal","bpm":BPM,"seconds":len(mix)/SR,
              "peak":float(np.max(np.abs(mix))),"rms":float(np.sqrt(np.mean(mix**2))),
              "sections":[dict(name=name,start_seconds=start*BAR,bars=bars) for name,start,bars in FORM],
              "lead_change_db":float(20*np.log10(.54/(.27*10**(9/20)))),
              "harmony_change_db":float(20*np.log10(.44/.24))}
    if args.sustained:
        metadata["lead_envelope"]={"attack_ms":60,"note_gate":.98,"release_ms":650,"reverb_decay_seconds":2.1,"reverb_predelay_ms":26}
    path.with_suffix(".json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    assert before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.suffix in (".ogg",".wav")}
    print(f"Exported full track: {len(mix)/SR:.1f}s; game music unchanged",flush=True)


if __name__=="__main__":
    main()
