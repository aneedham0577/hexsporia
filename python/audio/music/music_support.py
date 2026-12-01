from pathlib import Path
import sys,json,mido
import xml.etree.ElementTree as ET
import numpy as np
from audio_palette import SR
import surge_renderer as surge
ROOT=surge.ROOT
CACHE=ROOT/"temp/audio/music"
sys.path.insert(0,str(ROOT/"external/midi-agent-skill"))
from skills.generate_midi import parse_pitch,generate_midi_from_dict
midi=sys.modules[__name__]


CHORD={
 'Dm':('D1','A1',['D3','F3','A3','D4']),
 'Bb':('Bb1','F2',['D3','F3','Bb3','D4']),
 'F':('F1','C2',['C3','F3','A3','C4']),
 'C':('C2','G2',['C3','E3','G3','C4']),
 'G':('G1','D2',['B2','D3','G3','D4']),
 'Gm':('G1','D2',['Bb2','D3','G3','D4']),
 'Am':('A1','E2',['C3','E3','A3','C4'])}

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

def phrase(name,bar,pitches,durations,bpm,velocity=85):
    assert sum(durations)<=8
    assert not any([parse_pitch(p)%12 for p in pitches[i:i+4]]==[5,2,9,2] for i in range(len(pitches)-3))
    return place(score(name,list(zip(pitches,durations)),bpm,.92,velocity),bar*4,bpm)

def vibrato(wave,cents,hz=5.1):
    # Smooth pitch modulation by a tiny time-varying sample offset. Its derivative
    # gives the requested pitch deviation; duration and note scheduling stay fixed.
    t=np.arange(len(wave))/SR
    deviation=2**(cents/1200)-1
    positions=np.arange(len(wave))+SR*deviation/(2*np.pi*hz)*np.sin(2*np.pi*hz*t)
    return np.column_stack([np.interp(positions,np.arange(len(wave)),wave[:,i]) for i in range(2)]).astype(np.float32)

def configure_bass(p):
    pars={x.name:x for x in p._parameters}
    for name,text in [('A Amp EG Attack','8 ms'),('A Amp EG Sustain','100 %'),('A Amp EG Release','90 ms')]:
        x=pars[name];x.raw_value=x.get_raw_value_for_text(text)

OPTIONS={
 'soft_saw':dict(label='Soft saw ensemble',mix=[.7,0,.3],voices=5,detune=9,attack=65,release=300,edge=.025,cutoff=2500),
 'rounded_pulse':dict(label='Rounded pulse',mix=[.1,.5,.4],voices=2,detune=4,attack=30,release=190,edge=.025,cutoff=2700),
 'warm_mono':dict(label='Warm mono with grit',mix=[.75,0,.25],voices=1,detune=0,attack=35,release=240,edge=.15,cutoff=2300)}

def configuration(settings):
    def apply(plugin):
        configure_lead(plugin)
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

def active_level(wave,events,target):
    mask=np.zeros(len(wave),bool)
    for at,duration,_,_ in events:mask[round(at*SR):min(len(wave),round((at+duration+.1)*SR))]=True
    rms=float(np.sqrt(np.mean(wave[mask]**2)));assert rms>1e-6
    return wave*(target/rms)

def make_midi(name, sequence, bpm):
    score = {"title": "audition_"+name, "bpm": bpm,
             "tracks": [{"instrument": "lead-2-sawtooth",
                         "notes": [{"pitch":p,"duration":d} for p,d in sequence]}]}
    (CACHE/f"{name}.json").write_text(json.dumps(score,indent=2),encoding="utf-8")
    path = Path(generate_midi_from_dict(score))
    destination = CACHE/path.name
    path.replace(destination)
    return destination

def events(path):
    """Read the supplied generator's note times; no custom MIDI writing."""
    active = {}
    seconds = 0.0
    result = []
    for message in mido.MidiFile(path):
        seconds += message.time
        if message.type == "note_on" and message.velocity:
            active[(message.channel,message.note)] = seconds
        elif message.type in ("note_off","note_on"):
            key = (message.channel,message.note)
            if key in active:
                start = active.pop(key)
                result.append((start,seconds-start,message.note))
    return result
