"""Six newly composed, controlled build/combat auditions for the soundtrack reset."""
import hashlib
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Reverb,Delay,Distortion
import audition_themes as midi
import surge_renderer as surge
from audio_palette import SR,add,noise,write_ogg
from skills.generate_midi import parse_pitch,parse_duration

ROOT=surge.ROOT
OUT=ROOT/'docs/audio/auditions/round1'
CACHE=ROOT/'temp/audio/reset_round1'
CHORD={
 'Dm':('D1','A1',['D3','F3','A3','D4']),
 'Bb':('Bb1','F2',['D3','F3','Bb3','D4']),
 'F':('F1','C2',['C3','F3','A3','C4']),
 'C':('C2','G2',['C3','E3','G3','C4']),
 'G':('G1','D2',['B2','D3','G3','D4']),
 'Gm':('G1','D2',['Bb2','D3','G3','D4']),
 'Am':('A1','E2',['C3','E3','A3','C4'])}
BUILD=[('Dm',2),('Bb',2),('F',2),('C',2),('Dm',4),('G',2),('C',2),('Dm',2),('Bb',2),('G',1),('C',1),('Dm',2)]
COMBAT=[('Dm',2),('Bb',2),('Gm',2),('C',2),('Dm',2),('F',2),('Bb',2),('C',2),('G',2),('Dm',2),('C',1),('Am',1),('Dm',2)]
LEAD_SETTINGS={'A Osc 1 Type':'Modern','A Amp EG Attack':'45 ms',
 'A Amp EG Release':'220 ms','A Osc 1 Unison Voices':'3','A Osc 1 Unison Detune':'6 cents'}


def level(x,target):
    rms=float(np.sqrt(np.mean(x*x)))
    assert rms>1e-7
    return x*(target/rms)


def score(name,sequence,bpm,gate=1,velocity=85):
    path=midi.make_midi(name,[(p,str(4/d)) for p,d in sequence],bpm)
    ev=midi.events(path)
    assert len(ev)==len(sequence)
    assert abs(max(a+d for a,d,_ in ev)-sum(d for _,d in sequence)*60/bpm)<.003
    return [(a,d*gate,p,velocity) for a,d,p in ev]


def place(events,beats,bpm):return [(a+beats*60/bpm,d,p,v) for a,d,p,v in events]


def merge(sequence):
    result=[]
    for p,d in sequence:
        if result and result[-1][0]==p:result[-1]=(p,result[-1][1]+d)
        else:result.append((p,d))
    return result


def configure_lead(plugin):
    pars={x.name:x for x in plugin._parameters}
    for name,text in LEAD_SETTINGS.items():
        p=pars[name];p.raw_value=p.get_raw_value_for_text(text)
    # These stable oscillator slots are labelled using their initial Classic
    # aliases by this host. In Modern mode they are saw/pulse/triangle mix.
    # The VST adapter retains bipolar normalization for the initial aliases.
    # Ask it to convert the displayed value rather than assuming raw==physical.
    for alias,value in [('A Osc 1 Shape','32 %'),('A Osc 1 Width 1','0 %'),('A Osc 1 Width 2','68 %')]:
        p=pars[alias];p.raw_value=p.get_raw_value_for_text(value)
    plugin([],duration=.02,sample_rate=SR,reset=False)
    state=plugin.preset_data
    patch=ET.fromstring(state[state.find(b'<patch'):state.find(b'</patch>')+8])
    for key,expected in [('a_osc1_type',8),('a_osc1_param0',.32),('a_osc1_param1',0),('a_osc1_param2',.68)]:
        assert abs(float(patch.find('parameters/'+key).get('value'))-expected)<1e-5,key


def audit_patches():
    for role in ['reset_lead','reset_pad','reset_bass']:
        path=surge.FACTORY/surge.PATCHES[role]
        assert path.parent.name!='Sequences'
        b=path.read_bytes();root=ET.fromstring(b[b.find(b'<patch'):b.find(b'</patch>')+8])
        for p in root.find('parameters'):
            assert not ('lfo' in p.tag and 'shape' in p.tag and p.get('value')=='7'),role
            if 'pitch' in p.tag:
                assert all(abs(float(r.get('depth','0')))<1 for r in p),role


def foundation(combat,bass_style='pulse',bass_configure=None,bass_target=None):
    name='combat' if combat else 'build';bpm=140 if combat else 104
    progression=COMBAT if combat else BUILD
    seconds=24*240/bpm+3
    chord_events=[]
    for voice in range(4):
        seq=merge([(CHORD[ch][2][voice],bars*4) for ch,bars in progression])
        chord_events+=score(name+f'_chords{voice}',seq,bpm,.998,76)
    pad=surge.render('reset_pad',chord_events,seconds)
    pad=Pedalboard([HighpassFilter(cutoff_frequency_hz=130),LowpassFilter(cutoff_frequency_hz=2500)])(pad.T,SR).T
    pad=level(pad,.115)
    bass_seq=[]
    for ch,bars in progression:
        root,fifth,_=CHORD[ch]
        if bass_style=='steady':
            bass_seq.append((root,bars*4))
            continue
        durations=[.5]*8 if combat else [1,1,1,1]
        for b in range(bars):
            pitches=[root]*len(durations)
            if b==bars-1:pitches[-2]=fifth
            bass_seq+=list(zip(pitches,durations))
    bass=surge.render('reset_bass',score(name+'_bass',merge(bass_seq) if bass_style=='steady' else bass_seq,bpm,
                       .999 if bass_style=='steady' else (.68 if combat else .88),86),seconds,configure=bass_configure)
    bass=Pedalboard([LowpassFilter(cutoff_frequency_hz=700)])(bass.T,SR).T
    bass=np.repeat(bass.mean(axis=1)[:,None],2,axis=1)
    bass=level(bass,bass_target if bass_target is not None else (.043 if combat else .035))
    drum_events={r:[] for r in ['kick','snare','tom']}
    hats=np.zeros_like(pad);bar_seconds=240/bpm;beat=60/bpm
    hat=noise(.055,6291,6000,12500,65)
    for bar in range(2,24):
        reduced=8<=bar<12
        for step in ([0,1.5,2,2.75] if combat and not reduced else [0,2.5]):
            drum_events['kick'].append((bar*bar_seconds+step*beat,.12,48,90))
        for step in ([1,3] if combat and not reduced else [2]):
            drum_events['snare'].append((bar*bar_seconds+step*beat,.12,60,72))
        count=16 if combat and not reduced else 8
        for i in range(count):
            add(hats,hat,bar*bar_seconds+i*4/count*beat,.024 if i%4==0 else .012,-.3)
        if bar%8==7:
            for i in range(3):drum_events['tom'].append((bar*bar_seconds+(2.5+i*.5)*beat,.18,57-i*2,65+i*7))
    drums=hats
    for role,ev in drum_events.items():
        add(drums,level(surge.render(role,ev,seconds),{'kick':.025,'snare':.014,'tom':.007}[role]))
    drums=level(drums,.035 if combat else .019)
    backing=np.zeros_like(pad)
    for x in [pad,bass,drums]:add(backing,x)
    sf.write(CACHE/(name+'_foundation.wav'),backing,SR,subtype='FLOAT')
    print('Rendered fresh '+name+' foundation',flush=True)
    return backing,bpm,seconds


def phrase(name,bar,pitches,durations,bpm,velocity=85):
    assert sum(durations)<=8
    assert not any([parse_pitch(p)%12 for p in pitches[i:i+4]]==[5,2,9,2] for i in range(len(pitches)-3))
    return place(score(name,list(zip(pitches,durations)),bpm,.92,velocity),bar*4,bpm)


def melodic_score(combat,approach,bpm):
    label=('C' if combat else 'B')+str(approach);events=[]
    if not combat and approach==1:
        data=[(2,['F4','D4','Bb3'],[2,2,2]),(4,['A3','C4','F4'],[1,1,4]),
          (6,['E4','D4','C4'],[2,1,3]),(12,['D4','G4','B4','A4'],[1,2,1,2]),
          (14,['G4','E4','D4'],[2,2,2]),(16,['F4','E4','D4'],[2,1,3]),
          (18,['D4','F4','Bb4','F4'],[1,1,2,2]),(22,['A4','F4','D4'],[1,1,5])]
    elif not combat:
        data=[(2,['Bb3','D4','F4','D4','Bb3','D4','F4','A4'],[.5,.5,1,1,.5,.5,1,1]),
          (4,['A3','C4','F4','C4','A3','C4','F4','G4'],[.5,.5,1,1,.5,.5,1,1]),
          (6,['C4','G4','E4','D4','C4'],[.5,.5,1,1,3]),
          (12,['G3','B3','D4','G4'],[1,1,2,2]),(14,['C4','E4','G4','E4'],[1,1,2,2]),
          (16,['D4','F4','A4','F4','E4','D4'],[.5,.5,1,1,1,2]),
          (18,['Bb3','D4','F4','D4'],[1,1,2,2]),(22,['D4','A3','D4'],[2,1,4])]
    elif approach==1:
        data=[(0,['D4','D4','A4','F4','E4','D4'],[.5,.5,1,1,1,3]),
          (2,['D4','F4','Bb4','F4','D4'],[.5,.5,2,1,3]),
          (4,['G4','G4','D5','Bb4','A4','G4'],[.5,.5,1,1,1,3]),
          (6,['G4','E4','C4','D4','E4'],[1,1,1,1,3]),
          (12,['F4','D4','Bb3','D4','F4'],[1,1,1,1,3]),
          (14,['G4','E4','D4','C4'],[1,1,2,3]),
          (16,['B3','D4','G4','A4','B4'],[.5,.5,1,1,3]),
          (18,['A4','F4','E4','D4'],[1,1,1,4]),
          (22,['D4','F4','A4','D4'],[.5,.5,1,5])]
    else:
        data=[]
        cells=[(0,['D4','A4','F4','E4']),(2,['Bb3','F4','D4','C4']),
               (4,['G4','D5','Bb4','A4']),(6,['C4','G4','E4','D4'])]
        for bar,cell in cells:data.append((bar,cell*2,[.5]*8))
        data += [(12,['Bb3','F4','D4'],[2,2,3]),(14,['C4','G4','E4'],[2,2,3]),
          (16,['G3','D4','B3','A3','G3','B3','D4','G4'],[.5]*8),
          (18,['D4','A4','F4','D4'],[1,1,2,3]),(22,['D4','F4','E4','D4'],[1,1,1,4])]
    for i,(bar,notes,durations) in enumerate(data):
        events+=phrase(label+f'_phrase{i}',bar,notes,durations,bpm)
    return events


def lead_audio(combat,approach,bpm,seconds):
    ev=melodic_score(combat,approach,bpm)
    raw=surge.render('reset_lead',ev,seconds,configure=configure_lead)
    clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=220),LowpassFilter(cutoff_frequency_hz=2450)])(raw.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=650),Distortion(drive_db=7),LowpassFilter(cutoff_frequency_hz=2600)])(clean,SR)
    x=clean*.93+edge*.07
    x=Pedalboard([Delay(delay_seconds=60/bpm*.75,feedback=.16,mix=.075),
                   Reverb(room_size=.6,damping=.65,wet_level=.12,dry_level=.88)])(x,SR).T
    # Equal active-note RMS across motifs; retain real rests and natural dynamics.
    active=np.zeros(len(x),bool)
    for a,d,_,_ in ev:active[round(a*SR):min(len(x),round((a+d+.1)*SR))]=True
    rms=float(np.sqrt(np.mean(x[active]**2)))
    x*= (.085 if combat else .073)/max(rms,1e-7)
    print('Rendered '+('combat' if combat else 'build')+' melody '+str(approach),flush=True)
    return x


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--reuse-foundations',action='store_true')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list((ROOT/'docs/audio/final').rglob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    audit_patches();manifest=dict(engine='Surge XT 1.3.4 / Pedalboard 0.9.26',self_playing_sequences=False,
                                 lead_settings=LEAD_SETTINGS,modern_mix=dict(saw=.32,triangle=.68),auditions=[])
    for combat in [False,True]:
        cached=CACHE/(('combat' if combat else 'build')+'_foundation.wav')
        if args.reuse_foundations and cached.exists():
            backing,sr=sf.read(cached,dtype='float32');assert sr==SR
            bpm=140 if combat else 104;seconds=len(backing)/SR
        else:backing,bpm,seconds=foundation(combat)
        mixes=[backing.copy()]
        for approach in [1,2]:
            mix=backing.copy();add(mix,lead_audio(combat,approach,bpm,seconds));mixes.append(mix)
        # One phase gain, shared by all variants: never turn up the bed-only mix.
        rms=max(float(np.sqrt(np.mean(x*x))) for x in mixes[1:])
        peak=max(float(abs(x).max()) for x in mixes)
        gain=min(.16/rms,.82/peak)
        code='C' if combat else 'B'
        for i,x in enumerate(mixes):
            x*=gain
            n=round(.12*SR);x[:n]*=np.linspace(0,1,n)[:,None]
            x[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]
            filename=f'{code}{i}.ogg';write_ogg(OUT/filename,x)
            sf.write(CACHE/f'{code}{i}.wav',x,SR,subtype='PCM_16')
            manifest['auditions'].append(dict(id=code+str(i),file=filename,bpm=bpm,seconds=len(x)/SR,phase_gain=gain,
                 role='chord-led foundation' if i==0 else ('spacious theme' if i==1 else 'composed rhythmic figure'),
                 progression=COMBAT if combat else BUILD))
            print('Exported '+filename,flush=True)
    manifest['patches']={k:surge.patch_metadata()[k] for k in ['reset_lead','reset_pad','reset_bass','kick','snare','tom']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('All six new auditions ready; installed audio unchanged',flush=True)


if __name__=='__main__':main()
