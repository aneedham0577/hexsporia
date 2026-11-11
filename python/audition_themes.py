"""Three independent synth-first theme auditions; does not change game assets.

The bundled skill writes every MIDI file. An original subtractive-synth renderer
voices that MIDI with detuned oscillators, moving filters and saturation. Theme 2
also auditions the downloaded OpenSoundFont FM bank through the skill's renderer.
"""
import hashlib
import json
import sys
from pathlib import Path
import mido
import numpy as np
import soundfile as sf
from scipy import signal
from audio_palette import SR, add, tone, noise, write_ogg

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "external/midi-agent-skill"
sys.path.insert(0, str(SKILL))
from skills.generate_midi import generate_midi_from_dict
from skills.convert_to_wav import convert_to_wav, ConvertOptions

OUT = ROOT / "docs/audio/auditions"
CACHE = ROOT / "temp/audio/auditions"
FM_FONT = ROOT / "temp/audio/soundfonts/OpenSoundFont_FM.sf2"

# Each bar is four beats; the melodies intentionally use different rhythmic cells.
IDEAS = [
    dict(name="01_mycelium_reactor", bpm=104, lead="analog", bass="round",
         chords=[("D1","A1",["A2","D3","F3"]),
                 ("Bb1","F2",["Bb2","D3","F3"]),
                 ("G1","D2",["Bb2","D3","G3"]),
                 ("C2","G2",["G2","C3","E3"])],
         melody=[
             [("A3","d4"),("D4","8"),("F4","4"),("D4","4")],
             [("C4","4"),("A3","4"),("D4","2")],
             [("F4","d4"),("D4","8"),("Bb3","4"),("A3","4")],
             [("D4","4"),("F4","4"),("Bb3","2")],
             [("D4","d4"),("G4","8"),("F4","4"),("D4","4")],
             [("Bb3","4"),("A3","4"),("G3","2")],
             [("G3","4"),("C4","8"),("E4","8"),("G4","4"),("E4","4")],
             [("D4","d4"),("C4","8"),("A3","4"),("G3","4")],
         ]),
    dict(name="02_neon_caverns", bpm=112, lead="pulse", bass="rubber",
         chords=[("E1","B1",["G2","B2","E3"]),
                 ("C2","G2",["G2","C3","E3"]),
                 ("G1","D2",["G2","B2","D3"]),
                 ("D2","A2",["A2","D3","F#3"])],
         melody=[
             [("B3","8"),("E4","8"),("G4","4"),("E4","d4"),("B3","8")],
             [("G4","4"),("E4","4"),("B3","4"),("G3","4")],
             [("G3","8"),("C4","8"),("E4","4"),("G4","d4"),("E4","8")],
             [("D4","4"),("C4","4"),("G3","2")],
             [("D4","8"),("G4","8"),("B4","4"),("G4","d4"),("D4","8")],
             [("B3","4"),("D4","4"),("G4","2")],
             [("A3","8"),("D4","8"),("F#4","4"),("A4","d4"),("F#4","8")],
             [("E4","4"),("D4","4"),("A3","4"),("B3","4")],
         ]),
    dict(name="03_basalt_engine", bpm=126, lead="grit", bass="reese",
         chords=[("D1","A1",["A2","D3","F3"]),
                 ("D1","A1",["A2","D3","F3"]),
                 ("Bb1","F2",["Bb2","D3","F3"]),
                 ("C2","G2",["G2","C3","E3"])],
         melody=[
             [("D3","8"),("D3","8"),("A3","4"),("C4","4"),("D4","4")],
             [("F4","d4"),("D4","8"),("A3","2")],
             [("D4","8"),("C4","8"),("A3","4"),("F3","4"),("D3","4")],
             [("A3","d4"),("C4","8"),("D4","2")],
             [("F3","8"),("Bb3","8"),("D4","4"),("F4","4"),("D4","4")],
             [("Bb3","d4"),("A3","8"),("F3","2")],
             [("G3","8"),("C4","8"),("E4","4"),("G4","4"),("E4","4")],
             [("D4","4"),("C4","4"),("G3","4"),("A3","4")],
         ]),
]


def make_midi(name, sequence, bpm):
    score = {"title": "audition_"+name, "bpm": bpm,
             "tracks": [{"instrument": "lead-2-sawtooth",
                         "notes": [{"pitch":p,"duration":d} for p,d in sequence]}]}
    (CACHE/f"{name}.json").write_text(json.dumps(score,indent=2),encoding="utf-8")
    path = Path(generate_midi_from_dict(score))
    destination = CACHE/path.name
    path.replace(destination)
    return destination


def events(path):
    """Read the supplied generator's note times; no custom MIDI writing."""
    active = {}
    seconds = 0.0
    result = []
    for message in mido.MidiFile(path):
        seconds += message.time
        if message.type == "note_on" and message.velocity:
            active[(message.channel,message.note)] = seconds
        elif message.type in ("note_off","note_on"):
            key = (message.channel,message.note)
            if key in active:
                start = active.pop(key)
                result.append((start,seconds-start,message.note))
    return result


def lowpass(wave, frequency):
    return signal.sosfilt(signal.butter(3,frequency,fs=SR,output="sos"),wave,axis=0)


def oscillator(frequency, t, kind, detune=0):
    frequency *= 2**(detune/1200)
    phase = 2*np.pi*frequency*t
    if kind in ("gentle_triangle","wavetable","string_osc"):
        triangle=np.zeros(len(t))
        soft_saw=np.zeros(len(t))
        for harmonic in range(1,min(24,int(16000/frequency))+1):
            soft_saw+=(-1)**(harmonic+1)*np.sin(harmonic*phase)/harmonic**1.4
            if harmonic%2:
                triangle+=(-1)**((harmonic-1)//2)*np.sin(harmonic*phase)/harmonic**2
        triangle*=8/np.pi**2
        if kind=="gentle_triangle":
            return np.tanh((triangle*.88+soft_saw*.12)*1.15)*.75
        if kind=="string_osc":
            return triangle*.30+soft_saw*.70
        rounded=np.sin(phase)+.22*np.sin(2*phase)+.12*np.sin(3*phase)+.06*np.sin(5*phase)
        morph=.5+.5*np.sin(2*np.pi*.32*t)
        return ((triangle*(1-morph)+rounded*morph)*.8+soft_saw*.2)*.7
    if kind == "round":
        return np.sin(phase)+.24*np.sin(2*phase)+.12*np.sin(3*phase)
    if kind == "triangle_edge":
        triangle = np.zeros(len(t))
        saw = np.zeros(len(t))
        for harmonic in range(1,min(24,int(16000/frequency))+1):
            saw += (-1)**(harmonic+1)*np.sin(harmonic*phase)/harmonic
            if harmonic%2:
                triangle += (-1)**((harmonic-1)//2)*np.sin(harmonic*phase)/harmonic**2
        return .82*(8/np.pi**2)*triangle+.18*saw*.65
    if kind in ("silk", "hollow", "rasp"):
        # Odd-weighted, rounded waves avoid the saw's brass-like spectral shape.
        wave = np.sin(phase)+.23*np.sin(3*phase)+.10*np.sin(5*phase)+.045*np.sin(7*phase)
        if kind == "silk":
            wave += .075*np.sin(2*phase)
        elif kind == "hollow":
            wave += .10*np.sin(phase+.8*np.sin(2*phase))
        else:
            wave = np.tanh(wave*1.6)+.08*np.sin(4*phase)
        return wave*.7
    # Additive band-limited saw/pulse: retain harmonics, avoid a sine/flute timbre.
    wave = np.zeros(len(t))
    for harmonic in range(1,min(24,int(16000/frequency))+1):
        amplitude = (np.sin(np.pi*harmonic*.32)/harmonic if kind=="pulse" else (-1)**(harmonic+1)/harmonic)
        wave += amplitude*np.sin(harmonic*phase)
    return wave*.65


def synth_note(note, duration, kind, gate=1.0):
    pad = kind == "pad"
    bass = kind in ("round","rubber","reese")
    sustained=kind in ("sustained_saw","gentle_triangle","wavetable","synth_strings")
    release = .7 if pad else (.1 if bass else (.18 if kind=="motif_triangle" else (.65 if sustained else .24)))
    hold = duration*gate
    t = np.arange(round((hold+release)*SR))/SR
    frequency = 440*2**((note-69)/12)
    stereo = np.zeros((len(t),2))
    if pad:
        for pan,cents in [(-.7,-9),(.0,0),(.7,9)]:
            wave = oscillator(frequency,t,"analog",cents)
            add(stereo,wave,0,.38,pan)
        dark = lowpass(stereo,650)
        bright = lowpass(stereo,2100)
        motion = (.5+.5*np.sin(2*np.pi*.13*t))[:,None]
        stereo = dark*(1-motion*.55)+bright*motion*.55
        # A soft distorted midrange layer under a cleaner pad preserves pitch.
        stereo = .6*stereo+.4*lowpass(np.tanh(stereo*2.8),1800)
        attack = .4
    elif bass:
        if kind == "reese":
            for pan,cents in [(-.3,-11),(.3,11)]:
                add(stereo,oscillator(frequency,t,"analog",cents),0,.44,pan)
            stereo = lowpass(np.tanh(stereo*3.4),1250)
        else:
            add(stereo,oscillator(frequency,t,"round"),0,.9)
            if kind == "rubber":
                add(stereo,lowpass(oscillator(frequency,t,"analog"),800),0,.4)
        add(stereo,np.sin(2*np.pi*frequency*t),0,.5)
        stereo = lowpass(stereo,900 if kind=="reese" else 650)
        attack = .008
    else:
        wave_kind = kind if kind in ("pulse","silk","hollow","rasp","triangle_edge","gentle_triangle","wavetable") else "analog"
        if kind=="motif_triangle":
            wave_kind="gentle_triangle"
        oscillators=[(-.35,-5),(.35,5)]
        if kind=="synth_strings":
            wave_kind="string_osc"
            oscillators=[(-.6,-12),(-.3,-5),(0,0),(.3,5),(.6,12)]
        for pan,cents in oscillators:
            add(stereo,oscillator(frequency,t,wave_kind,cents),0,1.3/len(oscillators),pan)
        if kind == "grit":
            stereo = np.tanh(stereo*3.5)
        stereo = lowpass(stereo,2400 if kind=="pulse" else (1700 if kind in ("grit","rasp") else 2100))
        if kind in ("warm_saw","triangle_edge","sustained_saw","gentle_triangle","wavetable","synth_strings","motif_triangle"):
            stereo *= .45/max(float(np.sqrt(np.mean(stereo**2))),.001)
        attack = (.10 if kind=="synth_strings" else .06) if sustained else (.009 if kind in ("silk","hollow","rasp","warm_saw","triangle_edge") else (.014 if kind=="pulse" else .035))
        if kind=="motif_triangle":
            attack=.018
    envelope = np.minimum(t/attack,1)
    envelope *= np.exp(-np.maximum(t-hold,0)/(release/5))
    if not pad and not bass:
        if sustained:
            envelope *= .82+.18*np.exp(-t*3)
        else:
            envelope *= (.38+.62*np.exp(-t*10)) if kind in ("silk","hollow","rasp","warm_saw","triangle_edge") else (.65+.35*np.exp(-t*5))
    # A finite release prevents abrupt truncation of the sample buffer.
    envelope[-min(len(t),300):] *= np.linspace(1,0,min(len(t),300))
    return stereo*envelope[:,None]


def render_synth(name, sequence, bpm, kind, gate=1.0):
    path = make_midi(name,sequence,bpm)
    midi_events = events(path)
    length = max(start+duration for start,duration,_ in midi_events)
    output = np.zeros((round((length+1)*SR),2))
    for start,duration,note in midi_events:
        add(output,synth_note(note,duration,kind,gate),start)
    return output


def space(wave):
    result = wave.copy()
    for seconds,gain in [(.173,.19),(.311,.14),(.479,.1),(.731,.065)]:
        add(result,lowpass(wave[:,::-1],2500),seconds,gain)
    return result


def render_idea(index, idea):
    bpm = idea["bpm"]
    beat = 60/bpm
    duration = 64*beat+1.4
    mix = np.zeros((round(duration*SR),2))
    pad_mix = np.zeros_like(mix)
    voices = [[] for _ in idea["chords"][0][2]]
    bass = []
    pulse = []
    chord_bars = idea.get("chord_bars",2)
    for root,fifth,chord in idea["chords"]*2:
        for i in range(len(voices)):
            voices[i].append((chord[i],"1" if chord_bars==1 else "0.5"))
        if idea.get("motor_bass",False):
            bass += [(root,"8"),(root,"8"),(fifth,"8"),(root,"8"),(root,"8"),(root,"8"),(fifth,"8"),(root,"8")]*chord_bars
        elif index == 2:
            bass += [(root,"8"),(root,"8"),(root,"4"),(fifth,"8"),(root,"d4")]*chord_bars
        elif index == 1:
            bass += [(root,"d4"),(fifth,"8"),(root,"4"),(fifth,"4")]*chord_bars
        else:
            bass += [(root,"d2"),(fifth,"4")]*chord_bars
        pulse += [(chord[i],"8") for i in [0,2,1,2,0,1,2,1]]*chord_bars
    for voice,sequence in enumerate(voices):
        layer = render_synth(idea["name"]+f"_pad{voice}",sequence,bpm,"pad")
        add(pad_mix,layer,0,idea.get("pad_voice_gain",.23))
    pad_mix = space(pad_mix)
    drive = idea.get("pad_drive",4 if index==2 else 0)
    if drive:
        wet = idea.get("pad_wet",.25)
        pad_mix = (1-wet)*pad_mix+wet*lowpass(np.tanh(pad_mix*drive),1500)
    add(mix,pad_mix,0,1.0)
    bass_audio = render_synth(idea["name"]+"_bass",bass,bpm,idea["bass"],.7 if index==2 else .92)
    # Let the initial atmosphere establish the palette before bass and drums enter.
    fade = np.clip((np.arange(len(bass_audio))/SR-4*beat)/(4*beat),0,1)
    bass_audio *= fade[:,None]
    if idea.get("bass_drive",0):
        # Distort the midrange in parallel; keep the sub's definition.
        bass_audio = .65*bass_audio+.35*lowpass(np.tanh(bass_audio*idea["bass_drive"]),1800)
    add(mix,bass_audio,0,idea.get("bass_gain",.39 if index==2 else .34))
    pulse_audio = render_synth(idea["name"]+"_pulse",pulse,bpm,"pulse" if index==1 else "analog",.38)
    add(mix,space(pulse_audio),0,.035 if index!=1 else .055)
    melody = [note for bar in idea["melody"] for note in bar]
    lead = render_synth(idea["name"]+"_lead",melody,bpm,idea["lead"],idea.get("lead_gate",.8))
    lead = space(lead)
    # Tease the second half in bars 5–8 over its matching chords, then present
    # the complete eight-bar hook over the complete cycle in bars 9–16.
    teaser = [note for bar in idea["melody"][4:] for note in bar]
    early = render_synth(idea["name"]+"_teaser",teaser,bpm,idea["lead"],idea.get("lead_gate",.8))
    lead_boost = 10**(idea.get("lead_gain_db",0)/20)
    add(mix,space(early),16*beat,(.19 if index!=2 else .17)*lead_boost)
    add(mix,lead,32*beat,(.27 if index!=2 else .24)*lead_boost)
    if "harmony" in idea:
        harmony = [note for bar in idea["harmony"] for note in bar]
        backing = render_synth(idea["name"]+"_harmony",harmony,bpm,"triangle_edge",.9)
        add(mix,space(backing),32*beat,idea.get("harmony_gain",.22))
        answer = [note for bar in idea["harmony"][4:] for note in bar]
        answer_audio = render_synth(idea["name"]+"_harmony_teaser",answer,bpm,"triangle_edge",.9)
        add(mix,space(answer_audio),16*beat,.12)
    if index == 1:
        # Audition the newly downloaded bank as a sustained digital texture.
        score = {"title":"audition_fm_cavern_texture","bpm":bpm,"tracks":[
            {"instrument":"synth-strings-1","notes":[{"pitch":p,"duration":d} for p,d in voices[1]]}]}
        midi = Path(generate_midi_from_dict(score))
        wav = Path(convert_to_wav(str(midi),ConvertOptions(soundfont_path=str(FM_FONT),gain=.3,reverb=True,chorus=True)))
        fm,sr = sf.read(wav,always_2d=True)
        if sr != SR:
            raise ValueError("Unexpected FM render rate")
        fm = lowpass(fm,2000)
        fm /= max(np.max(np.abs(fm)),.001)
        add(mix,space(fm),0,.11)
        midi.replace(CACHE/midi.name)
        wav.replace(CACHE/wav.name)
    # Distinct drum arrangements: mechanical break, exploratory groove, heavy march.
    kick = tone(.36,155,44,14,.2)
    snare = noise(.23,230,800,7500,20)+tone(.23,190,160,22,.15)*.4
    hat = noise(.08,231,5500,12500,52)
    for bar in range(2,16):
        base = bar*4*beat
        full = bar>=8
        kicks = ([0,1.5,2.75] if index==0 else [0,2,2.5]) if index!=2 else [0,.75,1.5,2.5,3.25]
        groove = idea.get("groove","")
        if groove == "drive":
            kicks = [0,1,2,3] if full else [0,2,3.5]
        elif groove == "break":
            kicks = [0,.75,1.5,2.5,3.5]
        elif groove == "assault":
            kicks = [0,.5,1.5,2,2.75,3.5]
        for step in kicks:
            add(mix,kick,base+step*beat,.24 if index==2 else .19)
        for step in ([1,3] if groove else ([2] if index in (0,2) else [1,3])):
            add(mix,snare,base+step*beat,.15 if full else .09,.1)
        hat_steps = 16 if groove == "assault" and full else (8 if full else 4)
        for step in range(hat_steps):
            spacing = 4/hat_steps
            add(mix,hat,base+step*spacing*beat,.018 if step%2 else .032,-.35)
        if bar in (7,15):
            for step in range(4):
                add(mix,snare,base+(3+step*.25)*beat,.03+step*.018,step*.12-.2)
    # Soft master saturation glues the synthesized layers together.
    mix = np.tanh(mix*.9)
    # Comparable average loudness across ideas; retain headroom instead of clipping.
    rms = np.sqrt(np.mean(mix**2))
    mix *= .145/max(rms,.001)
    peak = np.max(np.abs(mix))
    if peak > .88:
        mix *= .88/peak
    intro = np.minimum(np.arange(len(mix))/SR/.6,1)
    outro = np.minimum(np.arange(len(mix))[::-1]/SR/1.2,1)
    mix *= (intro*outro)[:,None]
    write_ogg(OUT/(idea["name"]+".ogg"),mix)
    sf.write(OUT/(idea["name"]+".wav"),mix,SR,subtype="PCM_16")
    metadata = {"name":idea["name"],"bpm":bpm,"seconds":len(mix)/SR,
                "peak":float(np.max(np.abs(mix))),"rms":float(np.sqrt(np.mean(mix**2))),
                "render":"original subtractive synthesis + OpenSoundFont FM texture" if index==1 else "original subtractive synthesis"}
    (OUT/(idea["name"]+".json")).write_text(json.dumps(metadata,indent=2))
    print(f"Exported {idea['name']}: {metadata['seconds']:.1f}s, peak {metadata['peak']:.3f}, RMS {metadata['rms']:.3f}",flush=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    game = ROOT/"godot/assets/audio/music"
    before = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in game.glob("*") if p.suffix in (".wav",".ogg")}
    for index,idea in enumerate(IDEAS):
        render_idea(index,idea)
    after = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in game.glob("*") if p.suffix in (".wav",".ogg")}
    assert before == after,"Auditions must not alter installed game music"
    print("PASS: installed game music unchanged")


if __name__ == "__main__":
    main()
