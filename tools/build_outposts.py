"""Roadside reclamation yard, eastern artillery battery and water traders."""

from caravan import courtyard, souk
from ridge import antenna, emplacement
from roadhouse import apron,diner
from town_materials import save
import star_room

emplacement()
save("battery")
antenna()
save("antenna")
diner()
apron()
save("kitchen")
souk()
star_room.house()
save("souk")
star_room.fork()
save("transit_fork")
star_room.glass()
save("spyglass")
courtyard()
save("courtyard")
