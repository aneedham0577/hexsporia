"""Full-length arrangements of the approved softened-accent soundtrack."""
import hashlib
import argparse
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Distortion,Delay,Reverb
import music_support as base
import music_support as rounded
import music_support as sounds
from audio_palette import SR,add,noise,write_ogg
from skills.generate_midi import parse_pitch

ROOT=base.ROOT
OUT=ROOT/'temp/audio/auditions'
CACHE=ROOT/'temp/audio/full_length_softened_accents'
COMBAT_DRUM_RMS = .22  # Foreground combat rhythm, balanced against the combined music bed.
CELLS={
 'Dm':['D3','A3','F3','A3'],'Bb':['Bb2','F3','D3','F3'],
 'F':['F3','C4','A3','C4'],'C':['C3','G3','E3','G3'],
 'G':['G2','D3','B2','D3'],'Gm':['G2','D3','Bb2','D3']}

# Canonical soundtrack recipe. Variant 1 is the approved pair; variants 2 and
# 3 retain the same ambient chords / repetitive motif / accent architecture
# while changing harmony, motif contour, and synth voicing.
VARIANTS={
 1: dict(label='approved softened accents',
        build=['Dm','Bb','C','Dm','Dm','Bb','F','C','Dm','G','C','Dm','Bb','C','Dm','F','Bb','G','C','Dm',
               'Dm','Bb','G','Dm','Dm','Bb','F','C','Dm','G','C','Dm','Bb','C','Dm','F','Bb','C','Dm','Dm'],
        combat=['Dm','Bb','C','Dm','Dm','Bb','F','C','Dm','Gm','C','Dm','Bb','C','Dm','F','Bb','Gm','C','Dm',
                'Dm','Bb','Gm','Dm','Dm','Bb','F','C','Dm','Gm','C','Dm','Bb','C','Dm','F','Bb','Gm','C','Dm'],
        lead='rounded_pulse',chord='warm_mono',accent='rounded_pulse'),
 2: dict(label='glass current',
        build=['Am','F','C','G','Am','F','Dm','G','C','G','Am','F','C','G','Dm','Am','F','G','C','Am']*2,
        combat=['Gm','Bb','F','C','Gm','Bb','Dm','C','Gm','F','Dm','Am','Bb','C','Gm','Dm','F','C','Am','Gm']*2,
        lead='soft_saw',chord='rounded_pulse',accent='soft_saw'),
 3: dict(label='ember lattice',
        build=['G','C','Am','Dm','G','C','F','Am','G','C','F','Dm','Am','F','C','G','Dm','Am','F','G']*2,
        combat=['Dm','F','Am','C','Dm','Gm','Bb','C','Dm','F','Gm','Am','Bb','F','C','Dm','Gm','C','Am','Dm']*2,
        lead='warm_mono',chord='soft_saw',accent='rounded_pulse')}

MOTIFS={
 1: CELLS,
 2: {'Dm':['A4','F4','D4','F4'],'Bb':['Bb3','D4','F4','D4'],'F':['C4','A3','F4','A3'],
     'C':['C4','E4','G4','E4'],'G':['B3','D4','G4','D4'],'Gm':['Bb3','D4','G4','D4'],
     'Am':['A3','C4','E4','C4']},
 3: {'Dm':['D4','A3','F4','A3'],'Bb':['D4','Bb3','F4','Bb3'],'F':['F4','C4','A3','C4'],
     'C':['G4','E4','C4','E4'],'G':['G4','D4','B3','D4'],'Gm':['G4','D4','Bb3','D4'],
     'Am':['E4','C4','A3','C4']}}


def pitch_name(n):
    return ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][n%12]+str(n//12-1)


def chord_config(plugin,held=False,decaying=False,bpm=104,variant=1):
    settings=dict(sounds.OPTIONS[VARIANTS[variant]['chord']],voices=2,detune=5,attack=5 if decaying else 18,release=100)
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


def render(combat,held=False,decaying=False,variant=1,out_dir=OUT):
    name=('combat' if combat else 'build') if variant==1 else ('combat_%d' if combat else 'build_%d') % variant
    bpm=140 if combat else 104;beat=60/bpm;bar=4*beat
    progression=list(VARIANTS[variant]['combat' if combat else 'build'])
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
        cell=list(MOTIFS[variant][c])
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
    pad_role={1:'reset_pad',2:'space',3:'pad'}[variant]
    # Different registers and native pad patches give each cue its own bed.
    ambient_events=[(t,d,p+({1:0,2:12,3:-12}[variant]),v) for t,d,p,v in ambient_events]
    pad=base.surge.render(pad_role,ambient_events,seconds)
    pad=Pedalboard([HighpassFilter(cutoff_frequency_hz=180),LowpassFilter(cutoff_frequency_hz=2500)])(pad.T,SR).T
    grit=base.surge.render('reset_lead',chord_events,seconds,configure=lambda p:chord_config(p,held,decaying,bpm,variant))
    grit=rounded.vibrato(grit,23,4.8)
    dry=Pedalboard([HighpassFilter(cutoff_frequency_hz=95),LowpassFilter(cutoff_frequency_hz=1900)])(grit.T,SR)
    edge=Pedalboard([HighpassFilter(cutoff_frequency_hz=190),Distortion(drive_db=12),LowpassFilter(cutoff_frequency_hz=2200)])(dry,SR)
    grit=(.72*dry+.28*edge).T
    lead_role={1:'reset_lead',2:'distant',3:'organ'}[variant]
    lead=base.surge.render(lead_role,lead_events,seconds,
                          configure=sounds.configuration(sounds.OPTIONS['rounded_pulse']) if variant==1 else None)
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
        if combat and role=='kick':
            steps={1:[0,1.5,2,2.75],2:[0,.75,2,3.5],3:[0,1,2,2.75,3.5]}[variant]
        if combat:target=.065 if role=='kick' else .045
        ev=[(b*bar+s*beat,.12,48 if role=='kick' else 60,100 if combat else 80) for b in range(bars) for s in steps]
        add(drums,base.level(base.surge.render(role,ev,seconds),target))
    for b in range(bars):
        for i in range(16 if combat else 8):add(drums,hat,b*bar+i*(.25 if combat else .5)*beat,.022 if i%4==0 else .01,-.3)
    if combat:
        # Offbeat open hats, syncopated shakers, and pitched tom answers/fills.
        open_hat=noise(.18,9000+variant,4500,11000,60)
        shaker=noise(.028,9100+variant,2500,10000,60)
        tom_events=[]
        patterns={1:[.75,2.5],2:[.5,1.75,3.5],3:[.75,2.25,3.75]}
        for b in range(bars):
            for step in [.5,2.5]:add(drums,open_hat,(b*4+step)*beat,.016,.35)
            for step in patterns[variant]:add(drums,shaker,(b*4+step)*beat,.018,-.4)
            if b%4==3:
                for i in range(3 if b%8!=7 else 6):
                    tom_events.append(((b*4+2.5+i*.25)*beat,.16,60-i*2,72+i*3))
        add(drums,base.level(base.surge.render('tom',tom_events,seconds),.017))
        # Layer a clap on the backbeat and low tuned drums between kick hits.
        clap=noise(.12,9200+variant,700,6500,60)
        low_events=[]
        for b in range(bars):
            for step in [1,3]:
                for offset,level in [(0,.10),(.012,.07),(.025,.045)]:
                    add(drums,clap,(b*4+step)*beat+offset,level,.1)
            for step in {1:[.75,3.5],2:[1.5,2.75],3:[.5,1.75,3.25]}[variant]:
                low_events.append(((b*4+step)*beat,.2,43 if b%2==0 else 48,94))
            if b%8==7:
                for i in range(4):
                    add(drums,clap,(b*4+3+i*.25)*beat,.04+i*.015,-.1)
        add(drums,base.level(base.surge.render('tom',low_events,seconds),.035))
        # Gentle saturation controls drum peaks without burying their attacks.
        drums=np.tanh(drums*2)/2
    # Retain the approved softened-accent patch; notes follow each local chord.
    accents=[]
    figures={'Dm':['D4','F4','A4'],'Bb':['F4','D4','Bb3'],'F':['F4','A4','C5'],
             'C':['G5','E5','C5'],'G':['D4','B4','D5'],'Gm':['D4','Bb4','D5'],
             'Am':['E4','C4','A3']}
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
    import music_support as levels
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
                             ('bass',bass,.05 if combat else .038),('drums',drums,COMBAT_DRUM_RMS if combat else .02)]:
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
    out_dir.mkdir(parents=True,exist_ok=True)
    write_ogg(out_dir/(name+'.ogg'),mix)
    sf.write(out_dir/(name+'.wav'),mix,SR,subtype='PCM_16')
    print(name+' full-length master exported',flush=True)
    return dict(phase=name,variant=variant,label=VARIANTS[variant]['label'],bpm=bpm,bars=bars,seconds=len(mix)/SR,progression=progression,
                sections=[dict(name=n,start_bar=a,end_bar=b,start_seconds=a*bar) for n,a,b in sections],
                melody_notes=len(lead_events),accent_notes=len(accents),gain=gain,loop=True)


def main():
    parser=argparse.ArgumentParser(description='Render the canonical 80-bar build/combat soundtrack recipe.')
    parser.add_argument('--variants',type=int,choices=[1,2,3],default=1,
                        help='Highest variant to render. Variant 1 is the approved pair.')
    parser.add_argument('--audition-dir',type=Path,default=None,
                        help='Write rendered variants to this directory instead of the approved source directory.')
    parser.add_argument('--combat-only',action='store_true',help='Render only combat cues for mix auditions')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    output_dir=args.audition_dir or OUT
    versions=[]
    for variant in range(1,args.variants+1):
        if not args.combat_only:
            versions.append(render(False,True,True,variant,output_dir))
        versions.append(render(True,True,True,variant,output_dir))
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/'manifest.json').write_text(json.dumps(dict(recipe='canonical_phase_recipe',versions=versions),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Full-length pair ready; game audio and approved previews preserved',flush=True)


if __name__=='__main__':main()
