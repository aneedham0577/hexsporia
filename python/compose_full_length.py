"""Full-length arrangements of the approved softened-accent soundtrack."""
import hashlib
import argparse
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Distortion,Delay,Reverb
import compose_reset_round1 as base
import compose_rounded_pair as rounded
import audition_layered_leads as sounds
from audio_palette import SR,add,noise,write_ogg
from skills.generate_midi import parse_pitch

ROOT=base.ROOT
OUT=ROOT/'docs/audio/full_length/softened_accents'
CACHE=ROOT/'temp/audio/full_length_softened_accents'
CELLS={
 'Dm':['D3','A3','F3','A3'],'Bb':['Bb2','F3','D3','F3'],
 'F':['F3','C4','A3','C4'],'C':['C3','G3','E3','G3'],
 'G':['G2','D3','B2','D3'],'Gm':['G2','D3','Bb2','D3']}


def pitch_name(n):
    return ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][n%12]+str(n//12-1)


def chord_config(plugin,held=False,decaying=False,bpm=104):
    settings=dict(sounds.OPTIONS['warm_mono'],voices=2,detune=5,attack=5 if decaying else 18,release=100)
    sounds.configuration(settings)(plugin)
    if held:
        p=next(p for p in plugin._parameters if p.name=='A Amp EG Sustain')
        p.raw_value=p.get_raw_value_for_text('100 %')
    if decaying:
        pars={p.name:p for p in plugin._parameters}
        for name,text in [('A Amp EG Decay',f'{60/bpm*.75*1000} ms'),
                          ('A Amp EG Sustain','65 %'),
                          ('A Amp EG Release',f'{60/bpm*6.4*1000} ms'),
                          ('A Amp EG Release Shape','Linear')]:
            p=pars[name];p.raw_value=p.get_raw_value_for_text(text)


def render(combat,held=False,decaying=False):
    name='combat' if combat else 'build';bpm=140 if combat else 104;beat=60/bpm;bar=4*beat
    modal='Gm' if combat else 'G'
    theme=['Dm','Bb','F','C','Dm',modal,'C','Dm']
    contrast=['Bb','C','Dm','F','Bb',modal,'C','Dm']
    progression=['Dm','Bb','C','Dm']+theme+contrast+['Dm','Bb',modal,'Dm']+theme+contrast[:4]+['Bb',modal,'C','Dm']
    bars=len(progression)*2
    assert bars==80
    seconds=bars*bar+4;ambient_events=[];chord_events=[]
    for voice in range(4):
        sequence=base.merge([(base.CHORD[c][2][voice],8) for c in progression])
        ambient_events+=base.score(name+f'_ambient{voice}',sequence,bpm,.999,76)
    for voice in range(3):
        # Open low triads: root in octave 2, fifth above it, third in octave 3.
        seq=[]
        for c in progression:
            root,fifth,pitches=base.CHORD[c]
            root_n=parse_pitch(root)
            while root_n<36:root_n+=12
            while root_n>47:root_n-=12
            third=3 if c.endswith('m') else 4
            notes=[pitch_name(root_n),pitch_name(root_n+7),pitch_name(root_n+12+third)]
            seq += [(notes[voice],8)] if held else [(notes[voice],1 if combat else 2)]*(8 if combat else 4)
        if held and not decaying:seq=base.merge(seq)
        mode='decaying' if decaying else ('held' if held else 'rhythmic')
        chord_events+=base.score(name+f'_{mode}_chord{voice}',seq,bpm,.20 if decaying else (1 if held else .70),85)
    motif=[];cells=[]
    for index,c in enumerate(progression):
        cell=list(CELLS[c])
        if combat:cell[-1]=cell[0]
        if 12<=index<20:cell=cell[2:]+cell[:2]
        if 32<=index<36:cell=cell[1:]+cell[:1]
        if index==len(progression)-1:cell[-1]='D3'
        cells += [cell,cell]
        motif += [(p,1) for p in cell]*2
    lead_events=base.score(name+'_quarter_motif',motif,bpm,.88,86)
    assert len(lead_events)==bars*4
    assert all(abs(t-i*beat)<.003 and abs(d-.88*beat)<.003 for i,(t,d,_,_) in enumerate(lead_events))
    run=1
    for previous,current in zip(cells,cells[1:]):
        run=run+1 if previous==current else 1
        # Section envelopes remove the motif at introductory/breakdown joins.
    pad=base.surge.render('reset_pad',ambient_events,seconds)
    pad=Pedalboard([HighpassFilter(cutoff_frequency_hz=180),LowpassFilter(cutoff_frequency_hz=2500)])(pad.T,SR).T
    grit=base.surge.render('reset_lead',chord_events,seconds,configure=lambda p:chord_config(p,held,decaying,bpm))
    grit=rounded.vibrato(grit,23,4.8)
    dry=Pedalboard([HighpassFilter(cutoff_frequency_hz=95),LowpassFilter(cutoff_frequency_hz=1900)])(grit.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=190),Distortion(drive_db=12),LowpassFilter(cutoff_frequency_hz=2200)])(dry,SR)
    grit=(.72*dry+.28*edge).T
    lead=base.surge.render('reset_lead',lead_events,seconds,configure=sounds.configuration(sounds.OPTIONS['rounded_pulse']))
    lead=rounded.vibrato(lead,14,5.1)
    lead=Pedalboard([HighpassFilter(cutoff_frequency_hz=110),LowpassFilter(cutoff_frequency_hz=2700),
                    Delay(delay_seconds=beat*.75,feedback=.14,mix=.07),
                    Reverb(room_size=.55,damping=.65,wet_level=.1,dry_level=.9)])(lead.T,SR).T
    bass_notes=[(base.CHORD[c][0],8) for c in progression]
    bass=base.surge.render('reset_bass',base.score(name+'_held_bass',bass_notes,bpm,.999,86),seconds,configure=rounded.configure_bass)
    bass=Pedalboard([LowpassFilter(cutoff_frequency_hz=550)])(bass.T,SR).T
    bass=np.repeat(bass.mean(axis=1)[:,None],2,axis=1)
    drums=np.zeros_like(pad);hat=noise(.045,7264,5500,12500,60)
    for role,steps,target in [('kick',[0,2] if not combat else [0,1.5,2,2.75],.026),
                             ('snare',[2] if not combat else [1,3],.012)]:
        ev=[(b*bar+s*beat,.12,48 if role=='kick' else 60,80) for b in range(bars) for s in steps]
        add(drums,base.level(base.surge.render(role,ev,seconds),target))
    for b in range(bars):
        for i in range(16 if combat else 8):add(drums,hat,b*bar+i*(.25 if combat else .5)*beat,.022 if i%4==0 else .01,-.3)
    # Retain the approved softened-accent patch; notes follow each local chord.
    accents=[]
    figures={'Dm':['D4','F4','A4'],'Bb':['F4','D4','Bb3'],'F':['F4','A4','C5'],
             'C':['G5','E5','C5'],'G':['D4','B4','D5'],'Gm':['D4','Bb4','D5']}
    for b in [13,15,21,23,29,31,37,39,53,55,61,63,69,71]:
        notes=list(figures[progression[b//2]])
        if b in [21,37,61,69]:notes=notes[::-1]
        accents+=base.phrase(name+f'_accent_{b}',b+.5,notes,[.5,.5,1],bpm,76)
    accent=base.surge.render('reset_lead',accents,seconds,configure=sounds.configuration(
        dict(mix=[.48,.10,.42],voices=2,detune=5,attack=32,release=210)))
    accent=rounded.vibrato(accent,11,4.7)
    clean=Pedalboard([HighpassFilter(cutoff_frequency_hz=380),LowpassFilter(cutoff_frequency_hz=3600)])(accent.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=800),Distortion(drive_db=10),LowpassFilter(cutoff_frequency_hz=5600)])(clean,SR)
    accent=Pedalboard([Delay(delay_seconds=beat*.75,feedback=.16,mix=.075),
                      Reverb(room_size=.62,damping=.65,wet_level=.08,dry_level=.92)])(.92*clean+.08*edge,SR).T
    import compose_layered_round1 as levels
    accent=levels.active_level(accent,accents,(.09 if combat else .08)*10**(-3.5/20))
    accent[:,0]*=.92
    # Section levels: intro, theme, contrast, breakdown, return, coda.
    sections=[('intro',0,8),('theme',8,24),('contrast',24,40),
              ('breakdown',40,48),('return',48,72),('coda',72,80)]
    weights={'ambient_chords':[1,1,1,1.05,1,1],
             'gravelly_chords':[.45,1,1,.45,1,.55],
             'quarter_motif':[0,1,.9,0,1,.0],
             'bass':[.65,1,1,.65,1,.65],
             'drums':[.25,1,1,.2,1,.35], 'accents':[0,1,1,0,1,0]}
    def arrange(wave,part):
        env=np.zeros(len(wave),np.float32)
        for (_,start,end),weight in zip(sections,weights[part]):
            env[round(start*bar*SR):round(end*bar*SR)]=weight
        env[round(bars*bar*SR):]=weights[part][-1]
        # Small ramps avoid clicks while retaining the beat at section boundaries.
        width=round(.025*SR)
        for _,start,_ in sections[1:]:
            at=round(start*bar*SR)
            env[at-width:at+width]=np.linspace(env[at-width],env[at+width],2*width)
        return wave*env[:,None]
    mix=np.zeros_like(pad)
    for part,wave,target in [('ambient_chords',pad,.10),('gravelly_chords',grit,.07),('quarter_motif',lead,.07),
                             ('bass',bass,.05 if combat else .038),('drums',drums,.035 if combat else .02)]:
        # Match audition levels using the full-arrangement theme section.
        ref=wave[round(8*bar*SR):round(24*bar*SR)]
        wave=wave*(target/max(float(np.sqrt(np.mean(ref*ref))),1e-7))
        add(mix,arrange(wave,part))
    add(mix,arrange(accent,'accents'))
    # Wrap native release/effect tails into the opening for a musical loop.
    length=round(bars*bar*SR)
    tail=mix[length:].copy();mix=mix[:length].copy();mix[:len(tail)]+=tail
    gain=min(.16/float(np.sqrt(np.mean(mix*mix))),.88/float(abs(mix).max()))
    mix*=gain
    # A short seam crossfade suppresses residual native oscillator discontinuity.
    n=round(.012*SR)
    anchor=(mix[0]+mix[-1])*.5
    mix[:n]=anchor+(mix[:n]-anchor)*np.linspace(0,1,n)[:,None]
    mix[-n:]=anchor+(mix[-n:]-anchor)*np.linspace(1,0,n)[:,None]
    write_ogg(OUT/(name+'.ogg'),mix)
    sf.write(OUT/(name+'.wav'),mix,SR,subtype='PCM_16')
    print(name+' full-length master exported',flush=True)
    return dict(phase=name,bpm=bpm,bars=bars,seconds=len(mix)/SR,progression=progression,
                sections=[dict(name=n,start_bar=a,end_bar=b,start_seconds=a*bar) for n,a,b in sections],
                melody_notes=len(lead_events),accent_notes=len(accents),gain=gain,loop=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list((ROOT/'docs/audio/auditions/three_layer_upper_accents_softened').glob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False,True,True),render(True,True,True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Full-length pair ready; game audio and approved previews preserved',flush=True)


if __name__=='__main__':main()
