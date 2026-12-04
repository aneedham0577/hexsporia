"""Validate delivered audio and the offline listening package, then build its ZIP."""
import hashlib
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import zipfile

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'docs/audio/auditions/cinematic_v1'


class PlayerParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.audio = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'audio':
            assert 'loop' not in attrs
            self.audio.append(attrs['src'])


def main():
    global OUT
    parser_args=argparse.ArgumentParser()
    parser_args.add_argument('--version',choices=['v1','v2'],default='v1')
    version=parser_args.parse_args().version
    OUT=ROOT/f'docs/audio/auditions/cinematic_{version}'
    manifest = json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
    tracks = manifest['tracks']
    assert len(tracks) == 20
    assert len({e['verification']['sha256'] for e in tracks}) == 20
    for phase in ('build','combat'):
        assert sorted(e['index'] for e in tracks if e['phase']==phase) == list(range(1,11))
    records = []
    for track in tracks:
        path = OUT/track['file']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == track['verification']['sha256']
        wave,rate = sf.read(path,dtype='float32',always_2d=True)
        assert rate == 44100 and wave.shape[1] == 2
        assert np.isfinite(wave).all() and np.max(np.abs(wave)) < 1
        assert 165 < len(wave)/rate < 200
        assert np.sqrt(np.mean(wave[-rate:]**2)) < .012
        section_energy=[]
        for section in track['sections']:
            a=round((section['start_seconds']+2)*rate)
            b=min(a+4*rate,len(wave))
            section_energy.append(float(np.sqrt(np.mean(wave[a:b]**2))))
        assert max(section_energy) > .04
        assert max(section_energy)/max(min(section_energy),1e-8) > 1.3
        # No unintended long silence through the body of the song.
        energy=[float(np.sqrt(np.mean(wave[i:i+rate]**2))) for i in range(rate,len(wave)-10*rate,rate)]
        assert all(e > 1e-5 for e in energy)
        records.append(dict(file=track['file'],seconds=len(wave)/rate,
                            peak_dbfs=float(20*np.log10(np.max(np.abs(wave)))),
                            section_rms=section_energy,sha256=track['verification']['sha256']))
    parser=PlayerParser()
    parser.feed((OUT/'audition.html').read_text(encoding='utf-8'))
    expected={e['file'] for e in tracks}
    if version=='v2':
        import compose_cinematic_v2 as composer
        expected.update(e['melody_study'] for e in tracks)
        expected.update(e['pad_study'] for e in tracks if e.get('pad_study'))
        signatures=[]
        for track in tracks:
            score=json.loads((OUT/'scores'/f'{track["phase"]}_{track["index"]:02}_score.json').read_text(encoding='utf-8'))
            spec=score['spec']
            rows=composer.BUILD if track['phase']=='build' else composer.COMBAT
            current_spec=json.loads(json.dumps(composer.spec_for(rows[track['index']-1],track['index'],track['phase'])))
            assert spec==current_spec, 'Stale score export'
            signatures.append(json.dumps(spec['a']))
            allowed=({0,2,4,5,7,9,11} if spec['mode']=='major' else {0,2,3,5,7,8,10,11})
            for theme in ('a','b'):
                assert len(spec[theme])==8
                for bar_index,bar in enumerate(spec[theme]):
                    assert all(0<=at<4 and at+dur<=4+1e-8 and note%12 in allowed for at,dur,note in bar)
                    harmony=composer.chord(spec,spec['harmony_'+theme][bar_index])
                    for at,duration,note in bar:
                        if duration>.5:
                            assert all((spec['root']+note-p)%12 not in (1,11) for p in harmony), 'Unresolved sustained semitone clash'
                assert spec[theme][-1][-1][2]==0
            # Every full theme statement lands before the next section begins.
            for event in score['lead_events']:
                section_index=next(i for i,s in enumerate(track['sections']) if s['name']==event['section'])
                section=track['sections'][section_index]
                end=(section['start_bar']+section['bars'])*240/track['bpm']
                assert event['at']+event['beats']*60/track['bpm']<=end+1e-5
            if track['phase']=='combat':assert 144<=track['bpm']<=172
            if track.get('pad_study'):
                assert track.get('pad_study') and score.get('pad_events')
                beat=60/track['bpm']
                intro=score['pad_timeline'][:8]
                if track['phase']=='build':assert len({bar['chord'] for bar in intro})>=3
                # Every voice sustains right through unchanged-harmony bar lines.
                for left,right in zip(score['pad_timeline'],score['pad_timeline'][1:]):
                    if left['voices']==right['voices']:
                        boundary=right['bar']*4*beat
                        for pitch in left['voices']:
                            assert any(p==pitch and at<boundary-1e-6 and at+dur>boundary+1e-6
                                       for at,dur,p,velocity in score['pad_events'])
                pad,pad_rate=sf.read(OUT/track['pad_study'],dtype='float32',always_2d=True)
                assert np.isfinite(pad).all() and np.max(np.abs(pad))<1
                # The three former artificial gaps within held intro chords.
                for bar in (1,3,5,7):
                    center=round(bar*4*beat*pad_rate)
                    assert np.sqrt(np.mean(pad[center-1764:center+1764]**2))>1e-5
            study,study_rate=sf.read(OUT/track['melody_study'],dtype='float32',always_2d=True)
            assert np.isfinite(study).all() and np.max(np.abs(study))<1 and study_rate==44100
        assert len(set(signatures))==20,'Build and Combat must have independent themes'
    assert len(parser.audio)==len(expected) and all((OUT/p).is_file() for p in parser.audio)
    assert set(parser.audio)==expected
    runtime=json.loads((ROOT/'temp/audio/cinematic_v1/runtime_before.json').read_text())
    # Music was intentionally replaced on installation; retain the SFX guard.
    runtime={p:digest for p,digest in runtime.items() if 'music' not in Path(p).parts}
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest for p,digest in runtime.items())
    preservation={}
    baseline=ROOT/'temp/audio/v2_pad_fix_baseline.json'
    if version=='v2' and baseline.exists():
        before=json.loads(baseline.read_text())
        combat_pad_revision=all(e.get('pad_study') for e in tracks if e['phase']=='combat')
        if not combat_pad_revision:
            for path,digest in before['combat'].items():
                assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Approved Combat audio changed'
        for filename,events in before['leads'].items():
            after=json.loads((OUT/'scores'/filename).read_text(encoding='utf-8'))
            assert after['lead_events']==events,'Approved Build melody schedule changed'
        preservation={'combat_files_unchanged':0 if combat_pad_revision else len(before['combat']),
                      'build_melody_schedules_unchanged':len(before['leads']),
                      'build_pad_continuity_checked':10}
    combat_baseline=ROOT/'temp/audio/combat_pad_fix_baseline.json'
    if version=='v2' and combat_baseline.exists():
        before=json.loads(combat_baseline.read_text())
        for path,digest in before['build_hashes'].items():
            assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,'Build audio changed'
        for name,old in before['combat'].items():
            now=json.loads((ROOT/'docs/audio/soundtrack/combat'/name).read_text())
            assert now['spec']==old['spec']
            assert [e for e in now['events'] if not e.get('sustained_pad')]==old['events'],'Non-pad Combat event changed'
            assert now['effects']==old['effects']
            assert now['approved_melody_and_pad_schedule']['lead_events']==old['lead']
        preservation.update(build_files_unchanged=10,combat_non_pad_schedules_unchanged=10,combat_pad_continuity_checked=10)
    report={'tracks_verified':20,'runtime_audio_assets_unchanged':len(runtime),
            'total_minutes':sum(r['seconds'] for r in records)/60,'tracks':records,
            'preservation':preservation,
            'checks':['Count and phase coverage','Unique file hashes','Actual OGG decoding',
                      'Stereo sample rate','Finite samples and no clipping','Duration',
                      'Quiet endings','Section energy contrast','No silence inside songs',
                      'Player references','Runtime assets unchanged']}
    (OUT/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    archive=OUT.parent/f'Hexsporia_Cinematic_Auditions_{version.upper()}.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file():z.write(path,path.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert 'audition.html' in z.namelist()
        assert len([p for p in z.namelist() if p.endswith('.ogg')]) == len(expected)
    print(json.dumps({'tracks':20,'minutes':round(report['total_minutes'],2),
                      'zip_mb':round(archive.stat().st_size/1024**2,2),
                      'zip':str(archive),'runtime_assets_unchanged':len(runtime)},indent=2))


if __name__ == '__main__':main()
