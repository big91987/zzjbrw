"""Bobu residential courts, date palms and communal irrigation."""
from town_materials import save
from date_palms import palm
from cistern import orchard, spring_house
from weaver import weaving_house

palm()
save("date_palm")
palm(True)
save("young_palm")
spring_house()
save("spring_house")
orchard()
save("orchard")
weaving_house()
save("weaving_house")
