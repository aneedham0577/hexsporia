"""Three main-lead sounds over the fixed, approved B2/C2 layered arrangements."""
import hashlib
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Delay,Reverb,Distortion
import compose_reset_round1 as base
import compose_layered_round1 as layered
from audio_palette import SR,write_ogg

ROOT=base.ROOT
OUT=ROOT/'docs/audio/auditions/lead_variations'
CACHE=ROOT/'temp/audio/lead_variations'
OPTIONS={
 'soft_saw':dict(label='Soft saw ensemble',mix=[.7,0,.3],voices=5,detune=9,attack=65,release=300,edge=.025,cutoff=2500),
 'rounded_pulse':dict(label='Rounded pulse',mix=[.1,.5,.4],voices=2,detune=4,attack=30,release=190,edge=.025,cutoff=2700),
 'warm_mono':dict(label='Warm mono with grit',mix=[.75,0,.25],voices=1,detune=0,attack=35,release=240,edge=.15,cutoff=2300)}


def configuration(settings):
    def apply(plugin):
        base.configure_lead(plugin)
        pars={p.name:p for p in plugin._parameters}
        for name,text in [('A Amp EG Attack',f'{settings["attack"]} ms'),('A Amp EG Release',f'{settings["release"]} ms'),
                          ('A Osc 1 Unison Voices',str(settings['voices'])),('A Osc 1 Unison Detune',f'{settings["detune"]} cents')]:
            p=pars[name];p.raw_value=p.get_raw_value_for_text(text)
        for alias,value in zip(['A Osc 1 Shape','A Osc 1 Width 1','A Osc 1 Width 2'],settings['mix']):
            p=pars[alias];p.raw_value=p.get_raw_value_for_text(f'{value*100} %')
        plugin([],duration=.02,sample_rate=SR,reset=False)
        b=plugin.preset_data;r=ET.fromstring(b[b.find(b'<patch'):b.find(b'</patch>')+8])
        for i,value in enumerate(settings['mix']):assert abs(float(r.find(f'parameters/a_osc1_param{i}').get('value'))-value)<1e-5
    return apply


def fade(length):
    f=np.ones(length,dtype=np.float32);n=round(.12*SR)
    f[:n]=np.linspace(0,1,n);f[-2*SR:]=np.linspace(1,0,2*SR)
    return f[:,None]


def main():
    global OUT,CACHE
    parser=argparse.ArgumentParser()
    parser.add_argument('--octave-down',action='store_true',help='Lower only the main lead by 12 semitones')
    args=parser.parse_args()
    previous=OUT
    shift=-12 if args.octave_down else 0
    if args.octave_down:
        OUT=ROOT/'docs/audio/auditions/lead_variations_octave_down'
        CACHE=ROOT/'temp/audio/lead_variations_octave_down'
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    original_meta=json.loads((base.OUT/'manifest.json').read_text())
    layered_meta=json.loads((layered.OUT/'manifest.json').read_text())
    protected=list(layered.OUT.glob('*.ogg'))+list(base.OUT.glob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*'))
    if args.octave_down:protected+=list(previous.glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    manifest=dict(options=OPTIONS,melody_notes_change=bool(shift),lead_transposition_semitones=shift,
                  melody_rhythm_change=False,melody_pitch_classes_change=False,accompaniment_change=False,versions=[])
    for combat in [False,True]:
        code='C2' if combat else 'B2';bpm=140 if combat else 104
        original,sr=sf.read(base.CACHE/(code+'.wav'),dtype='float32');assert sr==SR
        approved,_=sf.read(layered.CACHE/(code+'_layered.wav'),dtype='float32')
        foundation,_=sf.read(base.CACHE/(('combat' if combat else 'build')+'_foundation.wav'),dtype='float32')
        gain=next(a['phase_gain'] for a in original_meta['auditions'] if a['id']==code)
        approved_gain=next(a['master_gain'] for a in layered_meta['versions'] if a['id']==code)
        f=fade(len(original))
        # Recover the already-rendered main lead by difference, leaving every
        # approved accompaniment sample intact (apart from existing PCM rounding).
        old_lead=(original-foundation*gain*f)*approved_gain
        fixed=approved-old_lead
        original_events=base.melodic_score(combat,2,bpm)
        events=[(at,duration,note+shift,velocity) for at,duration,note,velocity in original_events]
        assert all(0<=p<=127 for _,_,p,_ in events)
        assert all(a==x and d==y and q-p==shift and v==w
                   for (a,d,p,v),(x,y,q,w) in zip(original_events,events))
        seconds=len(original)/SR
        active=np.zeros(len(original),bool)
        for at,duration,_,_ in events:active[round(at*SR):min(len(active),round((at+duration+.1)*SR))]=True
        target=float(np.sqrt(np.mean(old_lead[active]**2)))
        results=[]
        for key,settings in OPTIONS.items():
            raw=base.surge.render('reset_lead',events,seconds,configure=configuration(settings))
            clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=220),LowpassFilter(cutoff_frequency_hz=settings['cutoff'])])(raw.T,SR)
            grit=Pedalboard([HighpassFilter(cutoff_frequency_hz=650),Distortion(drive_db=7),LowpassFilter(cutoff_frequency_hz=2600)])(clean,SR)
            x=clean*(1-settings['edge'])+grit*settings['edge']
            x=Pedalboard([Delay(delay_seconds=60/bpm*.75,feedback=.16,mix=.075),
                          Reverb(room_size=.6,damping=.65,wet_level=.12,dry_level=.88)])(x,SR).T
            x*=target/max(float(np.sqrt(np.mean(x[active]**2))),1e-7)
            x*=f
            results.append((key,fixed+x))
            print(code+' rendered '+settings['label'],flush=True)
        # The same gain for every sound keeps all accompaniment levels identical.
        shared=min(1.,.84/max(float(abs(x).max()) for _,x in results))
        for key,x in results:
            x*=shared;name=code+'_'+key
            write_ogg(OUT/(name+'.ogg'),x)
            sf.write(CACHE/(name+'.wav'),x,SR,subtype='PCM_16')
            start=0 if combat else 2*240/bpm;end=8*240/bpm
            clip=x[round(start*SR):round(end*SR)].copy();n=round(.08*SR)
            clip[:n]*=np.linspace(0,1,n)[:,None];clip[-n:]*=np.linspace(1,0,n)[:,None]
            write_ogg(OUT/(name+'_preview.ogg'),clip)
            manifest['versions'].append(dict(id=name,bpm=bpm,seconds=seconds,preview_seconds=len(clip)/SR,
                 shared_gain=shared,matched_active_lead_rms=target,
                 source_sha256=hashlib.sha256((layered.CACHE/(code+'_layered.wav')).read_bytes()).hexdigest()))
    for key in OPTIONS:
        clips=[]
        for code,bpm,start in [('B2',104,2*240/104),('C2',140,0)]:
            full,_=sf.read(CACHE/(code+'_'+key+'.wav'),dtype='float32')
            clip=full[round(start*SR):round(8*240/bpm*SR)].copy();n=round(.08*SR)
            clip[:n]*=np.linspace(0,1,n)[:,None];clip[-n:]*=np.linspace(1,0,n)[:,None]
            clips.append(clip)
        reel=np.concatenate([clips[0],np.zeros((SR,2),dtype=np.float32),clips[1]])
        write_ogg(OUT/('compare_'+key+'.ogg'),reel)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Lead-only comparisons exported; approved arrangements and game unchanged',flush=True)


if __name__=='__main__':main()
