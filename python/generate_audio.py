"""Render weapon families, modifier layers and fixed-pitch musical wave cues.

Run with the project's virtual environment: python python/generate_audio.py
All randomness is seeded so re-exporting produces the same assets.
"""
from pathlib import Path
import numpy as np
import soundfile as sf
from audio_palette import SR, tone, noise, add, finish, write_ogg

OUT = Path(__file__).resolve().parents[1] / "godot/assets/audio/sfx"


def weapon(key, variant):
    seed = 1700 + variant * 37
    pitch = [1.0, .94, 1.07, .98][variant]
    x = np.zeros(round(.75 * SR))
    def hit(wave, gain=1.0, when=0):
        add(x, wave, when, gain)
    if key == "turret_fire":
        hit(tone(.18, 210*pitch, 85, 28, .6), .7)
        hit(noise(.12, seed, 1200, 11000, 52), .65)
        hit(tone(.05, 1800*pitch, 900, 65), .12, .025)
    elif key == "bullet_hit":
        hit(noise(.1, seed, 1600, 10000, 45), .7)
        hit(tone(.08, 700*pitch, 280, 50), .35)
    elif key == "artillery_launch":
        hit(tone(.55, 170*pitch, 44, 10, .45), .9)
        hit(noise(.32, seed, 180, 2800, 15), .8)
        hit(noise(.14, seed+1, 1300, 7000, 35), .2, .08)
    elif key == "artillery_impact":
        hit(tone(.7, 115*pitch, 33, 7, .5), .95)
        hit(noise(.65, seed, 70, 4000, 9), .85)
        hit(noise(.22, seed+2, 1700, 11000, 22), .3, .08)
    elif key == "pylon_beam":
        hit(tone(.3, 1500*pitch, 420, 15, .2), .65)
        hit(tone(.24, 2250*pitch, 630, 19), .25)
        hit(noise(.06, seed, 3500, 11000, 65), .18)
    elif key == "pylon_hit":
        hit(tone(.22, 2400*pitch, 1000, 24), .5)
        hit(noise(.17, seed, 2200, 12000, 30), .4)
    elif key in ("tesla_fire", "tesla_chain"):
        for i in range(3 if key == "tesla_fire" else 2):
            hit(noise(.12, seed+i, 900, 11500, 40), .6, i*.024)
        hit(tone(.22, 185*pitch, 95, 22, .8), .45)
    elif key == "flak_fire":
        hit(noise(.2, seed, 450, 8500, 30), .85)
        hit(tone(.18, 280*pitch, 110, 25, .6), .7)
    elif key in ("flak_land", "flak_trigger"):
        for i, frequency in enumerate([1700, 2370, 3100]):
            hit(tone(.18, frequency*pitch, decay=35), .22, i*.012)
        hit(noise(.2, seed, 800, 10000, 25), .9 if key == "flak_trigger" else .25)
    elif key == "mod_arc":
        hit(noise(.12, seed, 1800, 9000, 35), .7)
    elif key == "mod_pierce":
        hit(tone(.18, 2700*pitch, 950, 25), .6)
    elif key == "mod_explosive":
        hit(tone(.3, 160*pitch, 45, 18, .4), .8)
    elif key == "mod_corrosive":
        hit(noise(.35, seed, 2400, 10000, 12), .6)
    else:
        raise ValueError(key)
    # Trim silent padding, retain a short fade to avoid discontinuities.
    audible = np.flatnonzero(np.abs(x) > .0005)
    return finish(x[:min(len(x), audible[-1]+round(.015*SR))], .68)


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
    OUT.mkdir(parents=True, exist_ok=True)
    keys = ["turret_fire", "bullet_hit", "artillery_launch", "artillery_impact",
            "pylon_beam", "pylon_hit", "tesla_fire", "tesla_chain", "flak_fire",
            "flak_land", "flak_trigger", "mod_arc", "mod_pierce", "mod_explosive", "mod_corrosive"]
    for key in keys:
        for variant in range(4):
            suffix = "" if variant == 0 else f"_{variant+1}"
            sf.write(OUT / f"sfx_{key}{suffix}.wav", weapon(key, variant), SR, subtype="PCM_16")
    for key in ["wave_start", "wave_clear", "wave_major"]:
        sf.write(OUT / f"sfx_{key}.wav", cue(key), SR, subtype="PCM_16")
    preview = np.zeros((round(18*SR),2))
    for index,key in enumerate(keys[:11]):
        add(preview,weapon(key,0),index*.9,.65)
    for index,key in enumerate(["wave_start","wave_clear","wave_major"]):
        add(preview,cue(key),10.3+index*2.5,.8)
    preview_dir = OUT.parents[3] / "temp/audio/final/sfx"
    preview_dir.mkdir(parents=True,exist_ok=True)
    write_ogg(preview_dir / "sound_effects_preview.ogg",preview)
    print("Exported 60 weapon/modifier sounds and three wave cues.")


if __name__ == "__main__":
    main()
