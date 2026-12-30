// Plan 3 Photoscanned PolyHaven / Megascans cliff outcrops, boulders & glTF props (Bedrock):
// Uses authored scan UVs with ARM (R=AO, G=Roughness, B=Metallic), detailed normal map,
// triplanar strata rim blending on unscanned cliff skirts (Coating.z > 1.5, UvB.x),
// and reservoir shoreline wet film on cliff/rock landforms (Coating.z >= 0.75).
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

// A rock scan's hidden back is closed down to the terrain by a skirt.
// Use a continuous bed there. Loose gravel belongs on horizontal talus.
if (Coating.z > 1.5 && UvB.x > 0.0)
{
    float rimWeight = smoothstep(0.0, .08, UvB.x);
    float3 tw = pow(max(abs(gn), 0.01), 4.0);
    tw /= (tw.x + tw.y + tw.z);
    float3 q = float3(pm.x, -pm.y, pm.z) / 4.8;
    float3 rock = Texture2DSample(Strata, StrataSampler, q.zy).rgb * tw.x
                + Texture2DSample(Strata, StrataSampler, q.xz).rgb * tw.y
                + Texture2DSample(Strata, StrataSampler, q.xy).rgb * tw.z;
    float2 nx = Texture2DSample(Fissure, FissureSampler, q.zy).rg*2.-1.;
    float2 ny = Texture2DSample(Fissure, FissureSampler, q.xz).rg*2.-1.;
    float2 nz = Texture2DSample(Fissure, FissureSampler, q.xy).rg*2.-1.;
    float3 gradient = float3(-nx.x, 0., nx.y)*tw.x
                    + float3(ny.y, ny.x, 0.)*tw.y
                    + float3(0., nz.x, nz.y)*tw.z;
    float2 local = mul(Parameters.TangentToWorld,gradient).xy;
    float mineral = dot(rock,float3(.2126,.7152,.0722));
    baseCol = lerp(baseCol,lerp(mineral.xxx,rock,.21),rimWeight);
    scanRough = lerp(scanRough,.76,rimWeight);
    scanAO = lerp(scanAO,bakedVtxAO,rimWeight);
    scanN = lerp(scanN,local*float2(1.,-1.),rimWeight);
    scanMetal *= 1. - rimWeight;
}

// A freshly fractured face follows object-local coordinates as it tumbles.
bool stone = Coating.z >= .75;
if (UvB.x < -.9)
{
    float3 rock = Texture2DSample(Strata, StrataSampler, UvA*.48).rgb;
    float mineral = dot(rock,float3(.2126,.7152,.0722));
    baseCol = stone ? lerp(mineral.xxx,rock,.14) : Texture2DSample(Talus, TalusSampler, UvA).rgb;
    scanN = Texture2DSample(Fissure, FissureSampler, UvA*.48).rg*2.-1.;
    scanMetal = 0.;
    scanRough = .8;
    scanAO = 1.;
}

// Preserve the scan's albedo, creases and rounded edges. Sub-grain slopes
// add roughness to exposed stone, including moving fracture pieces.
if (stone)
{
    float2 grain = Texture2DSample(Fissure,FissureSampler,UvA*6.7).rg*2.-1.;
    scanN += .23*grain;
    scanRough = clamp(scanRough + .065*dot(grain,grain),.32,.98);
    if (all(fieldUV >= 0.) && all(fieldUV <= 1.) && waterState.b > -.449)
    {
        // Capillary rise is greater in porous recesses. The glossy free
        // film stays below that damp fringe as the wave draws back.
        float pore = saturate(2.*(1.-scanAO) + .4*length(grain) + .36*scanRough);
        wetness = 1. - smoothstep(-.012, .065 + .19*pore, clearance);
    }
}
float saturation = wetness*(1.-scanMetal);
baseCol *= 1.-.34*saturation;
float film = saturate(1.-smoothstep(-.018,.045,clearance))*saturation;
scanRough = lerp(scanRough,.21+.15*arm.g,film);
scanN *= 1.-.28*film;
ao = scanAO;
#endif

hue = baseCol;
float nGain = 0.95;
bump = normalize(float3(scanN * float2(nGain, -nGain), 1.0));
finish = float3(scanMetal, scanRough, 0.38);
