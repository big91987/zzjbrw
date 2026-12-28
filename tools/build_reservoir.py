"""Tower and lake crossing. Run with the common town art dependencies."""
from town_materials import save
import intake
import spillway

intake.headrace()
save("aqueduct")
intake.tower()
intake.lantern_room()
save("intake")
intake.keeper()
save("keeper")
intake.fresnel()
save("fresnel")

spillway.spillway()
save("sluice")
spillway.slide()
save("slide_gate")
