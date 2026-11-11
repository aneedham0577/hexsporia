"""Standalone original boss-style motif study. No Godot installation or edits."""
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
from skills.generate_midi import parse_pitch,parse_duration

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/motif_study"
BPM=136
BEAT=60/BPM
BAR=4*BEAT
# Original two-bar cell. Every statement has exactly this contour and rhythm.
MOTIF=[(0,"d4"),(0,"8"),(3,"2"),(7,"4"),(3,"4"),(0,"2")]
MAIN_ROOTS=[62,60,58,62]  # D minor, C minor, Bb minor, D minor.
LIFT_ROOTS=[65,63,60,62]  # F minor, Eb minor, C minor, D minor.
NAMES=["C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B"]


def pitch(note):
    return NAMES[note%12]+str(note//12-1)


def motif_sequence(roots,stretch=1):
    return [(pitch(root+interval),duration if stretch==1 else str(4/(parse_duration(duration)*stretch)))
            for root in roots for interval,duration in MOTIF]


def progression(roots):
    result=[]
    for root in roots:
        bass=root-36
        # Same minor harmony and voicing translated with the entire motif.
        notes=[root-24,root-17,root-9,root-5]
        result.append((pitch(root)+" minor",8,pitch(bass),pitch(bass+7),[pitch(n) for n in notes]))
    return result


def rms(wave):
    return float(np.sqrt(np.mean(wave**2)))


def set_level(wave,target):
    return wave*target/max(rms(wave),.000001)


def bed(name,roots=None,chords=None):
    flow.BPM=BPM
    flow.BEAT=BEAT
    flow.BAR=BAR
    flow.PROGRESSION=chords if chords is not None else progression(roots)
    parts=flow.backing(name,True)
    pad=parts["pad"]
    pad=.55*pad+.45*synth.lowpass(np.tanh(pad*6),1900)
    band=signal.sosfilt(signal.butter(2,[230,1500],btype="bandpass",fs=SR,output="sos"),pad,axis=0)
    pad-=band*.50
    bass=.55*parts["bass"]+.45*synth.lowpass(np.tanh(parts["bass"]*5.5),1800)
    pulse=synth.lowpass(parts["pulse"],1800)
    output=np.zeros((round((8*BAR+3)*SR),2))
    add(output,pad,0,.7)
    add(output,bass,0,.46)
    add(output,pulse,0,.045)
    combat.BPM=BPM
    combat.BEAT=BEAT
    combat.BAR=BAR
    combat.percussion(output,0,8,1)
    return set_level(output,.12),parts["pad"]


def lead(name,roots=None,stretch=1,sequence=None):
    sequence=sequence if sequence is not None else motif_sequence(roots,stretch)
    dry=synth.render_synth(name,sequence,BPM,"gentle_triangle",.88)
    edge=synth.render_synth(name+"_edge",sequence,BPM,"warm_saw",.88)
    edge=signal.sosfilt(signal.butter(2,[350,2400],btype="bandpass",fs=SR,output="sos"),edge,axis=0)
    dry=dry*.85+np.tanh(edge*2.7)*.15
    room=lead_room(dry)*.36
    add(room,dry,0,.64)
    # Explicit stem-level balance: melody is at least as present as the entire
    # backing, rather than being lost among saturated pads and bass.
    return set_level(room,.14)


def save(name,data):
    clip=data.copy()
    n=round(.025*SR)
    clip[:n]*=np.linspace(0,1,n)[:,None]
    clip[-round(.6*SR):]*=np.linspace(1,0,round(.6*SR))[:,None]
    write_ogg(OUT/(name+".ogg"),clip)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/motif_study"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    main_bed,pad=bed("motif_main",MAIN_ROOTS)
    lift_bed,_=bed("motif_lift",LIFT_ROOTS)
    print("Rendered distorted beds and moving tonal centers",flush=True)
    main_lead=lead("motif_main_lead",MAIN_ROOTS)
    lift_lead=lead("motif_lift_lead",LIFT_ROOTS)
    slow_lead=lead("motif_slow",[62],2)
    mix=np.zeros((round((36*BAR+3)*SR),2),dtype=np.float32)
    # Intro 4 bars, statement 8, shifted statement 8, half-time bridge 4,
    # final statement 8, outro 4. Identity is retained throughout.
    intro_pad=pad[:round(4*BAR*SR)].copy()
    cross=round(.20*SR)
    intro_pad[-cross:]*=np.linspace(1,0,cross)[:,None]
    add(mix,synth.lowpass(intro_pad,800),0,.6)
    combat.percussion(mix,0,4,.45,True)
    add(mix,main_bed,4*BAR)
    add(mix,main_lead,4*BAR)
    add(mix,lift_bed,12*BAR)
    add(mix,lift_lead,12*BAR)
    bridge_pad=synth.render_synth("motif_bridge_pad",[("D3","0.25")],BPM,"pad")
    add(mix,lead_room(bridge_pad),20*BAR,.22)
    add(mix,slow_lead,20*BAR,.9)
    combat.percussion(mix,20,4,.6,True)
    add(mix,main_bed,24*BAR,1.03)
    add(mix,main_lead,24*BAR,1.03)
    add(mix,tone(.7,130,36.708,6,.3),24*BAR,.2)
    for note in [50,57,65]:
        part=synth.render_synth("motif_outro_"+str(note),[(pitch(note),"0.25")],BPM,"pad")
        add(mix,lead_room(part),32*BAR,.13)
    rise=noise(BAR,1600,350,6500,.05)*np.linspace(0,1,round(BAR*SR))**2
    add(mix,rise,3*BAR,.13)
    add(mix,rise,23*BAR,.13)
    mix[:round(.6*SR)]*=np.linspace(0,1,round(.6*SR))[:,None]
    mix[-round(2.5*SR):]*=np.linspace(1,0,round(2.5*SR))[:,None]
    mix=np.tanh(mix*.95)
    mix=set_level(mix,.16)
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    save("iron_signal_full",mix)
    sf.write(OUT/"iron_signal_full.wav",mix,SR,subtype="PCM_16")
    save("iron_signal_theme",mix[round(4*BAR*SR):round(20*BAR*SR)])
    solo=lead("motif_solo",[62])
    save("motif_solo",solo)
    meta=dict(bpm=BPM,seconds=len(mix)/SR,motif_intervals=[n for n,_ in MOTIF],
        motif_durations=[d for _,d in MOTIF],main_roots=MAIN_ROOTS,lift_roots=LIFT_ROOTS,
        lead_stem_rms=rms(main_lead),backing_stem_rms=rms(main_bed),
        peak=float(np.max(np.abs(mix))),rms=rms(mix))
    (OUT/"iron_signal.json").write_text(json.dumps(meta,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported original repeating-motif study: {len(mix)/SR:.1f}s; Godot unchanged",flush=True)


if __name__=="__main__":
    main()
