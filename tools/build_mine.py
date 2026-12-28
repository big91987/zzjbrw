"""Export the mine hoist with one rigid mesh per moving part."""
from town_materials import save
from mesh_parts import assembly
from streets import winding_house
from headworks import cage, drum, head_house, loading_deck, shaft, shutter, skip

winding_house()
save("pithead")
loading_deck()
head_house()
save("head_house")
shaft()
save("shaft")
cage()
save("cage")
shutter()
save("cage_gate")
drum()
save("windlass")
with assembly((.667,0,19.172)):
    skip()
with assembly((.667,0,21.666)):
    skip(False)
save("ore_wagons")

from mesh_parts import palette
from drift import excavation,platform

palette(shale="908a85")
excavation()
save("ore_body")
platform()
save("haulage")

from refuge import shelter,battery,compressor,blades,electric_loco,bypass
from fittings import wheel_valve

shelter()
save("refuge")
battery()
save("batteries")
compressor()
save("vent")
blades()
save("blades")
electric_loco()
save("mine_loco")

bypass()
save("charging_road")
wheel_valve(0,0,0,.173)
save("valve")
