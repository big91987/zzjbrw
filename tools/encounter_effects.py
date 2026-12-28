"""Point sounds for the game. Preserve transients and leave the low end mono."""

from pathlib import Path
import sys

import numpy as np
import soundfile as sf

root = Path(__file__).resolve().parent
out = root.parent / "godot/assets/ambience"
out.mkdir(parents=True, exist_ok=True)
selected = set(sys.argv[1:]) if __name__ == "__main__" else set()
written = set()


def effect(name, lead, drive, end=None, fade=2048, source=None, peak=.86):
    if selected and name not in selected:
        return
    samples, rate = sf.read(root / "recordings/encounters" / ((source or name) + ".wav"), always_2d=True)
    assert rate == 48000
    mono = samples.mean(axis=1)[round(rate * lead):round(rate * end) if end else None]
    mono -= mono.mean()
    mono = np.tanh(drive * mono / abs(mono).max())
    mono *= peak / abs(mono).max()
    mono[:96] *= np.linspace(0, 1, 96)
    mono[-fade:] *= np.linspace(1, 0, fade)
    if name.startswith("step_"):
        # Match energy per footfall, including the metal ring and splash.
        mono *= min(1., np.sqrt(.022 * rate * .1 / np.dot(mono,mono)))
    sf.write(out / (name + ".ogg"), mono, rate, subtype="VORBIS", compression_level=.6)
    written.add(name)


# Two separate catches and a quieter drift for treading water.
effect("swim_a", .335, 1.27, 1.715, 4352, "swim_pull", .56)
effect("swim_b", 1.993, 1.2, 3.727, 4876, "swim_pull", .56)
effect("swim_c", 3.929, 1.26, 5.58, 4876, "swim_pull", .53)

# One damp glass sweep between two relay stops, about 1.1 s apart.
effect("wiper", .553, 2.26, 1.976, source="wiper_motor", peak=.49)

# Dry panel detent, ticket punch and transmission through the hull.
effect("shutter", .24, .784, .749, fade=3512, peak=.632)
effect("click", .232, .86, .525, source="ratchet_detent", peak=.39)
effect("chime", .222, .82, .756, source="punch_stamp", peak=.58)
effect("hit", .354, .79, 1.46, source="armor_thump", peak=.69)
effect("hull_strike", .316, .837, 2.034, fade=8422, peak=.785)
effect("fork_strike", .521, .744, 1.247, fade=3684, peak=.681)

effect("iron_gate", .481, 1.23)
effect("breach", .562, 1.095)
effect("shear", .128, 1.917)
effect("rangefinder", .081, .87)
effect("ordnance", .252, 1.247)
effect("blast", .208, 1.376)

effect("airhorn", .012, .839)
effect("kickstart", .41, 1.26)

effect("punch", .088, 1.34, 1.548, fade=6800)
effect("sorting_crank", .452, 1.38, 3.14)
effect("dispatch_trolley", .101, 4.69)

effect("watch_bell", .017, .772)
effect("gulls", .018, .87, fade=60000)

effect("unlatch", 1.245, 1.143, 2.38)
effect("dog_lock", .542, 1.131, 1.846)
effect("rung", .276, 1.349, 1.026, source="unlatch")

effect("airband", .204, 1.588, 6.813, fade=18000)

# Cut the first contact out of the roll. The next contact is driven by
# the world collision normal and velocity of each individual case.
effect("brass", .781, .773, .981, 618, "brass_bounce")
effect("pistol", .258, .879, 2.09, source="wheelgun")
effect("shotgun", .388, .974, 2.592, source="scatter")
effect("rifle", .191, 1.349, 1.247, source="carbine")
effect("rail_p", 0, .926, 2.137, source="induction")
effect("mg", .296, 1.132, .859, source="coaxial")
effect("missile", .349, .976, 2.432, source="ejection")

# Four separate heel strikes per surface. Keep a little of the wood creak,
# metal resonance and falling drops after the initial contact.
for material, starts, tail in [
    ("boards", [1.371, 2.108, 2.818, 5.179], .383),
    ("stone", [2.572, 3.298, 4.027, 4.723], .294),
    ("earth", [1.763, 2.418, 3.141, 3.820], .379),
    ("steel", [1.452, 2.176, 2.985, 3.782], .579),
    ("water", [.854, 2.883, 3.911, 4.953], .787),
    ("sand", [.879, 2.237, 3.572, 4.899], .517),
]:
    source = "gangway" if material == "steel" else "boot_" + material
    for index, start in enumerate(starts):
        effect(f"step_{material}_{index}", start, 1.15, start + tail, 3824, source)

effect("flake",.301,1.13,1.41)
effect("splinter",.266,1.13,1.371)
effect("ricochet",.234,.86,1.87)
# Trigger at closest approach, keeping the leading pressure snap.
effect("flyby",.08,.799,.683,peak=.658)
effect("overflight",.819,.851,2.518,fade=9677,peak=.708)

effect("arc_weld",.103,.966,3.56,7502)
effect("air_line",.051,.891,2.79,9491)
effect("swatch",.348,1.318,.688,2061,source="paint_gun")
effect("town_bell",.567,.973)
# The eight escapement drops are one second apart, the first at 0.36 s.
effect("escapement",0,.95)
effect("iron_pour",.104,1.154)
effect("flushing",.033,.962)
effect("folding_gate",.617,.963)
effect("trommel",.283,1.189,fade=75661)

if selected - written:
    raise SystemExit("Unknown sound "+", ".join(sorted(selected - written)))
