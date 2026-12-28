// Recent crest height includes a brief drying time above the waterline.
float wetness = all(fieldUV >= 0.0) && all(fieldUV <= 1.0) && waterState.b > -.45
    ? 1.0 - smoothstep(0.0, .025, WorldCm.z*.01 - WaterLevel - waterState.b) : 0.0;
