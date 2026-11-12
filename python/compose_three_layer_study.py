"""Ambient bed, gravelly rhythmic chords, and an explicit quarter-note motif."""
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
OUT=ROOT/'docs/audio/auditions/three_layer_study'
CACHE=ROOT/'temp/audio/three_layer_study'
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
    progression=['Dm','Bb','F','C','Dm','Gm' if combat else 'G','C','Dm']
    seconds=16*bar+3;ambient_events=[];chord_events=[]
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
        if index==7:cell[-1]='D3'
        cells += [cell,cell]
        motif += [(p,1) for p in cell]*2
    lead_events=base.score(name+'_quarter_motif',motif,bpm,.88,86)
    assert len(lead_events)==64
    assert all(abs(t-i*beat)<.003 and abs(d-.88*beat)<.003 for i,(t,d,_,_) in enumerate(lead_events))
    run=1
    for previous,current in zip(cells,cells[1:]):
        run=run+1 if previous==current else 1
        assert run<=2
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
        ev=[(b*bar+s*beat,.12,48 if role=='kick' else 60,80) for b in range(16) for s in steps]
        add(drums,base.level(base.surge.render(role,ev,seconds),target))
    for b in range(16):
        for i in range(16 if combat else 8):add(drums,hat,b*bar+i*(.25 if combat else .5)*beat,.022 if i%4==0 else .01,-.3)
    print(name+' rendered all three musical layers',flush=True)
    mix=np.zeros_like(pad)
    for part,wave,target in [('ambient_chords',pad,.10),('gravelly_chords',grit,.07),('quarter_motif',lead,.07),
                             ('bass',bass,.05 if combat else .038),('drums',drums,.035 if combat else .02)]:
        wave=base.level(wave,target);add(mix,wave)
        if part in ['ambient_chords','gravelly_chords','quarter_motif']:
            write_ogg(OUT/(name+'_'+part+'.ogg'),wave*.7)
    gain=min(.16/float(np.sqrt(np.mean(mix*mix))),.84/float(abs(mix).max()))
    mix*=gain;mix*=sounds.fade(len(mix))
    write_ogg(OUT/(name+'.ogg'),mix);sf.write(CACHE/(name+'.wav'),mix,SR,subtype='PCM_16')
    return dict(phase=name,bpm=bpm,seconds=seconds,progression=progression,motif_cells=cells,
                melody_notes=64,onset_spacing_beats=1,note_gate_beats=.88,source_note_length_beats=1,
                musical_layers=['ambient chords','gravelly struck chords' if decaying else ('gravelly sustained chords' if held else 'gravelly rhythmic chords'),'quarter-note motif'],
                gravelly_chords_held=held and not decaying,gravelly_note_gate=.20 if decaying else (1 if held else .70),
                gravelly_envelope=dict(attack_ms=5,decay_beats=.75,sustain=.65,note_held_beats=1.6,release_beats=6.4) if decaying else None,
                gain=gain)


def main():
    global OUT,CACHE
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--held-chords',action='store_true')
    group.add_argument('--decaying-chords',action='store_true')
    args=parser.parse_args()
    previous=OUT
    held=args.held_chords or args.decaying_chords
    if held:
        folder='three_layer_decaying_chords' if args.decaying_chords else 'three_layer_held_chords'
        OUT=ROOT/'docs/audio/auditions'/folder
        CACHE=ROOT/'temp/audio'/folder
    OUT.mkdir(parents=True,exist_ok=True);CACHE.mkdir(parents=True,exist_ok=True);base.midi.CACHE=CACHE
    protected=list((ROOT/'godot/assets/audio').rglob('*'))+list(rounded.OUT.glob('*.ogg'))
    if held:protected+=list(previous.glob('*.ogg'))
    if args.decaying_chords:protected+=list((ROOT/'docs/audio/auditions/three_layer_held_chords').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    versions=[render(False,held,args.decaying_chords),render(True,held,args.decaying_chords)]
    (OUT/'manifest.json').write_text(json.dumps(dict(versions=versions,self_playing_sequence=False),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print('Three-layer studies ready; previous mixes and game audio unchanged',flush=True)


if __name__=='__main__':main()
