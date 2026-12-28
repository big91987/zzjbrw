"""Build the west tramway bore and ferry pier."""

import headland
import landing
import paddler
from town_materials import save

headland.passage()
save("sea_tunnel")
headland.trestle()
save("trestle")
landing.landing()
save("boat_stair")
landing.gangway()
save("gangway")

paddler.hull()
save("paddle_hull")
paddler.passengers()
save("promenade")
paddler.top_deck()
save("bridge_house")
paddler.bell()
save("watch_bell")
paddler.mooring()
save("hawser")
