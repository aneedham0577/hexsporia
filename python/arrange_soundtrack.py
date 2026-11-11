"""Compose through midi-agent-skill, then arrange rendered stems in audio.

The skill's unmodified generator handles all MIDI writing. Its simple sequential
format is used per voice; rests, dynamics, percussion and song form are mixed
after rendering. JSON scores and MIDI stems are retained in temp/audio.
"""
import json
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
from audio_palette import SR, tone, noise, add, finish, write_ogg

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "external/midi-agent-skill"
sys.path.insert(0, str(SKILL))
from skills.generate_midi import generate_midi_from_dict, parse_duration
from skills.convert_to_wav import convert_to_wav, ConvertOptions

OUT = ROOT / "godot/assets/audio/music"
CACHE = ROOT / "temp/audio"
PREVIEWS = ROOT / "docs/audio"


PALETTES = [
    ("factory_afterglow", 96, "lead-8-bass-lead", "pad-2-warm", "pad-2-warm"),
    ("spore_circuit", 92, "lead-8-bass-lead", "pad-2-warm", "pad-2-warm"),
    ("siege_engine", 100, "lead-8-bass-lead", "pad-2-warm", "pad-2-warm"),
]
COMBAT_BPMS = [128, 124, 132]
# Low-register minor/modal theme: no raised leading tone or bright major fanfare.
THEME = [
    [("G3","8"),("C4","d4"),("Eb4","8"),("G4","d4")],
    [("Eb4","4"),("D4","8"),("C4","8"),("G3","2")],
    [("F3","8"),("Bb3","d4"),("D4","4"),("F4","4")],
    [("Eb4","d4"),("D4","8"),("Bb3","2")],
    [("Eb3","8"),("Ab3","d4"),("C4","8"),("Eb4","d4")],
    [("D4","4"),("C4","8"),("Bb3","8"),("Ab3","2")],
    [("F3","8"),("Ab3","d4"),("C4","4"),("F4","4")],
    [("Eb4","d4"),("C4","8"),("Ab3","4"),("G3","4")],
]
BRIDGE = [
    [("Ab3","4"),("C4","4"),("Eb4","2")],
    [("C4","4"),("Bb3","4"),("Ab3","2")],
    [("G3","d4"),("Bb3","8"),("Eb4","2")],
    [("D4","4"),("Bb3","4"),("G3","2")],
    [("Ab3","4"),("C4","4"),("F4","2")],
    [("Eb4","d4"),("C4","8"),("Ab3","2")],
    [("Bb3","4"),("C4","4"),("F3","2")],
    [("D4","4"),("C4","4"),("Bb3","2")],
]
HARMONY = [
    ("C2","G2",["G3","C4","Eb4"]),
    ("Bb1","F2",["F3","Bb3","D4"]),
    ("Ab1","Eb2",["Ab3","C4","Eb4"]),
    ("F1","C2",["Ab3","C4","F4"]),
]
BRIDGE_HARMONY = [
    ("Ab1","Eb2",["Ab3","C4","Eb4"]),
    ("Eb2","Bb2",["G3","Bb3","Eb4"]),
    ("F1","C2",["Ab3","C4","F4"]),
    ("Bb1","F2",["F3","Bb3","C4"]),
]

# Combat has its own repeated rhythmic hook, contour and harmonic journey.
COMBAT_THEME = [
    [("G3","8"),("G3","8"),("Eb4","d4"),("D4","8"),("C4","4")],
    [("G3","8"),("C4","8"),("G4","4"),("Eb4","4"),("C4","4")],
    [("C4","8"),("Eb4","8"),("Ab4","d4"),("G4","8"),("Eb4","4")],
    [("C4","4"),("Eb4","8"),("C4","8"),("Ab3","2")],
    [("Bb3","8"),("Bb3","8"),("G4","d4"),("F4","8"),("Eb4","4")],
    [("G3","4"),("Bb3","4"),("Eb4","4"),("G4","4")],
    [("F4","8"),("D4","8"),("Bb3","d4"),("C4","8"),("D4","4")],
    [("F4","4"),("D4","4"),("Bb3","4"),("G3","4")],
]
COMBAT_BRIDGE = [
    [("C4","d4"),("Ab3","8"),("F3","4"),("Ab3","4")],
    [("C4","4"),("F4","4"),("C4","2")],
    [("Eb4","d4"),("C4","8"),("Ab3","4"),("C4","4")],
    [("Eb4","4"),("Ab4","4"),("Eb4","2")],
    [("G4","d4"),("Eb4","8"),("C4","4"),("G3","4")],
    [("C4","4"),("Eb4","4"),("G4","2")],
    [("F4","4"),("C4","4"),("Bb3","2")],
    [("D4","4"),("F4","4"),("G3","4"),("C4","4")],
]
COMBAT_HARMONY = [HARMONY[0], HARMONY[2], BRIDGE_HARMONY[1], HARMONY[1]]
COMBAT_BRIDGE_HARMONY = [HARMONY[3], HARMONY[2], HARMONY[0], BRIDGE_HARMONY[3]]


def notes(sequence):
    return [{"pitch": p, "duration": d} for p, d in sequence]


def stem(title, instrument, sequence, bpm):
    """Use the provided generator and renderer, without a custom MIDI writer."""
    score = {"title": title, "bpm": bpm, "tracks": [{"instrument": instrument, "notes": notes(sequence)}]}
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"{title}.json").write_text(json.dumps(score, indent=2), encoding="utf-8")
    midi = Path(generate_midi_from_dict(score))
    wav = Path(convert_to_wav(str(midi), ConvertOptions(gain=.4, reverb=False, chorus=False)))
    data, sr = sf.read(wav, always_2d=True)
    if sr != SR:
        raise ValueError(f"Unexpected sample rate {sr}")
    midi.replace(CACHE / midi.name)
    wav.replace(CACHE / wav.name)
    peak = np.max(np.abs(data))
    return data / max(peak, .001)


def put_gated(mix, source, start, sequence, bpm, gain, gate=.85, attack=.009):
    """Shape rendered note envelopes; the MIDI tool has no rest/velocity fields."""
    beat = 60 / bpm
    cursor = 0
    shaped = np.zeros_like(source)
    for pitch, duration in sequence:
        seconds = parse_duration(duration) * beat
        a = round(cursor * SR)
        b = min(len(source), round((cursor + seconds*gate)*SR))
        if b > a:
            segment = source[a:b].copy()
            n = min(round(attack*SR), len(segment)//2)
            if n:
                segment[:n] *= np.linspace(0,1,n)[:,None]
                segment[-n:] *= np.linspace(1,0,n)[:,None]
            shaped[a:b] = segment
        cursor += seconds
    add(mix, shaped, start, gain)


def drums(mix, bpm, combat, variant):
    beat = 60/bpm
    kick = tone(.24, 130, 48, 20, .15)
    snare = noise(.18, 801, 1000, 10000, 26) + tone(.18, 185, decay=30)*.3
    hat = noise(.065, 802, 6500, 15000, 70)
    for bar in range(32):
        section = bar//8
        base = bar*4*beat
        sparse = section == 2 or (not combat and section == 0)
        for step in ([0,2] if sparse else [0,1,2,3]):
            add(mix, kick, base+step*beat, .24 if combat else .065)
        for step in ([2] if sparse else [1,3]):
            add(mix, snare, base+step*beat, .14 if combat else .018, .08)
        for step in range(8 if combat else 4):
            spacing = .5 if combat else 1.0
            add(mix, hat, base+step*spacing*beat, (.028 if step%2 else .04) if combat else .009, -.3)
        if combat and bar%8 == 7:
            for i in range(4):
                add(mix, snare, base+(3+i*.25)*beat, .035+i*.018, (i-2)*.15)


def compose(variant, combat=False):
    name, bpm, lead, pluck, pad = PALETTES[variant]
    if combat:
        bpm = COMBAT_BPMS[variant]
    phase = "wave_combat" if combat else "build_phase"
    title = f"{phase}_{name}"
    beat = 60/bpm
    total = round(128*beat*SR)
    mix = np.zeros((total,2))
    melody = [n for bar in (COMBAT_THEME if combat else THEME) for n in bar]
    bridge = [n for bar in (COMBAT_BRIDGE if combat else BRIDGE) for n in bar]
    lead_audio = stem(f"{title}_theme", lead, melody, bpm)
    bridge_audio = stem(f"{title}_bridge", lead, bridge, bpm)
    # A low-register bass/lead patch retains synth harmonics without whistle-like highs.
    lowpass = signal.butter(3,[1500,1250,1700][variant],fs=SR,output="sos")
    lead_audio = signal.sosfilt(lowpass,np.tanh(lead_audio*1.4),axis=0)
    bridge_audio = signal.sosfilt(lowpass,np.tanh(bridge_audio*1.4),axis=0)
    # Four phrases: statement, answer with counterline, contrasting bridge, return.
    for phrase in range(4):
        seq, audio = (bridge, bridge_audio) if phrase == 2 else (melody, lead_audio)
        gain = [.11,.14,.10,.15][phrase] if not combat else [.20,.24,.16,.25][phrase]
        put_gated(mix, audio, phrase*32*beat, seq, bpm, gain, .93, .055)
        # A quiet delay adds space without a constant wash of reverb.
        put_gated(mix, audio[:,::-1], phrase*32*beat+.75*beat, seq, bpm, gain*.22, .93,.055)
    harmony = COMBAT_HARMONY if combat else HARMONY
    bridge_harmony = COMBAT_BRIDGE_HARMONY if combat else BRIDGE_HARMONY
    for bridge_section, chords in [(False,harmony),(True,bridge_harmony)]:
        tag = "bridge" if bridge_section else "main"
        bass, arp = [], []
        voices = [[],[],[]]
        counter = []
        for root, fifth, upper in chords:
            bass += ([(root,"8"),(root,"8"),(fifth,"4"),(root,"d4"),(fifth,"8")]*2 if combat else [(root,"1")]*2)
            arp += [(upper[i], "4") for i in [0,2,1,2]]*2
            if bridge_section and root == "Bb1":
                arp[-4:] = [("D4" if pitch == "C4" else pitch, duration) for pitch,duration in arp[-4:]]
            for i in range(3):
                # Eight beats per chord; only the final suspension moves mid-chord.
                if bridge_section and root == "Bb1" and i == 2:
                    voices[i] += [("C4","1"),("D4","1")]
                else:
                    voices[i] += [(upper[i],"0.5")]
            # A quiet pad response supports the theme rather than adding a second lead.
            counter += [(upper[2],"2"),(upper[1],"2")]*2
        bass_audio = stem(f"{title}_{tag}_bass", "synth-bass-2", bass,bpm)
        bass_audio = signal.sosfilt(signal.butter(3,350,fs=SR,output="sos"),bass_audio,axis=0)
        arp_audio = stem(f"{title}_{tag}_pluck",pluck,arp,bpm)
        arp_audio = signal.sosfilt(signal.butter(3,1100,fs=SR,output="sos"),arp_audio,axis=0)
        counter_audio = stem(f"{title}_{tag}_counter","pad-2-warm",counter,bpm)
        pad_audio = sum(stem(f"{title}_{tag}_pad{i}",pad,v,bpm) for i,v in enumerate(voices))/3
        # Keep pads warm and distant; lead and weapon attacks occupy the foreground.
        pad_audio = signal.sosfilt(signal.butter(2,2400,fs=SR,output="sos"),pad_audio,axis=0)
        for phrase in ([2] if bridge_section else [0,1,3]):
            start = phrase*32*beat
            put_gated(mix,bass_audio,start,bass,bpm,.40 if combat else .36,.86 if combat else 1.0,.015)
            put_gated(mix,arp_audio,start,arp,bpm,.075 if combat else .025,.85,.045)
            # Pads sustain across bars with slow envelopes instead of per-note chops.
            add(mix,finish(pad_audio[:round(32*beat*SR)],.8,.22),start,.26 if combat else .36)
            if phrase in [1,3]:
                put_gated(mix,counter_audio,start,counter,bpm,.045,.95,.08)
    drums(mix,bpm,combat,variant)
    # Subtle phrase-level breathing leaves space for repeated game events.
    mix = np.tanh(mix*1.1)
    mix = finish(mix,.68,.012)
    OUT.mkdir(parents=True,exist_ok=True)
    suffix = "" if variant==0 else f"_{variant+1}"
    path = OUT / f"bgm_{phase}_loop{suffix}.ogg"
    write_ogg(path,mix)
    # A genuinely shorter opening; the manager continues to the corresponding loop.
    intro = finish(mix[:round(16*beat*SR)],.62,.035)
    write_ogg(OUT/f"bgm_{phase}_intro{suffix}.ogg",intro)
    PREVIEWS.mkdir(parents=True,exist_ok=True)
    preview_name = f"{name}_combat" if combat else name
    write_ogg(PREVIEWS/f"{preview_name}.ogg",finish(mix[:round(32*beat*SR)],.68,.035))
    print(f"Exported {path.name}: {128*beat:.2f}s",flush=True)


def ambient_and_defeat(target):
    from ambient_audio import compose_defeat, render_ambient_drone
    OUT.mkdir(parents=True,exist_ok=True)
    # Existing ambience and defeat assets remain untouched during a score rebuild.
    if target == "defeat":
        compose_defeat()
    if target == "ambient":
        render_ambient_drone()


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target",choices=["all","build","combat","defeat","ambient"],default="all")
    parser.add_argument("--variation",type=int,choices=[1,2,3],default=None)
    args = parser.parse_args()
    for variant in ([args.variation-1] if args.variation else range(3)):
        if args.target in ("all","build"):
            compose(variant,False)
        if args.target in ("all","combat"):
            compose(variant,True)
    ambient_and_defeat(args.target)


if __name__ == "__main__":
    main()
