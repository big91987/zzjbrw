// Weathered canvas, timber, sacks, and awnings with normal relief and baked vertex AO.
float2 texel = UvA * max(0.1, Coating.z);
float3 fiber = Texture2DSample(Diffuse, DiffuseSampler, texel).rgb;
float2 n = Texture2DSample(Bump, BumpSampler, texel * 1.8).rg * 2.0 - 1.0;
float fade = smoothstep(0.3, 3.7, UvB.y);
float thread = saturate(1.0 - 58.0 * length(fwidth(texel)));
float crossgrain = sin(texel.x * 319.0) * cos(texel.y * 301.0);
float bakedAO = clamp(VertexTint.g, 0.30, 1.0);
#ifdef UE_MATERIAL
ao = bakedAO;
#endif
hue = InkColor.rgb * fiber * (0.78 + 0.22 * fade + 0.045 * crossgrain * thread) * lerp(0.55, 1.0, bakedAO);
bump = normalize(float3(n * 0.48 + float2(crossgrain * 0.08 * thread, 0.0), 1.0));
finish = float3(0.0, clamp(Coating.y - 0.08 * fade, 0.68, 0.98), 0.20);
