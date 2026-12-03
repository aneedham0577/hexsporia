"""Ten original, edit-oriented trailer cues with a melody-forward mix."""
from pathlib import Path
import json, html, hashlib, sys
import numpy as np
import soundfile as sf
from scipy import signal
from pedalboard import Pedalboard, Reverb, Compressor, HighpassFilter, LowpassFilter
import compose_cinematic_auditions as audio
from install_cinematic_soundtrack import write_midi

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'docs/trailer/music'
SR=audio.SR
SPECS=[
 dict(title='Chain Reaction',bpm=144,root=50,voice='pluck',pad='strings',style='break',counts=[2,6,4,4,8,8],
      chords=[(0,3),(0,3),(8,4),(7,4),(5,3),(8,4),(10,4),(0,3)],
      phrases=['7:.5 7:.5 12:1 10:.5 7:.5 3:1','8:1 7:.5 3:.5 5:1 7:1','12:1.5 10:.5 8:1 7:1','7:1 2:.5 5:.5 2:1 -:1','5:.5 7:.5 8:1 12:1 10:1','8:1.5 7:.5 3:1 0:1','10:1 14:.5 12:.5 10:1 7:1','3:1 2:.5 3:.5 0:2'],
      description='Industrial breakbeat: a clipped guitar-like hook, syncopated low riff, percussion-only pivot and an octave-lift action payoff.'),
 dict(title='A World Worth Defending',bpm=108,root=48,voice='piano',pad='warm',style='emotional',counts=[2,4,4,2,4,8],
      chords=[(0,3),(8,4),(3,4),(10,4),(5,3),(8,4),(7,4),(0,3)],
      phrases=['7:1 12:2 10:1','8:1.5 7:.5 3:2','7:1 10:1 15:1.5 14:.5','14:1 12:1 10:2','12:1.5 8:.5 7:1 5:1','8:2 7:1 3:1','2:1 7:1 11:1 14:1','12:2 7:1 0:1'],
      description='Emotional piano-to-cinema arc: intimate complete opening phrase, lyrical string response, rising toms and a warm major-tonic title resolution.'),
 dict(title='Overgrowth',bpm=120,root=42,voice='round',pad='space',style='dark',counts=[2,4,6,2,6,8],
      chords=[(0,3),(0,3),(1,4),(1,4),(8,4),(5,3),(7,4),(0,3)],
      phrases=['0:1.5 7:.5 3:1 2:1','0:2 3:1 7:1','8:1 5:1 1:2','5:1.5 8:.5 13:2','12:1 8:1 7:1 3:1','5:1 8:1 12:1 7:1','11:1 14:1 7:2','3:1 2:1 0:2'],
      description='Dark biological reveal: low pulse, chromatic harmonic threat, half-time impacts and a sustained synth/string climax; dramatic without brass.'),
 dict(title='Critical Mass',bpm=150,root=40,voice='lead',pad='strings',style='rock',counts=[2,6,4,4,10,8],
      chords=[(0,3),(3,4),(5,3),(0,3),(8,4),(5,3),(7,4),(0,3)],
      phrases=['0:.5 0:.5 7:1 10:.5 12:1.5','10:1 7:.5 3:.5 7:2','5:.5 7:.5 8:1 12:1 8:1','7:1.5 3:.5 2:1 0:1','8:.5 10:.5 12:1 15:1 12:1','12:1 8:1 7:1 5:1','7:.5 11:.5 14:1 11:1 7:1','12:1 10:.5 7:.5 0:2'],
      description='Electronic rock sprint: muscular bass riff, straight kick/snare drive, a stripped riff break and a bigger double-time final lead statement.'),
 dict(title='Against All Odds',bpm=132,root=43,voice='round',pad='choir',style='anthem',counts=[2,4,6,2,8,8],
      chords=[(0,3),(5,3),(8,4),(3,4),(10,4),(8,4),(7,4),(0,3)],
      phrases=['7:1 12:1.5 10:.5 7:1','8:1 12:1 15:2','15:1.5 12:.5 8:1 7:1','10:1 7:1 3:2','10:.5 12:.5 14:1 17:1 14:1','15:2 12:1 8:1','14:1 11:1 7:1 2:1','3:1 2:1 12:2'],
      description='Hopeful cinematic anthem: a broad rising theme, rolling tom crescendo, full octave melody return and an expansive final title chord.'),
 dict(title='Zero Hour',bpm=156,root=45,voice='pluck',pad='strings',style='chase',counts=[2,6,6,4,10,8],
      chords=[(0,3),(0,3),(5,3),(8,4),(3,4),(10,4),(7,4),(0,3)],
      phrases=['0:.5 7:.5 12:1 -:.5 10:.5 7:1','3:.5 7:.5 10:1 7:.5 3:.5 0:1','5:1 8:.5 12:.5 15:1 12:1','15:1 12:1 8:1 7:.5 8:.5','10:.5 12:.5 15:1 19:1 15:1','14:1.5 12:.5 10:1 7:1','11:.5 14:.5 19:1 14:1 11:1','12:1 7:1 3:.5 2:.5 0:1'],
      description='Urgent chase cue: agile guitar-like call-and-response, galloping triplet percussion, ticking low ostinatos and a high-speed final release.'),
 dict(title='Neon Uprising',bpm=128,root=47,voice='round',pad='space',style='neon',counts=[2,4,4,4,6,8],
      chords=[(0,3),(8,4),(3,4),(10,4),(5,3),(8,4),(10,4),(0,3)],
      phrases=['7:.75 12:.75 10:.5 7:1 3:1','8:1 12:.5 15:.5 12:1 8:1','10:.75 15:.75 19:.5 15:1 10:1','14:1 12:.5 10:.5 7:2','12:1.5 8:.5 7:1 5:1','8:.75 12:.75 15:.5 12:2','14:1 17:.5 14:.5 10:1 7:1','12:1.5 10:.5 7:.5 3:.5 0:1'],
      description='Neon festival reveal: a syncopated rounded-synth hook, four-on-the-floor drive, an intimate piano breakdown and a bright dance-style final drop.'),
 dict(title='Last Stand',bpm=112,root=41,voice='lead',pad='warm',style='march',counts=[2,4,4,2,6,8],
      chords=[(0,3),(5,3),(0,3),(8,4),(1,4),(5,3),(7,4),(0,3)],
      phrases=['0:1 7:1 12:1.5 10:.5','8:1.5 7:.5 5:2','7:1 3:1 0:1 7:1','8:1 12:1 15:2','13:1.5 8:.5 5:1 1:1','5:1 8:.5 12:.5 17:2','14:1 11:1 7:1.5 2:.5','12:2 3:1 0:1'],
      description='Heavy last-defense march: low assertive synth melody, deliberate stomps, snare rolls and a huge half-time final statement rather than constant fast hats.'),
 dict(title='Spark to Supernova',bpm=136,root=52,voice='piano',pad='strings',style='wonder',counts=[2,4,6,2,8,8],
      chords=[(0,3),(3,4),(8,4),(5,3),(10,4),(8,4),(7,4),(0,3)],
      phrases=['3:.5 7:.5 12:2 10:1','10:1 7:.5 3:.5 7:2','8:1 12:1 15:1.5 12:.5','12:1 8:1 5:2','14:.5 17:.5 14:1 12:1 10:1','15:1.5 12:.5 8:1 7:1','7:1 11:.5 14:.5 19:1 14:1','12:1 7:.5 3:.5 0:2'],
      description='Discovery-to-spectacle arc: clear electric piano, answering plucked strings, rolling cinematic toms and a sweeping final theme with an uplifting title chord.'),
 dict(title='Beyond the Breach',bpm=140,root=46,voice='round',pad='choir',style='resolve',counts=[2,6,4,2,10,8],
      chords=[(0,3),(8,4),(5,3),(10,4),(3,4),(8,4),(7,4),(0,3)],
      phrases=['7:1.5 12:.5 15:1 12:1','12:1 8:1 7:.5 8:.5 12:1','12:1.5 8:.5 5:1 7:1','10:1 14:1 17:1.5 14:.5','15:1.5 19:.5 22:1 19:1','15:1 12:.5 8:.5 7:2','14:1 11:.5 7:.5 2:1 7:1','12:2 7:1 0:1'],
      description='Triumphant breakthrough: a long-breathed rising synth theme, wide choir-like support, evolving tom/snare march and a luminous major-tonic conclusion.')]

def notes(pattern):
    at=0
    for token in pattern.split():
        p,d=token.split(':');d=float(d)
        if p!='-':yield at,d,int(p)
        at+=d
    assert abs(at-4)<1e-6

def render(spec):
    print('Composing',spec['title'],flush=True)
    beat=60/spec['bpm'];bar=beat*4
    total=sum(spec['counts']);ending=total*bar
    starts=np.cumsum([0]+spec['counts']).tolist()
    labels=['Immediate hook','Mechanic reveal','Momentum / development','Contrast / merge reveal','Escalation','Full payoff']
    sections=[dict(name=n,start_seconds=starts[i]*bar,bars=spec['counts'][i]) for i,n in enumerate(labels)]
    sections.append(dict(name='HEXSPORIA / title and CTA',start_seconds=ending))
    layers={k:np.zeros((60*SR,2),np.float32) for k in ['theme','harmony','bass','percussion','transitions']}
    events=[];effects=[];pad_events=[]
    melody_mask=np.zeros(60*SR,np.float32)
    def note(role,pitch,at,dur,gain,layer='theme',pan=0):
        dur=min(dur,59.3-at)
        if dur<=0:return
        if layer=='theme':
            gain*=1.8
            melody_mask[round(at*SR):round((at+dur)*SR)]=1
        audio.put(layers[layer],role,pitch,at,dur,gain,pan)
        events.append(dict(role=role,pitch=int(pitch),seconds=float(at),duration=float(dur),gain=gain,pan=pan,layer=layer))
    drum_pitch={'kick':36,'snare':38,'hat':42,'open':46,'tom':45,'crash':49,'impact':35}
    def hit(kind,at,gain,flavor=0):
        audio.add(layers['percussion'],audio.drum(kind,flavor),at,gain)
        if kind in drum_pitch:events.append(dict(role='percussion',pitch=drum_pitch[kind],seconds=float(at),duration=.1,gain=gain,kind=kind))
    root=spec['root'];style=spec['style']
    family={'chase':'break','neon':'break','march':'dark','wonder':'emotional','resolve':'anthem'}.get(style,style)
    previous=None;held={};pad_schedule=[]
    for b in range(total):
        sec=next(i for i in range(6) if starts[i]<=b<starts[i+1])
        local=b-starts[sec];t=b*bar
        ci=(local if sec in (0,3) else b-starts[1])%8
        cr,third=spec['chords'][ci];ch=[root+cr,root+cr+third,root+cr+7]
        energy=[.34,.48,.68,.32,.78,1.0][sec]
        # Theme is introduced as a real phrase, then answered, re-orchestrated,
        # widened and reprised; no combat or build arrangement is called.
        phrase_index=ci
        melody_on=(sec in (0,1,5) or (sec==2 and local%4<2) or (sec==4 and local>=spec['counts'][4]-4))
        if sec==3 and (family in ('emotional','anthem','dark') or style=='neon'):melody_on=True
        if melody_on:
            voice=spec['voice'] if sec!=3 else ('piano' if style!='emotional' else 'pluck')
            for at,dur,p in notes(spec['phrases'][phrase_index]):
                # The opening states a small motif. Final return expands register.
                register=12 if sec==5 else 0
                pitch=root+12+p+register
                note(voice,pitch,t+at*beat,dur*beat*.92,.37*energy)
                if sec==5 and family in ('anthem','emotional'):
                    note('strings',pitch-12,t+at*beat,dur*beat*.98,.12,pan=-.2)
        # Pads are rendered as a continuous, voice-led native synth performance.
        # Common pitches stay held through bar lines, avoiding repeated gaps.
        voiced=[]
        for j,p in enumerate(ch):
            candidates=[p+12*k for k in range(4) if 48<=p+12*k<=76]
            target=([53,60,67][j] if previous is None else previous[j])
            voiced.append(min(candidates,key=lambda x:abs(x-target)))
        previous=voiced
        if sec==3 and style in ('rock','break','chase'):voiced=[]
        active=set(voiced)
        for p in list(held):
            if p not in active:
                at,v=held.pop(p);pad_events.append((at,t-at+.08,p,v))
        for p in active:
            if p not in held:held[p]=(t,round(52+energy*38))
        pad_schedule.append(dict(seconds=t,pitches=voiced))
        # Bass design differentiates half-time, rock, breakbeat and orchestral cues.
        bass_on=sec not in (0,3) or (sec==0 and family in ('rock','break','dark'))
        if bass_on:
            bass_pitch=root+cr-12
            pattern=([0,.75,1.5,2.5,3.25] if style=='chase' else [0,.75,1.5,2,2.75,3.5] if style=='neon' else [0,1.5,2.75,3.5] if family=='break' else [0,.75,1.5,2,2.75,3.5] if family=='rock' else [0,2.5] if family=='dark' else [0,2])
            for j,at in enumerate(pattern):
                p=bass_pitch+(7 if style=='rock' and j==3 else 0)
                note('grit' if family in ('rock','dark') else 'bass',p,t+at*beat,beat*(.42 if family in ('rock','break') else 1.5),.37*energy,'bass')
        # Moving ostinatos are harmonic support rather than a second competing tune.
        if sec in (2,4,5):
            density=(12 if style=='chase' else 8 if sec!=5 or family=='dark' else 16)
            for j in range(density):
                p=ch[[0,2,1,2,0,1,2,1][j%8]]+12
                role='pluck' if family not in ('break','rock') else 'piano'
                note(role,p,t+j*bar/density,bar/density*.6,.085*energy,'harmony',(-.35 if j%2 else .35))
        # Each family has its own rhythmic identity, plus transitional fills.
        if sec in (1,2,4,5):
            g=.65*energy
            if style=='neon':
                for at in [0,1,2,3]:hit('kick',t+at*beat,g)
                for at in [1,3]:hit('snare',t+at*beat,g*.8)
                for at in [.5,1.5,2.5,3.5]:hit('open',t+at*beat,g*.14)
            elif style=='chase':
                for at in [0,1.5,2.5,3.5]:hit('kick',t+at*beat,g)
                for at in [1,3]:hit('snare',t+at*beat,g*.8)
                for j in range(12):hit('tom',t+j*beat/3,g*(.23 if j%3 else .4),j%4)
            elif family in ('emotional','anthem'):
                for at in ([0] if sec==1 else [0,2]):hit('kick',t+at*beat,g)
                if sec>=2:hit('snare',t+2*beat,g*.75)
                for at in ([1.5,3.5] if sec<4 else [.75,1.5,2.75,3.5]):hit('tom',t+at*beat,g*.48,(b+int(at))%4)
            elif family=='dark':
                hit('kick',t,g);hit('snare',t+2*beat,g*.85)
                if sec>=4:hit('kick',t+3.25*beat,g*.7)
                if style=='march' and local%2==1:
                    for j in range(4):hit('snare',t+(3+j/4)*beat,g*(.15+.06*j))
            else:
                for at in ([0,1.75,2.5] if style=='break' else [0,1.5,2,3.5]):hit('kick',t+at*beat,g)
                for at in [1,3]:hit('snare',t+at*beat,g*.85)
                if style=='break':hit('snare',t+2.75*beat,g*.25)
            hats=8 if family in ('break','rock') else 4
            if style=='chase':hats=12
            if style=='march':hats=2
            if sec==5:hats*=2
            for j in range(hats):hit('hat',t+j*bar/hats,g*.17,(b+j)%4)
            if sec in (4,5) and local%4==3:
                for j in range(4 if sec==4 else 8):hit('tom',t+3*beat+j*beat/(4 if sec==4 else 8),g*.45,j%4)
        elif sec==3:
            # Contrast is an audible new gesture, not the rejected lonely-note pause.
            if style in ('rock','break','chase'):
                for at,p in [(0,root),(1.5,root+7),(2.5,root+3)]:
                    note('grit',p-12,t+at*beat,.24,.34,'bass');hit('tom',t+at*beat,.3,int(at)%4)
        if b in starts[:-1]:
            hit('impact',t,.24 if b==0 else .37)
            if sec in (2,4,5):hit('crash',t,.25)
    for p,(at,v) in held.items():pad_events.append((at,ending-at+.1,p,v))
    # Final cadence and logo impact are authored separately from the busy climax.
    major=family in ('emotional','anthem') or style=='neon'
    for p in [root+12,root+12+(4 if major else 3),root+19,root+24]:
        pad_events.append((ending,2.2,p,82))
        note('piano' if style=='emotional' else spec['voice'],p,ending,1.5,.13,'theme')
    note('bass',root-12,ending,2,.38,'bass');hit('impact',ending,.52);hit('crash',ending,.24)
    for boundary in [starts[2]*bar,starts[4]*bar,starts[5]*bar,ending]:
        if boundary<3.5:continue
        audio.add(layers['transitions'],audio.drum('rise'),boundary-3.5,.42)
        effects.append(dict(kind='noise_riser',seconds=boundary-3.5,duration=3.5,gain=.42))
    pad=audio.surge.render(spec['pad'],pad_events,60,sr=SR)
    pad=signal.sosfilt(signal.butter(2,[160,6300],btype='bandpass',fs=SR,output='sos'),pad,axis=0).astype(np.float32)
    # Reduce the former .085 RMS pad bed by roughly 8 dB, then gently duck
    # sustained harmony during melodic phrases without introducing rests.
    pad*=.034/max(float(np.sqrt(np.mean(pad*pad))),1e-5)
    alpha=1-np.exp(-1/(SR*.08))
    envelope=signal.lfilter([alpha],[1,-(1-alpha)],melody_mask).astype(np.float32)
    pad*=(1-.28*envelope[:,None])
    layers['harmony']*=.72
    layers['harmony']+=pad[:60*SR]
    for at,dur,p,v in pad_events:
        events.append(dict(role=spec['pad'],pitch=p,seconds=at,duration=dur,gain=.048,velocity=v,sustained_pad=True,layer='harmony'))
    # Reverb is confined to musical layers so percussion stays direct.
    for role in ['theme','harmony']:
        layers[role]=Pedalboard([Reverb(room_size=.5,damping=.65,wet_level=.065 if role=='theme' else .10,dry_level=.98)])(layers[role].T,SR).T
    active=melody_mask>.5
    lead_rms=float(np.sqrt(np.mean(layers['theme'][active]**2)))
    harmony_rms=float(np.sqrt(np.mean(layers['harmony'][active]**2)))
    # A concrete mix floor: backing harmony must sit at least 6 dB beneath
    # the melodic bus during written melody, measured before the master.
    harmony_trim=min(1.,lead_rms/(max(harmony_rms,1e-8)*2))
    layers['harmony']*=harmony_trim
    balance_db=float(20*np.log10(max(lead_rms,1e-8)/max(harmony_rms*harmony_trim,1e-8)))
    mix=sum(layers.values())
    mix=Pedalboard([HighpassFilter(cutoff_frequency_hz=28),LowpassFilter(cutoff_frequency_hz=14500),Compressor(threshold_db=-16,ratio=2.2,attack_ms=18,release_ms=110)])(mix.T,SR).T
    mix=np.tanh(mix*1.12)
    gain=.84/max(float(np.max(np.abs(mix))),1e-6);mix*=gain
    fade=int(min(1.2,60-ending-.4)*SR)
    mix[-fade:]*=np.linspace(1,0,fade)[:,None]
    mix[:220]*=np.linspace(0,1,220)[:,None]
    slug=spec['title'].replace(' ','_');base=OUT/slug
    # libsndfile's Windows Vorbis encoder needs bounded writes.
    with sf.SoundFile(str(base)+'.ogg','w',samplerate=SR,channels=2,format='OGG',subtype='VORBIS') as out:
        for start in range(0,len(mix),16384):out.write(mix[start:start+16384])
    wav=signal.resample_poly(mix,160,147).astype(np.float32)
    sf.write(str(base)+'.wav',wav,48000,subtype='PCM_24')
    score=dict(title=spec['title'],spec=spec,seconds=60,sections=sections,events=events,effects=effects,pad_schedule=pad_schedule,patches=audio.PATCHES,production='Melody-forward remix: lead +5.1 dB, pad normalization .034 RMS, gentle phrase-based pad ducking, quieter ostinatos, drier lead reverb. Harmony bus trimmed to remain at least 6 dB below melodic bus over active melody windows. Native Surge pads, sampled Surge melodic voices, synthesized percussion; master filtering/compression/saturation.',mix=dict(lead_gain=1.8,pad_target_rms=.034,pad_duck_depth=.28,ostinato_gain=.72,harmony_trim=harmony_trim,melody_over_harmony_db=balance_db),master_gain=gain)
    base.with_suffix('.json').write_text(json.dumps(score,indent=2),encoding='utf-8')
    write_midi(score,base.with_suffix('.mid'))
    assert np.isfinite(wav).all() and np.max(np.abs(wav))<1
    assert sf.info(base.with_suffix('.wav')).duration==60
    windows=[float(np.sqrt(np.mean(mix[int(s['start_seconds']*SR):int(min(s['start_seconds']+bar,60)*SR)]**2))) for s in sections]
    row=dict(title=spec['title'],description=spec['description'],bpm=spec['bpm'],seconds=60,file=slug+'.ogg',wav=slug+'.wav',midi=slug+'.mid',score=slug+'.json',sections=sections,section_opening_rms=windows,melody_over_harmony_db=balance_db,peak_dbfs=float(20*np.log10(np.max(np.abs(wav)))),sha256=hashlib.sha256(base.with_suffix('.wav').read_bytes()).hexdigest())
    print('Finished',spec['title'],'title hit',round(ending,2),flush=True)
    audio.note_sample.cache_clear()
    return row

def main():
    OUT.mkdir(parents=True,exist_ok=True);audio.prepare_samples()
    entries=[]
    for spec in SPECS:
        row=render(spec);entries.append(row)
        (OUT/'manifest.json').write_text(json.dumps(entries,indent=2),encoding='utf-8')
    cards=[]
    for e in entries:
        markers=' / '.join(f'{s["start_seconds"]:.1f}s {s["name"]}' for s in e['sections'])
        cards.append(f'<article><h2>{html.escape(e["title"])}</h2><p>{html.escape(e["description"])}</p><audio controls preload="none" src="{e["file"]}"></audio><p><a href="{e["wav"]}" download>24-bit WAV</a> · <a href="{e["midi"]}" download>MIDI</a> · <a href="{e["score"]}">Composition</a></p><small>{markers}</small></article>')
    (OUT/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hexsporia / Trailer auditions</title><style>body{font:17px system-ui;background:#0b0f19;color:#e8f0fe;max-width:1050px;margin:35px auto;padding:20px}article{background:#161e2e;border:1px solid #334155;border-radius:10px;padding:24px;margin:20px 0}h1,a{color:#4cd9ff}p,small{line-height:1.7;color:#b7cadc}audio{width:100%}</style><h1>HEXSPORIA / TEN TRAILER DIRECTIONS</h1><p>Ten one-minute cues with a melody-forward mix: louder leads, quieter sustained chords and drier melodic reverb. The original five have also been remixed. Different rhythms, melodic identities and dramatic arcs. Each ends with a title hit and a closing tail; none loops or changes the game soundtrack.</p>'+''.join(cards)+'<script>document.addEventListener("play",e=>{if(e.target.tagName==="AUDIO")document.querySelectorAll("audio").forEach(a=>{if(a!==e.target)a.pause()})},true)</script></html>',encoding='utf-8')

if __name__=='__main__':main()
