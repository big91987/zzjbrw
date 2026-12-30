// Trace the same water parcel to the current or previous display time.
// The sill supports the sheet until release, including steps over the lip.
float age = max(VelocityAge.y, 0.);
float nextAge = max(VelocityAge.y + Delta, 0.);
float3 travel = float3(VelocityXY, VelocityAge.x + 9.81*age) * Delta;
travel.z -= 4.905 * (nextAge*nextAge - age*age);
return travel * 100.;
