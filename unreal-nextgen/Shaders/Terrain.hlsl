// Multi-layer terrain shader with dual-scale anti-tiling, true triplanar cliff rock
// on steep slopes, woodland pine-needle/gravel floor, road ruts, and micro-normal grit.
float2 p = UvA;
float stoneNoise = Texture2DSample(Grain, GrainSampler, p * 0.73).r;
float field = Texture2DSample(Grain, GrainSampler, p * 0.017 + 0.235).r;
float fine = Texture2DSample(Grain, GrainSampler, p * 2.45).r;
float micro = Texture2DSample(Grain, GrainSampler, p * 7.80).r;

// Rotated macro UV (0.21x) breaks up hillside repetition at medium/far range.
float2 pMacro = float2(p.x * 0.80 - p.y * 0.60, p.x * 0.60 + p.y * 0.80) * 0.21;
float macroMix = 0.34 + 0.22 * field;

float2 windrows = p * 0.32 + float2(0.025, 0.037) * (field - 0.5);
float2 siltUV = p * 0.42 + float2(0.2, -0.175);
float2 screeUV = p * 0.19;
float2 wetUV = p * 0.38;
float2 routeUV = p * 0.26;
float2 forestUV = p * 0.46;

float4 weights = saturate(float4(VertexTint.rgb, Fourth));
float rockBed = max(weights.w, 0.83 * smoothstep(19.0, 34.0, UvB.y));
weights.y = lerp(weights.y, smoothstep(0.22, 0.71, weights.y + (field - 0.54) * 0.48 + (stoneNoise - 0.52) * 0.22), 0.68);
weights.xyz *= 1.0 - rockBed * float3(0.75, 0.92, 0.82);
weights.w = rockBed;
weights /= max(0.001, dot(weights, float4(1, 1, 1, 1)));

// Dual-scale anti-tiled layer sampling + woodland litter variation.
float3 soil = lerp(Texture2DSample(Earth, EarthSampler, siltUV).rgb,
                   Texture2DSample(Earth, EarthSampler, pMacro * 1.4).rgb, macroMix) * float3(0.74, 0.73, 0.69);
float3 grassNear = Texture2DSample(Grass, GrassSampler, windrows).rgb;
float3 grassFar = Texture2DSample(Grass, GrassSampler, pMacro).rgb;
float3 litter = Texture2DSample(Forest, ForestSampler, forestUV).rgb * float3(0.84, 0.82, 0.76);
float litterMask = smoothstep(0.46, 0.78, field * 0.65 + stoneNoise * 0.45) * weights.y * 0.52;
float3 grassBed = lerp(lerp(grassNear, grassFar, macroMix) * float3(0.76, 0.92, 0.50), litter, litterMask);

float3 shoal = lerp(Texture2DSample(Beach, BeachSampler, wetUV).rgb,
                    Texture2DSample(Forest, ForestSampler, wetUV * 1.35).rgb, 0.32) * float3(1.06, 0.96, 0.83);
float3 stone = lerp(Texture2DSample(Rock, RockSampler, screeUV).rgb,
                    Texture2DSample(Rock, RockSampler, pMacro * 0.85).rgb, macroMix) * float3(0.84, 0.80, 0.77);
float3 asphalt = Texture2DSample(Road, RoadSampler, routeUV).rgb;

float chippedEdge = UvB.x + (stoneNoise - 0.5) * 1.42 + (field - 0.42) * 1.64;
float margin = 1.0 - smoothstep(3.2, 5.38, chippedEdge);
float parallelRut = 1.0 - smoothstep(0.19, 0.52, abs(UvB.x - 1.31 + 0.08 * (fine - 0.5)));
float intact = 1.0 - smoothstep(2.91, 3.82, chippedEdge);
float bury = max(weights.z * 0.91, weights.y * 0.68);
bury = max(bury, (1.0 - smoothstep(21.0, 52.0, p.y)) * (1.0 - smoothstep(-96.0, -64.0, p.x)));
float tar = intact * (1.0 - bury) * smoothstep(0.18, 0.52, field + 0.25 * stoneNoise);
float washed = 1.0 - smoothstep(-0.38, 0.65, UvB.y + (stoneNoise - 0.54) * 0.15);
// Finer sediment retains moisture above the water longer than coarse gravel.
float tideline = saturate(wetness + wetness*(1.0-wetness)*(1.0-2.0*stoneNoise));
float wetFilm = smoothstep(.76, 1.0, tideline);

hue = soil * weights.x + grassBed * weights.y + shoal * weights.z + stone * weights.w;
hue = lerp(hue, lerp(soil, litter, 0.45) * (0.77 + 0.20 * fine), margin * (0.52 + 0.28 * parallelRut));
hue = lerp(hue, asphalt * (0.68 + 0.28 * stoneNoise), tar);

float2 detail = (Texture2DSample(EarthN, EarthNSampler, siltUV).rg - 0.5) * weights.x;
detail += lerp(Texture2DSample(GrassN, GrassNSampler, windrows).rg - 0.5,
               Texture2DSample(ForestN, ForestNSampler, forestUV).rg - 0.5, litterMask) * weights.y;
detail += (Texture2DSample(BeachN, BeachNSampler, wetUV).rg - 0.5) * weights.z;
detail += (Texture2DSample(RockN, RockNSampler, screeUV).rg - 0.5) * weights.w;
detail = lerp(detail, Texture2DSample(RoadN, RoadNSampler, routeUV).rg - 0.5, tar);

// True triplanar cliff rock projection on steep slopes eliminates vertical UV smearing.
float cliffBlend = 0.0;
#ifdef UE_MATERIAL
float3 wn = normalize(PixNormalWS);
float slope = 1.0 - saturate(abs(wn.z));
cliffBlend = smoothstep(0.22, 0.48, slope + (stoneNoise - 0.5) * 0.12) * (1.0 - tar * 0.85);
if (cliffBlend > 0.01)
{
    float3 wm = float3(WorldCm.y, WorldCm.z, -WorldCm.x) * 0.01;
    float2 triWeights = abs(float2(wn.y, wn.x));
    triWeights /= max(0.001, triWeights.x + triWeights.y);
    float2 cUVx = float2(wm.z, -wm.y) * 0.22;
    float2 cUVz = float2(wm.x, -wm.y) * 0.22;
    float3 cliffCol = (Texture2DSample(Cliff, CliffSampler, cUVx).rgb * triWeights.x
                     + Texture2DSample(Cliff, CliffSampler, cUVz).rgb * triWeights.y) * float3(0.86, 0.82, 0.78);
    float2 cliffN = (Texture2DSample(CliffN, CliffNSampler, cUVx).rg - 0.5) * triWeights.x
                  + (Texture2DSample(CliffN, CliffNSampler, cUVz).rg - 0.5) * triWeights.y;
    hue = lerp(hue, cliffCol * (0.82 + 0.28 * stoneNoise), cliffBlend);
    detail = lerp(detail, cliffN * 1.35, cliffBlend);
}
#endif

// High-frequency micro-grit normal keeps ground crisp right next to tank treads & boots.
float2 microN = float2(fine - 0.5, micro - 0.5) * 0.24;
detail += microN * (1.0 - 0.5 * tideline);

hue *= (0.80 + field * 0.33) * (1.0 - 0.09 * washed - 0.27 * tideline);
float3 slopeWS = float3(detail.y, detail.x, 0.) * (1.85 * (1.0 - 0.32 * tideline));
bump = normalize(wn + slopeWS - wn*dot(slopeWS,wn));
float baseRough = lerp(0.72 + 0.22 * stoneNoise, 0.62 + 0.18 * fine, tar);
baseRough = lerp(baseRough, 0.78, cliffBlend);
finish = float3(0.0, clamp(lerp(baseRough, 0.41 + 0.19 * stoneNoise - 0.14 * wetFilm, tideline), 0.20, 0.98), lerp(0.34, 0.255, wetFilm));
