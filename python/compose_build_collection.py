"""Ten original standalone build auditions; never installs game audio."""
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import audition_themes as synth
import compose_clear_chords as clear
from compose_reactor_full import lead_room
from audio_palette import SR,add,tone,noise,write_ogg
from skills.generate_midi import parse_pitch,parse_duration

ROOT=clear.ROOT
OUT=ROOT/'docs/audio/workbench/build_collection'
# Chord pitch classes are spread/inverted below to minimize individual movement.
CHORDS={'Dm':('D1','A1',['D','F','A']), 'Bb':('Bb1','F2',['Bb','D','F']),
 'F':('F1','C2',['F','A','C']), 'C':('C2','G2',['C','E','G']),
 'G':('G1','D2',['G','B','D']), 'Gm':('G1','D2',['G','Bb','D']),
 'Am':('A1','E2',['A','C','E']), 'Em':('E1','B1',['E','G','B']),
 'D':('D2','A2',['D','F#','A']), 'A':('A1','E2',['A','C#','E']),
 'Bm':('B1','F#2',['B','D','F#']), 'E':('E1','B1',['E','G#','B'])}

IDEAS=[
 dict(name='01_signal_horizon',title='Signal Horizon',bpm=104,
  chords=['Dm','Bb','F','C','Dm','G','Bb','C'],style='steady',kind='gentle_triangle',
  active=[1,3,4,6],motifs=[['F4','A4','D4'],['G4','E4','C4'],['A4','F4','D4'],['F4','D4','Bb3']],
  rhythm=[1,1,2],description='Closest to the selected sound: broad chords, a restrained three-note hook, and whole phrases of breathing room.'),
 dict(name='02_copper_rain',title='Copper Rain',bpm=112,
  chords=['Em','C','G','D','Em','Am','C','D'],style='broken',kind='motif_triangle',
  active=[0,2,5,7],motifs=[['B4','G4','E4','G4'],['D5','B4','G4','B4'],['E5','C5','A4','C5'],['A4','F#4','D4','F#4']],
  rhythm=[.5,.5,1,2],description='A light mechanical break, brief digital answers, and an arpeggio that appears only between lead phrases.'),
 dict(name='03_glass_frontier',title='Glass Frontier',bpm=96,
  chords=['Am','F','C','G','Am','D','F','G'],style='slow',kind='wavetable',
  active=[1,4,7],motifs=[['A4','C5'],['E5','C5'],['D5','B4']],rhythm=[2,2],
  description='Wide sustained synth, very few melody notes, and a Dorian lift in the second half.'),
 dict(name='04_tidal_machines',title='Tidal Machines',bpm=108,
  chords=['Dm','G','Dm','C','Bb','F','G','Dm'],style='dub',kind='gentle_triangle',
  active=[],motifs=[],rhythm=[],description='No foreground lead: a moving upper chord voice, warm bass, and delayed offbeat synth chords carry the theme.'),
 dict(name='05_ember_atlas',title='Ember Atlas',bpm=100,
  chords=['Bm','G','D','A','Bm','Em','G','A'],style='march',kind='synth_strings',
  active=[0,2,4,6],motifs=[['F#4','D4','B3'],['A4','F#4','D4'],['D5','B4','F#4'],['B4','G4','D4']],
  rhythm=[1.5,.5,2],description='A low cinematic synth-string theme, distant toms, and a stronger rising answer in the second half.'),
 dict(name='06_orbital_garden',title='Orbital Garden',bpm=114,
  chords=['C','G','Am','F','C','Em','F','G'],style='triplet',kind='gentle_triangle',
  active=[1,3,5,7],motifs=[['B4','D5','G4'],['C5','A4','F4'],['B4','G4','E4'],['D5','B4','G4']],
  rhythm=[1,1,2],description='More hopeful without becoming cheerful: a three-against-four sequencer and spacious answering phrases.'),
 dict(name='07_blackwater_grid',title='Blackwater Grid',bpm=106,
  chords=['Em','Am','C','Bm','Em','G','Am','D'],style='industrial',kind='triangle_edge',
  active=[0,3,4,7],motifs=[['E4','B4','G4','E4'],['F#4','D4','B3','D4'],['G4','E4','B3','E4'],['A4','F#4','E4','D4']],
  rhythm=[.5,.5,1,2],description='The darkest option: low distorted atmosphere beneath clean chords, restrained industrial percussion, and a compact hook.'),
 dict(name='08_wayfinder',title='Wayfinder',bpm=110,
  chords=['Dm','F','Bb','C','Gm','Bb','C','Dm'],style='broken',kind='gentle_triangle',
  active=[0,1,4,5],motifs=[['A4','F4','D4'],['C5','A4','F4'],['D5','Bb4','G4'],['F5','D5','Bb4']],
  rhythm=[1,1,2],description='Call and response between two synth registers; the lead then steps aside for a chord-and-bass passage.'),
 dict(name='09_distant_relay',title='Distant Relay',bpm=92,
  chords=['Am','C','F','Em','Am','G','F','E'],style='ambient',kind='gentle_triangle',
  active=[],motifs=[],rhythm=[],description='Almost ambient: no lead or snare, long harmonic movement, a low heartbeat, and occasional high synth fragments.'),
 dict(name='10_first_light_foundry',title='First Light Foundry',bpm=116,
  chords=['G','D','Em','C','G','Bm','C','D'],style='steady',kind='motif_triangle',
  active=[0,2,4,7],motifs=[['D5','B4','G4','B4'],['B4','G4','E4','G4'],['G4','B4','D5','B4'],['A4','F#4','E4','D4']],
  rhythm=[.5,1,.5,2],description='The most forward-moving choice: a warmer major center, syncopated synth phrases, and a fuller final passage.')]


def voicings(names):
    previous=[50,57,62,65]
    result=[]
    for name in names:
        root,fifth,classes=CHORDS[name]
        pcs={parse_pitch(p+'3')%12 for p in classes}
        candidates=[n for n in range(46,74) if n%12 in pcs]
        options=[v for v in itertools.combinations(candidates,4)
                 if {n%12 for n in v}==pcs and all(3<=b-a<=12 for a,b in zip(v,v[1:])) and v[-1]-v[0]>=12]
        best=min(options,key=lambda v:sum(abs(a-b) for a,b in zip(v,previous))+.08*abs(sum(v)/4-60))
        pitches=[synth_note_name(n) for n in best]
        result.append((name,8,root,fifth,pitches));previous=best
    return result


def synth_note_name(n):
    return clear.source.figures.NAMES[n%12]+str(n//12-1)


def phrase(name,notes,durations,bpm,kind,level=.085):
    seq=list(zip(notes,[str(4/d) for d in durations]))
    dry=synth.render_synth(name,seq,bpm,kind,.86)
    wet=lead_room(dry)*.15
    add(wet,dry,0,.85)
    return clear.source.level(wet,level)


def percussion(idea,length):
    bpm=idea['bpm'];beat=60/bpm;bar=4*beat;style=idea['style']
    mix=np.zeros((length,2))
    kick=tone(.32,120,43,16,.25)
    hat=noise(.05,1201,6000,12500,65)
    rim=noise(.08,1202,1500,5000,55)+tone(.08,270,220,50,.1)*.15
    tom=tone(.28,135,65,15,.25)
    for b in range(16):
        if b<2 or (b in [8,9] and style not in ['steady','march']):continue
        t=b*bar
        kicks=[0] if style in ['ambient','slow','march'] else ([0,2.75] if style=='broken' else [0,2.5])
        for k in kicks:add(mix,kick,t+k*beat,.22)
        if style!='ambient':
            for k in ([2] if style not in ['broken','industrial'] else [1,3]):
                add(mix,rim,t+k*beat,.09,.2)
            for k in range(8 if style in ['steady','broken','triplet'] else 4):
                add(mix,hat,t+k*(.5 if style in ['steady','broken','triplet'] else 1)*beat,.013 if k%2 else .021,-.35)
        if style in ['march','industrial'] and b%4==3:
            for k in [2.5,3,3.5]:add(mix,tom,t+k*beat,.07,.25)
    return clear.source.level(mix,.012 if style=='ambient' else .021)


def render(index,idea):
    name=idea['name'];bpm=idea['bpm'];beat=60/bpm;bar=4*beat
    length=round((16*bar+3)*SR)
    chords=voicings(idea['chords'])
    clear.flow.BPM=bpm
    pad=clear.clean_pad(name+'_chords',chords)
    if idea['style'] in ['ambient','slow']:pad=synth.lowpass(pad,1400)
    pad=clear.source.level(pad,.13)
    mix=np.zeros((length,2),dtype=np.float32);add(mix,pad)
    add(mix,percussion(idea,length))
    # Bass enters after two bars; long roots leave space beneath the chord body.
    for i,(_,_,root,fifth,_) in enumerate(chords):
        durations=[2,2,2,2] if idea['style'] not in ['ambient','slow'] else [4,4]
        pitches=[root,root,fifth,root] if len(durations)==4 else [root,fifth]
        low=synth.render_synth(name+f'_bass{i}',list(zip(pitches,[str(4/d) for d in durations])),bpm,
                               'reese' if idea['style'] in ['industrial','march'] else 'round',.9)
        if i: add(mix,clear.source.level(low,.035),i*2*bar)
    # Explicit phrase placement creates real rests rather than a perpetual lead.
    for j,i in enumerate(idea['active']):
        start=(i*2+(0 if j%2==0 else .5))*bar
        add(mix,phrase(name+f'_theme{j}',idea['motifs'][j],idea['rhythm'],bpm,idea['kind']),start)
    # Secondary patterns are deliberately restricted to selected passages.
    for i,(_,_,_,_,pitches) in enumerate(chords):
        style=idea['style']; start=i*2*bar
        if style in ['broken','triplet'] and i not in idea['active']:
            d=1/3 if style=='triplet' else .5
            steps=12 if style=='triplet' else 8
            notes=[synth_note_name(parse_pitch(pitches[k%3])+12) for k in range(steps)]
            layer=phrase(name+f'_sequence{i}',notes,[d]*steps,bpm,'motif_triangle',.027)
            add(mix,layer,start+bar)
        elif style=='dub' and i>=1:
            for k in [1.5,4.5]:
                for v,pitch in enumerate(pitches[1:]):
                    layer=phrase(name+f'_stab{i}_{k}_{v}',[pitch],[.75],bpm,'triangle_edge',.018)
                    add(mix,layer,start+k*beat,1,(-.3,0,.3)[v])
                    add(mix,synth.lowpass(layer[:,::-1],1800),start+(k+.75)*beat,.28)
        elif style=='ambient' and i in [1,3,5,7]:
            notes=[synth_note_name(parse_pitch(pitches[-1])+12),synth_note_name(parse_pitch(pitches[-2])+12)]
            add(mix,phrase(name+f'_distant{i}',notes,[1,2],bpm,'wavetable',.032),start+bar)
    # Gentle section shaping, without a compressor or saturation on the chords.
    t=np.arange(length)/SR
    movement=1+.06*np.sin(2*np.pi*t/(8*bar))
    mix*=movement[:,None]
    mix=clear.source.level(mix,.145)
    if abs(mix).max()>.82:mix*=.82/float(abs(mix).max())
    mix[:round(.12*SR)]*=np.linspace(0,1,round(.12*SR))[:,None]
    mix[-round(2*SR):]*=np.linspace(1,0,round(2*SR))[:,None]
    write_ogg(OUT/(name+'.ogg'),mix)
    sf.write(synth.CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    metadata=dict(idea,seconds=len(mix)/SR,voicings=[c[-1] for c in chords],
                  melodic_phrases=len(idea['active']),pad_distortion=False,master_saturation=False)
    (OUT/(name+'.json')).write_text(json.dumps(metadata,indent=2))
    print(f'{index+1}/10 {idea["title"]}: {len(mix)/SR:.1f}s',flush=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/'temp/audio/workbench/build_collection'
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=list((ROOT/'docs/audio/final').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    for i,idea in enumerate(IDEAS):render(i,idea)
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    write_catalog()
    print('All ten auditions complete; installed soundtrack unchanged',flush=True)


def write_catalog():
    lines=['# Build theme auditions','', 'Ten original 16-bar studies. Installed game audio is unchanged.', '']
    for i,d in enumerate(IDEAS):
        lines += [f'## {i+1}. {d["title"]} — {d["bpm"]} BPM','',d['description'],'',
                  f'Progression: {" → ".join(d["chords"])}. Two bars per chord.', '',f'Audio: `{d["name"]}.ogg`.','']
    lines+=['Regenerate: `.venv/Scripts/python.exe python/compose_build_collection.py`.','',
            'MIDI uses the bundled skill. Original synths; no soundfont required. Clean chord bus and linear master.',
            'Lossless WAVs and MIDI scores are retained in `temp/audio/workbench/build_collection/`.']
    (OUT/'README.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':main()
