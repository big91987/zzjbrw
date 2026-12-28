"""Prepare the original stereo field recordings for seamless playback in Godot."""

from pathlib import Path

import numpy as np
import soundfile as sf


def prepare(recording, output):
    samples, rate = sf.read(recording, always_2d=True)
    assert rate == 48000 and samples.shape[1] == 2
    # Keep only the steady cruise and helmet wind, past the approach.
    start = {"cruising": 4.72, "road_wind": 5.45, "clockwork": 5.118}.get(recording.stem, 0)
    samples=samples[round(start*rate):]
    # A gentle subsonic cut restores headroom under the engine and cannon.
    hz = np.fft.rfftfreq(len(samples), 1/rate)
    response = hz**2 / np.sqrt(hz**4+32**4)
    clips = np.fft.irfft(np.fft.rfft(samples,axis=0)*response[:,None],axis=0,n=len(samples))
    # Equal-power overlap. After the crossfade, splice *between adjacent
    # samples from the same take* at the file boundary.
    overlap = int((.664 if recording.stem=="mill" else 1.415)*rate)
    x = np.linspace(0,np.pi/2,overlap)[:,None]
    join = clips[-overlap:]*np.cos(x)+clips[:overlap]*np.sin(x)
    mix = np.vstack([clips[overlap:-overlap], join])
    mix *= 10**(-26/20)/np.sqrt(np.mean(mix**2))
    mix = .82*np.tanh(mix/.82)
    # Put the Vorbis block boundary in a quiet spot near a stereo zero crossing.
    segment=mix[:rate]
    score=np.sum(segment[1:]**2+segment[:-1]**2+np.diff(segment,axis=0)**2,axis=1)
    at=1+np.argmin(score+np.convolve(score,np.ones(95)/95,mode="same"))
    mix=np.roll(mix,-at,axis=0)
    sf.write(output,mix,rate,subtype="VORBIS",compression_level=.31)
    audio, sr = sf.read(output,always_2d=True)
    assert sr == rate and audio.shape == mix.shape
    rms = 20*np.log10(np.sqrt(np.mean(audio**2)))
    peak = np.abs(audio).max()
    delta = np.abs(audio[0]-audio[-1]).max()
    print(f"{output.stem}: {len(audio)/rate:.2f} s; {rms:.1f} dB RMS; peak {peak:.3f}; seam {delta:.6f}")
    assert -30<rms<-23 and peak < .988 and delta < .08


if __name__=="__main__":
    base = Path(__file__).resolve().parent
    out = base.parent/"godot/assets/ambience"
    out.mkdir(exist_ok=True)
    for original in sorted((base/"recordings").glob("*.wav")):
        prepare(original,out/(original.stem+".ogg"))
