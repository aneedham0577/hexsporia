"""Add interlocking musical parts to the selected B2 and C2 without rewriting them."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Delay,Reverb
import compose_reset_round1 as base
from audio_palette import SR,add,write_ogg

ROOT=base.ROOT
OUT=ROOT/'docs/audio/auditions/round1_layered'
CACHE=ROOT/'temp/audio/round1_layered'


def configure_pulse(p):
    base.configure_lead(p)
    pars={x.name:x for x in p._parameters}
    for name,text in [('A Amp EG Attack','12 ms'),('A Amp EG Release','90 ms')]:
        x=pars[name];x.raw_value=x.get_raw_value_for_text(text)


def pulse_score(combat,bpm):
    events=[];bar=0
    for chord,bars in (base.COMBAT if combat else base.BUILD):
        root,fifth,pitches=base.CHORD[chord]
        tones=[pitches[0],pitches[2],pitches[1],pitches[2]]
        for i in range(bars):
            # Alternate a short offbeat figure with a broader inner response.
            # Each exact four-note cell occurs only once before a change.
            notes=tones if i%2==0 else [pitches[1],pitches[2],pitches[0],pitches[1]]
            durations=[.5]*4 if combat or i%2==0 else [1]*4
            if bar+i>=2:
                events+=base.phrase(f'{"C" if combat else "B"}_inner_{bar+i}',
                                    bar+i+(0.125 if i%2==0 else 0),notes,durations,bpm,72)
        bar+=bars
    return events


def answer_score(combat,bpm):
    if combat:
        phrases=[(1,['A3','D4','F4'],[.5,.5,2]),(3,['F4','D4','Bb3'],[.5,.5,2]),
          (5,['D5','Bb4','G4'],[.5,.5,2]),(7,['E4','G4','C5'],[1,.5,1.5]),
          (8.5,['A3','D4','F4'],[1,1,3]),(10.5,['C4','A3','F4'],[1,1,3]),
          (13.5,['F4','Bb4'],[.5,.5]),(15.5,['G4','E4'],[.5,.5]),
          (17,['B4','A4','G4'],[.5,.5,2]),(19.5,['F4','A4','D5'],[.5,.5,1]),
          (20,['E4','G4'],[1,1]),(21,['E4','C4','A3'],[.5,.5,2])]
    else:
        phrases=[(3.5,['F4','D4'],[1,1]),(5.5,['F4','G4','A4'],[.5,.5,1]),
          (7.5,['G4','E4'],[1,1]),(8.5,['F4','E4','D4'],[1,1,4]),
          (11,['A3','D4','F4'],[1,1,1]),(13.5,['B4','A4','G4'],[.5,.5,1]),
          (15.5,['E4','C4'],[1,1]),(17.5,['A4','F4','D4'],[.5,.5,1]),
          (19.5,['F4','D4'],[1,1]),(20,['G4','D4'],[1,1]),
          (21,['E4','G4'],[1,1])]
    ev=[]
    for i,(bar,notes,durations) in enumerate(phrases):
        ev+=base.phrase(f'{"C" if combat else "B"}_answer_{i}',bar,notes,durations,bpm,78)
    return ev


def accents_score(combat,bpm):
    phrases=([(4,['Bb4','D5']), (12,['F4','Bb4']), (16,['D5','B4']), (22,['A4','D5'])]
             if combat else [(4,['A4','C5']), (12,['D5','B4']), (16,['A4','D5']), (22,['F4','A4'])])
    ev=[]
    for i,(bar,notes) in enumerate(phrases):
        ev+=base.phrase(f'{"C" if combat else "B"}_accent_{i}',bar,notes,[1,2],bpm,62)
    return ev


def active_level(wave,events,target):
    mask=np.zeros(len(wave),bool)
    for at,duration,_,_ in events:mask[round(at*SR):min(len(wave),round((at+duration+.1)*SR))]=True
    rms=float(np.sqrt(np.mean(wave[mask]**2)));assert rms>1e-6
    return wave*(target/rms)


def render(combat):
    code='C2' if combat else 'B2';bpm=140 if combat else 104
    selected=base.CACHE/(code+'.wav')
    if not selected.exists():raise FileNotFoundError('Render the selected round-one studies first')
    original,sr=sf.read(selected,dtype='float32');assert sr==SR
    seconds=len(original)/SR
    original_manifest=json.loads((base.OUT/'manifest.json').read_text())
    gain=next(a['phase_gain'] for a in original_manifest['auditions'] if a['id']==code)
    layers=[];metadata=[]
    for name,events,target,pan,cutoff in [
        ('inner_pulse',pulse_score(combat,bpm),.043 if combat else .037,-.27,1700),
        ('answer_line',answer_score(combat,bpm),.052 if combat else .045,.28,2800),
        ('upper_accents',accents_score(combat,bpm),.029 if combat else .024,-.12,3100)]:
        raw=base.surge.render('reset_lead',events,seconds,configure=configure_pulse if name=='inner_pulse' else base.configure_lead)
        raw=Pedalboard([HighpassFilter(cutoff_frequency_hz=270 if name=='inner_pulse' else 380),
                       LowpassFilter(cutoff_frequency_hz=cutoff),
                       Delay(delay_seconds=60/bpm*.75,feedback=.16,mix=.08 if name=='inner_pulse' else .12),
                       Reverb(room_size=.55,damping=.65,wet_level=.10,dry_level=.90)])(raw.T,SR).T
        raw=active_level(raw,events,target)*gain
        layers.append((raw,pan))
        sf.write(CACHE/(code+'_'+name+'.wav'),raw,SR,subtype='FLOAT')
        metadata.append(dict(part=name,notes=len(events),pan=pan,active_rms_before_phase_gain=target))
        print(code+' rendered '+name,flush=True)
    added=np.zeros_like(original)
    for wave,pan in layers:add(added,wave,0,1,pan)
    n=round(.12*SR);added[:n]*=np.linspace(0,1,n)[:,None]
    added[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]
    mix=original+added
    # Keep the existing lead/chord relationship; only apply linear peak headroom.
    master=min(1.,.84/float(abs(mix).max()));mix*=master
    write_ogg(OUT/(code+'_layered.ogg'),mix)
    sf.write(CACHE/(code+'_layered.wav'),mix,SR,subtype='PCM_16')
    print('Exported '+code+' layered arrangement',flush=True)
    return dict(id=code,bpm=bpm,seconds=seconds,source_sha256=hashlib.sha256(selected.read_bytes()).hexdigest(),
                main_melody_change=False,backing_change=False,layers=metadata,master_gain=master)


def main():
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list(base.OUT.glob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False),render(True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions,self_playing_sequences=False),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Selected originals and game audio preserved',flush=True)


if __name__=='__main__':main()
