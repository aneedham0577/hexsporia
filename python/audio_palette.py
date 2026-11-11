"""Deterministic sound design shared by the soundtrack and SFX exporters."""
import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100


def write_ogg(path, data):
    # Windows libsndfile can fail on a single large Vorbis write. Stream blocks.
    # Publish only a complete file so the running editor cannot import half a render.
    temporary = path.with_name("." + path.name + ".rendering")
    with sf.SoundFile(temporary, "w", samplerate=SR, channels=2, format="OGG", subtype="VORBIS") as output:
        for offset in range(0, len(data), 16384):
            output.write(data[offset:offset+16384])
    temporary.replace(path)


def tone(duration, start, end=None, decay=8.0, grit=0.0):
    t = np.arange(round(duration * SR)) / SR
    end = start if end is None else end
    frequency = end + (start - end) * np.exp(-t * 18)
    phase = 2 * np.pi * np.cumsum(frequency) / SR
    wave = np.sin(phase) + grit * (np.sin(phase * 2) + .4 * np.sin(phase * 3))
    return np.tanh(wave * (1 + grit)) * np.exp(-t * decay) * np.minimum(t / .002, 1)


def noise(duration, seed, low=500, high=9000, decay=15):
    t = np.arange(round(duration * SR)) / SR
    wave = np.random.default_rng(seed).normal(size=len(t))
    sos = signal.butter(2, [low, high], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, wave) * np.exp(-t * decay) * np.minimum(t / .001, 1)


def add(destination, source, seconds=0.0, gain=1.0, pan=0.0):
    start = round(seconds * SR)
    count = min(len(source), len(destination) - start)
    if count <= 0:
        return
    source = source[:count]
    if destination.ndim == 2 and source.ndim == 1:
        source = np.column_stack((source * np.sqrt((1-pan)/2), source * np.sqrt((1+pan)/2)))
    destination[start:start+count] += source * gain


def finish(data, peak=.75, fade=.008):
    data = np.asarray(data, dtype=np.float64).copy()
    n = min(round(SR * fade), len(data)//2)
    if n:
        ramp = np.linspace(0, 1, n)
        if data.ndim == 2:
            ramp = ramp[:, None]
        data[:n] *= ramp
        data[-n:] *= ramp[::-1]
    maximum = np.max(np.abs(data))
    if maximum > 0:
        data *= peak / maximum
    return data
