float3 baseCol = Texture2DSample(Diffuse, DiffuseSampler, UvA).rgb * InkColor.rgb;
float3 arm = Texture2DSample(ARM, ARMSampler, UvA).rgb;
float2 scanN = Texture2DSample(NormalMap, NormalMapSampler, UvA).rg * 2.0 - 1.0;

float scanAO = Coating.z < .20 ? 1.0 : saturate(arm.r);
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
        float3 q = float3(pm.x, -pm.y, pm.z) * 0.132;
        float3 talusCol = Texture2DSample(Talus, TalusSampler, q.zy).rgb * tw.x
                        + Texture2DSample(Talus, TalusSampler, q.xz).rgb * tw.y
                        + Texture2DSample(Talus, TalusSampler, q.xy).rgb * tw.z;
        float2 fN = (Texture2DSample(Fissure, FissureSampler, q.zy).rg * 2.0 - 1.0) * tw.x
                  + (Texture2DSample(Fissure, FissureSampler, q.xz).rg * 2.0 - 1.0) * tw.y
                  + (Texture2DSample(Fissure, FissureSampler, q.xy).rg * 2.0 - 1.0) * tw.z;
        baseCol = lerp(baseCol, talusCol, rimWeight);
        scanRough = lerp(scanRough, 0.78, rimWeight);
        scanAO = lerp(scanAO, 1.0, rimWeight);
        scanN = lerp(scanN, fN * 0.81, rimWeight);
        scanMetal = lerp(scanMetal, 0.0, rimWeight);
    }
}

// Wetting follows the local water history for rocks, piers and mobile props.
baseCol *= 1.0 - .21 * wetness;
scanRough = lerp(scanRough, .27, wetness);
ao = scanAO;
#endif

hue = baseCol;
// At a distance unresolved normal detail contributes to roughness.
float footprint = max(length(ddx(WorldCm)), length(ddy(WorldCm)));
float unresolved = smoothstep(1.5, 12.0, footprint);
float nGain = lerp(0.78, 0.40, unresolved);
scanRough = min(0.97, scanRough + unresolved * 0.07);
bump = normalize(float3(scanN * float2(nGain, -nGain), 1.0));
finish = float3(scanMetal, scanRough, lerp(.4,.255,wetness));
