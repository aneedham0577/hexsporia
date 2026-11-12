"""Add rising and falling synth accents to the approved struck-chord pair."""
import argparse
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
from audition_layered_leads import configuration

ROOT=base.ROOT
SOURCE=ROOT/'temp/audio/three_layer_decaying_chords'
OUT=ROOT/'docs/audio/auditions/three_layer_upper_accents'
CACHE=ROOT/'temp/audio/three_layer_upper_accents'
SOFTENED=False


def score(combat,bpm):
    # Brief three-note gestures at phrase endings, leaving space between accents.
    third='Bb4' if combat else 'B4'
    phrases=[(5.5,['F4','A4','C5'],[.5,.5,1]),
             (7.5,['G5','E5','C5'],[.5,.5,1]),
             (11.5,['D4',third,'D5'],[.5,.5,1]),
             (13.5,['G5','E5','C5'],[.5,.5,1])]
    events=[]
    for i,(bar,notes,durations) in enumerate(phrases):
        events+=base.phrase(('combat' if combat else 'build')+f'_upper_phrase{i}',bar,notes,durations,bpm,76)
    return events


def render(combat):
    name='combat' if combat else 'build';bpm=140 if combat else 104;bar=240/bpm
    source=SOURCE/(name+'.wav')
    original,sr=sf.read(source,dtype='float32');assert sr==SR
    seconds=len(original)/SR;events=score(combat,bpm)
    settings=dict(mix=[.48,.10,.42],voices=2,detune=5,attack=32,release=210) if SOFTENED else dict(mix=[.65,.10,.25],voices=2,detune=5,attack=12,release=180)
    wave=base.surge.render('reset_lead',events,seconds,configure=configuration(settings))
    wave=rounded.vibrato(wave,11,4.7)
    clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=380),LowpassFilter(cutoff_frequency_hz=3600 if SOFTENED else 5200)])(wave.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=800),Distortion(drive_db=10),LowpassFilter(cutoff_frequency_hz=5600)])(clean,SR)
    edge_mix=.08 if SOFTENED else .18
    wave=Pedalboard([Delay(delay_seconds=60/bpm*.75,feedback=.16,mix=.075),
                     Reverb(room_size=.62,damping=.65,wet_level=.08,dry_level=.92)])((1-edge_mix)*clean+edge_mix*edge,SR).T
    original_meta=json.loads((ROOT/'docs/audio/auditions/three_layer_decaying_chords/manifest.json').read_text())
    original_gain=next(v['gain'] for v in original_meta['versions'] if v['phase']==name)
    wave=levels.active_level(wave,events,.09 if combat else .08)*original_gain
    if SOFTENED:wave*=10**(-3.5/20)
    # Allow a short natural tail, then leave genuine space in the middle and end.
    envelope=np.zeros(len(wave),dtype=np.float32)
    for start,end in [(4,8),(10,14)]:
        a=round(start*bar*SR);b=round(end*bar*SR);n=round(.25*SR)
        envelope[a:b]=1;envelope[b:b+n]=np.linspace(1,0,n)
    wave*=envelope[:,None]
    # A small stereo offset distinguishes the counterline without hard panning.
    wave[:,0]*=.92
    mix=original+wave
    gain=min(1.,.94/float(abs(mix).max()));mix*=gain
    write_ogg(OUT/(name+'.ogg'),mix)
    write_ogg(OUT/(name+'_upper_alone.ogg'),wave)
    sf.write(CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    sf.write(CACHE/(name+'_upper.wav'),wave,SR,subtype='FLOAT')
    print('Exported '+name+' with bright three-note accents',flush=True)
    return dict(phase=name,bpm=bpm,seconds=seconds,upper_notes=len(events),gesture_bars=[5.5,7.5,11.5,13.5],original_parts_changed=False,
                upper_sections_bars=[[4,8],[10,14]],tail_seconds=.25,shared_output_gain=gain,
                softened=SOFTENED,accent_gain_change_db=-3.5 if SOFTENED else 0,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())


def main():
    global SOFTENED,OUT,CACHE
    parser=argparse.ArgumentParser()
    parser.add_argument('--softened',action='store_true')
    SOFTENED=parser.parse_args().softened
    if SOFTENED:
        OUT=ROOT/'docs/audio/auditions/three_layer_upper_accents_softened'
        CACHE=ROOT/'temp/audio/three_layer_upper_accents_softened'
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list((ROOT/'docs/audio/auditions/three_layer_decaying_chords').glob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False),render(True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Approved parts and installed game audio preserved',flush=True)


if __name__=='__main__':main()
