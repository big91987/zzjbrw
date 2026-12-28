"""Export the ore line and its independent moving carriages."""

from cableway import carriage, portal, slide, trolley
from concentrator import build as build_mill
from town_materials import save
from ore_stations import lifting_gate, return_sheave, valley, headwall

for paint in ("stripe", "teal"):
    carriage(paint)
    slide(paint)
    save("slide_" + paint)
trolley()
portal(False)
portal(True)
lifting_gate()
return_sheave()
valley()
headwall()

build_mill()
