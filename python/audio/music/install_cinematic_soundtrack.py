"""Archive complete approved arrangements and install exact V2 listening exports.

MIDI is an editable arrangement, not an embedded Surge preset/effect recording.
The companion JSON preserves patch, gain, pan, articulation and production data.
"""
import argparse
import contextlib
import hashlib
import json
import math
from pathlib import Path
import shutil

import mido
import numpy as np
import compose_cinematic_v2 as composer

ROOT=composer.ROOT
SOURCE=composer.OUT
ARCHIVE=ROOT/'docs/audio/soundtrack'
GAME=ROOT/'godot/assets/audio/music'
PROGRAMS={'warm':89,'space':99,'choir':91,'strings':50,'piano':4,'glass':10,
          'pluck':27,'horn':62,'lead':81,'round':80,'bass':38,'grit':39}
DRUMS={'kick':36,'snare':38,'hat':42,'open':46,'tom':45,'crash':49,'impact':35,'rise':55}


def capture(spec):
    """Execute the exact approved arrangement loops without re-rendering audio."""
    audio=composer.audio;events=[];fx=[]
    def put(dst,role,pitch,at,duration,gain,pan=0.,**kwargs):
        events.append(dict(role=role,pitch=int(pitch),seconds=float(at),duration=float(duration),
                           gain=float(gain),pan=float(pan),release=kwargs.get('release')))
    def add(dst,source,at=0.,gain=1.,pan=0.):
        if isinstance(source,tuple) and source[0]=='drum':
            kind,flavor=source[1:]
            durations={'kick':.6,'snare':.36,'hat':.1,'open':.35,'tom':.8,'crash':2.8,'impact':2.3,'rise':3.5}
            event=dict(role='percussion',pitch=([41,43,45,47][flavor%4] if kind=='tom' else DRUMS[kind]),seconds=float(at),duration=durations[kind],
                       gain=float(gain),pan=float(pan),kind=kind,flavor=flavor)
            (fx if kind=='rise' else events).append(event)
    def pad(spec,sections,bars,seconds):
        score=json.loads((SOURCE/'scores'/f'{spec["phase"]}_{spec["index"]:02}_score.json').read_text(encoding='utf-8'))
        for at,duration,pitch,velocity in score['pad_events']:
            events.append(dict(role=spec['pad'],pitch=pitch,seconds=at,duration=duration,
                               gain=.105 if spec['phase']=='combat' else .18,pan=0.,velocity=velocity,sustained_pad=True))
        return np.zeros((1,2),np.float32),score['pad_events'],score['pad_timeline'],None
    saved=(audio.put,audio.add,audio.drum,composer.articulated_put,composer.sustained_build_pad)
    try:
        audio.put=put;audio.add=add;audio.drum=lambda kind,flavor=0:('drum',kind,flavor)
        composer.articulated_put=put;composer.sustained_build_pad=pad
        result=composer.render(spec,score_only=True)
    finally:
        audio.put,audio.add,audio.drum,composer.articulated_put,composer.sustained_build_pad=saved
    result.update(events=sorted(events,key=lambda e:e['seconds']),effects=fx,
                  patches=composer.audio.PATCHES,production_source='python/audio/music/compose_cinematic_v2.py',
                  midi_note='GM programs approximate Surge roles. Exact patches, gains, releases, pan, FX and mastering remain in JSON/source.')
    return result


def write_midi(score,path):
    midi=mido.MidiFile(type=1,ticks_per_beat=960)
    tempo=mido.bpm2tempo(score['spec']['bpm'])
    def tick(seconds):return round(mido.second2tick(seconds,960,tempo))
    meta=mido.MidiTrack();midi.tracks.append(meta)
    meta.append(mido.MetaMessage('track_name',name=score['title']))
    meta.append(mido.MetaMessage('set_tempo',tempo=tempo))
    meta.append(mido.MetaMessage('time_signature',numerator=4,denominator=4))
    previous=0
    for section in score['sections']:
        at=tick(section['start_seconds']);meta.append(mido.MetaMessage('marker',text=section['name'],time=at-previous));previous=at
    end=tick(score['seconds']);meta.append(mido.MetaMessage('end_of_track',time=end-previous))
    def lane(event):
        return event['role']+('_pad' if event.get('sustained_pad') else '')
    roles=sorted({lane(e) for e in score['events']})
    channel=0
    for role in roles:
        ch=9 if role=='percussion' else channel
        if role!='percussion':
            channel+=1
            if channel==9:channel+=1
        track=mido.MidiTrack();midi.tracks.append(track)
        track.append(mido.MetaMessage('track_name',name=role))
        original_role=role.removesuffix('_pad')
        if role!='percussion':track.append(mido.Message('program_change',channel=ch,program=PROGRAMS[original_role]))
        messages=[]
        for event in score['events']:
            if lane(event)!=role:continue
            at=tick(event['seconds']);off=max(at+1,tick(event['seconds']+event['duration']))
            velocity=event.get('velocity',max(28,min(115,round(98*math.sqrt(event['gain']/.4)))))
            messages.extend([(at,1,mido.Message('note_on',channel=ch,note=event['pitch'],velocity=velocity)),
                             (off,0,mido.Message('note_off',channel=ch,note=event['pitch'],velocity=0))])
        previous=0
        for at,order,message in sorted(messages,key=lambda x:(x[0],x[1])):
            message.time=at-previous;track.append(message);previous=at
        track.append(mido.MetaMessage('end_of_track',time=max(0,end-previous)))
    midi.save(path)
    check=mido.MidiFile(path)
    assert sum(m.type=='note_on' and m.velocity>0 for t in check.tracks for m in t)==len(score['events'])
    assert abs(check.length-score['seconds'])<.05


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--install',action='store_true');args=parser.parse_args()
    manifest=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))
    assert len(manifest['tracks'])==20
    installed=[]
    for entry in manifest['tracks']:
        phase=entry['phase'];index=entry['index'];source=SOURCE/entry['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['verification']['sha256']
        row=(composer.BUILD if phase=='build' else composer.COMBAT)[index-1]
        spec=composer.spec_for(row,index,phase)
        score=capture(spec)
        assert score['lead_events']==json.loads((SOURCE/'scores'/f'{phase}_{index:02}_score.json').read_text(encoding='utf-8'))['lead_events']
        # Use the song title in both the MIDI archive and runtime file names.
        title=entry['title'].replace(' — Rewritten','')
        folder=ARCHIVE/phase;folder.mkdir(parents=True,exist_ok=True)
        score.update(title=title,audio_sha256=entry['verification']['sha256'],
                     approved_melody_and_pad_schedule=json.loads((SOURCE/'scores'/f'{phase}_{index:02}_score.json').read_text(encoding='utf-8')))
        (folder/(title+'.json')).write_text(json.dumps(score,indent=2),encoding='utf-8')
        write_midi(score,folder/(title+'.mid'))
        runtime=f'{phase}/{title}.ogg'
        if args.install:
            target=GAME/runtime;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,target)
            assert hashlib.sha256(target.read_bytes()).hexdigest()==entry['verification']['sha256']
        installed.append(dict(title=title,phase=phase,file=runtime,bpm=entry['bpm'],
                              seconds=entry['verification']['seconds'],sha256=entry['verification']['sha256'],
                              midi=(folder/(title+'.mid')).relative_to(ROOT).as_posix(),
                              score=(folder/(title+'.json')).relative_to(ROOT).as_posix()))
    payload=dict(tracks=installed,loop=False,selection='Random within active phase; no immediate repeats')
    ARCHIVE.mkdir(parents=True,exist_ok=True)
    instruments=ARCHIVE/'instruments';instruments.mkdir(exist_ok=True)
    payload['instruments']={}
    for role,relative in composer.audio.PATCHES.items():
        patch=composer.audio.surge.FACTORY/relative
        target=instruments/(role+'.fxp');shutil.copy2(patch,target)
        payload['instruments'][role]={'file':target.relative_to(ARCHIVE).as_posix(),
                                     'source':relative,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    (ARCHIVE/'manifest.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
    if args.install:
        (GAME/'soundtrack_manifest.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
        # Retire only the explicitly superseded tracks, after all 20 installs validate.
        obsolete=[f'bgm_{phase}_{i}.ogg' for phase in ('build','combat') for i in range(1,4)]
        obsolete+=['bgm_build_phase.ogg','bgm_wave_combat.ogg']
        for name in obsolete:
            for suffix in ('','.import'):
                target=GAME/(name+suffix)
                if target.exists():target.unlink()
    print('Saved 20 complete MIDI arrangements and composition records; installed:',args.install)


if __name__=='__main__':main()
