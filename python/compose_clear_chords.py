"""Clear chord voicings and clean pad bus for the evolving cinematic study."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import audition_themes as synth
import compose_evolving_cinematic as source
import compose_flowing_study as flow
import compose_combat_theme as combat
from audio_palette import SR,add,write_ogg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/audio/workbench/clear_chords"
BPM=source.BPM
BAR=source.BAR
MAIN=[("Dm",8,"D1","A1",["D3","F3","A3","D4"]),
      ("Bb",8,"Bb1","F2",["Bb2","D3","F3","Bb3"]),
      ("F",8,"F1","C2",["C3","F3","A3","C4"]),
      ("C",8,"C2","G2",["C3","E3","G3","C4"])]
SHIFT=[("Em",8,"E1","B1",["E3","G3","B3","E4"]),
       ("C",8,"C2","G2",["C3","E3","G3","C4"]),
       ("G",8,"G1","D2",["D3","G3","B3","D4"]),
       ("D",8,"D2","A2",["D3","F#3","A3","D4"])]
RETURN=[MAIN[0],("Bb",4,*MAIN[1][2:]),("Dm",4,*MAIN[0][2:])]


def clean_pad(name,chords):
    voices=[[],[],[],[]]
    for _,beats,_,_,pitches in chords:
        for i,pitch in enumerate(pitches):
            voices[i].append((pitch,str(4/beats)))
    pad=sum(flow.legato_voice(name+f"_voice{i}",notes,pan)
            for i,(notes,pan) in enumerate(zip(voices,[-.65,-.22,.22,.65])))
    pad=signal.sosfilt(signal.butter(2,100,btype="highpass",fs=SR,output="sos"),pad,axis=0)
    # No saturation, no midrange notch, and only two quiet reflections. Keep
    # the separate chord tones audible instead of folding them into a wash.
    wide=pad.copy()
    add(wide,synth.lowpass(pad[:,::-1],2600),.082,.12)
    add(wide,synth.lowpass(pad,2200),.19,.07)
    return source.level(wide,.15)


def bed(name,chords,bars,half=False):
    flow.BPM=BPM
    flow.BEAT=60/BPM
    flow.BAR=BAR
    pad=clean_pad(name,chords)
    bass_notes=[]
    for _,beats,root,fifth,_ in chords:
        bass_notes += [(fifth if step%8==6 else root,"8") for step in range(round(beats*2))]
    bass=synth.render_synth(name+"_bass",bass_notes,BPM,"reese",.62)
    bass=.8*synth.lowpass(bass,180)+.2*bass
    bass=source.level(bass,.045)
    mix=np.zeros((round((bars*BAR+3)*SR),2))
    combat.BPM=BPM
    combat.BEAT=60/BPM
    combat.BAR=BAR
    combat.percussion(mix,0,bars,.85,half)
    mix=source.level(mix,.033)
    add(mix,pad)
    add(mix,bass)
    return mix,pad


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/"temp/audio/workbench/clear_chords"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/"godot/assets/audio").rglob("*.ogg"))+list((ROOT/"godot/assets/audio").rglob("*.wav"))
    protected += [ROOT/"godot/assets/scripts/audio_manager.gd"]
    protected += list((ROOT/"docs/audio/workbench/evolving_cinematic").glob("*.ogg"))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    a,pad=bed("clear_main",MAIN,8)
    held,_=bed("clear_held",MAIN,8,True)
    b,_=bed("clear_shift",SHIFT,8)
    c,_=bed("clear_return",RETURN,4)
    print("Rendered clean mid-register chord voices",flush=True)
    first=source.lead("clear_mix_lead",source.figures.CELLS)
    longer=source.lead("clear_mix_long_notes",source.LONG_CELLS,stretch=2)
    shifted=source.lead("clear_mix_shifted",source.figures.CELLS,2)
    returning=source.lead("clear_mix_return",source.figures.RETURN)
    mix=np.zeros((round((28*BAR+3)*SR),2),dtype=np.float32)
    for start,back,melody in [(0,a,first),(8,held,longer),(16,b,shifted),(24,c,returning)]:
        add(mix,back,start*BAR)
        add(mix,melody,start*BAR,.87)
    # Preserve the clean chord bus through the master stage too.
    mix=source.level(mix,.17)
    if np.max(np.abs(mix))>.88:mix*=.88/float(np.max(np.abs(mix)))
    n=round(.04*SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.4*SR):]*=np.linspace(1,0,round(1.4*SR))[:,None]
    write_ogg(OUT/"clear_chords_full.ogg",mix)
    sf.write(OUT/"clear_chords_full.wav",mix,SR,subtype="PCM_16")
    preview=mix[:round(16*BAR*SR)].copy()
    preview[-round(.1*SR):]*=np.linspace(1,0,round(.1*SR))[:,None]
    write_ogg(OUT/"clear_chords_preview.ogg",preview)
    pad=pad.copy()
    pad[:n]*=np.linspace(0,1,n)[:,None]
    pad[-SR:]*=np.linspace(1,0,SR)[:,None]
    write_ogg(OUT/"clean_chord_layer.ogg",pad)
    metadata=dict(bpm=BPM,seconds=len(mix)/SR,main_chords=[c[0] for c in MAIN],
        pad_distortion=False,master_saturation=False,pad_rms=.15,bass_rms=.045,drum_rms=.033,
        melody_change=False,note_duration_change=False,peak=float(np.max(np.abs(mix))))
    (OUT/"clear_chords.json").write_text(json.dumps(metadata,indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f"Exported clear-chord comparison: {len(mix)/SR:.1f}s; Godot and previous mix unchanged",flush=True)


if __name__=="__main__":
    main()
