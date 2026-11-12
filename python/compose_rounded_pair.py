"""Selected low rounded-pulse pair: expressive synths and a darker, steadier combat cue."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Delay,Reverb,Distortion
import compose_reset_round1 as base
import compose_layered_round1 as layers
import audition_layered_leads as sounds
from audio_palette import SR,add,write_ogg

ROOT=base.ROOT
OUT=ROOT/'docs/audio/auditions/rounded_pair'
CACHE=ROOT/'temp/audio/rounded_pair'
DARK_COMBAT=[('Gm' if ch=='G' else ch,bars) for ch,bars in base.COMBAT]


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


def dark_main(bpm):
    phrases=[(0,['D3','A3','F3','D3']*2,[.5]*8),
      (2,['Bb2','F3','D3','C3']*2,[.5]*8),(4,['G2','D3','F3','D3']*2,[.5]*8),
      (6,['C3','G3','D3','C3']*2,[.5]*8),(12,['Bb2','F3','D3'],[2,2,3]),
      (14,['C3','G3','C3'],[2,2,3]),(16,['G2','D3','Bb2','A2','G2','Bb2','D3','G3'],[.5]*8),
      (18,['D3','A3','F3','D3'],[1,1,2,3]),(22,['D3','F3','E3','D3'],[1,1,1,4])]
    ev=[]
    for i,(bar,notes,durations) in enumerate(phrases):ev+=base.phrase('dark_main'+str(i),bar,notes,durations,bpm)
    return ev


def dark_answers(bpm):
    phrases=[(1,['A3','F3','D3'],[.5,.5,2]),(3,['F4','D4','Bb3'],[.5,.5,2]),
      (5,['D4','Bb3','G3'],[.5,.5,2]),(7,['G4','D4','C4'],[1,.5,1.5]),
      (8.5,['A3','F3','D3'],[1,1,3]),(10.5,['C4','A3','F3'],[1,1,3]),
      (13.5,['F4','Bb4'],[.5,.5]),(15.5,['G4','C4'],[.5,.5]),
      (17,['Bb3','A3','G3'],[.5,.5,2]),(19.5,['F4','E4','D4'],[.5,.5,1]),
      (20,['G4','D4'],[1,1]),(21,['E4','C4','A3'],[.5,.5,2])]
    ev=[]
    for i,(bar,notes,durations) in enumerate(phrases):ev+=base.phrase('dark_answer'+str(i),bar,notes,durations,bpm,78)
    return ev


def synth_part(name,events,seconds,bpm,target,configure,cents,edge,cutoff,pan=0):
    raw=base.surge.render('reset_lead',events,seconds,configure=configure)
    raw=vibrato(raw,cents)
    # Lower cut than the first auditions retains the selected lower lead's body.
    clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=110 if name=='main' else 230),
                      LowpassFilter(cutoff_frequency_hz=cutoff)])(raw.T,SR)
    grit=Pedalboard([HighpassFilter(cutoff_frequency_hz=400),Distortion(drive_db=10),
                     LowpassFilter(cutoff_frequency_hz=3000)])(clean,SR)
    x=(1-edge)*clean+edge*grit
    x=Pedalboard([Delay(delay_seconds=60/bpm*.75,feedback=.18,mix=.085),
                  Reverb(room_size=.6,damping=.65,wet_level=.12,dry_level=.88)])(x,SR).T
    x=layers.active_level(x,events,target)
    sf.write(CACHE/(('combat' if bpm==140 else 'build')+'_'+name+'.wav'),x,SR,subtype='FLOAT')
    return x,pan


def render(combat):
    name='combat' if combat else 'build';code='C2' if combat else 'B2';bpm=140 if combat else 104
    old_meta=json.loads((base.OUT/'manifest.json').read_text())
    gain=next(a['phase_gain'] for a in old_meta['auditions'] if a['id']==code)
    if combat:
        previous_cache,previous_progression=base.CACHE,base.COMBAT
        try:
            base.CACHE=CACHE;base.COMBAT=DARK_COMBAT
            backing,bpm,seconds=base.foundation(True,bass_style='steady',bass_configure=configure_bass,bass_target=.058)
            pulse=layers.pulse_score(True,bpm)
        finally:base.CACHE,base.COMBAT=previous_cache,previous_progression
        main=dark_main(bpm);answer=dark_answers(bpm)
        accents=layers.accents_score(True,bpm)
        # Remove the previous B-natural lift from the G-minor arrival.
        accents=[(a,d,p-1 if round(a/(240/bpm))==16 and p%12==11 else p,v) for a,d,p,v in accents]
    else:
        backing,sr=sf.read(base.CACHE/'build_foundation.wav',dtype='float32');assert sr==SR
        seconds=len(backing)/SR
        main=[(a,d,p-12,v) for a,d,p,v in base.melodic_score(False,2,bpm)]
        pulse=layers.pulse_score(False,bpm);answer=layers.answer_score(False,bpm);accents=layers.accents_score(False,bpm)
    mix=backing.copy()
    parts=[('main',main,.085 if combat else .073,sounds.configuration(sounds.OPTIONS['rounded_pulse']),18 if combat else 14,.18,2700,0),
      ('inner_pulse',pulse,.043 if combat else .037,layers.configure_pulse,8,.12,1700,-.27),
      ('answer_line',answer,.052 if combat else .045,base.configure_lead,16,.15,2800,.28),
      ('upper_accents',accents,.029 if combat else .024,base.configure_lead,10,.12,3100,-.12)]
    for part,ev,target,configure,cents,edge,cutoff,pan in parts:
        wave,pan=synth_part(part,ev,seconds,bpm,target,configure,cents,edge,cutoff,pan)
        add(mix,wave,0,1,pan)
        print(name+' rendered expressive '+part,flush=True)
    mix*=gain
    peak_gain=min(1.,.84/float(abs(mix).max()));mix*=peak_gain
    f=sounds.fade(len(mix));mix*=f
    write_ogg(OUT/(name+'.ogg'),mix);sf.write(CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    start=0 if combat else 2*240/bpm;end=18*240/bpm
    preview=mix[round(start*SR):round(end*SR)].copy();n=round(.08*SR)
    preview[:n]*=np.linspace(0,1,n)[:,None];preview[-n:]*=np.linspace(1,0,n)[:,None]
    write_ogg(OUT/(name+'_preview.ogg'),preview)
    return dict(phase=name,bpm=bpm,seconds=seconds,melody_change=combat,lead='rounded pulse, octave down',
      combat_harmony=DARK_COMBAT if combat else None,steady_bass=combat,bass_target_rms=.058 if combat else .035,
      vibrato_cents={p[0]:p[4] for p in parts},distortion_parallel={p[0]:p[5] for p in parts},master_gain=peak_gain)


def main():
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list((ROOT/'docs/audio/auditions/lead_variations_octave_down').glob('*.ogg'))+list(layers.OUT.glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False),render(True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions,game_audio_updated=False),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Rounded pulse pair complete; previous mixes and installed game audio unchanged',flush=True)


if __name__=='__main__':main()
