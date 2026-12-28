"""Synchronise the two gate strikes and drum with the physical run of the cage."""
from pathlib import Path

import numpy as np
import soundfile as sf

base=Path(__file__).resolve().parent
out=base.parent/"godot/assets/ambience"
rate=48000


def read(stem):
    samples,sr=sf.read(base/"recordings/mine"/(stem+".wav"))
    assert sr==rate
    return samples


def play(start,audio,attack=.014,release=.041):
    head=round(start*rate)
    m,n=round(attack*rate),round(release*rate)
    audio[:m]*=np.sin(np.linspace(0,np.pi/2,m))[:,None]
    audio[-n:]*=np.cos(np.linspace(0,np.pi/2,n))[:,None]
    result[head:head+len(audio)]+=audio


result=np.zeros((int(rate*9.46),2))
gate=read("winder")[round(.449*rate):round(4.386*rate)]
motor=read("windlass")
# Resample the original slide so the impact coincides with the catch on
# the 1.1-second closing gate. Brake on the final half-revolution.
play(0.,gate[::2]*1.04)
play(.814,motor[:round(5.1*rate)]*.679,release=.426)
play(5.386,motor[round(.568*rate):round(1.907*rate)][::-1]*.631,attack=.373,release=.184)
play(6.837,gate[::2]*.811)
play(7.859,gate[round(2.101*rate):round(3.68*rate)]*.329)
result-=np.mean(result,axis=0)
result=.92*np.tanh(result*4.16)
sf.write(out/"hoist.ogg",result,rate,subtype="VORBIS",compression_level=.48)
