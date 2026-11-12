"""Build study led by Surge's Game On 3 sequence, rather than a solo lead."""
import hashlib
import json
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard,HighpassFilter,LowpassFilter,Delay,Reverb
import compose_surge_study as source
import surge_renderer as surge
from audio_palette import SR,add,write_ogg,noise
from skills.generate_midi import parse_pitch

ROOT=surge.ROOT
OUT=ROOT/'docs/audio/workbench/sequence_build'
# Pedalboard's VST host provides 120 BPM. Match the composition to the native
# tempo-synced sequence instead of letting its clock drift against the drums.
BPM=120
BEAT=60/BPM
BAR=4*BEAT
SECONDS=24*BAR+3


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source.midi.CACHE=ROOT/'temp/audio/workbench/sequence_build'
    source.midi.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=list((ROOT/'docs/audio/final').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    pad_events=[]
    for voice in range(4):
        pad_events+=source.events(f'sequence_pad{voice}',[c[4][voice] for c in source.CHORDS],
                                 [c[2]*4 for c in source.CHORDS],BPM,.995,76)
    pad=surge.render('pad',pad_events,SECONDS)
    pad=Pedalboard([HighpassFilter(cutoff_frequency_hz=130),LowpassFilter(cutoff_frequency_hz=2700)])(pad.T,SR).T
    # One held note drives the preset's actual internal sequence. Root changes
    # transpose that sequence at each chord; don't add a second busy lead.
    seq_events=[];bass_events=[]
    for _,start,bars,root,_ in source.CHORDS:
        if start==0:continue
        if start not in [10,12]:
            # Keep the sequence in its middle register, with a varied return.
            midi_note=parse_pitch(root)+12
            if start in [18,20]:midi_note+=12
            names=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B']
            pitch_name=names[midi_note%12]+str(midi_note//12-1)
            seq_events+=source.shifted(source.events(f'sequence_root{start}',[pitch_name],[bars*4],BPM,.985,85),start*BAR)
        bass_events+=source.shifted(source.events(f'sequence_bass{start}',[root]*4,[2]*4,BPM,.86,88),start*BAR)
    sequence=surge.render('game_on_3',seq_events,SECONDS)
    sequence=Pedalboard([HighpassFilter(cutoff_frequency_hz=180),LowpassFilter(cutoff_frequency_hz=3500)])(sequence.T,SR).T
    bass=surge.render('bass',bass_events,SECONDS)
    bass=Pedalboard([LowpassFilter(cutoff_frequency_hz=550)])(bass.T,SR).T
    print('Rendered Game On 3 sequence, clear pad and bass',flush=True)
    # Factory space patch fills the instrumental break at low level.
    ambient_events=source.shifted(source.events('sequence_space',['F4','C4'],[8,8],BPM,.95,65),10*BAR)
    space=surge.render('space',ambient_events,SECONDS)
    space=Pedalboard([HighpassFilter(cutoff_frequency_hz=450),LowpassFilter(cutoff_frequency_hz=2200)])(space.T,SR).T
    drums=np.zeros((round(SECONDS*SR),2),dtype=np.float32)
    kicks=[];snares=[]
    hat=noise(.045,2351,5500,12000,65)
    for b in range(2,24):
        for step in [0,2.5]:kicks.append((b*BAR+step*BEAT,.13,48,80))
        if b not in [10,11]:snares.append((b*BAR+2*BEAT,.12,60,65))
        if b not in [10,11]:
            for step in range(8):add(drums,hat,b*BAR+step*.5*BEAT,.016 if step%2 else .022,-.3)
    for role,ev,target in [('kick',kicks,.025),('snare',snares,.012)]:
        add(drums,source.level(surge.render(role,ev,SECONDS),target))
    backing=np.zeros_like(drums)
    for part,target in [(pad,.115),(bass,.033),(drums,.018),(space,.012)]:add(backing,source.level(part,target))
    for name,delay,wet in [('sequence_build',.09,.10),('sequence_build_more_fx',.22,.18)]:
        processed=Pedalboard([Delay(delay_seconds=.375,feedback=.24,mix=delay),
                   Reverb(room_size=.65,damping=.65,wet_level=wet,dry_level=1-wet)])(sequence.T,SR).T
        mix=backing.copy();add(mix,source.level(processed,.085))
        mix=source.level(mix,.16)
        if abs(mix).max()>.84:mix*=.84/float(abs(mix).max())
        n=round(.12*SR);mix[:n]*=np.linspace(0,1,n)[:,None]
        mix[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]
        write_ogg(OUT/(name+'.ogg'),mix)
        sf.write(source.midi.CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
        preview=mix[round(2*BAR*SR):round(18*BAR*SR)].copy()
        preview[:n]*=np.linspace(0,1,n)[:,None];preview[-n:]*=np.linspace(1,0,n)[:,None]
        write_ogg(OUT/(name+'_preview.ogg'),preview)
    # Expose the exact preset alone to make the changed musical role clear.
    write_ogg(OUT/'sequence_alone.ogg',source.level(sequence[round(2*BAR*SR):round(10*BAR*SR)],.12))
    (OUT/'manifest.json').write_text(json.dumps(dict(bpm=BPM,seconds=SECONDS,
        sequence_patch=surge.patch_metadata()['game_on_3'],lead=None,
        progression=[c[0] for c in source.CHORDS],instrumental_break_bars=[10,14],
        fx=dict(delay_seconds=.375,feedback=.24,versions=['subtle','more_fx']),
        sequence_input='Held root notes; native preset supplies internal notes and rhythm'),indent=2))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print('Sequence-led build versions exported; game unchanged',flush=True)


if __name__=='__main__':main()
