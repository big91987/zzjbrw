// Plan 3 Photoscanned PolyHaven / Megascans cliff outcrops, boulders & glTF props (Bedrock):
// Uses authored scan UVs with ARM (R=AO, G=Roughness, B=Metallic), detailed normal map,
// triplanar strata rim blending on unscanned cliff skirts (Coating.z > 1.5, UvB.x),
// and reservoir shoreline dampness + moss/algae band on cliff/rock landforms (Coating.z >= 0.75).
float3 baseCol = Texture2DSample(Diffuse, DiffuseSampler, UvA).rgb * InkColor.rgb;
float3 arm = Texture2DSample(ARM, ARMSampler, UvA).rgb;
float2 scanN = Texture2DSample(NormalMap, NormalMapSampler, UvA).rg * 2.0 - 1.0;

float bakedVtxAO = clamp(VertexTint.g, 0.28, 1.0);
float rawAO = (Coating.z < 0.20) ? bakedVtxAO : (arm.r * bakedVtxAO);
float scanAO = clamp(rawAO, 0.20, 1.0);
float roughScale = (Coating.z < 0.75) ? clamp(Coating.y, 0.35, 1.15) : 1.0;
float minRough = (Coating.z < 0.75) ? 0.14 : 0.32;
float scanRough = clamp(max(minRough, arm.g * roughScale), 0.14, 0.98);
float scanMetal = saturate(arm.b * Coating.x);

#ifdef UE_MATERIAL
float3 wn = normalize(PixNormalWS);
// Godot metres: X = WorldCm.y*0.01, Y(up) = WorldCm.z*0.01, Z = -WorldCm.x*0.01
float3 pm = float3(WorldCm.y, WorldCm.z, -WorldCm.x) * 0.01;
float3 gn = float3(wn.y, wn.z, -wn.x);

// Seamless triplanar rock strata transition on cliff top skirts (Coating.z > 1.5 indicates rim skirt surface).
if (Coating.z > 1.5)
{
    float rimWeight = smoothstep(0.0, 0.014, UvB.x);
    if (rimWeight > 0.005)
    {
        float3 tw = pow(max(abs(gn), 0.01), 4.0);
        tw /= (tw.x + tw.y + tw.z);
        float3 q = float3(pm.x, -pm.y + sin(pm.z * 0.61) * 0.21, pm.z) * 0.132;
        float3 talusCol = Texture2DSample(Talus, TalusSampler, q.zy).rgb * tw.x
                        + Texture2DSample(Talus, TalusSampler, q.xz).rgb * tw.y
                        + Texture2DSample(Talus, TalusSampler, q.xy).rgb * tw.z;
        float bedding = 0.5 + 0.5 * cos(pm.y * 3.26 + pm.z * 0.37 + talusCol.g * 4.11);
        talusCol *= (0.85 + 0.21 * bedding);
        float2 fN = (Texture2DSample(Fissure, FissureSampler, q.zy).rg * 2.0 - 1.0) * tw.x
                  + (Texture2DSample(Fissure, FissureSampler, q.xz).rg * 2.0 - 1.0) * tw.y
                  + (Texture2DSample(Fissure, FissureSampler, q.xy).rg * 2.0 - 1.0) * tw.z;
        baseCol = lerp(baseCol, talusCol * float3(0.88, 0.85, 0.82), rimWeight);
        scanRough = lerp(scanRough, 0.78, rimWeight);
        scanAO = lerp(scanAO, 0.85 * bakedVtxAO, rimWeight);
        scanN = lerp(scanN, fN * 1.10, rimWeight);
        scanMetal = lerp(scanMetal, 0.0, rimWeight);
    }
}

// Reservoir shoreline waterline dampness & organic moss/algae fringe on cliff/boulder landforms (water_y = 0.80m).
if (Coating.z >= 0.75)
{
    float hAboveWater = pm.y - 0.80;
    float pore = 1.0 - arm.r;
    float tideLine = hAboveWater - pore * 0.32 - 0.20 * arm.g - 0.06 * sin(2.4 * pm.z + pm.x);
    float wetBand = 1.0 - smoothstep(0.05, 0.68, tideLine);
    float mossBand = smoothstep(-0.22, 0.12, tideLine) * (1.0 - smoothstep(0.24, 0.92, tideLine));
    float3 mossTint = float3(0.46, 0.63, 0.35) * (0.72 + baseCol.g);
    baseCol = lerp(baseCol, baseCol * mossTint, mossBand * 0.78) * (1.0 - wetBand * 0.42);
    scanRough = lerp(scanRough, 0.15 + 0.16 * arm.g, wetBand);
}
ao = scanAO;
#endif

hue = baseCol * lerp(0.50, 1.0, scanAO);
float nGain = 0.95;
bump = normalize(float3(scanN * float2(nGain, -nGain), 1.0));
finish = float3(scanMetal, scanRough, 0.38);
