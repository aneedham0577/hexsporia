"""Second-round synth auditions, developing Mycelium Reactor + Basalt Engine."""
from copy import deepcopy
import hashlib
import numpy as np
import soundfile as sf
from pathlib import Path
import audition_themes as synth

OUT = synth.OUT / "round2"


def variations():
    drive = deepcopy(synth.IDEAS[0])
    drive.update(name="04_reactor_drive",bpm=118,lead="silk",bass="reese",
                 groove="drive",motor_bass=True,pad_drive=5,pad_wet=.38,
                 bass_drive=3.2,bass_gain=.40,lead_gate=.72,lead_gain_db=9.0)
    fracture = deepcopy(synth.IDEAS[0])
    fracture.update(name="05_sporebreaker",bpm=126,lead="hollow",bass="reese",
                    groove="break",motor_bass=True,pad_drive=6,pad_wet=.44,
                    bass_drive=4.0,bass_gain=.42,lead_gate=.65)
    fracture["chords"] = [synth.IDEAS[0]["chords"][i] for i in [0,2,1,3]]
    fracture["melody"] = [
        [("A3","8"),("D4","8"),("F4","d4"),("D4","8"),("C4","4")],
        [("D4","4"),("A3","8"),("C4","8"),("F4","4"),("D4","4")],
        [("G3","8"),("Bb3","8"),("D4","d4"),("F4","8"),("G4","4")],
        [("F4","4"),("D4","4"),("Bb3","4"),("G3","4")],
        [("Bb3","8"),("D4","8"),("F4","d4"),("D4","8"),("Bb3","4")],
        [("F4","4"),("D4","8"),("Bb3","8"),("A3","4"),("F3","4")],
        [("G3","8"),("C4","8"),("E4","d4"),("G4","8"),("E4","4")],
        [("D4","4"),("C4","4"),("G3","8"),("A3","8"),("D4","4")],
    ]
    overdrive = deepcopy(synth.IDEAS[2])
    overdrive.update(name="06_basalt_overdrive",bpm=136,lead="rasp",bass="reese",
                     groove="assault",motor_bass=False,pad_drive=7,pad_wet=.50,
                     bass_drive=5.0,bass_gain=.44,lead_gate=.70)
    return [(0,drive),(0,fracture),(2,overdrive)]


def snapshot():
    paths = list((synth.ROOT/"godot/assets/audio/music").glob("*"))
    paths += list((synth.ROOT/"docs/audio/auditions").glob("*"))
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.suffix in (".ogg",".wav")}


def reactor_signal():
    style, idea = variations()[0]
    idea["name"] = "07_reactor_signal"
    # One repeated rhythmic cell, a restrained third, then a descending answer.
    # The same hook over Dm and Bb establishes identity; Gm lifts the final note.
    idea["melody"] = [
        [("D4","4"),("D4","8"),("F4","8"),("D4","2")],
        [("C4","d2"),("A3","4")],
        [("D4","4"),("D4","8"),("F4","8"),("D4","2")],
        [("C4","2"),("Bb3","4"),("A3","4")],
        [("D4","4"),("D4","8"),("F4","8"),("G4","2")],
        [("F4","2"),("D4","4"),("Bb3","4")],
        [("E4","4"),("E4","8"),("G4","8"),("E4","2")],
        [("D4","2"),("C4","4"),("A3","4")],
    ]
    return style,idea


def lead_comparison():
    style,idea = reactor_signal()
    saw = deepcopy(idea)
    saw.update(name="08_reactor_signal_saw",lead="warm_saw")
    triangle = deepcopy(idea)
    triangle.update(name="09_reactor_signal_triangle",lead="triangle_edge")
    return [(style,saw),(style,triangle)]


def harmonic_signal():
    style,idea = reactor_signal()
    idea.update(name="10_reactor_signal_harmonized",lead="warm_saw",chord_bars=1,
                pad_voice_gain=.18,harmony_gain=.24)
    # Eight-bar harmonic journey, with open extensions and a modal turnaround.
    # Four independently moving pad voices rather than root-position block chords.
    idea["chords"] = [
        ("D1","A1",["F2","A2","E3","D4"]),       # Dm(add9)
        ("Bb1","F2",["F2","A2","D3","Bb3"]),    # Bbmaj7
        ("F1","C2",["F2","A2","C3","G3"]),      # F(add9)
        ("C2","G2",["G2","C3","D3","G3"]),     # Csus2
        ("G1","D2",["G2","Bb2","D3","F3"]),    # Gm7
        ("Bb1","F2",["F2","Bb2","D3","C4"]),    # Bb(add9)
        ("A1","E2",["G2","A2","D3","E4"]),     # A7sus4
        ("A1","E2",["G2","A2","C3","E4"]),     # Am7 -> Dm
    ]
    idea["melody"] = [
        [("D4","4"),("D4","8"),("F4","8"),("D4","2")],
        [("F4","d2"),("D4","4")],
        [("A4","4"),("G4","8"),("F4","8"),("C4","2")],
        [("D4","2"),("G4","4"),("E4","4")],
        [("D4","4"),("D4","8"),("F4","8"),("G4","2")],
        [("F4","2"),("D4","4"),("C4","4")],
        [("E4","4"),("E4","8"),("G4","8"),("A4","2")],
        [("G4","4"),("E4","4"),("C4","4"),("A3","4")],
    ]
    idea["harmony"] = [
        [("A3","2"),("F4","2")],
        [("D4","2"),("F3","2")],
        [("F3","2"),("A3","2")],
        [("G3","2"),("C4","2")],
        [("Bb3","2"),("D4","2")],
        [("Bb3","2"),("Bb3","2")],
        [("G3","2"),("D4","2")],
        [("G3","2"),("E3","2")],
    ]
    return style,idea


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--melody",action="store_true",help="Render Reactor Signal's more restrained melody")
    parser.add_argument("--lead-comparison",action="store_true",help="Compare saw and triangle leads on Reactor Signal")
    parser.add_argument("--harmonies",action="store_true",help="Render the developed progression and backing harmony")
    args = parser.parse_args()
    before = snapshot()
    synth.OUT = OUT
    synth.CACHE = synth.ROOT/"temp/audio/auditions/round2"
    synth.OUT.mkdir(parents=True,exist_ok=True)
    synth.CACHE.mkdir(parents=True,exist_ok=True)
    ideas = [harmonic_signal()] if args.harmonies else (lead_comparison() if args.lead_comparison else ([reactor_signal()] if args.melody else variations()))
    for style,idea in ideas:
        synth.render_idea(style,idea)
        if args.lead_comparison or args.melody or args.harmonies:
            audio,sr = sf.read(synth.OUT/(idea["name"]+".wav"),always_2d=True)
            hook = audio[round(32*60/idea["bpm"]*sr):].copy()
            n = round(.025*sr)
            hook[:n] *= np.linspace(0,1,n)[:,None]
            synth.write_ogg(synth.OUT/(idea["name"]+"_hook.ogg"),hook)
    assert before == snapshot(), "Original auditions and installed music must be preserved"
    print("PASS: original auditions and installed music unchanged")


if __name__ == "__main__":
    main()
