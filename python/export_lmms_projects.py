"""Native, self-contained LMMS projects from the selected soundtrack scores."""
import argparse
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
import soundfile as sf
import compose_clear_phase_pair as pair
import compose_combat_strike as strike
from skills.generate_midi import parse_duration,parse_pitch

ROOT=pair.ROOT
OUT=ROOT/'docs/audio/lmms'
FACTORY=Path('C:/Program Files/LMMS/data/presets')
TICKS=48


def sub(parent,tag,**attrs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})


def triple(kind):
    it=ET.Element('instrumenttrack',dict(vol='35',pan='0',pitch='0',basenote='57',pitchrange='1',fxch='0',usemasterpitch='1'))
    osc=sub(sub(it,'instrument',name='tripleoscillator'),'tripleoscillator')
    for i,(shape,vol,detune) in enumerate([(1,75,0),(2,13,-5),(1,12,5)] if kind=='triangle' else [(2,34,-9),(2,33,0),(2,33,9)]):
        for key,value in dict(wavetype=shape,vol=vol,coarse=0,finel=detune,finer=-detune,pan=0,phoffset=0,stphdetun=0,userwavefile='').items():
            osc.set(key+str(i),str(value))
        osc.set('modalgo'+str(i+1),'2')
    el=sub(it,'eldata',fwet='1',ftype='0',fcut='1900' if kind=='triangle' else '1600',fres='.7')
    sub(el,'elvol',amt=1,att=.025,hold=0,dec=.2,sustain=.83,rel=.16,pdel=0,lamt=0,lspd=.1,x100=0)
    sub(it,'chordcreator',**{'chord-enabled':0})
    sub(it,'arpeggiator',**{'arp-enabled':0})
    sub(it,'fxchain',enabled=0,numofeffects=0)
    return it


def zyn(relative):
    preset=ET.fromstring(gzip.decompress((FACTORY/'ZynAddSubFX'/relative).read_bytes()).lstrip())
    it=ET.Element('instrumenttrack',dict(vol='30',pan='0',pitch='0',basenote='57',pitchrange='1',fxch='0',usemasterpitch='1'))
    plugin=sub(sub(it,'instrument',name='zynaddsubfx'),'zynaddsubfx',filterq=64,filterfreq=64,bandwidth=64,fmgain=127,portamento=0,forwardmidicc=1,rescenterfreq=64,resbandwidth=64)
    state=sub(plugin,'ZynAddSubFX-data',**{'version-major':2,'version-minor':4,'version-revision':1,'ZynAddSubFX-author':'Nasca Octavian Paul'})
    if preset.find('BASE_PARAMETERS') is not None:state.append(copy.deepcopy(preset.find('BASE_PARAMETERS')))
    master=sub(state,'MASTER')
    sub(master,'par',name='volume',value=80)
    sub(master,'par',name='key_shift',value=64)
    part=sub(master,'PART',id=0)
    for name,value in [('enabled','yes')]:sub(part,'par_bool',name=name,value=value)
    for name,value in [('volume',96),('panning',64),('key_shift',64),('rcv_chn',0),('min_key',0),('max_key',127)]:sub(part,'par',name=name,value=value)
    part.append(copy.deepcopy(preset.find('INSTRUMENT')))
    sub(it,'fxchain',enabled=0,numofeffects=0)
    return it


def drum_preset(name):
    it=copy.deepcopy(ET.parse(FACTORY/'Kicker'/name).find('.//instrumenttrack'))
    for fx in list(it.findall('fxchain')):it.remove(fx)
    sub(it,'fxchain',enabled=0,numofeffects=0)
    it.set('fxch','0');it.set('basenote','57')
    return it


def document(bpm):
    root=ET.Element('lmms-project',dict(creator='LMMS',creatorversion='1.2.2',version='1.0',type='song'))
    sub(root,'head',bpm=bpm,mastervol=65,masterpitch=0,timesig_numerator=4,timesig_denominator=4)
    song=sub(root,'song');container=sub(song,'trackcontainer')
    sub(song,'timelinestate',lpstate=0,lp0pos=0,lp1pos=192*8)
    return root,container


def track(container,name,instrument,vol,muted=False):
    tr=sub(container,'track',type=0,name=name,muted=int(muted),solo=0)
    it=copy.deepcopy(instrument);it.set('vol',str(vol));tr.append(it)
    return tr


def pattern(tr,label,start,bars,events):
    p=sub(tr,'pattern',type=1,name=label,pos=round(start*TICKS),len=round(bars*4*TICKS),steps=round(bars*16),muted=0)
    for at,duration,pitch,velocity in events:
        sub(p,'note',key=pitch-12,pos=round(at*TICKS),len=max(1,round(duration*TICKS)),vol=velocity,pan=0)
    return p


def notes(seq,gate=1):
    result=[];at=0
    for pitch,d in seq:
        duration=parse_duration(d)
        result.append((at,duration*gate,parse_pitch(pitch),85));at+=duration
    return result


def chords_events(chords):
    result=[];at=0
    for _,beats,_,_,pitches in chords:
        for pitch in pitches:result.append((at,beats,parse_pitch(pitch),78))
        at+=beats
    return result


def bass_events(chords,combat):
    result=[];at=0;step=.25 if combat else 1
    for _,beats,root,fifth,_ in chords:
        for i in range(round(beats/step)):
            p=fifth if i%(16 if combat else 4)==(14 if combat else 3) else root
            result.append((at+i*step,step*(.6 if combat else .86),parse_pitch(p),85))
        at+=beats
    return result


def drums_events(bars,combat):
    result={k:[] for k in ['kick','snare','hat','tom']}
    for b in range(bars):
        at=b*4
        for s in ([0,.75,1.5,2,2.75,3.5] if combat else [0,2.5]):result['kick'].append((at+s,.18,69,95))
        for s in ([1,3] if combat else [2]):result['snare'].append((at+s,.15,69,85))
        for i in range(16 if combat else 8):result['hat'].append((at+i*(.25 if combat else .5),.08,69,70 if i%4==0 else 45))
        if combat and b%4==3:
            for i in range(4):result['tom'].append((at+3+i*.25,.2,62-i*2,65+i*8))
    return result


def save(root,name):
    ET.indent(root,space='  ')
    text='<?xml version="1.0"?>\n<!DOCTYPE lmms-project>\n'+ET.tostring(root,encoding='unicode')+'\n'
    (OUT/name).write_text(text,encoding='utf-8')
    # No references to external soundfonts, sample files, or VST libraries.
    assert not any(e.get(a) for e in root.iter() for a in ['src','file','userwavefile0','userwavefile1','userwavefile2'])
    return sum(1 for _ in root.iter('note'))


def presets():
    return dict(triangle=triple('triangle'),soft_saw=triple('saw'),
        pad=zyn('Pads/0009-Resonance Pad2.xiz'),
        space=zyn('Fantasy/0065-Long SpaceChoir1.xiz'),
        saw=zyn('Misc/0006-SuperSaw 1.xiz'),
        organ=zyn('Dual/0005-Organ and Saw.xiz'),
        bass=zyn('Bass/0001-Bass 1.xiz'),
        kick=drum_preset('KickPower.xpf'),snare=drum_preset('SnareMarch.xpf'),
        hat=drum_preset('HihatClosed.xpf'),tom=drum_preset('TR909-RimShot.xpf'))


def full_project(combat,bank):
    bpm=148 if combat else 108
    root,container=document(bpm)
    chord=track(container,'CHORDS - Resonance Pad2',bank['pad'],25)
    bass=track(container,'BASS - Bass 1',bank['bass'],34)
    lead=track(container,'LEAD - Triangle hybrid (active)',bank['triangle'],35)
    alternatives=[track(container,'ALT LEAD - '+label+' (muted)',bank[key],25,True)
                  for key,label in [('saw','Zyn SuperSaw 1'),('organ','Zyn Organ and Saw'),('space','Zyn SpaceChoir')]]
    percussion={key:track(container,key.upper()+' - Synth drum',bank[key],vol)
                for key,vol in [('kick',32),('snare',14),('hat',9),('tom',14)]}
    if combat:
        plan=[(0,pair.clear.MAIN,strike.sequence()),(8,pair.clear.MAIN,strike.sequence(answer=True)),
              (16,pair.clear.SHIFT,strike.sequence(shift=2)),(24,pair.clear.RETURN,strike.sequence(home=True))]
    else:
        m=pair.music
        plan=[(0,pair.clear.MAIN,m.sequence(m.LONG_CELLS,stretch=2)),
              (8,pair.clear.MAIN,m.sequence(m.LONG_CELLS,stretch=2)),
              (16,pair.clear.SHIFT,m.sequence(m.LONG_CELLS,2,2)),
              (24,pair.clear.RETURN,m.sequence([m.figures.RETURN[0],m.figures.RETURN[-1]],stretch=2))]
    for index,(bar,chords,melody) in enumerate(plan):
        bars=sum(c[1] for c in chords)/4;label=['Opening','Answer','Shifted harmony','Return'][index]
        pattern(chord,label,bar*4,bars,chords_events(chords))
        pattern(bass,label,bar*4,bars,bass_events(chords,combat))
        for tr in [lead]+alternatives:pattern(tr,label,bar*4,bars,notes(melody,.9 if combat else .88))
        for key,events in drums_events(int(bars),combat).items():
            if events:pattern(percussion[key],label,bar*4,bars,events)
    name='Combat_Strike.mmp' if combat else 'Build_Clear_Chords.mmp'
    n=save(root,name)
    print(f'{name}: {n} editable notes',flush=True)


def lab(bank):
    root,container=document(108)
    pattern(track(container,'CHORDS - Resonance Pad2 (active)',bank['pad'],25),'Dm / Bb / F / C',0,8,chords_events(pair.clear.MAIN))
    pattern(track(container,'ALT CHORDS - SpaceChoir (muted)',bank['space'],22,True),'Dm / Bb / F / C',0,8,chords_events(pair.clear.MAIN))
    for label,combat,muted in [('Long roots',False,False),('Fast pulse',True,True)]:
        tr=track(container,'BASS - '+label,bank['bass'],32,muted)
        ev=bass_events(pair.clear.MAIN,combat)
        if not combat:ev=[(at,2,parse_pitch(root),85) for at,root in [(0,'D1'),(4,'D1'),(8,'Bb1'),(12,'Bb1'),(16,'F1'),(20,'F1'),(24,'C2'),(28,'C2')]]
        pattern(tr,label,0,8,ev)
    # Bring the mixer melody phrases across from its skill-generated MIDI.
    cache=ROOT/'temp/audio/workbench/build_parts'
    placements={'sparse':[4,20],'answer':[0,10,16,26],'hook':[0,4,8,16,24,28]}
    for name,starts in placements.items():
        events=[]
        for i,start in enumerate(starts):
            data=json.loads((cache/f'melody_{name}_triangle_{i}.json').read_text())
            sequence=[(x['pitch'],x['duration']) for x in data['tracks'][0]['notes']]
            events += [(at+start,d,p,v) for at,d,p,v in notes(sequence,.9)]
        tr=track(container,'MELODY - '+name,bank['triangle'],35,name!='sparse')
        pattern(tr,name+' / real rests',0,8,events)
        if name=='sparse':
            for key,label in [('saw','SuperSaw 1'),('organ','Organ and Saw'),('space','SpaceChoir')]:
                pattern(track(container,'ALT SOUND - '+label,bank[key],25,True),'Same sparse notes',0,8,events)
    for key,events in drums_events(8,False).items():
        if events:pattern(track(container,key.upper(),bank[key],22 if key=='kick' else 9),'Half-time',0,8,events)
    save(root,'Build_Sound_Lab.mmp')
    print('Build_Sound_Lab.mmp: editable parts and muted alternatives',flush=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'docs/audio/final').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    bank=presets()
    full_project(False,bank);full_project(True,bank);lab(bank)
    preset_dir=OUT/'presets';preset_dir.mkdir(exist_ok=True)
    for name in ['triangle','soft_saw','pad','space','saw','organ','bass']:
        root=ET.Element('lmms-project',dict(creator='LMMS',creatorversion='1.2.2',version='1.0',type='instrumenttracksettings'))
        sub(root,'head');t=sub(root,'instrumenttracksettings',type=0,name=name,muted=0,solo=0);t.append(copy.deepcopy(bank[name]))
        ET.indent(root);ET.ElementTree(root).write(preset_dir/(name+'.xpf'),encoding='utf-8',xml_declaration=True)
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print('Three self-contained projects and seven presets exported; game unchanged',flush=True)


if __name__=='__main__':main()
