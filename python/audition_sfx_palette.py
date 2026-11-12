"""Sample-layered SFX palette auditions; never modifies installed game audio."""
from pathlib import Path
import hashlib,json
import numpy as np
import soundfile as sf
from scipy import signal
from audio_palette import SR,add,write_ogg

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT/'python/assets/audio_sources/kenney'
OUT=ROOT/'docs/audio/sfx/auditions/palette_round1'
ORDER=['turret_shot','bullet_hit','cannon_shot','bomb_explosion','pylon_laser','tesla_zap','acid_movement','acid_death','ui_click']
TARGETS=dict(zip(ORDER,[.14,.095,.18,.16,.12,.12,.065,.10,.10]))
LAYERS={
 'turret_shot':[('sci-fi-sounds','explosionCrunch_000',1.65,.5,0,.12),('rpg-audio','metalLatch',1.25,.5,0,.10),('impact-sounds','impactSoft_medium_000',.85,.35,0,.12)],
 'bullet_hit':[('impact-sounds','impactMetal_light_000',1.4,.35,0,.09),('impact-sounds','impactSoft_medium_000',1.2,.65,0,.09)],
 'cannon_shot':[('sci-fi-sounds','explosionCrunch_000',.8,.85,0,.42),('sci-fi-sounds','lowFrequency_explosion_000',1.2,.65,.005,.65),('rpg-audio','metalLatch',.8,.20,.025,.18)],
 'bomb_explosion':[('sci-fi-sounds','explosionCrunch_001',.85,.7,0,.9),('sci-fi-sounds','lowFrequency_explosion_000',.8,.8,.012,1.5),('impact-sounds','impactPlate_medium_000',.65,.12,.08,.55)],
 'pylon_laser':[('sci-fi-sounds','laserSmall_000',.85,.85,0,.25),('sci-fi-sounds','forceField_000',1.5,.15,0,.12)],
 'tesla_zap':[('sci-fi-sounds','forceField_000',1.8,.6,0,.18),('impact-sounds','impactMetal_light_000',1.8,.16,0,.045)],
 'acid_movement':[('sci-fi-sounds','slime_000',1.4,.6,0,.2),('rpg-audio','handleSmallLeather',.85,.35,.025,.18)],
 'acid_death':[('sci-fi-sounds','slime_000',.85,.65,0,.4),('sci-fi-sounds','slime_001',1.1,.35,0,.38),('impact-sounds','impactSoft_medium_000',.8,.25,0,.15)],
 'ui_click':[('rpg-audio','metalClick',1.15,.5,0,.065),('impact-sounds','impactSoft_medium_000',1.3,.5,0,.055)]}


def band(x,lo=55,hi=7500):
 return signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x).astype(np.float32)


def source(pack,name,rate,duration):
 p=SOURCES/pack/'Audio'/(name+'.ogg')
 x,sr=sf.read(p,always_2d=True,dtype='float32');x=x.mean(axis=1)
 if sr!=SR:x=signal.resample_poly(x,SR,sr)
 # Tighten only actual leading silence; preserve recorded articulations.
 nz=np.flatnonzero(abs(x)>.008*abs(x).max())
 x=x[max(0,nz[0]-round(.001*SR)):]
 x=signal.resample_poly(x,1000,round(rate*1000))[:round(duration*SR)]
 x/=max(float(abs(x).max()),1e-7)
 n=min(round(.008*SR),len(x)//2)
 x[-n:]*=np.linspace(1,0,n)
 return x


def make(key,treatment):
 x=np.zeros(round(1.8*SR),np.float32)
 for pack,name,rate,gain,at,duration in LAYERS[key]:
  if treatment=='B' and key in ['turret_shot','cannon_shot'] and name=='explosionCrunch_000':
   name='explosionCrunch_001';rate*=.9
  if treatment=='B' and key=='acid_movement' and name=='slime_000':name='slime_001'
  add(x,source(pack,name,rate,duration),at,gain)
 if key=='tesla_zap':
  t=np.arange(round(.16*SR))/SR
  fm=np.sin(2*np.pi*610*t+4*np.sin(2*np.pi*137*t))
  add(x,band(fm,450,6500)*np.exp(-24*t)*np.minimum(t/.001,1),0,.24)
 if key=='acid_movement':
  t=np.arange(len(x))/SR;x*=np.exp(-8*t)
 if treatment=='B':
  # More material/body and a restrained parallel edge, not simply louder.
  low=band(x,55,1100)
  grit=band(np.tanh(x*2.2)/2.2,600,5600)
  x=.80*x+.16*low+.18*grit
  if key in ['cannon_shot','bomb_explosion','acid_death']:
   wet=x.copy();add(x,wet,.028,.10);add(x,wet,.057,.055)
 else:
  t=np.arange(len(x))/SR
  x*=np.exp(-t*(1.6 if key=='bomb_explosion' else .9))
 x=band(x,45 if key in ['cannon_shot','bomb_explosion'] else 100,6500 if treatment=='B' else 7800)
 # Compare variants at the same early RMS per event, with peak headroom.
 active=x[:round(min(.16,len(x)/SR)*SR)]
 gain=min(TARGETS[key]/max(float(np.sqrt(np.mean(active**2))),1e-8),.82/max(float(abs(x).max()),1e-8))
 x*=gain
 nz=np.flatnonzero(abs(x)>.00015)
 x=x[:min(len(x),nz[-1]+round(.015*SR))]
 n=round(.002*SR);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
 return x


def main():
 OUT.mkdir(parents=True,exist_ok=True)
 protected=[p for p in (ROOT/'godot/assets/audio').rglob('*') if p.is_file()]
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
 sources_meta=json.loads((SOURCES/'sources.json').read_text())
 for v in sources_meta['files']:
  assert hashlib.sha256((SOURCES/v['file']).read_bytes()).hexdigest()==v['sha256']
 music,sr=sf.read(ROOT/'docs/audio/full_length/softened_accents/combat.ogg',dtype='float32')
 assert sr==SR
 seconds=26;offset=round(24*SR)
 bed=music[offset:offset+seconds*SR]*10**(-6/20)
 assert len(bed)==seconds*SR
 build_music,build_sr=sf.read(ROOT/'docs/audio/full_length/softened_accents/build.ogg',dtype='float32')
 assert build_sr==SR
 build_bed=build_music[offset:offset+seconds*SR]*10**(-6/20)
 outputs={};events=[];report={}
 for treatment in ['A','B']:
  waves={k:make(k,treatment) for k in ORDER}
  solo=np.zeros((18*SR,2),np.float32)
  mixed=np.zeros((seconds*SR,2),np.float32)
  for i,key in enumerate(ORDER):
   at=i*2+.3;add(solo,waves[key],at);add(mixed,waves[key],at)
   if treatment=='A':events.append(dict(key=key,seconds=at))
   sf.write(OUT/(treatment+'_'+key+'.wav'),waves[key],SR,subtype='PCM_16')
  # Same dense sequence in both treatments; bounded rather than every enemy at once.
  for i in range(18):add(mixed,waves['turret_shot'],19+i*.31,.60,(-.4 if i%2 else .4))
  for at in [19.3,20.7,22.1,23.5]:
   add(mixed,waves['bullet_hit'],at,.65)
   add(mixed,waves['acid_death'],at+.08,.50,-.2)
  for at in [19.7,22.5]:
   add(mixed,waves['cannon_shot'],at,.8,-.25)
   add(mixed,waves['bomb_explosion'],at+.7,.8,.25)
  for at in [20.2,21.8,23.4]:add(mixed,waves['tesla_zap'],at,.7,.3)
  for at in [19.5,21.1,22.7,24.3]:add(mixed,waves['acid_movement'],at,.6,-.4)
  outputs[treatment+'_build']=mixed+build_bed
  mixed+=bed
  outputs[treatment+'_solo']=solo;outputs[treatment+'_music']=mixed
  report[treatment]={key:dict(seconds=len(x)/SR,peak=float(abs(x).max()),onset_rms=float(np.sqrt(np.mean(x[:round(.16*SR)]**2)))) for key,x in waves.items()}
 # One shared master gain preserves matching between A/B and solo/context reels.
 gain=min(1.,.94/max(float(abs(x).max()) for x in outputs.values()))
 for name,x in outputs.items():
  x*=gain
  n=round(.025*SR);x[:n]*=np.linspace(0,1,n)[:,None];x[-n:]*=np.linspace(1,0,n)[:,None]
  write_ogg(OUT/(name+'.ogg'),x)
 manifest=dict(order=events,dense_battle_seconds=[19,25],music_source='docs/audio/full_length/softened_accents/combat.ogg',build_music_source='docs/audio/full_length/softened_accents/build.ogg',music_start_seconds=24,music_gain_db=-6,shared_master_gain=gain,profiles=report,source_layers=LAYERS,treatment_B_source_overrides=dict(turret_shot='explosionCrunch_001 at 0.9x base rate',cannon_shot='explosionCrunch_001 at 0.9x base rate',acid_movement='slime_001'),source_revision=sources_meta['revision'])
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
 assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
 print('Rendered two nine-event palettes, solo/context reels and dense battle comparisons; installed audio unchanged')


if __name__=='__main__':main()
