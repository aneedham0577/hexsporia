"""Original Mindustry-inspired build/combat studies using actual Surge XT."""
import hashlib
import json
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Reverb
import audition_themes as midi
import surge_renderer as surge
from audio_palette import SR,add,noise,write_ogg
from skills.generate_midi import parse_duration,parse_pitch

ROOT=surge.ROOT
OUT=ROOT/'docs/audio/workbench/surge_study'
# Two bars per chord; Dorian G major brings life into the minor center.
CHORDS=[('Dm',0,2,'D2',['D3','F3','A3','D4']),
 ('Dm',2,2,'D2',['D3','F3','A3','D4']),
 ('C',4,2,'C2',['C3','E3','G3','C4']),
 ('G',6,2,'G1',['B2','D3','G3','D4']),
 ('Dm',8,2,'D2',['A2','D3','F3','D4']),
 ('Bb',10,2,'Bb1',['Bb2','D3','F3','Bb3']),
 ('F',12,2,'F2',['A2','C3','F3','C4']),
 ('Dm',14,2,'D2',['A2','D3','F3','D4']),
 ('Bb',16,2,'Bb1',['Bb2','D3','F3','D4']),
 ('G',18,2,'G1',['B2','D3','G3','D4']),
 ('C',20,2,'C2',['C3','E3','G3','E4']),
 ('Dm',22,2,'D2',['D3','F3','A3','D4'])]
CELLS=[['D4','A4','E4','G4'],['C4','G4','D4','E4'],['G4','D5','A4','B4'],['D4','A4','G4','F4']]


def events(name,notes,durations,bpm,gate=1,velocity=90):
    seq=list(zip(notes,[str(4/d) for d in durations]))
    path=midi.make_midi(name,seq,bpm)
    result=[(at,d*gate,n,velocity) for at,d,n in midi.events(path)]
    assert len(result)==len(notes),'MIDI note loss'
    assert abs(max(a+d/gate for a,d,_,_ in result)-sum(durations)*60/bpm)<.003
    return result


def shifted(items,seconds):return [(at+seconds,d,n,v) for at,d,n,v in items]


def level(wave,target):
    rms=float(np.sqrt(np.mean(wave*wave)))
    assert rms>1e-6
    return wave*(target/rms)


def melody(bpm,combat):
    bar=240/bpm;out=[]
    for i,start in enumerate([2,4,6,8]):
        cell=CELLS[i]
        if combat:
            altered=cell[:-1]+[cell[0]]
            notes=cell*2+altered*2;dur=[.5]*16
        elif start==8:
            notes=['D4','A4','F4','E4','D4'];dur=[2,1,1,2,2]
        else:
            notes=cell*2+[cell[2],cell[0]];dur=[.5]*8+[1,2]
        out+=shifted(events(f'{"combat" if combat else "build"}_hook{i}',notes,dur,bpm,.88),start*bar)
    # Four-bar instrumental break: no melody at bars 10-14.
    for start,cell in [(14,CELLS[0]),(16,['Bb3','F4','C4','D4']),
                       (18,CELLS[2]),(20,CELLS[1])]:
        notes=cell*2;dur=[1]*8
        out+=shifted(events(f'{"combat" if combat else "build"}_answer{start}',notes,dur,bpm,.94),start*bar)
    out+=shifted(events(f'{"combat" if combat else "build"}_landing',['D4','A3','D4'],[3,1,4],bpm,.95),22*bar)
    return out


def render(combat=False,alternate=False):
    bpm=148 if combat else 108;bar=240/bpm;beat=60/bpm;seconds=24*bar+3
    name='combat' if combat else ('build_organ' if alternate else 'build')
    # Four independently voiced MIDI lines render together into one native synth.
    chord_events=[]
    for voice in range(4):
        seq=[ch[4][voice] for ch in CHORDS]
        chord_events+=events(name+f'_padvoice{voice}',seq,[ch[2]*4 for ch in CHORDS],bpm,.995,76)
    pad=surge.render('pad',chord_events,seconds)
    pad=Pedalboard([HighpassFilter(cutoff_frequency_hz=130),LowpassFilter(cutoff_frequency_hz=2600)])(pad.T,SR).T
    mix=np.zeros((round(seconds*SR),2),dtype=np.float32);add(mix,level(pad,.12))
    bass_events=[]
    for _,start,bars,root,_ in CHORDS:
        if start==0:continue
        division=.5 if combat else 1
        steps=round(bars*4/division)
        bass_events+=shifted(events(name+f'_bass{start}',[root]*steps,[division]*steps,bpm,.65 if combat else .88,90),start*bar)
    bass=surge.render('bass',bass_events,seconds)
    bass=Pedalboard([LowpassFilter(cutoff_frequency_hz=650)])(bass.T,SR).T
    add(mix,level(bass,.044 if combat else .034))
    lead=surge.render('organ' if alternate else 'lead',melody(bpm,combat),seconds)
    lead=Pedalboard([HighpassFilter(cutoff_frequency_hz=250),LowpassFilter(cutoff_frequency_hz=2800),
                      Reverb(room_size=.65,damping=.6,wet_level=.12,dry_level=.88)])(lead.T,SR).T
    add(mix,level(lead,.085))
    # Factory Surge drum patches handle kick, snare and tom; only hats use noise.
    drum_events={'kick':[],'snare':[],'tom':[]}
    hats=np.zeros_like(mix)
    hat=noise(.045,1841,5500,12500,65)
    for b in range(2,24):
        for pos in ([0,.75,1.5,2,2.75,3.5] if combat else [0,2.5]):drum_events['kick'].append((b*bar+pos*beat,.13,48,85))
        for pos in ([1,3] if combat else [2]):drum_events['snare'].append((b*bar+pos*beat,.12,60,70))
        for step in range(16 if combat else 8):add(hats,hat,b*bar+step*(.25 if combat else .5)*beat,.026 if step%4==0 else .012,-.3)
        if combat and b%4==3:
            for i in range(4):drum_events['tom'].append((b*bar+(3+i*.25)*beat,.15,55-i*2,60+i*8))
    drums=hats
    for role,ev in drum_events.items():
        if ev:
            # Timings are explicit drum placement; source synth is native Surge.
            raw=surge.render(role,ev,seconds)
            add(drums,level(raw,dict(kick=.026,snare=.014,tom=.009)[role]))
    add(mix,level(drums,.031 if combat else .017))
    mix=level(mix,.16)
    if abs(mix).max()>.84:mix*=.84/float(abs(mix).max())
    fade=round(.12*SR);mix[:fade]*=np.linspace(0,1,fade)[:,None]
    mix[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]
    write_ogg(OUT/(name+'.ogg'),mix)
    sf.write(midi.CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    preview=mix[:round(14*bar*SR)].copy()
    preview[-round(.1*SR):]*=np.linspace(1,0,round(.1*SR))[:,None]
    write_ogg(OUT/(name+'_preview.ogg'),preview)
    print(f'Rendered {name}: {seconds:.1f}s at {bpm} BPM',flush=True)
    return dict(file=name+'.ogg',bpm=bpm,seconds=seconds,lead='organ' if alternate else 'lead')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    midi.CACHE=ROOT/'temp/audio/workbench/surge_study';midi.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=list((ROOT/'docs/audio/final').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    versions=[render(),render(alternate=True),render(combat=True)]
    (OUT/'manifest.json').write_text(json.dumps(dict(engine='Surge XT 1.3.4 VST3',host='Pedalboard 0.9.26',versions=versions,
         patches=surge.patch_metadata(),composition='Original; no reference melodies copied',sections=['2-bar intro','8-bar hook','4-bar instrumental break','8-bar developed answer','2-bar landing']),indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print('Native Surge studies complete; installed game audio unchanged',flush=True)


if __name__=='__main__':main()
