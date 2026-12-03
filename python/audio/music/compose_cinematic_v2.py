"""Second audition pass: authored melody periods and independent combat songs.

Only synthesis/mixing primitives and the cached instrument bank are reused from V1.
Pitch, rhythm, harmony, form, and combat production are newly arranged here.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import mido
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard, HighpassFilter, LowpassFilter, Reverb, Compressor

import compose_cinematic_auditions as audio
from skills.generate_midi import generate_midi_from_dict

ROOT=audio.ROOT
OUT=ROOT/'docs/audio/auditions/cinematic_v2'
SR=audio.SR

# Bars are explicitly notated: semitones above tonic : duration in quarter beats.
# A dash is a real rest. Every bar totals four beats. No pitch snapping, inversion,
# tempo-based phrase compression, or truncation of unfinished phrase endings.
BUILD=[
 ('The Living Frontier',50,96,'minor','horn','warm','pluck',
  '7:1 3:.5 5:.5 7:1 -:1','12:1.5 10:.5 7:1 3:1',
  '8:1 5:.5 3:.5 0:1 3:1','2:1 7:1 11:1 -:1',
  'Patient horn theme with a clear rise, answering fall and a final tonic landing.'),
 ('Beneath the Biolights',45,100,'minor','glass','space','piano',
  '-:.5 3:.5 7:1 5:.5 3:.5 0:1','3:1 2:.5 0:.5 7:1 -:1',
  '8:1 5:.5 3:.5 0:1 -:1','2:1 7:1 11:1 -:1',
  'A compact glass hook with breathing space and a gentle, stepwise answer.'),
 ('A Garden of Machines — Rewritten',53,92,'major','piano','warm','glass',
  '0:1 4:1 7:1 4:1','2:1 4:1 0:1 -:1',
  '5:1 9:1 7:.5 5:.5 0:1','2:1 7:1 11:1 -:1',
  'Recomposed in clear F major and 4/4: a small piano idea, familiar return, resolved answer.'),
 ('Signals Across the Mycelium',52,108,'minor','pluck','strings','piano',
  '0:.75 3:.25 7:1 7:.5 5:.5 3:1','2:.5 3:.5 5:1 3:1 -:1',
  '3:1 5:.5 3:.5 8:1 0:1','7:1 11:1 2:1 -:1',
  'A syncopated guitar call that keeps its identity when the harmony opens out.'),
 ('Glass Beneath the Ash',55,94,'minor','glass','choir','pluck',
  '7:1.5 3:.5 0:1 -:1','3:1 5:1 7:1 -:1',
  '8:1 5:.5 3:.5 0:1 3:1','2:1 7:1 11:1 -:1',
  'A falling crystal gesture answered by a climbing line; fewer competing foreground layers.'),
 ('The Last Quiet Sector',48,88,'minor','piano','strings','horn',
  '0:2 3:1 2:.5 0:.5','0:1 7:1 5:1 3:1',
  '3:1.5 5:.5 8:1 0:1','7:1 11:1 2:1 -:1',
  'An intimate, singable minor-key theme with sustained notes and deliberate phrase punctuation.'),
 ('Orbital Rain',54,110,'minor','round','space','pluck',
  '-:.5 7:.5 7:1 3:1 5:1','7:1 10:.5 7:.5 5:1 3:1',
  '8:1 5:.5 3:.5 0:1 -:1','7:1 11:1 2:1 -:1',
  'A buoyant rounded hook with a repeated-note identity and a descending release.'),
 ('Roots Remember',47,84,'minor','horn','choir','piano',
  '0:1.5 3:.5 7:2','5:1 3:1 2:.5 0:.5 -:1',
  '8:1 5:.5 3:.5 0:1 3:1','2:1 7:1 11:1 -:1',
  'Broad, restrained horn phrases; the opening leap is answered by an easy descent.'),
 ('A Light in the Void',51,98,'minor','lead','space','glass',
  '3:1 2:.5 0:.5 7:1 -:1','7:1 5:.5 3:.5 2:.5 0:1.5',
  '3:1 8:1 5:.5 3:.5 0:1','2:1 7:1 11:1 -:1',
  'A dark but centered melody; the raised leading tone appears only at the planned dominant cadence.'),
 ('Tomorrow Takes Root',50,112,'major','horn','strings','round',
  '0:1 4:.5 7:.5 9:1 7:1','4:1 2:.5 0:.5 4:1 -:1',
  '5:1 9:1 7:1 5:1','2:1 7:1 11:1 -:1',
  'A hopeful major-key anthem with a single high point and an unmistakable home note.'),
]

# Combat has no shared themes or paired keys/tempos with the Build collection.
# Production families: electro drive, breakbeat, gallop, four-on-floor, drum/bass.
COMBAT=[
 ('Breach Protocol',48,148,'minor','round','strings','pluck',
  '0:.5 0:.5 7:.75 3:.25 5:.5 3:.5 -:1','7:.5 7:.5 10:1 7:.5 5:.5 3:1',
  '8:1 5:.5 3:.5 0:.5 3:.5 -:1','7:1 11:.5 2:.5 7:1 -:1',
  'Electro drive: clipped syncopated hook, dry kick/snare, offbeat bass and a decisive drop.'),
 ('Sporebreaker',55,164,'minor','pluck','warm','round',
  '7:.75 7:.25 3:.5 5:.5 7:1 -:1','12:.5 10:.5 7:1 5:.5 3:.5 0:1',
  '8:.5 8:.5 5:.5 3:.5 0:1 -:1','2:.5 11:.5 7:1 2:1 -:1',
  'Fast broken beat: percussive guitar hook, tight sixteenths and a bright attack.'),
 ('Core Overdrive',45,156,'minor','round','strings','horn',
  '0:.5 7:.5 0:.5 3:.5 7:1 3:1','5:.5 3:.5 2:.5 0:.5 7:1 -:1',
  '3:.5 3:.5 8:1 5:.5 3:.5 0:1','7:.5 11:.5 2:1 7:1 -:1',
  'Galloping bass, low synth stabs and a compact action theme with an answering descent.'),
 ('Neon Counterattack',52,144,'major','round','warm','glass',
  '0:.5 4:.5 7:1 9:.5 7:.5 4:1','2:.5 4:.5 7:1 4:1 -:1',
  '5:.5 9:.5 12:1 9:.5 7:.5 5:1','2:1 7:.5 11:.5 7:1 -:1',
  'Upbeat four-on-floor electro anthem with a major-key hook and pumping chord stabs.'),
 ('Flakstorm',54,172,'minor','pluck','space','round',
  '7:.5 3:.5 7:.5 10:.5 7:1 -:1','3:.5 5:.5 7:.5 5:.5 3:1 0:1',
  '8:.5 5:.5 3:1 0:.5 3:.5 8:1','2:.5 11:.5 7:.5 11:.5 2:1 -:1',
  'Drum-and-bass pulse: brisk melodic fragments, crisp backbeats and controlled low end.'),
 ('No Ground Given',50,152,'minor','horn','strings','round',
  '0:1 3:.5 7:.5 7:.75 5:.25 3:1','7:1 12:1 10:.5 7:.5 -:1',
  '8:1 5:.5 3:.5 0:1 -:1','7:1 11:1 2:1 -:1',
  'A bold action march with a short horn call, punchy kit and wide final hook.'),
 ('Arc Runner',47,160,'minor','round','warm','pluck',
  '-:.5 0:.5 3:.5 7:.5 5:.5 3:.5 0:1','7:.5 10:.5 7:.5 5:.5 3:1 -:1',
  '3:.5 5:.5 8:1 5:.5 3:.5 0:1','2:.5 11:.5 7:1 2:1 -:1',
  'Fast electro breakbeat with a pickup hook, elastic bass syncopation and short drum-room tails.'),
 ('Redline Bloom',53,146,'major','pluck','strings','round',
  '0:.75 4:.25 7:.5 9:.5 7:1 4:1','7:.5 4:.5 2:1 0:1 -:1',
  '5:1 9:.5 12:.5 9:1 7:1','7:1 11:.5 9:.5 7:1 -:1',
  'Bright kinetic synth-rock energy with a repeatable guitar hook and an emphatic final answer.'),
 ('Containment Zero',49,168,'minor','round','space','horn',
  '0:.5 0:.25 3:.25 7:.5 3:.5 5:.5 3:.5 -:1','7:.5 10:.5 12:1 10:.5 7:.5 3:1',
  '8:1 5:.5 3:.5 0:.5 3:.5 -:1','7:.5 11:.5 2:1 7:1 -:1',
  'Dark high-speed breakbeat, rhythmic lead call and bass answers with space around the snare.'),
 ('We Hold the Core',51,154,'minor','horn','warm','pluck',
  '7:1 3:.5 0:.5 3:.5 5:.5 7:1','12:1 10:.5 7:.5 5:.5 3:.5 -:1',
  '8:1 0:1 5:.5 3:.5 -:1','2:1 7:.5 11:.5 7:1 -:1',
  'A separate heroic combat finale: propulsive bass, layered drums and a clear call-and-response anthem.'),
]


def parse_bar(text):
    items=[]; at=0.
    for token in text.split():
        pitch,duration=token.split(':'); duration=float(duration)
        if pitch!='-':items.append((at,duration,int(pitch)))
        at+=duration
    assert abs(at-4)<1e-8,(text,at)
    return items


def spec_for(row,index,phase):
    title,root,bpm,mode,voice,pad,alt,*rest=row
    h0,h1,q0,q1,description=rest
    major=mode=='major'; third=4 if major else 3
    # Strong final answer: dominant chord tones approach tonic from below.
    cadence0='7:1 11:1 14:1 11:1'
    cadence1=f'12:2 7:.5 {third}:.5 0:.5 -:.5'
    a=[h0,h1,q0,q1,h0,h1,cadence0,cadence1]
    # B phrase is explicitly written to a contrasting IV/VI, tonic-inversion,
    # predominant/dominant, then final tonic harmony; never inverted from A.
    if major:
        b=['9:1 7:.5 5:.5 4:1 5:1','7:1 4:1 2:1 -:1',
           '5:1 9:1 7:1 5:1','2:1 7:1 11:1 -:1',
           '9:1 12:1 9:1 7:1','7:1 4:.5 2:.5 0:1 -:1',cadence0,cadence1]
        harmony_a=['I','I','IV','V','I','I','V','I']
        harmony_b=['IV','I','IV','V','IV','I','V','I']
    else:
        b=['8:1 5:.5 3:.5 0:1 3:1','7:1 3:1 0:1 -:1',
           '5:1 8:1 12:1 8:1','2:1 7:1 11:1 -:1',
           '8:1 12:1 8:1 3:1','7:1 3:.5 2:.5 0:1 -:1',cadence0,cadence1]
        harmony_a=['i','i','VI','V','i','i','V','i']
        harmony_b=['VI','i','iv','V','VI','i','V','i']
    # Each B section develops that song's own authored answering idea, rather
    # than handing every song the same contrasting melody template.
    b[0]=q0;b[1]=h1;b[3]=q1;b[4]=q0;b[5]=h1
    return dict(title=title,root=root,bpm=bpm,mode=mode,voice=voice,pad=pad,alt=alt,
                a=[parse_bar(x) for x in a],b=[parse_bar(x) for x in b],
                harmony_a=harmony_a,harmony_b=harmony_b,index=index,phase=phase,
                description=description,groove=(index-1)%5)


def chord(spec,name):
    definitions={'i':(0,3),'I':(0,4),'VI':(8,4),'iv':(5,3),'IV':(5,4),'V':(7,4)}
    root,third=definitions[name]
    return [spec['root']+root+d for d in (0,third,7)]


def voices_for(pitches,previous):
    candidates=[]
    pcs=[p%12 for p in pitches]
    for low in range(45,57):
        for mid in range(low+3,low+13):
            for high in range(mid+3,min(mid+13,77)):
                if sorted([low%12,mid%12,high%12])==sorted(pcs):
                    candidates.append([low,mid,high])
    return min(candidates,key=lambda v:sum(abs(x-y) for x,y in zip(v,previous or [48,55,64])))


def period_events(spec,kind):
    """Ask the existing writer to encode pitches/durations; restore authored rests."""
    schedule=[]; notes=[]
    for bar,events in enumerate(spec[kind]):
        for at,dur,pitch in events:
            schedule.append((bar*4+at,dur))
            notes.append({'pitch':audio.pitch_name(spec['root']+12+pitch),'duration':str(4/dur)})
    source=Path(generate_midi_from_dict({'title':f'v2_{spec["phase"]}_{spec["index"]}_{kind}_pitch_material',
                'bpm':spec['bpm'],'tracks':[{'instrument':'piano','notes':notes}]}))
    target=OUT/'scores'/source.name;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.move(str(source),target)
    pitches=[m.note for m in mido.MidiFile(target) if m.type=='note_on' and m.velocity]
    assert len(pitches)==len(schedule)
    return [(at,dur,pitch) for (at,dur),pitch in zip(schedule,pitches)]


def form(spec):
    total=round((176*spec['bpm']/240)/8)*8
    combat=spec['phase']=='combat'
    counts=([4,16,16,8,8,16,16,4] if combat else [8,8,8,8,8,8,8,8])
    extra=total-sum(counts)
    for n in range(extra//8):counts[[1,2,5][n%3]]+=8
    labels=(['Ignition','Hook A','Second strike','Bass engine','Break and rebuild','Hook returns','Final assault','Resolution'] if combat else
            ['Opening','Theme A','Answer B','Instrumental passage','Breathing space','Theme returns','Final ascent','Coda'])
    sections=[];start=0
    for name,bars in zip(labels,counts):
        assert bars>=4
        sections.append(dict(name=name,bars=bars,start_bar=start,start_seconds=start*240/spec['bpm']))
        start+=bars
    return sections,start


def save_audio(path,wave):
    path.parent.mkdir(parents=True,exist_ok=True)
    with sf.SoundFile(path,'w',samplerate=SR,channels=2,format='OGG',subtype='VORBIS') as out:
        for start in range(0,len(wave),16384):out.write(wave[start:start+16384])


def articulated_put(destination,role,pitch,at,duration,gain,pan=0.,release=.12):
    """Preserve note onset while keeping repeated synth tails out of the groove."""
    sample=audio.note_sample(role,int(pitch),round(max(.07,duration),2))
    count=min(len(sample),round((duration+release)*SR))
    sample=sample[:count].copy()
    tail=min(round(release*SR),len(sample))
    sample[-tail:]*=np.linspace(1,0,tail)[:,None]
    audio.add(destination,sample,at,gain,pan)


def harmony_name(spec,section_index,local_bar):
    tonic='I' if spec['mode']=='major' else 'i'
    if spec['phase']=='build':
        if section_index==0:
            # Two-bar harmonic breaths instead of eight attacks on one tonic.
            return [tonic,'IV' if spec['mode']=='major' else 'VI',
                    tonic if spec['mode']=='major' else 'iv','V'][(local_bar//2)%4]
        if section_index==4:
            return [tonic,'IV' if spec['mode']=='major' else 'VI'][(local_bar//4)%2]
        if section_index==7:
            return tonic
    elif section_index in (0,4,7):
        return tonic
    return spec['harmony_b' if section_index==2 else 'harmony_a'][local_bar%8]


def sustained_build_pad(spec,sections,bars,seconds):
    """Native sustained synthesis: tie common tones, including across bar lines.

    Long notes are rendered by Surge itself, not shortened finite samples. This
    permits whole phrases of sustained sound without periodic envelope restarts.
    """
    beat=60/spec['bpm'];previous=None;timeline=[]
    for si,section in enumerate(sections):
        for local in range(section['bars']):
            name=harmony_name(spec,si,local)
            voices=voices_for(chord(spec,name),previous);previous=voices
            timeline.append(dict(bar=section['start_bar']+local,chord=name,voices=voices))
    events=[]
    for voice in range(3):
        start=0;pitch=timeline[0]['voices'][voice]
        for bar in range(1,bars+1):
            next_pitch=timeline[bar]['voices'][voice] if bar<bars else None
            if next_pitch!=pitch:
                events.append((start*4*beat,(bar-start)*4*beat,pitch,80))
                start=bar;pitch=next_pitch
    def configure(plugin):
        parameters={p.name:p for p in plugin._parameters}
        for scene in ('A','B'):
            for name,value in [('Attack','120 ms'),('Release','450 ms')]:
                parameter=parameters.get(f'{scene} Amp EG {name}')
                if parameter is not None:
                    parameter.raw_value=parameter.get_raw_value_for_text(value)
    wave=audio.surge.render(spec['pad'],events,seconds,sr=SR,configure=configure)
    wave=wave.astype(np.float32)
    rms=float(np.sqrt(np.mean(wave**2)))
    wave*=.052/max(rms,1e-8)
    # Slow section-level dynamics without resetting held note envelopes.
    gains=[.46,.83,.86,.72,.38,.92,1.,.42]
    knots=[0.];values=[gains[0]]
    for si,section in enumerate(sections[1:],1):
        at=section['start_seconds']
        knots.extend([max(knots[-1]+.001,at-1.2),at+1.2])
        values.extend([gains[si-1],gains[si]])
    knots.append(seconds);values.append(gains[-1])
    wave*=np.interp(np.arange(len(wave))/SR,knots,values).astype(np.float32)[:,None]
    # A diagnostic solo excerpt covers the opening and its transition to Theme A.
    study=wave[:round(min(44,seconds)*SR)].copy()
    study[-22050:]*=np.linspace(1,0,22050)[:,None]
    path=OUT/'pad_studies'/f'build_{spec["index"]:02}.ogg';save_audio(path,study)
    return wave,events,timeline,path.relative_to(OUT).as_posix()


def render(spec,score_only=False):
    phase=spec['phase'];i=spec['index'];combat=phase=='combat';beat=60/spec['bpm']
    sections,bars=form(spec);seconds=bars*4*beat+4
    shape=(1 if score_only else round(seconds*SR),2)
    bed=np.zeros(shape,np.float32);lead=np.zeros(shape,np.float32);rhythm=np.zeros(shape,np.float32)
    if score_only:
        saved=json.loads((OUT/'scores'/f'{phase}_{i:02}_score.json').read_text(encoding='utf-8'))
        themes={name:saved['theme_'+name] for name in ('a','b')}
    else:
        themes={name:period_events(spec,name) for name in ('a','b')}
    pad_events=[];pad_timeline=[];pad_study=None
    if not combat:
        print('Rendering sustained Build pad:',i,flush=True)
        pad,pad_events,pad_timeline,pad_study=sustained_build_pad(spec,sections,bars,seconds)
        # The VST host floors fractional frame counts; the score rounds them.
        audio.add(bed,pad,0)
        del pad
    previous=None;rng=np.random.default_rng(7200+i+100*combat)
    emitted=[]
    for si,section in enumerate(sections):
        print(phase,i,section['name'],flush=True)
        start=section['start_bar'];end=start+section['bars'];energy=[.46,.83,.86,.72,.38,.92,1.,.42][si]
        kind='b' if si==2 else 'a'
        for bar in range(start,end):
            local=bar-start;at=bar*4*beat
            hn=harmony_name(spec,si,local)
            ch=chord(spec,hn)
            voices=voices_for(ch,previous);previous=voices
            if combat:
                # Combat retains its approved short articulated background.
                for j,p in enumerate(voices):
                    articulated_put(bed,spec['pad'],p,at,3.55*beat,.105*energy,[-.45,0,.45][j],release=.10)
            bass=ch[0]
            while bass>43:bass-=12
            while bass<29:bass+=12
            if combat:
                positions=[[0,.75,1.5,2.5,3.25],[0,.5,1.75,2.5,3.5],
                           [0,.75,1.5,2,2.75,3.5],[.5,1.5,2.5,3.5],
                           [0,.75,1.5,2.75,3.5]][spec['groove']]
                if si in (0,4,7):positions=[0,2] if si==0 else [0]
                for k,pos in enumerate(positions):
                    articulated_put(rhythm,'grit',bass+(7 if k==len(positions)-1 and local%4==3 else 0),
                              at+pos*beat,.25*beat,.52*energy,release=.045)
                if si not in (0,4,7):
                    # Short chord stabs, distinct from a washed sustained Build bed.
                    for pos in ([.5,1.5,2.5,3.5] if spec['groove']==3 else [0,1.75,3]):
                        for p in (ch[0]+12,ch[2]+12):
                            articulated_put(bed,'round',p,at+pos*beat,.18*beat,.095*energy,release=.055)
            else:
                audio.put(rhythm,'bass',bass,at,3.4*beat,.29*energy)
            if si in (2,3,5,6) and local%4 in (1,3):
                for k,p in enumerate([ch[2]+12,ch[1]+12,ch[0]+12]):
                    audio.put(bed,spec['alt'],p,at+(k*.5+2)*beat,.30*beat,.065*energy,.4)
            if si not in (4,7) and (si!=0 or local>=2):
                gain=(.64 if combat else .16)*energy
                if combat:
                    kick=[[0,1.5,2,2.75],[0,.75,2.5],[0,.75,1.5,2.75],[0,1,2,3],[0,1.75,2.5]][spec['groove']]
                else:kick=[0,2.5] if i%2 else [0]
                for pos in kick:audio.add(rhythm,audio.drum('kick',i%3),at+pos*beat,gain)
                for pos in [1,3]:audio.add(rhythm,audio.drum('snare',i%4),at+pos*beat,gain*.76)
                subdivisions=4 if combat else 2
                for k in range(4*subdivisions):
                    if k%4==3 and local%2==0:continue
                    audio.add(rhythm,audio.drum('hat'),at+k*beat/subdivisions,
                              gain*(.29 if k%2==0 else .12),.3)
                if combat:
                    for pos in [.5,2.5]:audio.add(rhythm,audio.drum('open'),at+pos*beat,gain*.20,.2)
                    if local%4==3:
                        for k in range(4):
                            audio.add(rhythm,audio.drum('tom',3-k),at+(3+k*.25)*beat,gain*.5,-.5+k*.3)
            if si in (1,2,5,6) and local%8==0:
                audio.add(rhythm,audio.drum('crash'),at,.11 if combat else .04,.2)
        if si in (1,2,5,6):
            for phrase_start in range(start,end,8):
                for onset,duration,pitch in themes[kind]:
                    absolute=(phrase_start*4+onset)*beat
                    # Four-bar partial sections are never used for melodic statements.
                    assert absolute+duration*beat<=(phrase_start+8)*4*beat+1e-6
                    strength=.94 if onset%4==0 else .84
                    role=spec['voice'] if si!=2 else spec['alt']
                    gain=(.39 if combat else .29)*energy*strength
                    gate=.66 if combat else .88
                    articulated_put(lead,role,pitch,absolute+rng.uniform(0,.006),duration*beat*gate,gain,-.10,release=.10 if combat else .22)
                    emitted.append(dict(at=absolute,beats=duration,pitch=pitch,section=section['name']))
                    if si==6:
                        articulated_put(lead,'horn' if combat else 'strings',pitch-12,absolute,duration*beat*.8,gain*.25,.2,release=.10 if combat else .22)
        if si in (1,5,6):
            at=start*4*beat
            audio.add(rhythm,audio.drum('impact'),at,.18 if combat else .055)
            if si!=1:audio.add(bed,audio.drum('rise'),max(0,at-3.5),.14 if combat else .06,-.3)
        if si==7:
            tonic=spec['root']+12
            for step,pitch in enumerate([tonic+7,tonic+(4 if spec['mode']=='major' else 3),tonic]):
                audio.put(lead,spec['alt'],pitch,(start*4+step)*beat,1.6*beat,.18)
    if score_only:
        return dict(spec=spec,sections=sections,seconds=seconds,lead_events=emitted)
    # Combat bass/kick briefly ducks the accompanying layers on each quarter beat.
    # A short transient-shaped dip leaves attacks intact instead of sustained pumping.
    if combat:
        cycle=np.arange(len(bed),dtype=np.float32)/SR%beat
        duck=1-.25*np.exp(-cycle/.065)
        bed*=duck[:,None]
    bed=Pedalboard([HighpassFilter(cutoff_frequency_hz=160 if combat else 110),
                   LowpassFilter(cutoff_frequency_hz=6000),
                   Reverb(room_size=.52 if combat else .72,damping=.72,
                          wet_level=.065 if combat else .15,dry_level=.95)])(bed.T,SR).T
    lead=Pedalboard([HighpassFilter(cutoff_frequency_hz=200),LowpassFilter(cutoff_frequency_hz=4900),
                    Reverb(room_size=.45 if combat else .60,damping=.72,
                           wet_level=.045 if combat else .10,dry_level=.96)])(lead.T,SR).T
    rhythm=Pedalboard([Compressor(threshold_db=-15,ratio=2,attack_ms=18,release_ms=80)])(rhythm.T,SR).T
    mix=bed+lead+rhythm
    del bed,lead,rhythm
    mix=Pedalboard([HighpassFilter(cutoff_frequency_hz=28),
                   Compressor(threshold_db=-12,ratio=1.6,attack_ms=30,release_ms=140)])(mix.T,SR).T
    target=.155 if combat else .125
    mix*=target/max(float(np.sqrt(np.mean(mix**2))),1e-7)
    mix=np.tanh(mix*1.05)/1.05
    peak=float(np.max(np.abs(mix)))
    if peak>.87:mix*=.87/peak
    n=round(7*SR);mix[-n:]*=np.linspace(1,0,n)[:,None]**1.5
    mix[:441]*=np.linspace(0,1,441)[:,None]
    slug=f'{i:02}_'+''.join(c if c.isalnum() else '_' for c in spec['title'].lower()).strip('_')
    path=OUT/phase/(slug+'.ogg');save_audio(path,mix)
    actual,rate=sf.read(path,dtype='float32',always_2d=True)
    stats=dict(seconds=len(actual)/rate,sample_rate=rate,finite=bool(np.isfinite(actual).all()),
               peak_dbfs=float(20*np.log10(np.max(np.abs(actual)))),
               rms_dbfs=float(20*np.log10(np.sqrt(np.mean(actual**2)))),
               end_rms=float(np.sqrt(np.mean(actual[-rate:]**2))),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    assert stats['finite'] and stats['peak_dbfs']<0 and 165<stats['seconds']<200 and stats['end_rms']<.012
    entry=dict(index=i,title=spec['title'],phase=phase,bpm=spec['bpm'],meter='4/4',
               description=spec['description'],file=path.relative_to(OUT).as_posix(),sections=sections,verification=stats)
    if pad_study:entry['pad_study']=pad_study
    path.with_suffix('.json').write_text(json.dumps(entry,indent=2),encoding='utf-8')
    score=dict(spec=spec,lead_events=emitted,theme_a=themes['a'],theme_b=themes['b'])
    if not combat:score.update(pad_events=pad_events,pad_timeline=pad_timeline)
    (OUT/'scores'/f'{phase}_{i:02}_score.json').write_text(json.dumps(score,indent=2),encoding='utf-8')
    # A short lead-and-harmony study makes the new melody easy to judge separately.
    preview=np.zeros((round(32*beat*SR),2),np.float32)
    for bar in range(8):
        ch=chord(spec,spec['harmony_a'][bar])
        for p in voices_for(ch,None):audio.put(preview,'piano',p,bar*4*beat,3.5*beat,.11)
    for onset,duration,pitch in themes['a']:
        audio.put(preview,'piano',pitch,onset*beat,duration*beat*.88,.42)
    preview*=.75/max(.75,float(np.max(np.abs(preview))))
    preview[-2205:]*=np.linspace(1,0,2205)[:,None]
    previewpath=OUT/'melody_studies'/f'{phase}_{i:02}.ogg';save_audio(previewpath,preview)
    entry['melody_study']=previewpath.relative_to(OUT).as_posix()
    path.with_suffix('.json').write_text(json.dumps(entry,indent=2),encoding='utf-8')
    audio.note_sample.cache_clear()
    print('FINISHED',phase,i,spec['title'],round(stats['seconds'],1),flush=True)


def gallery():
    old_out=audio.OUT;audio.OUT=OUT
    entries=audio.gallery();audio.OUT=old_out
    path=OUT/'audition.html';page=path.read_text(encoding='utf-8')
    page=page.replace('Cinematic Auditions','Cinematic Auditions V2').replace('cinematic-v1','cinematic-v2')
    page=page.replace('Original themes, evolving arrangements, clear openings and closing codas.',
      'Rewritten melodies, complete eight-bar phrases and independent, punchier Combat songs. Build pads now sustain through bar lines, with slow intro chord changes.')
    for entry in entries:
        needle=f'<audio controls preload="none" src="{entry["file"]}"></audio>'
        page=page.replace(needle,needle+f'<details><summary>Check the melody: piano + harmony</summary><audio controls preload="none" src="{entry["melody_study"]}"></audio></details>')
        if entry.get('pad_study'):
            page=page.replace(needle,needle+f'<details><summary>Check the sustained background chords</summary><audio controls preload="none" src="{entry["pad_study"]}"></audio></details>')
    path.write_text(page,encoding='utf-8')
    manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
    manifest['collection']='Hexsporia — Cinematic Auditions V2: Melody rewrite'
    manifest['paired_phases']=False
    manifest['build_pad_revision']='Native sustained chords with tied common tones and slow intro harmony'
    manifest['composition_references']=['https://openmusictheory.github.io/period.html','https://musictheory.pugetsound.edu/mt21c/SentenceStructure.html']
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return entries


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase',choices=['build','combat']);parser.add_argument('--index',type=int);parser.add_argument('--resume',action='store_true');parser.add_argument('--gallery-only',action='store_true')
    args=parser.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if not args.gallery_only:
        audio.prepare_samples()
        for phase,rows in [('build',BUILD),('combat',COMBAT)]:
            if args.phase and args.phase!=phase:continue
            for index,row in enumerate(rows,1):
                if args.index and args.index!=index:continue
                spec=spec_for(row,index,phase)
                if args.resume:
                    metadata=list((OUT/phase).glob(f'{index:02}_*.json'))
                    if metadata:
                        e=json.loads(metadata[0].read_text(encoding='utf-8'))
                        current_pad=(phase!='build' or bool(e.get('pad_study')))
                        if current_pad and hashlib.sha256((OUT/e['file']).read_bytes()).hexdigest()==e['verification']['sha256']:
                            print('Verified existing',phase,index,flush=True);continue
                render(spec)
    entries=gallery();print('V2 gallery:',len(entries),'songs',OUT/'audition.html',flush=True)


if __name__=='__main__':main()
