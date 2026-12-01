"""Project-local Surge XT instrument hosting through Pedalboard."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import shutil
import threading
import time
import mido
import numpy as np
import pedalboard._pedalboard as wrapper
from pedalboard import VST3Plugin

ROOT=Path(__file__).resolve().parents[1]
SURGE=ROOT/'temp/audio/surge_xt/Surge Synth Team'
PLUGIN=SURGE/'Surge XT.vst3/Contents/x86_64-win/Surge XT.vst3'
FACTORY=SURGE/'SurgeXTData/patches_factory'
PATCHES={
 'lead': 'Leads/Classic Lead 1.fxp',
 'organ': 'Leads/Organ Donor.fxp',
 'pad': 'Pads/Winter Warmer.fxp',
 'space': 'Pads/Computers In Space.fxp',
 'bass': 'Basses/Mellow.fxp',
 'kick': 'Percussion/Kick 909ish.fxp',
 'snare': 'Percussion/Snare Tight.fxp',
 'tom': 'Percussion/Synth Tom 1.fxp',
 'distant': 'Leads/In The Distance.fxp',
 'game_on_3': 'Sequences/Game On 3.fxp',
 'reset_lead': 'Templates/Init Modern.fxp',
 'reset_pad': 'Pads/Pad 1.fxp',
 'reset_bass': 'Basses/Plain.fxp',
}
LOCK=threading.Lock()


def prepare_bank():
    bank=SURGE/'SurgeXTUserData/Patches/MIDI Programs'
    bank.mkdir(parents=True,exist_ok=True)
    for filename in ['00_lead.fxp','01_organ.fxp','02_pad.fxp']:
        # Only the three startup-probe files created by this task.
        p=bank/filename
        if p.exists():p.unlink()
    for index,(name,path) in enumerate(PATCHES.items()):
        shutil.copy2(FACTORY/path,bank/f'{index:02d}_hexsporia_{name}.fxp')
    return {name:i for i,name in enumerate(PATCHES)}


@contextmanager
def fast_initialization():
    # Pedalboard 0.9.26 eagerly probes 1000 values for every Surge parameter.
    # We load native presets and address raw parameters, so skip that discovery.
    # Scope the compatibility shim to construction and restore it immediately.
    with LOCK:
        old=wrapper._PythonExternalPluginMixin.__set_initial_parameter_values__
        wrapper._PythonExternalPluginMixin.__set_initial_parameter_values__=lambda self,values:None
        try:yield
        finally:wrapper._PythonExternalPluginMixin.__set_initial_parameter_values__=old


def instrument(role,sr=44100):
    programs=prepare_bank()
    with fast_initialization():p=VST3Plugin(str(PLUGIN))
    # MIDI program loading uses a background worker. Let the patch finish loading
    # before any composition notes arrive, then keep the instance alive.
    p([mido.Message('program_change',program=programs[role])],duration=.2,sample_rate=sr,reset=True)
    time.sleep(.2)
    p([],duration=.2,sample_rate=sr,reset=False)
    expected=f'<meta name="{programs[role]:02d}_hexsporia_{role}"'.encode()
    for _ in range(20):
        if expected in p.preset_data:return p
        time.sleep(.05)
        p([],duration=.05,sample_rate=sr,reset=False)
    raise RuntimeError(f'Surge did not finish loading the requested patch: {role}')


def render(role,events,seconds,sr=44100,configure=None):
    """Events are read from skill-generated MIDI, in seconds; never write MIDI."""
    p=instrument(role,sr)
    if configure is not None:configure(p)
    messages=[]
    for at,duration,note,velocity in events:
        messages += [mido.Message('note_on',note=int(note),velocity=int(velocity),time=float(at)),
                     mido.Message('note_off',note=int(note),velocity=0,time=float(at+duration))]
    messages.sort(key=lambda m:(m.time,m.type=='note_on'))
    audio=p(messages,duration=seconds,sample_rate=sr,num_channels=2,buffer_size=512,reset=False)
    assert np.isfinite(audio).all() and np.max(np.abs(audio))>1e-6,f'Silent/invalid Surge patch: {role}'
    return audio.T.copy()


def patch_metadata():
    return {name:dict(file=path,sha256=hashlib.sha256((FACTORY/path).read_bytes()).hexdigest()) for name,path in PATCHES.items()}
