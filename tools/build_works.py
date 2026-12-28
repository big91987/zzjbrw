"""North shore power station grounds and the workers' housing."""
from town_materials import save
from residence import apartments, feed_lines, residence, spool
from substation import blade, bus_stop, switch_house, verge
from turbine import build_hall
import transmission

residence()
feed_lines()
save("residence")
apartments()
save("tenants")
spool()
save("spool")
switch_house()
save("substation")
blade()
save("power_blade")
bus_stop()
save("bus_stop")
verge()
save("works_yard")

build_hall()
save("turbine")

transmission.build()
