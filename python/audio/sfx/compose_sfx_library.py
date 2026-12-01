"""Build the complete selected A SFX family and its Godot mix registry."""
from pathlib import Path
import hashlib,json,copy
import numpy as np
import soundfile as sf
from scipy import signal
import audition_sfx_palette as palette
from audio_palette import SR,add,write_ogg
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'godot/assets/audio/sfx'
DOC=ROOT/'docs/audio/sfx'
# Additional material definitions use the same tracked source subset as palette A.
EXTRA={
 'flak_fire':([('sci-fi-sounds','explosionCrunch_000',1.9,.55,0,.16),('rpg-audio','metalLatch',1.1,.5,.008,.14)],.135),
 'flak_land':([('impact-sounds','impactMetal_light_000',1.5,.4,0,.09),('impact-sounds','impactSoft_medium_000',1.2,.5,0,.09)],.075),
 'flak_trigger':([('impact-sounds','impactPlate_medium_000',1.6,.5,0,.15),('sci-fi-sounds','explosionCrunch_000',2,.35,0,.13)],.11),
 'mod_arc':([('sci-fi-sounds','forceField_000',2.1,.8,0,.11)],.08),
 'mod_pierce':([('rpg-audio','metalLatch',1.6,.6,0,.08),('sci-fi-sounds','laserSmall_000',1.4,.2,0,.09)],.075),
 'mod_explosive':([('sci-fi-sounds','explosionCrunch_000',1.3,.65,0,.19),('sci-fi-sounds','lowFrequency_explosion_000',1.5,.3,0,.24)],.09),
 'mod_corrosive':([('sci-fi-sounds','slime_000',1.7,.8,0,.14)],.075),
 'slime_pop_magma':([('sci-fi-sounds','slime_000',.65,.65,0,.45),('sci-fi-sounds','explosionCrunch_000',1.6,.22,.015,.2)],.105),
 'slime_pop_void':([('sci-fi-sounds','forceField_000',.65,.5,0,.38),('sci-fi-sounds','slime_000',1.3,.4,0,.25)],.10),
 'enemy_move_magma':([('sci-fi-sounds','slime_000',.8,.55,0,.24),('impact-sounds','footstep_snow_000',.9,.3,.02,.15)],.065),
 'enemy_move_void':([('sci-fi-sounds','forceField_000',1.3,.6,0,.15)],.065),
 'void_arrive':([('sci-fi-sounds','forceField_000',1.7,.5,0,.12),('impact-sounds','impactSoft_medium_000',1.4,.35,0,.08)],.055),
 'enemy_spawn':([('sci-fi-sounds','slime_000',1.2,.65,0,.21)],.07),
 'defense_place':([('rpg-audio','metalLatch',.9,.65,0,.14),('impact-sounds','impactSoft_medium_000',.8,.45,.015,.13)],.11),
 'defense_merge':([('rpg-audio','metalLatch',.9,.6,0,.15),('rpg-audio','metalClick',1.25,.35,.09,.08),('sci-fi-sounds','forceField_000',1.2,.18,.015,.2)],.12),
 'defense_sell':([('rpg-audio','metalLatch',1.3,.55,0,.13),('rpg-audio','handleSmallLeather',1.3,.25,.025,.14)],.10),
 'defense_destroy':([('impact-sounds','impactMetal_heavy_000',.8,.6,0,.25),('sci-fi-sounds','explosionCrunch_000',1.1,.3,0,.24)],.12),
 'error_deny':([('impact-sounds','impactSoft_medium_000',1,.7,0,.08),('rpg-audio','metalClick',.8,.35,.07,.07)],.11),
 'core_hit':([('sci-fi-sounds','lowFrequency_explosion_000',1.4,.55,0,.4),('impact-sounds','impactMetal_heavy_000',.7,.45,0,.23)],.17),
 'resource_hit':([('sci-fi-sounds','slime_000',1.6,.5,0,.1),('impact-sounds','impactSoft_medium_000',1.5,.35,0,.075)],.08),
 'resource_harvest':([('sci-fi-sounds','slime_000',1.35,.5,0,.24),('rpg-audio','metalClick',1.3,.22,.07,.075)],.11)}
ALIASES={'turret_fire':'turret_shot','bullet_hit':'bullet_hit','artillery_launch':'cannon_shot','artillery_impact':'bomb_explosion','pylon_beam':'pylon_laser','tesla_fire':'tesla_zap','slime_pop_acid':'acid_death','enemy_move_acid':'acid_movement','ui_click':'ui_click'}
SINGLE={'ui_click','defense_place','defense_merge','defense_sell','defense_destroy','error_deny','core_hit','resource_harvest'}


def policy(key):
 group='Weapons';gain=0.;priority=4;cooldown=.055;voices=3
 if key in ['bullet_hit','flak_land','flak_trigger','artillery_impact','resource_hit']:
  group='Impacts';gain=-3.;priority=3;cooldown=.08;voices=2
 if key.startswith('slime_pop') or key=='enemy_spawn':
  group='Enemies';gain=-3.;priority=2;cooldown=.10;voices=2
 if key.startswith('enemy_move') or key=='void_arrive':
  group='Movement';gain=-10.;priority=0;cooldown=.25;voices=1
 if key.startswith('mod_'):gain=-9.;priority=1;cooldown=.1;voices=2
 if key in ['ui_click','defense_place','defense_merge','defense_sell','error_deny']:
  group='UI';gain=-2.;priority=6;cooldown=.06;voices=3
 if key in ['core_hit','defense_destroy','resource_harvest']:
  group='Actions';gain=-1.;priority=5;cooldown=.14;voices=2
 if key=='core_hit':priority=7;gain=0.
 if key in ['artillery_launch','artillery_impact']:voices=2;cooldown=.12
 if key=='turret_fire':voices=4
 return dict(group=group,gain_db=gain,priority=priority,cooldown=cooldown,voices=voices)


def render(key,variant):
 base_key=ALIASES.get(key,key)
 if key in EXTRA:palette.LAYERS[base_key],palette.TARGETS[base_key]=EXTRA[key]
 original=copy.deepcopy(palette.LAYERS[base_key])
 if variant:
  rng=np.random.default_rng(911+variant*173+sum(map(ord,key)))
  layers=[]
  for pack,name,rate,gain,at,duration in original:
   if name=='explosionCrunch_000' and variant==2:name='explosionCrunch_001'
   layers.append((pack,name,rate*rng.uniform(.95,1.05),gain*rng.uniform(.84,1.16),max(0,at+rng.uniform(-.003,.003)),duration*rng.uniform(.93,1.06)))
  palette.LAYERS[base_key]=layers
 try:return palette.make(base_key,'A')
 finally:palette.LAYERS[base_key]=original


def main():
 OUT.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)
 protected=[p for p in (OUT.parent/'music').glob('*') if p.is_file()]+list(OUT.glob('sfx_wave_*.wav'))
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
 registry={};entries=[];first={}
 for key in list(ALIASES)+list(EXTRA):
  count=1 if key in SINGLE else 4
  registry[key]=dict(file=f'sfx_{key}.wav',variants=count,**policy(key))
  for v in range(count):
   x=render(key,v);name='sfx_'+key+('' if v==0 else f'_{v+1}')+'.wav'
   sf.write(OUT/name,x,SR,subtype='PCM_16')
   entries.append(dict(file=name,event=key,variant=v,seconds=len(x)/SR,peak=float(abs(x).max())))
   if v==0:first[key]=x
 (OUT/'events.json').write_text(json.dumps(registry,indent=2))
 (OUT/'sound_events.gd').write_text('extends RefCounted\n# Generated by compose_sfx_library.py; keep in sync via the generator.\nconst EVENTS = '+json.dumps(registry,indent=2)+'\n')
 order=['turret_fire','bullet_hit','artillery_launch','artillery_impact','pylon_beam','tesla_fire','flak_fire','flak_land','flak_trigger','slime_pop_acid','slime_pop_magma','slime_pop_void','enemy_move_acid','enemy_move_magma','enemy_move_void','ui_click','defense_place','defense_merge','defense_sell','error_deny','resource_harvest','core_hit']
 preview=np.zeros((round(len(order)*1.8*SR),2))
 for i,key in enumerate(order):add(preview,first[key],i*1.8,10**(registry[key]['gain_db']/20))
 write_ogg(DOC/'selected_A_full_preview.ogg',preview)
 (DOC/'manifest.json').write_text(json.dumps(dict(palette='A',preview_order=order,spacing_seconds=1.8,assets=entries,source_manifest='python/assets/audio_sources/kenney/sources.json',movement_default=False),indent=2))
 assert before=={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
 print(f'Installed A palette: {len(registry)} events / {len(entries)} WAVs; music and wave cues preserved')


if __name__=='__main__':main()
