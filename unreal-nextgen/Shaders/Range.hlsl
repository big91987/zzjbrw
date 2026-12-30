// High-detail distant alpine range with true 3D triplanar granite & cliff fault strata,
// northern slate-to-southern sandstone geology, sub-alpine evergreen pine forest foothills,
// wind-drifted couloir snow shelves, and baked topographic cirque/valley AO (VertexTint.g) & arête crest (VertexTint.b).
float heightM = UvB.x;
float upDot = saturate(UvB.y);
float valleyAO = clamp(VertexTint.g, 0.25, 1.0);
float ridgeCrest = saturate(VertexTint.b);

#ifdef UE_MATERIAL
float3 wn = normalize(PixNormalWS);
// Godot world axes in metres: X = WorldCm.y*0.01, Y(up) = WorldCm.z*0.01, Z = -WorldCm.x*0.01
float3 pm = float3(WorldCm.y, WorldCm.z, -WorldCm.x) * 0.01;
float3 an = abs(float3(wn.y, wn.z, -wn.x));
float3 triW = an / max(0.05, an.x + an.y + an.z);

// Multi-scale triplanar granite + steep cliff-face fault rock eliminates all distant polygon UV stretching.
float3 granMacro = Texture2DSample(Rock, RockSampler, pm.zy * 0.011).rgb * triW.x
                 + Texture2DSample(Rock, RockSampler, pm.xz * 0.016).rgb * triW.y
                 + Texture2DSample(Rock, RockSampler, pm.xy * 0.009).rgb * triW.z;
float3 granDetail = Texture2DSample(Rock, RockSampler, pm.zy * 0.058).rgb * triW.x
                  + Texture2DSample(Rock, RockSampler, pm.xz * 0.064).rgb * triW.y
                  + Texture2DSample(Rock, RockSampler, pm.xy * 0.052).rgb * triW.z;

float2 nMacro = (Texture2DSample(RockN, RockNSampler, pm.xz * 0.016).rg * 2.0 - 1.0) * triW.y
              + (Texture2DSample(RockN, RockNSampler, pm.zy * 0.011).rg * 2.0 - 1.0) * triW.x
              + (Texture2DSample(RockN, RockNSampler, pm.xy * 0.009).rg * 2.0 - 1.0) * triW.z;
float2 nDetail = (Texture2DSample(RockN, RockNSampler, pm.xz * 0.064).rg * 2.0 - 1.0) * triW.y
               + (Texture2DSample(RockN, RockNSampler, pm.zy * 0.058).rg * 2.0 - 1.0) * triW.x
               + (Texture2DSample(RockN, RockNSampler, pm.xy * 0.052).rg * 2.0 - 1.0) * triW.z;

float2 cliffUV = float2(0.018 * pm.x + 0.022 * pm.z, 0.016 * pm.y);
float3 cliffCol = Texture2DSample(Cliff, CliffSampler, cliffUV).rgb;
float2 cliffNorm = Texture2DSample(CliffN, CliffNSampler, cliffUV * 2.4).rg * 2.0 - 1.0;

float rockLum = dot(lerp(granMacro, granDetail, 0.38), float3(0.29, 0.62, 0.09));
float rake = dot(pm.xz, float2(0.012, 0.019));
float strata = sin(pm.y * 0.35 + rake + rockLum * 4.0) * 0.042 + sin(0.08 * pm.y + rockLum * 6.0) * 0.105;
float warmth = smoothstep(-420.0, 160.0, pm.z + 0.26 * pm.x);
float cut = smoothstep(0.06, 0.38, cliffCol.g);
float ledge = 1.0 - smoothstep(0.36, 0.87, an.y);

// Northern dark alpine granite/slate transitioning to southern warm sandstone cliffs.
float3 slatePalette = float3(0.118, 0.126, 0.136);
float3 sandstonePalette = float3(0.365, 0.196, 0.108);
float3 stone = lerp(slatePalette, sandstonePalette, warmth) * (0.42 + rockLum * 1.78 + strata);
stone = lerp(stone, cliffCol * float3(0.76, 0.72, 0.68), ledge * 0.42);
stone *= (1.0 + ledge * (cut - 0.5) * 0.78 + ridgeCrest * 0.22);

// Sub-alpine evergreen pine/spruce forest canopy belt on foothills (seamlessly extends 3D HISM forests!).
float forestBelt = (1.0 - smoothstep(68.0, 148.0, pm.y + rockLum * 28.0)) * smoothstep(2.5, 16.0, pm.y) * (1.0 - warmth * 0.72);
float canopyDensity = forestBelt * smoothstep(0.42, 0.88, an.y + (granDetail.g - 0.45) * 0.25) * 0.84;
float3 spruceCanopy = float3(0.030, 0.068, 0.042) * (0.58 + 2.15 * granDetail.g + 0.22 * cut);
stone = lerp(stone, spruceCanopy, canopyDensity);

// Alpine snow collects in concave couloirs & benches while leaving steep dark granite arêtes exposed.
float alpine = 1.0 - smoothstep(-920.0, -410.0, pm.z + 0.051 * pm.x);
float couloirTrap = (1.0 - valleyAO) * 46.0 - ridgeCrest * 28.0;
float drift = pm.y + 92.0 * (an.y - 0.66) + 72.0 * (cut - 0.41) + 84.0 * (rockLum - 0.26) + couloirTrap;
float snow = saturate(alpine * smoothstep(192.0, 264.0, drift) * smoothstep(0.18, 0.64, an.y + 0.30 * rockLum));
float3 snowAlbedo = float3(0.80, 0.85, 0.91) * (0.72 + 0.52 * rockLum);
stone = lerp(stone, snowAlbedo, snow);

ao = lerp(valleyAO, 1.0, snow * 0.45);
hue = stone;

float2 combinedN = nMacro * 0.65 + nDetail * (0.55 + 0.65 * canopyDensity) + cliffNorm * (0.65 * ledge);
combinedN *= (1.0 - 0.55 * snow);
float3 slopeWS = float3(combinedN.y,combinedN.x,0.) * 1.25;
bump = normalize(wn + slopeWS - wn*dot(slopeWS,wn));
finish = float3(0.0, clamp(lerp(lerp(0.89, 0.94, canopyDensity), 0.58, snow), 0.45, 0.97), lerp(0.30, 0.46, snow));
#else
float2 uvNear = UvA * 0.042;
float2 uvFar = UvA * 0.0095;
float3 rockA = Texture2DSample(Rock, RockSampler, uvNear).rgb;
float3 rockB = Texture2DSample(Rock, RockSampler, uvFar).rgb;
float2 nA = Texture2DSample(RockN, RockNSampler, uvNear).rg * 2.0 - 1.0;
float2 nB = Texture2DSample(RockN, RockNSampler, uvFar).rg * 2.0 - 1.0;
float3 baseRock = lerp(rockA, rockB, 0.55) * float3(0.82, 0.80, 0.78);
float snowLine = smoothstep(145.0, 265.0, heightM + (rockB.r - 0.5) * 48.0) * smoothstep(0.38, 0.74, upDot);
hue = lerp(baseRock * (0.72 + 0.38 * upDot), float3(0.82, 0.86, 0.90), snowLine * 0.85) * lerp(0.55, 1.0, valleyAO);
bump = normalize(float3((nA * 0.55 + nB * 0.75) * (1.0 - 0.5 * snowLine), 1.0));
finish = float3(0.0, lerp(0.88, 0.62, snowLine), 0.32);
#endif
