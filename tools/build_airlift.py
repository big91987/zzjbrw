"""The last air bridge beyond Bobu."""
from town_materials import save
from relief_flight import medical_cargo
from nav_station import cockpit,receiver
from airscrew import spar,tail,torn_engine,end_panel
from airlift import fuselage, ramp, flight_deck

fuselage()
ramp()
flight_deck()
save("air_bridge")


spar(-1)
spar(1)
save("radials")
tail()
save("tailplane")

cockpit()
save("nav_station")
receiver()
save("airband")

medical_cargo()
save("air_freight")

torn_engine()
save("torn_engine")
end_panel()
save("wing_tip")
