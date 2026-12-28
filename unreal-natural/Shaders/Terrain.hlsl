// UV0 is metres. Match the scan footprint of the reconstructed geometry.
float2 p = UvA;
float2 roadUV = p*.23, soilUV = p*.36, meadowUV = p*.32, beachUV = p*.38;
float2 forestUV = p*.38, stoneUV = p*.19;
float4 survey = saturate(float4(VertexTint, Fourth));
float grain = Texture2DSample(Grain, GrainSampler, soilUV).r;
float meadow = smoothstep(.20, .76, survey.y);
float beach = smoothstep(.25, .80, survey.z);
float shoulder = UvB.x + (grain-.74)*2.6;
float road = (1.0 - smoothstep(2.65, 4.65, shoulder)) * (1.0 - beach);
float3 wn = normalize(PixNormalWS);
float stone = max(survey.w, smoothstep(.16, .46, 1.0-abs(wn.z)));
float litter = smoothstep(.60, .87, survey.y) * (1.0-smoothstep(0.65, 0.97, abs(wn.z)));
float3 soil = Texture2DSample(Earth, EarthSampler, soilUV).rgb;
float3 turf = Texture2DSample(Grass, GrassSampler, meadowUV).rgb;
float3 leaves = Texture2DSample(Forest, ForestSampler, forestUV).rgb;
float3 shingle = Texture2DSample(Beach, BeachSampler, beachUV).rgb;
float3 asphalt = Texture2DSample(Road, RoadSampler, roadUV).rgb;
hue = lerp(soil, lerp(turf, leaves, litter), meadow);
hue = lerp(lerp(hue, shingle, beach), asphalt, road);

float2 soilN = Texture2DSample(EarthN, EarthNSampler, soilUV).rg;
float2 turfN = Texture2DSample(GrassN, GrassNSampler, meadowUV).rg;
float2 litterN = Texture2DSample(ForestN, ForestNSampler, forestUV).rg;
float2 detail = lerp(soilN, lerp(turfN, litterN, litter), meadow);
detail = lerp(detail, Texture2DSample(BeachN, BeachNSampler, beachUV).rg, beach);
detail = lerp(detail, Texture2DSample(RoadN, RoadNSampler, roadUV).rg, road);
float3 gradient = float3(detail.yx*2.0-1.0, 0.0);

// Cliff projections use their own world bases. No lighting is stored in the soil.
float3 m = WorldCm * .01;
float2 u = float2(-m.x, -m.z)*.20;
float2 v = float2(m.y, -m.z)*.20;
float3 tri = pow(abs(wn), 4.0);
tri /= max(dot(tri, float3(1,1,1)), .001);
float3 strata = Texture2DSample(Rock, RockSampler, stoneUV).rgb*tri.z
              + Texture2DSample(Cliff, CliffSampler, u).rgb*tri.y
              + Texture2DSample(Cliff, CliffSampler, v).rgb*tri.x;
float2 rockN = Texture2DSample(RockN, RockNSampler, stoneUV).rg*2.0-1.0;
float2 cliffU = Texture2DSample(CliffN, CliffNSampler, u).rg*2.0-1.0;
float2 cliffV = Texture2DSample(CliffN, CliffNSampler, v).rg*2.0-1.0;
float3 rockGradient = float3(rockN.yx,0.0)*tri.z + float3(-cliffU.x,0.0,cliffU.y)*tri.y
                    + float3(0.0,cliffV.x,cliffV.y)*tri.x;
gradient = lerp(gradient, rockGradient, stone);
hue = lerp(hue, strata, stone) * (1.0 - .26*wetness);
bump = normalize(wn + (gradient - wn*dot(gradient, wn)) * (1.0-.26*wetness));
// Layer roughness from the surveyed materials. A recently wetted surface
// carries a thin dielectric film until the high-water mark recedes.
float dry = lerp(lerp(lerp(grain, .94, meadow), .84, beach), .89, road);
finish = float3(0.0, lerp(lerp(dry, .82, stone), .34, wetness), lerp(.4,.255,wetness));
