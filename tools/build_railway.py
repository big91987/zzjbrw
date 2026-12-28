"""Rebuild the passenger terminal, 24-m viaduct spans and rolling stock."""
from town_materials import save
from terminal import shell, left_luggage, locker_door, ticket_office, waiting, repair_cases, station_key
from railcar import coach, passenger_cabin, whistle, in_service
from viaduct import pier, deck, electrification, collapse

pier()
save("rail_pier")
deck()
save("rail_deck")
electrification()
save("catenary")
collapse()
save("derailment")
coach()
save("motorcoach")
passenger_cabin()
save("commuter")
whistle()
save("whistle")

shell()
save("east_terminal")
left_luggage()
ticket_office()
waiting()
save("waiting_room")
locker_door()
save("baggage_lock")
repair_cases()
save("repair_cases")
station_key()
save("coach_key")

# The cinema shows this same line before the loss of the middle span.
electrification(intact=True)
save("overhead_line")
in_service()
save("sliding_doors")
