"""Add an intermittent syncopated upper voice to the approved struck-chord pair."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Delay,Reverb,Distortion
import compose_reset_round1 as base
import compose_rounded_pair as rounded
import compose_layered_round1 as levels
from audio_palette import SR,write_ogg

ROOT=base.ROOT
SOURCE=ROOT/'temp/audio/three_layer_decaying_chords'
OUT=ROOT/'docs/audio/auditions/three_layer_upper_harmony'
CACHE=ROOT/'temp/audio/three_layer_upper_harmony'


def score(combat,bpm):
    # The original quarter-note motif remains in the source audio. This voice
    # uses offbeat entries and 3+3+2-like subdivisions, in its own upper register.
    first=['F4','C5','A4','G4','A4','F4'] if combat else ['F4','A4','C5','A4','G4','A4']
    modal=['Bb4','D5','C5','Bb4','A4','G4'] if combat else ['B4','D5','A4','G4','D4','G4']
    phrases=[(4.125,first,[.75,.75,.5,1,.5,.5]),(5.5,['A4','G4','F4'],[.5,.5,1]),
      (6.125,['G4','E4','D4','E4','G4','E4'],[.75,.75,.5,1,.5,.5]),
      (7.5,['G4','E4','C4'],[.5,.5,1]),
      (10.125,modal,[.75,.75,.5,1,.5,.5]),
      (11.5,['D5','Bb4' if combat else 'B4','G4'],[.5,.5,1]),
      (12.125,['E4','G4','C5','G4','E4','D4'],[.75,.75,.5,1,.5,.5]),
      (13.5,['G4','E4','C4'],[.5,.5,1])]
    events=[]
    for i,(bar,notes,durations) in enumerate(phrases):
        events+=base.phrase(('combat' if combat else 'build')+f'_upper_phrase{i}',bar,notes,durations,bpm,76)
    return events


def render(combat):
    name='combat' if combat else 'build';bpm=140 if combat else 104;bar=240/bpm
    source=SOURCE/(name+'.wav')
    original,sr=sf.read(source,dtype='float32');assert sr==SR
    seconds=len(original)/SR;events=score(combat,bpm)
    wave=base.surge.render('reset_lead',events,seconds,configure=base.configure_lead)
    wave=rounded.vibrato(wave,11,4.7)
    clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=380),LowpassFilter(cutoff_frequency_hz=3300)])(wave.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=800),Distortion(drive_db=8),LowpassFilter(cutoff_frequency_hz=3500)])(clean,SR)
    wave=Pedalboard([Delay(delay_seconds=60/bpm*.75,feedback=.20,mix=.12),
                     Reverb(room_size=.62,damping=.65,wet_level=.14,dry_level=.86)])(.92*clean+.08*edge,SR).T
    original_meta=json.loads((ROOT/'docs/audio/auditions/three_layer_decaying_chords/manifest.json').read_text())
    original_gain=next(v['gain'] for v in original_meta['versions'] if v['phase']==name)
    wave=levels.active_level(wave,events,.048 if combat else .042)*original_gain
    # Allow a short natural tail, then leave genuine space in the middle and end.
    envelope=np.zeros(len(wave),dtype=np.float32)
    for start,end in [(4,8),(10,14)]:
        a=round(start*bar*SR);b=round(end*bar*SR);n=round(.25*SR)
        envelope[a:b]=1;envelope[b:b+n]=np.linspace(1,0,n)
    wave*=envelope[:,None]
    # A small stereo offset distinguishes the counterline without hard panning.
    wave[:,0]*=.78
    mix=original+wave
    gain=min(1.,.94/float(abs(mix).max()));mix*=gain
    write_ogg(OUT/(name+'.ogg'),mix)
    write_ogg(OUT/(name+'_upper_alone.ogg'),wave)
    sf.write(CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    sf.write(CACHE/(name+'_upper.wav'),wave,SR,subtype='FLOAT')
    print('Exported '+name+' with intermittent upper melody',flush=True)
    return dict(phase=name,bpm=bpm,seconds=seconds,upper_notes=len(events),original_parts_changed=False,
                upper_sections_bars=[[4,8],[10,14]],tail_seconds=.25,shared_output_gain=gain,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())


def main():
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list((ROOT/'docs/audio/auditions/three_layer_decaying_chords').glob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False),render(True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Approved parts and installed game audio preserved',flush=True)


if __name__=='__main__':main()
