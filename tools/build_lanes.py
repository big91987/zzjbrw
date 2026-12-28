"""Rebuild the streets behind the market and guild in Lado."""
from town_materials import save
from bakehouse import house
from cinema import picture_house, seats

picture_house()
save("picture_house")
seats()
save("stalls")

house()
save("bakehouse")
