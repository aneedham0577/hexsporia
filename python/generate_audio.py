"""Render restrained weapon families, gameplay feedback and tactile UI clicks.

Run with the project's virtual environment: python python/generate_audio.py
All randomness is seeded so re-exporting produces the same assets.
"""
from pathlib import Path
import numpy as np
import soundfile as sf
from audio_palette import SR, tone, noise, add, finish, write_ogg

OUT = Path(__file__).resolve().parents[1] / "godot/assets/audio/sfx"


def weapon(key, variant=0):
    from scipy import signal
    seed=1700+variant*37;pitch=[1.,.96,1.04,.985][variant]
    x=np.zeros(round(1.15*SR))
    def hit(wave,gain=1.,when=0):add(x,wave,when,gain)
    peak=.36;target=.065;cutoff=4800
    if key=='turret_fire':
        hit(noise(.09,seed,300,4200,48),.7)
        hit(tone(.13,175*pitch,72,35,.25),.65)
        hit(noise(.028,seed+1,1600,6000,100),.16,.008)
    elif key=='bullet_hit':
        peak=.23;target=.045
        hit(noise(.075,seed,500,3700,65),.7)
        hit(tone(.065,430*pitch,190,65,.12),.22)
    elif key=='artillery_launch':
        peak=.5;target=.095;cutoff=3400
        hit(noise(.16,seed,100,3600,25),1.15)
        hit(tone(.48,135*pitch,42,12,.4),.85)
        hit(noise(.5,seed+1,55,600,8),.55,.012)
        hit(noise(.13,seed+2,300,1900,28),.28,.055)
    elif key=='artillery_impact':
        peak=.48;target=.085;cutoff=3200
        hit(noise(.15,seed,150,4300,22),.9)
        hit(tone(.9,90*pitch,30,6,.35),.8)
        hit(noise(1.05,seed+1,40,850,5),.85,.018)
        hit(noise(.45,seed+2,350,2700,13),.25,.08)
    elif key in ('pylon_beam','pylon_hit'):
        peak=.3;target=.06;cutoff=4300
        hit(tone(.21,1250*pitch,320,23,.16),.65)
        hit(tone(.15,1820*pitch,490,30),.16)
        hit(noise(.04,seed,1100,4500,85),.09)
    elif key in ('tesla_fire','tesla_chain','mod_arc'):
        peak=.32;target=.06;cutoff=4200
        # Fast irregular crackle plus a frequency-modulated electrical discharge.
        t=np.arange(round(.17*SR))/SR
        fm=np.sin(2*np.pi*430*pitch*t+3*np.sin(2*np.pi*91*t))
        hit(fm*np.exp(-30*t)*np.minimum(t/.0015,1),.42)
        for i in range(3):hit(noise(.065,seed+i,650,4300,65),.4,i*.017)
    elif key=='flak_fire':
        peak=.34;target=.065;cutoff=4100
        hit(noise(.15,seed,250,4300,35),.9)
        hit(tone(.17,240*pitch,90,30,.3),.55)
        hit(noise(.05,seed+2,750,3200,70),.15,.035)
    elif key in ('flak_land','flak_trigger'):
        peak=.21 if key=='flak_land' else .29
        target=.038 if key=='flak_land' else .055;cutoff=3300
        hit(noise(.12,seed,450,3400,40),.65)
        hit(tone(.09,310*pitch,155,45,.3),.3)
        if key=='flak_trigger':hit(noise(.09,seed+2,200,2100,38),.5,.012)
    elif key=='mod_pierce':
        peak=.2;target=.035;cutoff=3000
        hit(noise(.1,seed,800,3200,35),.45)
        hit(tone(.08,780*pitch,280,40,.1),.2)
    elif key=='mod_explosive':
        peak=.25;target=.045;cutoff=2200
        hit(tone(.28,120*pitch,40,17,.3),.6)
        hit(noise(.24,seed,80,1600,17),.6)
    elif key=='mod_corrosive':
        peak=.2;target=.035;cutoff=3000
        hit(noise(.24,seed,450,3100,20),.6)
    elif key in ('ui_click','defense_place','defense_sell','error_deny'):
        peak=.28;target=.055;cutoff=2700
        hit(noise(.032,seed,350,2600,120),.55)
        hit(tone(.055,240*pitch,120,80,.1),.45)
        if key=='defense_place':hit(tone(.075,165,95,55,.15),.3,.018)
        if key=='defense_sell':hit(noise(.045,seed+1,220,1700,80),.25,.025)
        if key=='error_deny':
            hit(noise(.04,seed+1,220,1700,80),.4,.065)
            hit(tone(.06,145,100,60,.15),.25,.065)
    elif key=='core_hit':
        peak=.4;target=.08;cutoff=2400
        hit(tone(.35,145,46,13,.4),.8)
        hit(noise(.23,seed,100,2500,18),.6)
    elif key.startswith('slime_pop_'):
        peak=.23;target=.04;cutoff=2600
        hz={'slime_pop_acid':240,'slime_pop_magma':150,'slime_pop_void':105}[key]
        hit(tone(.16,hz*pitch,55,30,.25),.6)
        hit(noise(.15,seed,170,2400,35),.4)
    else:raise ValueError(key)
    x=signal.sosfilt(signal.butter(2,[38,cutoff],btype='bandpass',fs=SR,output='sos'),x)
    audible=np.flatnonzero(abs(x)>.00015)
    x=x[:min(len(x),audible[-1]+round(.015*SR))]
    # Preserve family-specific loudness rather than peak-normalizing everything equally.
    active=x[:max(1,round(min(.16,len(x)/SR)*SR))]
    x*=min(target/max(float(np.sqrt(np.mean(active*active))),1e-8),peak/max(float(abs(x).max()),1e-8))
    n=min(round(.003*SR),len(x)//2)
    x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
    return x


def cue(name):
    start = name != "wave_clear"
    x = np.zeros((round((1.35 if start else 2.2) * SR), 2))
    # A-D-F-A motif and F-E-D answer, matching the selected D-minor score.
    pitches = [57, 62, 65, 69] if start else [65, 64, 62]
    spacing = .15 if start else .26
    for i, note in enumerate(pitches):
        hz = 440 * 2**((note-69)/12)
        synth = tone(.95, hz, decay=3.8, grit=.18)
        synth *= np.minimum(np.arange(len(synth))/SR/.045,1.0)
        add(x, synth, .08+i*spacing, .35, (i-1)*.18)
    add(x, tone(.9, 146.832, 73.416, 7, .2), 0, .3)
    if start:
        add(x, noise(.2, 500, 900, 7500, 25), 0, .18)
        if name == "wave_major":
            add(x, tone(1.0, 95, 36.708, 5, .5), 0, .6)
    else:
        for note in [50, 53, 57]:
            add(x, tone(1.5, 440*2**((note-69)/12), decay=3), .6, .12)
    return finish(x, .78, .025)


def main():
    import argparse,hashlib,json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wave-cues',action='store_true',help='Also regenerate the existing musical wave cues')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    protected=list(OUT.parent.joinpath('music').glob('*'))
    if not args.wave_cues:protected+=list(OUT.glob('sfx_wave_*.wav'))
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    keys=['turret_fire','bullet_hit','artillery_launch','artillery_impact','pylon_beam','pylon_hit',
          'tesla_fire','tesla_chain','flak_fire','flak_land','flak_trigger','mod_arc','mod_pierce','mod_explosive','mod_corrosive']
    singles=['ui_click','defense_place','defense_sell','error_deny','core_hit','slime_pop_acid','slime_pop_magma','slime_pop_void']
    entries=[]
    for key in keys+singles:
        for variant in range(4 if key in keys else 1):
            suffix='' if variant==0 else f'_{variant+1}'
            data=weapon(key,variant);file=OUT/f'sfx_{key}{suffix}.wav'
            sf.write(file,data,SR,subtype='PCM_16')
            entries.append(dict(file=file.name,seconds=len(data)/SR,peak=float(abs(data).max())))
    if args.wave_cues:
        for key in ['wave_start','wave_clear','wave_major']:
            sf.write(OUT/f'sfx_{key}.wav',cue(key),SR,subtype='PCM_16')
    preview_dir=OUT.parents[3]/'docs/audio/sfx'
    preview_dir.mkdir(parents=True,exist_ok=True)
    order=['turret_fire','bullet_hit','artillery_launch','artillery_impact','pylon_beam','tesla_fire',
           'flak_fire','flak_land','flak_trigger','ui_click','defense_place','defense_sell','error_deny']
    preview=np.zeros((round(len(order)*1.5*SR),2))
    for i,key in enumerate(order):add(preview,weapon(key),i*1.5,1.)
    write_ogg(preview_dir/'weapon_ui_preview.ogg',preview)
    (preview_dir/'manifest.json').write_text(json.dumps(dict(preview_order=order,spacing_seconds=1.5,assets=entries),indent=2))
    assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    print(f'Exported {len(entries)} restrained weapon, impact, UI and gameplay sounds; soundtrack preserved.')


if __name__=='__main__':main()
