// Project in the source survey axes. The surface normal must use the same
// basis as the position or a vertical wall samples a single row of texels.
float scale = max(0.05, Coating.z);

float3 wn = normalize(PixNormalWS);
float3 an = abs(wn.yzx);
float3 triW = pow(max(an - 0.18, 0.001), 4.0);
triW /= (triW.x + triW.y + triW.z);
// World metres in Godot axes: X = WorldCm.y*0.01, Y(up) = WorldCm.z*0.01, Z = -WorldCm.x*0.01.
float3 wm = float3(WorldCm.y, WorldCm.z, -WorldCm.x) * 0.01;
float2 uvX = float2(wm.z, -wm.y);
float2 uvY = float2(wm.x, wm.z);
float2 uvZ = float2(wm.x, -wm.y);

float3 coat = Texture2DSample(Diffuse, DiffuseSampler, uvX * scale).rgb * triW.x
            + Texture2DSample(Diffuse, DiffuseSampler, uvY * scale).rgb * triW.y
            + Texture2DSample(Diffuse, DiffuseSampler, uvZ * scale).rgb * triW.z;
float roughMap = Texture2DSample(Grain, GrainSampler, uvX * scale).r * triW.x
               + Texture2DSample(Grain, GrainSampler, uvY * scale).r * triW.y
               + Texture2DSample(Grain, GrainSampler, uvZ * scale).r * triW.z;
float2 nX = Texture2DSample(NormalMap, NormalMapSampler, uvX * scale).rg * 2.0 - 1.0;
float2 nY = Texture2DSample(NormalMap, NormalMapSampler, uvY * scale).rg * 2.0 - 1.0;
float2 nZ = Texture2DSample(NormalMap, NormalMapSampler, uvZ * scale).rg * 2.0 - 1.0;
// Map each sampled slope back along its own U and -V directions in UE.
float3 slopeWS = float3(-nX.x, 0.0, nX.y) * triW.x
               + float3(nY.y, nY.x, 0.0) * triW.y
               + float3(0.0, nZ.x, nZ.y) * triW.z;
// Keep colour and roughness from the same scanned finish. The mesh
// supplies bevels, panel joints and occlusion.
float3 dry = lerp(coat * InkColor.rgb, InkColor.rgb, Painted);
hue = dry * (1.0 - .18 * wetness);
bump = normalize(wn + (slopeWS - wn * dot(slopeWS, wn)));
float rough = clamp(roughMap, .12, .97);
finish = float3(saturate(Coating.x), lerp(rough, .29, wetness), lerp(.44,.255,wetness));
