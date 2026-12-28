"""Soundtrack for the small cinema, with the shutter on a separate spatial loop."""
from pathlib import Path
import numpy as np
import soundfile as sf
from loop_ambience import prepare

root=Path(__file__).resolve().parent
source=root/"recordings/cinema"
out=root.parent/"godot/assets/ambience"
out.mkdir(exist_ok=True)
prepare(source/"projector.wav",out/"projector.ogg")
score,rate=sf.read(source/"viaduct.wav",always_2d=True)
assert rate==48000 and abs(len(score)/rate-32)<.02
score*=.843/np.abs(score).max()
score[:4096]*=np.linspace(0.,1.,4096)[:,None]
score[-rate:]*=np.linspace(1.,0.,rate)[:,None]
sf.write(out/"viaduct.ogg",score,rate,subtype="VORBIS",compression_level=.58)
