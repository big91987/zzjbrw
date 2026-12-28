// Textured meadow grass blades with root-to-tip ambient occlusion, organic meadow
// patch variation, and normal relief so grass blends seamlessly with the terrain.
float2 p = float2(WorldCm.y, -WorldCm.x) * 0.01;
float patch = 0.5 + 0.22 * sin(p.x * 0.53 + p.y * 0.63) + 0.19 * sin(p.x * 1.72 - p.y * 0.76) + 0.10 * cos(p.x * 4.8);
float3 texCol = Texture2DSample(Blade, BladeSampler, UvA * 1.45 + p * 0.08).rgb;
float2 texN = Texture2DSample(BladeN, BladeNSampler, UvA * 1.45 + p * 0.08).rg * 2.0 - 1.0;
float3 meadowTint = lerp(float3(0.11, 0.16, 0.04), float3(0.42, 0.36, 0.11), patch);
float rootAO = lerp(0.32, 1.24, saturate(UvA.y));
hue = lerp(meadowTint, texCol * float3(0.82, 0.95, 0.54), 0.55) * lerp(0.68, 1.15, UvA.x) * rootAO;
bump = normalize(float3(texN * 0.45, 1.0));
#ifdef UE_MATERIAL
ao = clamp(0.38 + 0.62 * UvA.y, 0.35, 1.0);
#endif
finish = float3(0.0, clamp(0.86 - 0.18 * UvA.y, 0.58, 0.94), 0.18);
