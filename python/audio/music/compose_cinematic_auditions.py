"""Twenty original through-arranged Hexsporia auditions; never installs game assets.

Uses the bundled score writer for MIDI themes and genuine Surge XT preset renders
for a multisampled instrument bank. Arranging/mixing is deterministic given that bank.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
from pathlib import Path
import shutil
import sys
from functools import lru_cache

import mido
import numpy as np
import soundfile as sf
from scipy import signal
from pedalboard import Pedalboard, Reverb, HighpassFilter, LowpassFilter, Compressor

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'external/midi-agent-skill'))
from skills.generate_midi import generate_midi_from_dict
import surge_renderer as surge

SR = 44100
OUT = ROOT / 'docs/audio/auditions/cinematic_v1'
CACHE = ROOT / 'temp/audio/cinematic_v1'
SURGE = ROOT / 'temp/audio/surge_xt/Surge Synth Team'
surge.SURGE = SURGE
surge.PLUGIN = SURGE / 'Surge XT.vst3/Contents/x86_64-win/Surge XT.vst3'
surge.FACTORY = SURGE / 'SurgeXTData/patches_factory'
PATCHES = {
    'warm': 'Pads/MKS-70 Warm Pad.fxp',
    'space': 'Pads/Computers In Space.fxp',
    'choir': 'Pads/Choir Pad Thing.fxp',
    'strings': 'Pads/Winter Warmer.fxp',
    'piano': 'Keys/Soft Suitcase.fxp',
    'glass': 'Plucks/Bell 1.fxp',
    'pluck': 'Plucks/Ambient E-Guitar.fxp',
    'horn': 'Brass/Brassy.fxp',
    'lead': 'Leads/In The Distance.fxp',
    'round': 'Leads/Butter.fxp',
    'bass': 'Basses/Mellow.fxp',
    'grit': 'Basses/Plain.fxp',
}
surge.PATCHES = PATCHES

SCALES = {
    'aeolian': [0,2,3,5,7,8,10], 'dorian': [0,2,3,5,7,9,10],
    'lydian': [0,2,4,6,7,9,11], 'minor': [0,2,3,5,7,8,11],
}
# Every pair has its own theme, harmonic route, meter, orchestration and groove.
# Degrees are zero-based diatonic scale positions; phrase rhythms contain rests
# between their long melodic statements rather than a continuous four-note cell.
PIECES = [
 dict(title='The Living Frontier', combat='Hold the Living Line', root=50, mode='dorian', bpm=94, cbpm=128, meter=4,
      pad='warm', voice='horn', alt='pluck', groove=0,
      a=[0,5,2,6,0,3,5,4], b=[2,6,3,0,5,1,4,0],
      motif=[0,4,5,4,2,1,2,4,6,5,2,0],
      rhythm=[1.5,.5,2,1,1,2,3,1,2,2,2,4],
      description='Expansive Dorian frontier theme; answering guitar, warm synth horns, a hopeful final ascent.'),
 dict(title='Beneath the Biolights', combat='Bioluminescent Breakout', root=57, mode='aeolian', bpm=100, cbpm=136, meter=4,
      pad='space', voice='glass', alt='piano', groove=1,
      a=[0,2,5,6,3,0,4,0], b=[5,3,2,6,1,5,4,0],
      motif=[4,2,1,0,2,5,4,6,7,6,4,2],
      rhythm=[.5,1.5,1,3,1,.5,1.5,2,3,1,2,4],
      description='Glowing bell melody and submerged pads; a spacious downtempo build and fluid breakbeat combat.'),
 dict(title='A Garden of Machines', combat='The Clockwork Canopy', root=53, mode='lydian', bpm=84, cbpm=114, meter=3,
      pad='warm', voice='piano', alt='glass', groove=2,
      a=[0,4,1,5,0,2,4,0], b=[5,1,3,0,2,4,1,0],
      motif=[0,2,4,6,5,4,1,3,2,0],
      rhythm=[1,2,.5,1.5,2,1,2,1,3,3],
      description='Lydian wonder in three; lyrical electric keys, floating countermelody, rolling cinematic toms.'),
 dict(title='Signals Across the Mycelium', combat='No Signal Lost', root=52, mode='aeolian', bpm=106, cbpm=142, meter=4,
      pad='strings', voice='pluck', alt='lead', groove=3,
      a=[0,6,3,5,2,6,4,0], b=[3,5,0,2,6,1,4,0],
      motif=[0,1,4,3,2,4,7,6,5,4,1,0],
      rhythm=[1,.5,1.5,2,2,1,3,1,2,2,2,4],
      description='Delayed guitar calls over wide strings; syncopated forward motion and a broad melodic release.'),
 dict(title='Glass Beneath the Ash', combat='The Crystal Offensive', root=55, mode='dorian', bpm=92, cbpm=124, meter=3,
      pad='choir', voice='glass', alt='horn', groove=4,
      a=[0,3,5,2,6,3,4,0], b=[2,5,1,3,6,0,4,0],
      motif=[2,4,7,6,4,5,3,2,1,0],
      rhythm=[1,1,2,1,2,.5,1.5,2,3,3],
      description='A lilting crystal-and-choir score; restrained opening, low percussion, then a widescreen horn answer.'),
 dict(title='The Last Quiet Sector', combat='Sector Under Siege', root=48, mode='aeolian', bpm=88, cbpm=120, meter=4,
      pad='strings', voice='piano', alt='horn', groove=5,
      a=[0,5,3,6,2,5,4,0], b=[3,6,2,5,1,3,4,0],
      motif=[0,2,1,4,3,2,5,4,2,1,0,0],
      rhythm=[2,1,1,3,1,2,2,2,1,1,2,4],
      description='Intimate minor-key piano grows into a patient siege anthem; half-time drums and deep brass.'),
 dict(title='Orbital Rain', combat='Storm Over the Hexfield', root=54, mode='aeolian', bpm=110, cbpm=148, meter=4,
      pad='space', voice='round', alt='pluck', groove=6,
      a=[0,2,6,3,5,0,4,0], b=[5,2,3,6,1,5,4,0],
      motif=[4,7,6,4,5,2,3,4,2,1,2,0],
      rhythm=[1,2,.5,1.5,1,2,1,3,2,1,2,4],
      description='Rounded melodic electronica with a wide orbital pad; elastic percussion and a soaring final chorus.'),
 dict(title='Roots Remember', combat='Ancient Systems Awake', root=59, mode='dorian', bpm=78, cbpm=108, meter=3,
      pad='choir', voice='horn', alt='piano', groove=7,
      a=[0,3,6,2,5,3,4,0], b=[2,6,1,5,3,0,4,0],
      motif=[0,4,3,2,5,4,6,2,1,0],
      rhythm=[2,1,2,1,2,1,2,2,2,3],
      description='Ancient biological scale meets a patient machine pulse; spacious choir and a ceremonial triple-meter march.'),
 dict(title='A Light in the Void', combat='Against the Null Tide', root=51, mode='minor', bpm=96, cbpm=132, meter=4,
      pad='space', voice='lead', alt='glass', groove=8,
      a=[0,5,3,4,0,2,5,4], b=[5,2,6,3,1,5,4,0],
      motif=[0,2,4,6,7,4,5,3,2,1,6,7],
      rhythm=[2,1,1,2,3,1,2,2,1,1,2,4],
      description='A darker harmonic-minor narrative: hollow synth lead, distant glass, tense ascent and a resolved final cadence.'),
 dict(title='Tomorrow Takes Root', combat='Until the Core Goes Dark', root=50, mode='dorian', bpm=112, cbpm=152, meter=4,
      pad='strings', voice='horn', alt='round', groove=9,
      a=[0,3,2,6,5,3,4,0], b=[2,5,6,3,1,2,4,0],
      motif=[0,4,7,6,5,4,2,3,5,4,1,0],
      rhythm=[1,1,3,1,1,1,2,2,2,2,2,4],
      description='A defiant end-credit-scale melody; rising strings, open brass, broken-beat propulsion and a full final statement.'),
]


def degree(spec, number, register=0):
    return spec['root'] + SCALES[spec['mode']][number % 7] + 12 * (number // 7 + register)


def pitch_name(n):
    return ['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][n % 12] + str(n // 12 - 1)


def theme_events(spec, index, combat):
    """Use the supplied MIDI writer, then read actual note timing for the renderer."""
    bpm = spec['cbpm'] if combat else spec['bpm']
    themes = []
    for phrase in range(3):
        degrees = list(spec['motif'])
        if phrase == 1:
            degrees = [2-d if i < 5 else d+2 for i,d in enumerate(degrees[::-1])]
        elif phrase == 2:
            degrees = [d + (2 if i % 4 == 2 else 0) for i,d in enumerate(degrees)]
        # Combat receives a distinct rhythmic reading of the same world/theme.
        durations = list(spec['rhythm'])
        if combat:
            durations = durations[2:] + durations[:2]
        notes = [{'pitch': pitch_name(degree(spec, d, 1)), 'duration': str(4/t)}
                 for d,t in zip(degrees, durations)]
        data = {'title': f'cinematic_{index:02}_{int(combat)}_{phrase}', 'bpm': bpm,
                'tracks': [{'instrument': 'piano', 'notes': notes}]}
        source = Path(generate_midi_from_dict(data))
        target = OUT / 'themes' / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), target)
        active = {}; events = []; time = 0
        for msg in mido.MidiFile(target):
            time += msg.time
            if msg.type == 'note_on' and msg.velocity:
                active[msg.note] = time
            elif msg.type in ('note_off','note_on') and msg.note in active:
                start = active.pop(msg.note)
                events.append((start, time-start, msg.note))
        themes.append(sorted(events))
    return themes


def prepare_samples():
    CACHE.mkdir(parents=True, exist_ok=True)
    if not surge.PLUGIN.exists():
        # Reuse the existing pinned, hash-verified installer with a correct project root.
        import setup_surge
        setup_surge.ROOT = ROOT
        setup_surge.DIRECTORY = ROOT / 'temp/audio/surge_xt'
        setup_surge.main()
    (SURGE / 'SurgeXTUserData').mkdir(exist_ok=True)
    for role in PATCHES:
        target = CACHE / (role + '.npz')
        if target.exists():
            continue
        keys = [24,36,48] if role in ('bass','grit') else [36,48,60,72,84]
        print('Sampling Surge XT:', role, flush=True)
        hold = 7.0
        events = [(i*10,hold,n,90) for i,n in enumerate(keys)]
        wave = surge.render(role, events, len(keys)*10, sr=SR)
        samples = {}
        for i,n in enumerate(keys):
            x = wave[round(i*10*SR):round((i*10+9.5)*SR)].astype(np.float32)
            x = signal.sosfilt(signal.butter(2, 8500 if role not in ('bass','grit') else 1800,
                                          fs=SR, output='sos'), x, axis=0).astype(np.float32)
            rms = float(np.sqrt(np.mean(x[:SR*4]**2)))
            if not np.isfinite(x).all() or rms < 1e-6:
                raise ValueError(f'Invalid sample {role}/{n}')
            x *= min(.14/rms, 20)
            x = np.tanh(x)
            samples[str(n)] = x
        np.savez(target, **samples)


@lru_cache(maxsize=12)
def bank(role):
    with np.load(CACHE / (role+'.npz')) as data:
        return {int(k): data[k] for k in data.files}


@lru_cache(maxsize=128)
def note_sample(role, pitch, duration):
    samples = bank(role)
    key = min(samples, key=lambda n: abs(n-pitch))
    ratio = 2 ** ((pitch-key)/12)
    source = samples[key]
    tail = .65 if role in ('bass','grit') else 1.5
    count = round((duration+tail)*SR)
    pos = np.arange(count, dtype=np.float64)*ratio
    release = round(duration*SR)
    if release < count:
        # Shorten the held sample, then crossfade into its natural note-off tail.
        pos[release:] = 7*SR + np.arange(count-release)*ratio
    x = np.column_stack([np.interp(pos, np.arange(len(source)), source[:,c], right=0) for c in range(2)]).astype(np.float32)
    seam = min(round(.02*SR),release//2)
    if seam:
        x[max(0,release-seam):release] *= np.linspace(1,.3,seam)[:,None]
        x[release:release+seam] *= np.linspace(.3,1,seam)[:,None]
    attack = min(round(.012*SR),len(x))
    x[:attack] *= np.linspace(0,1,attack)[:,None]
    x[release:] *= np.exp(-np.arange(count-release)/(SR*(tail/3)))[:,None]
    x[-min(220,len(x)):] *= np.linspace(1,0,min(220,len(x)))[:,None]
    return x


def add(dst, src, at, gain=1., pan=0.):
    start = max(0,round(at*SR)); count = min(len(src),len(dst)-start)
    if count <= 0:
        return
    gains = np.array([math.sqrt(1-pan),math.sqrt(1+pan)],np.float32)*gain
    if src.ndim == 1:
        dst[start:start+count] += src[:count,None]*gains
    else:
        dst[start:start+count] += src[:count]*gains


def put(dst, role, pitch, at, duration, gain, pan=0.):
    add(dst, note_sample(role,int(pitch),round(max(.07,duration),2)),at,gain,pan)


@lru_cache(maxsize=48)
def drum(kind, flavor=0):
    rng = np.random.default_rng(719+flavor*43)
    duration = {'kick':.6,'snare':.36,'hat':.10,'open':.35,'tom':.8,'crash':2.8,'rise':3.5,'impact':2.3}[kind]
    t = np.arange(round(duration*SR))/SR
    noise = rng.normal(0,1,len(t))
    def filtered(low,high):
        return signal.sosfilt(signal.butter(2,[low,high],btype='bandpass',fs=SR,output='sos'),noise)
    if kind == 'kick':
        freq = 45+7*(flavor%3)+110*np.exp(-t*24)
        x = np.sin(2*np.pi*np.cumsum(freq)/SR)*np.exp(-t*9)+.08*filtered(1000,4500)*np.exp(-t*100)
    elif kind == 'snare':
        x = .36*filtered(600,6500)*np.exp(-t*17)+.3*np.sin(2*np.pi*(165+flavor*3)*t)*np.exp(-t*22)
    elif kind in ('hat','open'):
        x = .24*filtered(4500,13000)*np.exp(-t*(55 if kind=='hat' else 13))
    elif kind == 'tom':
        freq = 65+flavor*9+70*np.exp(-t*13)
        x = .8*np.sin(2*np.pi*np.cumsum(freq)/SR)*np.exp(-t*5)+.12*filtered(130,1100)*np.exp(-t*11)
    elif kind == 'crash':
        x = .3*filtered(2800,13000)*np.exp(-t*2.7)*(1+.12*np.sin(2*np.pi*31*t))
    elif kind == 'rise':
        x = .19*filtered(800,6500)*(t/duration)**2
    else:
        freq = 35+90*np.exp(-t*9)
        x = .8*np.sin(2*np.pi*np.cumsum(freq)/SR)*np.exp(-t*3.6)+.14*filtered(180,1600)*np.exp(-t*5)
    x *= np.minimum(t/.003,1)
    x[-441:] *= np.linspace(1,0,441)
    return x.astype(np.float32)


def section_plan(spec, combat):
    bpm = spec['cbpm'] if combat else spec['bpm']; meter = spec['meter']
    total = round((176*bpm/60/meter)/4)*4
    # Different musical architecture for the two phases; every ending resolves.
    proportions = ([.08,.18,.15,.12,.11,.16,.13,.07] if combat else [.10,.18,.17,.10,.12,.16,.10,.07])
    counts = [max(4,round(total*p/4)*4) for p in proportions]
    counts[5] += total-sum(counts)
    names = ['Opening','Theme A','Answer B','Development','Stillness','Theme returns','Final ascent','Coda']
    result=[]; bar=0
    for label,count in zip(names,counts):
        result.append(dict(name=label,start_bar=bar,bars=count,start_seconds=bar*meter*60/bpm))
        bar += count
    return result,bar


def chord_for(spec, bar, section):
    prog = spec['b'] if section in (2,3,4) else spec['a']
    deg = prog[(bar//2)%len(prog)]
    return [degree(spec, deg+offset) for offset in (0,2,4)]


def friendly_note(pitch, chord):
    # Avoid sustained semitone rubs against the held triad while retaining contour.
    options = [pitch+i for i in (0,-1,1,-2,2,-3,3)]
    return next((p for p in options if all((p-c)%12 not in (1,11) for c in chord)),pitch)


def render_piece(spec,index,combat):
    phase = 'combat' if combat else 'build'
    title = spec['combat'] if combat else spec['title']
    slug = f'{index:02}_{title.lower().replace(" ","_")}'
    dest = OUT/phase; dest.mkdir(parents=True,exist_ok=True)
    bpm = spec['cbpm'] if combat else spec['bpm']; beat = 60/bpm; meter = spec['meter']
    sections,bars = section_plan(spec,combat)
    seconds = bars*meter*beat+5
    shape=(round(seconds*SR),2)
    bed=np.zeros(shape,np.float32); melody=np.zeros(shape,np.float32); rhythm=np.zeros(shape,np.float32)
    themes=theme_events(spec,index,combat)
    rng=np.random.default_rng(1000+index*13+int(combat))
    previous=None
    section_gains=[.40,.70,.78,.87,.38,.86,1.,.43]
    for sec,s in enumerate(sections):
        energy=section_gains[sec]
        start=s['start_bar']; end=start+s['bars']
        print(f'  {phase}/{index:02}: {s["name"]}',flush=True)
        for bar in range(start,end):
            local=bar-start; at=bar*meter*beat
            # A long final tonic closes each song instead of wrapping to the intro.
            chord=chord_for(spec,bar,sec) if sec!=7 else [degree(spec,d) for d in (0,2,4)]
            if local%2==0:
                # Invert into smoothly moving, open voicings rather than block jumps.
                candidates=[]
                for inversion in range(3):
                    values=sorted([chord[(j+inversion)%3]+(12 if j+inversion>=3 else 0) for j in range(3)])
                    while values[0]>55: values=[p-12 for p in values]
                    for octave in (-12,0,12):
                        v=[p+octave for p in values]
                        if 43<=v[0]<=62:
                            candidates.append(v)
                voices=min(candidates,key=lambda v:sum(abs(a-b) for a,b in zip(v,previous))) if previous else candidates[0]
                previous=voices
                for j,pitch in enumerate(voices):
                    put(bed,spec['pad'],pitch,at+j*.025,2*meter*beat-.08,.26*energy,[-.45,0,.45][j])
                if sec in (3,5,6) and combat:
                    for pitch in (chord[0],chord[2]):
                        put(bed,'horn',pitch,at,.9*beat,.15*energy)
            # Bass phrases: held roots in the build; varying root/fifth rhythms in combat.
            bass=chord[0]
            while bass>43: bass-=12
            while bass<28: bass+=12
            if sec not in (0,4,7) or local%2==0:
                positions = [0] if not combat or sec in (0,4,7) else [[0,1.5,2.75],[0,.75,2,3.5],[0,1,2.5]][index%3]
                for k,pos in enumerate(positions):
                    if pos>=meter: continue
                    length=(meter*beat*.92 if len(positions)==1 else .52*beat)
                    put(rhythm,'grit' if combat else 'bass',bass+(7 if k==len(positions)-1 and local%4==3 else 0),
                        at+pos*beat,length,(.36 if combat else .29)*energy)
            # Arpeggios are supporting figures, with holes and evolving order.
            if sec in (1,2,3,5,6) and local%4!=3:
                steps=meter*(2 if combat or index in (4,7) else 1)
                order=([0,2,1,2,0,1,2,1] if index%2 else [0,1,2,1,2,0,1,2])
                for k in range(steps):
                    if (k+bar+index)%7==0:continue
                    pitch=chord[order[(k+local//4)%8]]+12
                    put(bed,spec['alt'],pitch,at+(k*meter/steps)*beat,.22*beat,.065*energy,(-.5 if k%2 else .5))
            # Hand-arranged groove families: sparse, broken, half-time, or cinematic triple.
            if sec not in (0,4,7) or (sec==0 and local>=s['bars']//2):
                drumgain=(.40 if combat else .13)*energy
                kick_patterns=[[0,2.5],[0,1.75,2.5],[0,1.5],[0,.75,2.5],[0,1.5],
                               [0,2.75],[0,1.5,2.75],[0,2],[0,1.75,3],[0,.75,2,3.5]]
                kicks=[p for p in kick_patterns[index-1] if p<meter]
                if not combat:kicks=kicks[:1]
                for p in kicks:add(rhythm,drum('kick',index%3),at+p*beat,drumgain)
                back=[1,3] if meter==4 else [1.5]
                if index in (6,9):back=[2] if meter==4 else [1.5]
                for p in back:
                    if p<meter:add(rhythm,drum('snare',index%4),at+p*beat,drumgain*.55)
                subdivision=2 if combat else 1
                for k in range(meter*subdivision):
                    if (k+bar)%5==0:continue
                    swing=.09*beat if index in (2,7) and k%2 else 0
                    add(rhythm,drum('hat'),at+k*beat/subdivision+swing,drumgain*(.22 if k%2 else .33),.3)
                if combat and local%4==3:
                    for k in range(3 if local%8!=7 else 6):
                        add(rhythm,drum('tom',k%4),at+(meter-.75+k*.125)*beat,drumgain*.55,(-.5+k*.17))
                if meter==3 and sec in (3,5,6):
                    add(rhythm,drum('tom',index%4),at+2*beat,drumgain*.65,-.3)
            # An answering counterline only in open spaces, never a nonstop lead.
            if sec in (2,5,6) and local%8 in (5,7):
                for k,offset in enumerate((4,2,0)):
                    put(melody,spec['alt'],friendly_note(chord[k%3]+12,chord),at+k*.65*beat,
                        .8*beat,.15*energy, .35)
        # A/B/development statements, followed by at least two bars of breathing space.
        if sec in (1,2,3,5,6):
            phrase=1 if sec==2 else (2 if sec==3 else 0)
            for phrase_bar in range(start,end,8):
                for note_i,(t,d,pitch) in enumerate(themes[phrase]):
                    t*=.79 if meter==3 else 1
                    d*=.79 if meter==3 else 1
                    absolute=phrase_bar*meter*beat+t
                    if absolute>=(min(phrase_bar+6,end))*meter*beat: continue
                    bar=int(absolute/(meter*beat)); chord=chord_for(spec,bar,sec)
                    pitch=friendly_note(pitch,chord)
                    role=spec['alt'] if sec==2 else spec['voice']
                    # Only the final statement doubles the melody at a lower octave.
                    gain=(.34 if combat else .28)*energy*(.91+.09*rng.random())
                    put(melody,role,pitch,absolute+rng.uniform(0,.012),d*.86,gain,-.12)
                    if sec==6:
                        put(melody,'strings',pitch-12,absolute,d*.91,gain*.32,.3)
        # Musical transitions: small breath, reverse noise, low impacts, cymbal tails.
        if sec in (1,2,3,5,6):
            at=start*meter*beat
            add(rhythm,drum('crash'),at,.13 if combat else .055,.3)
            if sec in (3,5,6):
                add(bed,drum('rise'),max(0,at-3.5),.20 if combat else .09,-.3)
                add(rhythm,drum('impact'),at,.16 if combat else .06)
        if sec==7:
            at=start*meter*beat
            for j,p in enumerate([degree(spec,d,1) for d in (4,2,0)]):
                put(melody,spec['alt'],p,at+j*beat,2*beat,.19,-.2+j*.2)
    # Separate spaces for score, lead and drums keep the foreground from becoming shrill.
    bed=Pedalboard([HighpassFilter(cutoff_frequency_hz=110),LowpassFilter(cutoff_frequency_hz=6500),
                   Reverb(room_size=.78,damping=.7,wet_level=.19,dry_level=.85)])(bed.T,SR).T
    melody=Pedalboard([HighpassFilter(cutoff_frequency_hz=220),LowpassFilter(cutoff_frequency_hz=4400),
                      Reverb(room_size=.68,damping=.7,wet_level=.14,dry_level=.9)])(melody.T,SR).T
    # Dotted-eighth echo adds depth but stays below the primary melody.
    shift=round(beat*.75*SR)
    melody[shift:]+=melody[:-shift,::-1].copy()*.12
    mix=bed+melody+rhythm
    del bed,melody,rhythm
    mix=Pedalboard([HighpassFilter(cutoff_frequency_hz=28),
                   Compressor(threshold_db=-14,ratio=1.8,attack_ms=25,release_ms=180)])(mix.T,SR).T
    rms=float(np.sqrt(np.mean(mix**2)))
    mix*=min(.13/max(rms,1e-8),3.)
    mix=np.tanh(mix*1.12)/1.12
    peak=float(np.max(np.abs(mix)))
    if peak>.87:mix*=.87/peak
    fadein=round(.12*SR); fadeout=round((7 if index%2 else 10)*SR)
    mix[:fadein]*=np.linspace(0,1,fadein)[:,None]
    mix[-fadeout:]*=np.linspace(1,0,fadeout)[:,None]**1.5
    path=dest/(slug+'.ogg')
    temporary=path.with_suffix('.rendering')
    with sf.SoundFile(temporary,'w',samplerate=SR,channels=2,format='OGG',subtype='VORBIS') as stream:
        for offset in range(0,len(mix),16384):stream.write(mix[offset:offset+16384])
    temporary.replace(path)
    # Decode the actual delivered file for verification, including lossy peak overshoot.
    delivered,rate=sf.read(path,dtype='float32',always_2d=True)
    stats={'seconds':len(delivered)/rate,'sample_rate':rate,'peak_dbfs':20*np.log10(max(float(np.max(np.abs(delivered))),1e-9)),
           'rms_dbfs':20*np.log10(max(float(np.sqrt(np.mean(delivered**2))),1e-9)),
           'finite':bool(np.isfinite(delivered).all()),'end_rms':float(np.sqrt(np.mean(delivered[-SR:]**2))),
           'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    assert 165<stats['seconds']<200 and stats['finite'] and stats['peak_dbfs']<0,stats
    assert stats['end_rms']<.012,stats
    result=dict(index=index,title=title,phase=phase,bpm=bpm,meter=f'{meter}/4',
                key=pitch_name(spec['root'])[:-1]+' '+spec['mode'],description=spec['description'],
                file=path.relative_to(OUT).as_posix(),sections=sections,verification=stats)
    (dest/(slug+'.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('FINISHED',phase,index,title,round(stats['seconds'],1),'seconds',flush=True)
    note_sample.cache_clear()
    return result


def gallery():
    entries=[]
    for phase in ('build','combat'):
        for path in sorted((OUT/phase).glob('*.json')):entries.append(json.loads(path.read_text(encoding='utf-8')))
    manifest={'collection':'Hexsporia — Cinematic Auditions Vol. 1','tracks':entries,'loop':False,
              'instrument':'Surge XT 1.3.4 native factory presets, multisampled locally',
              'patches':{role:{'file':path,'sha256':hashlib.sha256((surge.FACTORY/path).read_bytes()).hexdigest()}
                         for role,path in PATCHES.items()},
              'references':['https://github.com/Anuken/Mindustry/tree/v146/core/assets/music',
                            'https://mindustry-unofficial.fandom.com/wiki/Music'],
              'reference_use':'Arrangement and texture reference only; no Mindustry audio is sampled in these songs.'}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    cards=[]
    for e in entries:
        marks=''.join(f'<button onclick="seek(this,{s["start_seconds"]:.2f})">{html.escape(s["name"])}</button>' for s in e['sections'])
        cards.append(f'<article data-phase="{e["phase"]}"><small>{e["phase"].upper()} · {e["index"]:02} · {e["bpm"]} BPM · {e["meter"]} · {e["verification"]["seconds"]/60:.2f} min</small>'
                     f'<h2>{html.escape(e["title"])}</h2><p>{html.escape(e["description"])}</p>'
                     f'<audio controls preload="none" src="{e["file"]}"></audio><div class="marks">{marks}</div>'
                     f'<label>Rating <select><option>Unrated</option><option>Favorite</option><option>Keep exploring</option><option>Pass</option></select></label>'
                     f'<textarea placeholder="Listening notes" aria-label="Notes for {html.escape(e["title"])}"></textarea>'
                     f'<a href="{e["file"]}" download>Download OGG</a></article>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hexsporia — Cinematic Auditions</title><style>
body{background:#080b09;color:#e6f0fa;font:16px system-ui;margin:0;padding:36px;max-width:1350px;margin:auto}
h1{color:#4ade80;font-size:clamp(26px,4vw,48px)}h2{font-size:23px;margin:12px 0}p{line-height:1.6;color:#b5c6bf}
nav{position:sticky;top:0;background:#080b09ee;padding:14px 0;z-index:2}button,select{background:#1e332a;color:#d5ffe5;border:1px solid #47705a;padding:9px;border-radius:6px;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(350px,1fr));gap:20px}article{background:#121c18;border:1px solid #2d493a;border-radius:12px;padding:24px}
audio{width:100%;margin:14px 0}small{color:#75c8a0}.marks{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:18px}.marks button{font-size:11px;padding:6px}
textarea{display:block;box-sizing:border-box;width:100%;height:65px;margin:12px 0;background:#080b09;color:white;border:1px solid #365543;padding:9px}a{color:#4ade80}
</style><h1>HEXSPORIA / CINEMATIC AUDITIONS</h1>
<p>10 Build songs · 10 Combat songs · approximately three minutes each.<br>Original themes, evolving arrangements, clear openings and closing codas. These are auditions; the game's installed soundtrack is unchanged.</p>
<nav><button onclick="filter('all')">All 20</button> <button onclick="filter('build')">Build / planning</button> <button onclick="filter('combat')">Combat</button> <button onclick="exportNotes()">Export listening notes</button></nav>
<main class="grid">'''+''.join(cards)+'''</main><script>
const cards=[...document.querySelectorAll('article')];
document.addEventListener('play',e=>{if(e.target.tagName==='AUDIO')document.querySelectorAll('audio').forEach(a=>{if(a!==e.target)a.pause()})},true);
function filter(p){cards.forEach(c=>c.hidden=p!=='all'&&c.dataset.phase!==p)}
function seek(b,s){const a=b.closest('article').querySelector('audio');a.currentTime=s;a.play()}
const key=c=>'hexsporia-cinematic-v1-'+c.querySelector('audio').getAttribute('src');
cards.forEach(c=>{const s=c.querySelector('select'),t=c.querySelector('textarea');try{const d=JSON.parse(localStorage.getItem(key(c))||'{}');s.value=d.rating||'Unrated';t.value=d.notes||''}catch{};[s,t].forEach(x=>x.addEventListener('input',()=>{try{localStorage.setItem(key(c),JSON.stringify({rating:s.value,notes:t.value}))}catch{}}))});
function exportNotes(){const data=cards.map(c=>({track:c.querySelector('h2').textContent,phase:c.dataset.phase,rating:c.querySelector('select').value,notes:c.querySelector('textarea').value}));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='hexsporia-listening-notes.json';a.click();URL.revokeObjectURL(a.href)}
</script></html>'''
    (OUT/'audition.html').write_text(page,encoding='utf-8')
    return entries


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--index',type=int);parser.add_argument('--phase',choices=['build','combat']);parser.add_argument('--gallery-only',action='store_true');parser.add_argument('--resume',action='store_true')
    args=parser.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if not args.gallery_only:
        prepare_samples()
        for i,spec in enumerate(PIECES,1):
            if args.index and i!=args.index:continue
            for combat in (False,True):
                if args.phase and args.phase!=('combat' if combat else 'build'):continue
                phase='combat' if combat else 'build'
                if args.resume:
                    existing=list((OUT/phase).glob(f'{i:02}_*.json'))
                    if existing:
                        data=json.loads(existing[0].read_text(encoding='utf-8'))
                        audio=OUT/data['file']
                        if audio.exists() and hashlib.sha256(audio.read_bytes()).hexdigest()==data['verification']['sha256']:
                            print('Verified existing:',phase,i,flush=True)
                            continue
                render_piece(spec,i,combat)
    entries=gallery();print('Gallery:',OUT/'audition.html','Tracks:',len(entries),flush=True)


if __name__=='__main__':main()
