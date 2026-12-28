// Full Godot aged_surface parity + fragment-level triplanar projection + dual-octave
// micro-normal + baked vertex crevice AO (VertexTint.g) & weathering mask (Fourth).
float scale = max(0.05, Coating.z);

#ifdef UE_MATERIAL
// Smooth fragment-level triplanar eliminates all per-vertex axis-snap UV seams on buildings & rocks.
float3 wn = normalize(PixNormalWS);
float3 an = abs(wn);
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
float3 rawSub = Texture2DSample(Worn, WornSampler, uvX * 0.38 + float2(0.23, 0.18)).rgb * triW.x
              + Texture2DSample(Worn, WornSampler, uvY * 0.38 + float2(0.23, 0.18)).rgb * triW.y
              + Texture2DSample(Worn, WornSampler, uvZ * 0.38 + float2(0.23, 0.18)).rgb * triW.z;

// Base normal + 5.7x high-frequency micro-grain normal for crisp close-up masonry/concrete/metal relief.
float2 nX = (Texture2DSample(NormalMap, NormalMapSampler, uvX * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvX * scale * 5.7).rg * 2.0 - 1.0);
float2 nY = (Texture2DSample(NormalMap, NormalMapSampler, uvY * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvY * scale * 5.7).rg * 2.0 - 1.0);
float2 nZ = (Texture2DSample(NormalMap, NormalMapSampler, uvZ * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvZ * scale * 5.7).rg * 2.0 - 1.0);
float2 n = nX * triW.x + nY * triW.y + nZ * triW.z;

float2 wallXY = lerp(float2(wm.x + wm.z * 0.71, -wm.y), float2(wm.x, wm.z), smoothstep(0.58, 0.92, an.z));
float2 chipUV = uvX * triW.x + uvY * triW.y + uvZ * triW.z;
#else
float2 tile = UvA * scale;
float3 coat = Texture2DSample(Diffuse, DiffuseSampler, tile).rgb;
float roughMap = Texture2DSample(Grain, GrainSampler, tile).r;
float3 rawSub = Texture2DSample(Worn, WornSampler, UvA * 0.38 + float2(0.23, 0.18)).rgb;
float2 n = (Texture2DSample(NormalMap, NormalMapSampler, tile).rg * 2.0 - 1.0)
         + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, tile * 5.7).rg * 2.0 - 1.0);
float2 wallXY = float2(UvB.x, -UvB.y);
float2 chipUV = UvA;
#endif

// Rain runoff drips, macro soot clouds, and edge chipping centred on rust scan median 0.78.
float drip = Texture2DSample(Rust, RustSampler, wallXY * float2(0.277, 0.036)).r;
float macro = Texture2DSample(Rust, RustSampler, wallXY * 0.036 + float2(0.26, 0.57)).r;
float chips = Texture2DSample(Rust, RustSampler, chipUV * 0.71).r;

float lightness = dot(coat, float3(0.285, 0.635, 0.080));
float3 paint = lerp(coat, float3(lightness, lightness, lightness) * 1.38, saturate(Coating.x * 2.6)) * InkColor.rgb;
paint *= (1.03 + 0.55 * Coating.x);

float foot = 1.0 - smoothstep(-0.22, 1.45, UvB.y + 1.65 * (chips - 0.78));
float wet = 1.0 - smoothstep(78.0, 148.0, WorldCm.z + 18.0 * (drip - 0.55));
// Baked 3D architectural corner/crevice AO (VertexTint.g) & convex 90-degree edge chamfer wear (1 - VertexTint.b)!
float bakedAO = clamp(VertexTint.g, 0.24, 1.0);
float convexEdge = saturate(1.0 - VertexTint.b);
float score = (0.78 - drip) * 0.75 + (0.78 - macro) * 0.35 + (0.78 - chips) * 0.65 + 0.085 * foot + convexEdge * 0.14;
float damage = smoothstep(0.085, 0.185, score + 0.14 * (1.0 - Fourth));
float patinaMask = saturate(damage * (0.48 + 1.35 * Coating.x) + convexEdge * 0.30 * (0.55 + chips));
float soot = clamp(0.95 + 1.25 * (drip - 0.78) - 0.26 * foot - 0.24 * wet + 0.68 * (macro - 0.78), 0.42, 1.18);

// Subtle poured-concrete architectural formwork panel seams (2.4m x 1.2m) on large non-metallic industrial walls
// so distant power-plant & bridge structures read with crisp structural scale instead of flat boxes!
float panelShade = 1.0;
#ifdef UE_MATERIAL
ao = bakedAO;
if (Coating.x < 0.12)
{
    float wallMask = saturate(1.0 - abs(wn.z) * 1.45);
    if (wallMask > 0.05)
    {
        float2 formGrid = abs(frac(wallXY * float2(0.4167, 0.8333)) - 0.5);
        float seamX = 1.0 - smoothstep(0.478, 0.498, formGrid.x);
        float seamY = 1.0 - smoothstep(0.472, 0.498, formGrid.y);
        float seam = (1.0 - min(seamX, seamY)) * wallMask;
        panelShade = 1.0 - seam * 0.18;
        float2 seamGrad = float2((frac(wallXY.x * 0.4167) > 0.5 ? 1.0 : -1.0) * (1.0 - seamX),
                                 (frac(wallXY.y * 0.8333) > 0.5 ? 1.0 : -1.0) * (1.0 - seamY)) * (wallMask * 0.34);
        n += seamGrad;
    }
}
#endif

hue = lerp(paint, rawSub * 0.84, patinaMask) * soot * panelShade * lerp(0.44, 1.0, bakedAO);
hue = lerp(hue, hue * 1.14 + float3(0.018, 0.017, 0.015), convexEdge * 0.38);
float bumpGain = 0.82 + 0.44 * damage;
bump = normalize(float3(n * float2(bumpGain, -bumpGain), sqrt(max(0.12, 1.0 - saturate(dot(n, n) * 0.35)))));
float finalRough = clamp(lerp(0.38 + 0.54 * roughMap, 0.19, 0.70 * wet) + damage * 0.13 + convexEdge * 0.08 - 0.14 * Coating.x, 0.16, 0.98);
finish = float3(Coating.x * (1.0 - patinaMask * 0.82), finalRough, 0.42);
