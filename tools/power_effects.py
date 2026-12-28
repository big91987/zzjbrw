"""Match the bus passing under the window to the headroom of the tape recording."""

from pathlib import Path

import numpy as np
import soundfile as sf

root=Path(__file__).resolve().parent
source=root/"recordings/works"
out=root.parent/"godot/assets/ambience"
out.mkdir(exist_ok=True)
rate=48000


def load(stem):
    raw,sr=sf.read(source/(stem+".wav"),always_2d=True)
    assert sr==rate and raw.shape[1]==2
    return raw


def export(name,samples):
    samples[:384]*=np.linspace(0,1,384)[:,None]
    samples[-2048:]*=np.linspace(1,0,2048)[:,None]
    samples*=.81/np.abs(samples).max()
    sf.write(out/(name+".ogg"),samples,rate,subtype="VORBIS",compression_level=.55)


relay=load("relay")
hit=np.nonzero(abs(relay[:,0])>.26*abs(relay[:,0]).max())[0][0]
export("relay",relay[max(0,hit-int(rate*.319)):])
room=load("last_bus")
bus=load("departure")
room*=.06/np.sqrt(np.mean(room[:6*rate]**2))
# The spool clunk at the end is much closer than the passing vehicle.
room=.491*np.tanh(room/.491)
bus*=.112/np.sqrt(np.mean(bus[:4*rate]**2))
bus[:576]*=np.linspace(0,1,576)[:,None]
bus[-rate:]*=np.linspace(1,0,rate)[:,None]
start=int(3.32*rate)
room[start:start+len(bus)]+=bus
mono=room.mean(axis=1)
hz=np.fft.rfftfreq(len(mono),1/rate)
muffled=np.fft.irfft(np.fft.rfft(mono)*hz**2/np.sqrt(hz**4+120**4)/np.sqrt(1+(hz/4180)**6),n=len(mono))
export("last_bus",np.tanh(1.58*muffled[:,None]))
