"""Matched soft-lead previews over Reactor Signal's approved melody and backing."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import audition_themes as synth
import compose_reactor_full as track
from audition_variations import harmonic_signal
from audio_palette import SR, add, write_ogg

OUT=track.OUT/"lead_comparison"
PATCHES=[("01_triangle_hybrid","gentle_triangle"),
         ("02_soft_wavetable","wavetable"),
         ("03_synth_strings","synth_strings")]


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=track.ROOT/"temp/audio/soft_lead_auditions"
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    preserved=list(track.OUT.glob("*.ogg"))+list((track.ROOT/"godot/assets/audio/music").glob("*.ogg"))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in preserved}
    _,idea=harmonic_signal()
    stems=track.prepare("soft_lead_comparison",idea,sustained=True)
    backing=np.zeros((round((8*track.BAR+4)*SR),2))
    for key,gain in dict(pad=1,bass=.4,pulse=.035,harmony=.44).items():
        add(backing,stems[key],0,gain)
    track.drums(backing,0,8,.85)
    melody=[note for bar in idea["melody"] for note in bar]
    reference_rms=np.sqrt(np.mean(stems["lead"]**2))
    for name,patch in PATCHES:
        dry=synth.render_synth(name+"_lead",melody,track.BPM,patch,.98)
        lead=track.pan(track.lead_room(dry),-.1)
        lead*=reference_rms/max(float(np.sqrt(np.mean(lead**2))),.000001)
        mix=backing.copy()
        add(mix,lead,0,.54)
        mix=np.tanh(mix*.85)
        mix*=.145/max(float(np.sqrt(np.mean(mix**2))),.001)
        peak=float(np.max(np.abs(mix)))
        if peak>.88:
            mix*=.88/peak
        n=round(.04*SR)
        mix[:n]*=np.linspace(0,1,n)[:,None]
        fade=round(.5*SR)
        mix[-fade:]*=np.linspace(1,0,fade)[:,None]
        write_ogg(OUT/(name+".ogg"),mix)
        sf.write(OUT/(name+".wav"),mix,SR,subtype="PCM_16")
        metadata=dict(patch=patch,bpm=track.BPM,seconds=len(mix)/SR,
                      lead_rms=float(np.sqrt(np.mean(lead**2))),
                      mix_rms=float(np.sqrt(np.mean(mix**2))),peak=float(np.max(np.abs(mix))))
        (OUT/(name+".json")).write_text(json.dumps(metadata,indent=2),encoding="utf-8")
        print("Exported "+name,flush=True)
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in preserved}
    print("PASS: existing full mixes and game music preserved")


if __name__=="__main__":
    main()
