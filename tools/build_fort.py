"""Build the iron gate, elevator, improvised defences and prisoner wing."""
from sys import argv

from town_materials import save
import stockade
import holding_wing
import loading_bays as bays


def export(name,make,*args):
    if len(argv)==1 or name in argv[1:]:
        make(*args)
        save(name)


export("bridgehouse",stockade.loading_gate)
export("iron_west",stockade.leaf,1)
export("iron_east",stockade.leaf,-1)
export("watch_lamp",stockade.flood)
for i in range(3):
    export(f"yard_wall_{i}",stockade.wall,i)

export("silo_poured",stockade.bin_tower,True)
export("silo_lined",stockade.bin_tower,False)
export("headhouse",stockade.headhouse)
export("bucket_auger",stockade.elevator)

export("flour_lorry",stockade.grist_lorry)
export("blockade",stockade.breakwater)
export("elevator_drive",stockade.drive_room)

export("bath_block",holding_wing.infirmary)
export("cell_gate",holding_wing.shutter)
export("old_ward",holding_wing.ward)
export("steam_header",holding_wing.boiler)

export("strongbox",bays.stores,False)
export("drug_box",bays.stores,True)
export("crate_lid",bays.lid)
export("road_block",bays.abutment)
export("grain_stop",bays.grain_stop)
export("bagging_hall",bays.packing_room)
export("hopper_scales",bays.sacks_and_scales)
export("recovery_bay",bays.recovery_bay)
export("parts_hull",bays.dismantler)
export("weighbridge",bays.dead_scale)
export("carrier_shell",bays.broken_carrier)
