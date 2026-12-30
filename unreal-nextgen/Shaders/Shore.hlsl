// Capillary fringe above the most recent crest. A receding wave leaves
// saturated pores, then a damp transition above the specular film.
float clearance = WorldCm.z*.01 - WaterLevel - waterState.b;
float wetness = all(fieldUV >= 0.0) && all(fieldUV <= 1.0) && waterState.b > -.449
    ? 1.0 - smoothstep(-.008, .14, clearance) : 0.0;
