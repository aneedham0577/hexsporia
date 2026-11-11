"""Standalone build/combat companions retaining the approved clean chord sound."""
import hashlib
import argparse
import json
import numpy as np
import soundfile as sf
import compose_clear_chords as clear
import compose_evolving_cinematic as music
import audition_themes as synth
from audio_palette import SR, add, tone, noise, write_ogg

ROOT=clear.ROOT
OUT=ROOT/'docs/audio/workbench/clear_phase_pair'


def drums(bars,bpm,combat):
    beat=60/bpm
    mix=np.zeros((round((bars*4*beat+3)*SR),2))
    kick=tone(.27,165,43,18,.25)
    snare=noise(.2,910,800,8000,24)+tone(.2,190,145,25,.25)*.4
    hat=noise(.055,911,5500,12500,70)
    shaker=noise(.035,917,3800,11000,90)
    tom=tone(.25,145,72,15,.28)
    for bar in range(bars):
        t=bar*4*beat
        for step in ([0,.75,1.5,2,2.75,3.5] if combat else [0,2.5]):
            add(mix,kick,t+step*beat,.30 if combat else .17)
        for step in ([1,3] if combat else [2]):
            add(mix,snare,t+step*beat,.24 if combat else .075,.08)
        for i in range(16 if combat else 8):
            add(mix,hat,t+i*(.25 if combat else .5)*beat,
                (.035 if i%4==0 else .017) if combat else .009,-.3)
            if combat:
                add(mix,shaker,t+(i+.5)*.25*beat,.009 if i%2 else .014,.4)
        if combat and bar%4==3:
            for i in range(4):
                add(mix,tom,t+(3+i*.25)*beat,.06+i*.02,(i-1.5)*.2)
    return music.level(mix,.049 if combat else .019)


def section(name,chords,cells,bpm,combat,semitones=0,stretch=1,lead_factory=None):
    beat=60/bpm
    bars=sum(c[1] for c in chords)/4
    mix=drums(int(bars),bpm,combat)
    clear.flow.BPM=bpm
    clear.flow.BEAT=beat
    clear.flow.BAR=4*beat
    pad=clear.clean_pad(name,chords)
    add(mix,pad)
    bass=[]
    for _,beats,root,fifth,_ in chords:
        count=round(beats*(4 if combat else 1))
        bass.extend((fifth if i%(16 if combat else 4)==(14 if combat else 3) else root,
                     '16' if combat else '4') for i in range(count))
    low=synth.render_synth(name+'_bass',bass,bpm,'reese',.60 if combat else .86)
    low=.8*synth.lowpass(low,180)+.2*low
    add(mix,music.level(low,.045 if combat else .037))
    music.BPM=bpm
    lead=lead_factory(name+'_lead') if lead_factory else music.lead(name+'_lead',cells,semitones,stretch)
    if not combat:
        lead=synth.lowpass(lead,2300)
    add(mix,lead,0,.87 if combat else .65)
    return mix


def render(combat,revised=False):
    name='combat' if combat else 'build'
    bpm=136 if combat else 108
    bar=240/bpm
    # Double the accepted eighth-note figure speed for combat. A developed
    # second pass fills the phrase without exceeding two identical cycles.
    fast=music.figures.CELLS+music.figures.RETURN+music.figures.CELLS[4:]
    home=music.figures.RETURN+music.figures.CELLS[:4]
    if combat and revised:
        # Retain the approved phrase/chord alignment. Acceleration belongs in
        # the rhythm section; scaling every lead duration also made 32nd notes.
        plan=[(0,clear.MAIN,music.figures.CELLS,0,1),
              (8,clear.MAIN,music.LONG_CELLS,0,2),
              (16,clear.SHIFT,music.figures.CELLS,2,1),
              (24,clear.RETURN,music.figures.RETURN,0,1)]
    elif combat:
        plan=[(0,clear.MAIN,fast,0,.5),(8,clear.MAIN,music.figures.CELLS,0,1),
              (16,clear.SHIFT,fast,2,.5),(24,clear.RETURN,home,0,.5)]
    else:
        plan=[(0,clear.MAIN,music.LONG_CELLS,0,2),
              (8,clear.MAIN,music.LONG_CELLS,0,2),
              (16,clear.SHIFT,music.LONG_CELLS,2,2),
              (24,clear.RETURN,[music.figures.RETURN[0],music.figures.RETURN[-1]],0,2)]
    mix=np.zeros((round((28*bar+3)*SR),2),dtype=np.float32)
    for start,chords,cells,shift,stretch in plan:
        part=section(f'{name}_{start}',chords,cells,bpm,combat,shift,stretch)
        add(mix,part,start*bar)
    mix=music.level(mix,.17 if combat else .15)
    peak=float(abs(mix).max())
    if peak>.88:mix*=.88/peak
    n=round(.08*SR)
    mix[:n]*=np.linspace(0,1,n)[:,None]
    mix[-round(1.5*SR):]*=np.linspace(1,0,round(1.5*SR))[:,None]
    write_ogg(OUT/f'{name}_full.ogg',mix)
    sf.write(OUT/f'{name}_full.wav',mix,SR,subtype='PCM_16')
    preview=mix[:round(16*bar*SR)].copy()
    preview[-round(.15*SR):]*=np.linspace(1,0,round(.15*SR))[:,None]
    write_ogg(OUT/f'{name}_preview.ogg',preview)
    (OUT/f'{name}.json').write_text(json.dumps(dict(bpm=bpm,seconds=len(mix)/SR,
        clean_chords=True,master_saturation=False,lead_notes=('approved eighth-note phrasing with longer-note contrast' if revised else 'sixteenths with eighth-note contrast') if combat else 'quarters',
        bass_notes='sixteenths' if combat else 'quarters',max_identical_cycles=2,
        section_seconds=[start*bar for start,*_ in plan]),indent=2))
    print(f'Rendered {name}: {len(mix)/SR:.1f}s at {bpm} BPM',flush=True)


def main():
    global OUT
    parser=argparse.ArgumentParser()
    parser.add_argument('--combat-revised',action='store_true')
    parser.add_argument('--build-only',action='store_true')
    args=parser.parse_args()
    if args.combat_revised:
        OUT=ROOT/'docs/audio/workbench/clear_combat_revised'
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/'temp/audio/workbench'/OUT.name
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=[ROOT/'godot/assets/scripts/audio_manager.gd']
    protected+=list(clear.OUT.glob('*.ogg'))
    protected+=list((ROOT/'docs/audio/workbench/clear_phase_pair').glob('*.ogg')) if args.combat_revised else []
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    if not args.combat_revised:render(False)
    if not args.build_only:render(True,args.combat_revised)
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print('Approved comparison and Godot unchanged',flush=True)


if __name__=='__main__':main()
