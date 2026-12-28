"""Export the coastal street after the earth opened under the tracks."""
from town_materials import save
from highrise import hall, guestrooms, coast_watch, skeleton
from tramway import streetcar, trackbed
from department_store import streamlined, escalators
from airmail import mailplane
from relief import provisions
from post_office import shell, instruments, hand_crank, basket, packet
import printworks
import motor_wrecks
import boulevard
import rowhouses
import receiving

hall()
guestrooms()
save("port_hotel")
coast_watch()
save("coast_watch")
skeleton()
save("folded_wing")

streetcar()
save("tramcar")
trackbed()
save("traction")

streamlined()
save("emporium")
receiving.escape()
receiving.yard()
save("receiving")
escalators()
save("escalators")
mailplane()
save("airmail")
provisions()
save("provisions")

shell()
save("general_post")
instruments()
save("telegraph")
hand_crank()
save("sorting_crank")
basket()
save("mail_basket")
packet()
save("last_parcel")

printworks.shell()
save("press_hall")
printworks.rotary()
save("press_rotary")
printworks.composing_room()
save("press_type")

rowhouses.barber()
save("shears")
rowhouses.passage()
save("barber_house")
rowhouses.studio()
save("portrait_house")
rowhouses.negative_room()
save("darkroom")
rowhouses.tavern()
save("keel")
boulevard.street()
save("civic_street")
motor_wrecks.saloon()
save("tourer")
