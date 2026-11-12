"""Interchangeable build stems and fair melody-instrument comparisons."""
import base64
import argparse
import hashlib
import io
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
OUT=ROOT/'docs/audio/workbench/build_parts'
BPM=108
BEAT=60/BPM
SECONDS=32*BEAT
N=round(SECONDS*SR)
PREVIEW_SR=16000
CHORDS=clear.MAIN
ASSETS=[]
TONES=['triangle','supersaw','organ_saw','space']


def level(wave,rms):
    return clear.source.level(wave,rms)


def fold(wave):
    result=np.zeros((N,2))
    for start in range(0,len(wave),N):
        part=wave[start:start+N]
        result[:len(part)]+=part
    return result


def save(key,label,role,wave,rms,**extra):
    wave=level(wave,rms)
    assert len(wave)==N and np.isfinite(wave).all()
    assert abs(wave).max()<.9,(key,float(abs(wave).max()))
    write_ogg(OUT/(key+'.ogg'),wave)
    sf.write(synth.CACHE/(key+'.wav'),wave,SR,subtype='PCM_16')
    # Small mono previews keep all real audio embedded in the inline mixer.
    preview=signal.resample_poly(wave.mean(axis=1),PREVIEW_SR,SR).astype(np.float32)
    b=io.BytesIO();sf.write(b,preview,PREVIEW_SR,format='OGG',subtype='VORBIS',compression_level=1.)
    ASSETS.append(dict(id=key,label=label,role=role,rms=rms,
                       audio=base64.b64encode(b.getvalue()).decode(),**extra))
    print('Rendered '+key,flush=True)


def patch(note,duration,kind):
    """Original patches inspired by instrument families, not copied presets."""
    freq=440*2**((note-69)/12)
    hold=duration*.92
    release=.38
    t=np.arange(round((hold+release)*SR))/SR
    wave=np.zeros((len(t),2))
    if kind=='triangle':
        return synth.synth_note(note,duration,'gentle_triangle',.92)
    if kind=='supersaw':
        for pan,cents in [(-.65,-10),(-.25,-4),(.25,4),(.65,10)]:
            add(wave,synth.oscillator(freq,t,'analog',cents),0,.20,pan)
        wave=synth.lowpass(wave,2000)
        attack=.035
    elif kind=='organ_saw':
        phase=2*np.pi*freq*t
        organ=np.sin(phase)+.34*np.sin(2*phase)+.18*np.sin(3*phase)+.07*np.sin(4*phase)
        add(wave,organ,0,.62)
        add(wave,synth.oscillator(freq,t,'analog',-4),0,.15,-.3)
        add(wave,synth.oscillator(freq,t,'analog',4),0,.15,.3)
        wave=synth.lowpass(wave,2500);attack=.025
    else:
        for pan,cents in [(-.6,-7),(.6,7)]:
            add(wave,synth.oscillator(freq,t,'wavetable',cents),0,.5,pan)
        wave=synth.lowpass(wave,1900);attack=.09
    envelope=np.minimum(t/attack,1)*np.exp(-np.maximum(t-hold,0)/(release/5))
    envelope[-300:]*=np.linspace(1,0,300)
    return wave*envelope[:,None]


def render_phrase(key,notes,durations,kind):
    seq=list(zip(notes,[str(4/d) for d in durations]))
    events=synth.events(synth.make_midi(key,seq,BPM))
    result=np.zeros((round((sum(durations)*BEAT+2)*SR),2))
    for start,duration,note in events:add(result,patch(note,duration,kind),start)
    return result


def pads():
    clear.flow.BPM=BPM
    raw=clear.clean_pad('parts_chord_cycle',CHORDS*3)
    pad=raw[N:2*N].copy()
    # Match the oscillator continuation at the wrap without shortening the bar.
    count=round(.04*SR);ramp=np.linspace(0,1,count)[:,None]
    pad[:count]=raw[2*N:2*N+count]*(1-ramp)+pad[:count]*ramp
    save('chords_open','Open sustained chords','chords',pad,.115)
    # Higher clean layer and slow filter movement, not extra distortion.
    high=signal.sosfilt(signal.butter(2,350,btype='highpass',fs=SR,output='sos'),pad,axis=0)
    airy=.72*pad+.28*synth.space(high)
    save('chords_air','Airy moving pad','chords',airy,.115)
    breathing=pad*(.76+.24*(.5-.5*np.cos(2*np.pi*np.arange(N)/SR/(2*BEAT))))[:,None]
    save('chords_breathe','Slow breathing chords','chords',breathing,.115)


def basses():
    for key,label,division,kind in [('bass_long','Long warm roots',2,'round'),
                                   ('bass_pulse','Steady quarter pulse',4,'reese'),
                                   ('bass_sync','Syncopated root / fifth',0,'reese')]:
        seq=[]
        for _,beats,root,fifth,_ in CHORDS:
            if division:
                seq += [(root,str(division))]*round(beats/(4/division))
            else:
                seq += list(zip([root,root,fifth,root,root],['d4','8','4','d4','8']))*1
                seq += [(root,'d2')]
        assert abs(sum(parse_duration(d) for _,d in seq)-32)<1e-8
        low=synth.render_synth(key,seq,BPM,kind,.88 if division==2 else .65)
        save(key,label,'bass',fold(.8*synth.lowpass(low,180)+.2*low),.035)


def melodies():
    # Each phrase starts within its matching two-bar chord. Empty bars are real
    # rests; no random note generation or automatically transposed whole songs.
    patterns={
      'sparse':[(1,['A4','F4','D4'],[1,1,2]),(5,['C5','A4','F4'],[1,1,2])],
      'answer':[(0,['D4','F4','A4'],[1,1,2]),(2.5,['F4','D4','Bb3'],[.5,.5,1]),
                (4,['F4','A4','C5'],[1,1,2]),(6.5,['G4','E4','C4'],[.5,.5,1])],
      'hook':[(0,['D4','A4','F4','D4'],[.5,.5,1,2]),(1,['D4','F4','E4','D4'],[.5,.5,1,2]),
              (2,['Bb3','F4','D4','Bb3'],[.5,.5,1,2]),(4,['F4','C5','A4','F4'],[.5,.5,1,2]),
              (6,['C4','G4','E4','C4'],[.5,.5,1,2]),(7,['C4','E4','G4','E4'],[.5,.5,1,2])]
    }
    labels={'sparse':'Sparse long phrases','answer':'Call and response','hook':'Defined rhythmic hook'}
    tone_labels={'triangle':'Soft triangle hybrid','supersaw':'Soft detuned supersaw',
                 'organ_saw':'Organ + saw blend','space':'Evolving space synth'}
    for name,events in patterns.items():
        for kind in TONES:
            wave=np.zeros((N+2*SR,2))
            for i,(bar,notes,durations) in enumerate(events):
                assert bar*4+sum(durations)<=32
                part=render_phrase(f'melody_{name}_{kind}_{i}',notes,durations,kind)
                add(wave,part,bar*4*BEAT)
            room=lead_room(wave)*.12
            add(room,wave,0,.88)
            save('melody_'+name+'_'+kind,labels[name],'melody',fold(room),.065,
                 pattern=name,tone=kind,tone_label=tone_labels[kind])


def drums():
    kick=tone(.29,140,43,18,.25)
    snare=noise(.16,310,1000,6500,25)+tone(.16,180,145,26,.2)*.25
    hat=noise(.05,311,5500,12500,65)
    tom=tone(.25,130,65,17,.2)
    for key,label in [('drums_heart','Low heartbeat'),('drums_half','Half-time groove'),('drums_machine','Light mechanical beat')]:
        wave=np.zeros((N+SR,2))
        for bar in range(8):
            start=bar*4*BEAT
            steps=[0] if key=='drums_heart' else ([0,2.5] if key=='drums_half' else [0,1.5,2.75])
            for t in steps:add(wave,kick,start+t*BEAT,.25)
            if key!='drums_heart':
                for t in ([2] if key=='drums_half' else [1,3]):add(wave,snare,start+t*BEAT,.13,.15)
                for step in range(8):add(wave,hat,start+step*.5*BEAT,.016 if step%2 else .025,-.3)
            if key=='drums_machine' and bar%4==3:
                for step in [3,3.5]:add(wave,tom,start+step*BEAT,.065,.25)
        save(key,label,'drums',fold(wave),.018)


def textures():
    for key,label,kind in [('texture_drone','Low distorted atmosphere','reese'),('texture_pulse','Quiet upper synth motion','motif_triangle')]:
        seq=[]
        for _,_,root,_,pitches in CHORDS:
            seq += [(root,'0.5')] if kind=='reese' else [(pitches[i],'8') for i in [1,2,1,3,1,2,0,2]]*2
        wave=synth.render_synth(key,seq,BPM,kind,.95 if kind=='reese' else .42)
        if kind=='reese':
            wave=synth.lowpass(np.tanh(wave*2),550)
            wave=signal.sosfilt(signal.butter(2,110,btype='highpass',fs=SR,output='sos'),wave,axis=0)
        save(key,label,'texture',fold(synth.space(wave)),.014)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--package-only',action='store_true')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE=ROOT/'temp/audio/workbench/build_parts'
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    if args.package_only:
        manifest=json.loads((OUT/'parts.json').read_text())
        assets=[]
        for item in manifest['assets']:
            wave,_=sf.read(synth.CACHE/(item['id']+'.wav'))
            preview=signal.resample_poly(wave.mean(axis=1),PREVIEW_SR,SR).astype(np.float32)
            b=io.BytesIO();sf.write(b,preview,PREVIEW_SR,format='OGG',subtype='VORBIS',compression_level=1.)
            assets.append(dict(item,audio=base64.b64encode(b.getvalue()).decode()))
        package(dict(manifest,assets=assets))
        return
    protected=list((ROOT/'godot/assets/audio').rglob('*.ogg'))+list((ROOT/'godot/assets/audio').rglob('*.wav'))
    protected+=list((ROOT/'docs/audio/final').glob('*.ogg'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    pads();basses();melodies();drums();textures()
    manifest=dict(bpm=BPM,beats=32,seconds=N/SR,key='D minor',progression=['Dm','Bb','F','C'],
        assets=[{k:v for k,v in a.items() if k!='audio'} for a in ASSETS])
    (OUT/'parts.json').write_text(json.dumps(manifest,indent=2))
    (synth.CACHE/'embedded_audio.json').write_text(json.dumps(dict(manifest,assets=ASSETS),separators=(',',':')))
    package(dict(manifest,assets=ASSETS))
    assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
    print(f'{len(ASSETS)} stems ready; embedded audio {sum(len(a["audio"]) for a in ASSETS):,} bytes; game unchanged',flush=True)


def package(data):
    text=(ROOT/'python/build_parts_mixer.html').read_text(encoding='utf-8')
    text=text.replace('__PARTS_DATA__',json.dumps(data,separators=(',',':')))
    assert len(text.encode())<1_000_000,'Mixer preview exceeds inline size limit'
    (OUT/'build_mixer.html').write_text(text,encoding='utf-8')
    print(f'Packaged mixer: {len(text.encode()):,} bytes',flush=True)


if __name__=='__main__':main()
