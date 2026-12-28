// Physically calibrated & optically natural UE5 Single Layer Water:
// - True alpine lake scattering & absorption (translucent turquoise shallows -> deep sapphire-slate basin)
// - Seamless PlanarReflection WITHOUT sky-alpha stencil cutout (preserves reflected SkyAtmosphere, clouds & fog!)
// - Microfacet slope-roughness attenuated grazing Fresnel (prevents unnatural glowing liquid-mercury chrome sheet!)
// - Natural distance roughness broadening for warm dancing sun-glitter path across ripples.
float2 p = UvA;
float2 wp = WorldCm.xy * 0.01;
float t = TickTime;

#ifdef UE_MATERIAL
float depthM = max(0.0, WaterDepthCm * 0.01);
#else
float depthM = max(0.0, UvB.x);
#endif

float shoreFade = smoothstep(0.0, 0.28, depthM);
float deep = smoothstep(0.10, 3.4, depthM);
float footprint = max(length(ddx(wp)), length(ddy(wp)));
float distAtten = 1.0 / (1.0 + footprint * 2.2);

#ifdef UE_MATERIAL
// 4 counter-scrolling, rotated octaves of seamless multi-scale wave normal map + wind-gust patches.
float3 meta = Texture2DSample(WaterNoise, WaterNoiseSampler, wp * 0.014 + float2(t * 0.007, -t * 0.005)).rgb;
float gust = 0.52 + 0.48 * meta.b;

float2 uv1 = wp * 0.034 + float2(t * 0.018, t * 0.009);
float2 r2 = float2(wp.x * 0.866 - wp.y * 0.5, wp.x * 0.5 + wp.y * 0.866);
float2 uv2 = r2 * 0.105 + float2(-t * 0.029, t * 0.023);
float2 r3 = float2(wp.x * 0.60 + wp.y * 0.80, -wp.x * 0.80 + wp.y * 0.60);
float2 uv3 = r3 * 0.34 + float2(t * 0.046, -t * 0.038);
float2 uv4 = wp * 1.05 + float2(-t * 0.072, -t * 0.054);

float2 n1 = Texture2DSample(WaterWaveN, WaterWaveNSampler, uv1).rg * 2.0 - 1.0;
float2 n2 = Texture2DSample(WaterWaveN, WaterWaveNSampler, uv2).rg * 2.0 - 1.0;
float2 n3 = Texture2DSample(WaterWaveN, WaterWaveNSampler, uv3).rg * 2.0 - 1.0;
float2 n4 = Texture2DSample(WaterWaveN, WaterWaveNSampler, uv4).rg * 2.0 - 1.0;

float2 slope = (n1 * 0.22 + n2 * 0.19 * gust + n3 * 0.14 * gust * distAtten + n4 * 0.09 * distAtten) * shoreFade;

// Delicate lacy shoreline & obstacle contact foam + wind-gust micro-foam wisps.
float cellA = Texture2DSample(WaterNoise, WaterNoiseSampler, wp * 0.38 + float2(t * 0.035, -t * 0.025)).r;
float cellB = Texture2DSample(WaterNoise, WaterNoiseSampler, r2 * 0.88 - float2(t * 0.05, t * 0.04)).r;
float lacy = saturate(cellA * 0.62 + cellB * 0.54);
float contactBand = (1.0 - smoothstep(0.015, 0.22, depthM)) * smoothstep(0.002, 0.035, depthM);
float contactFoam = smoothstep(0.48, 0.86, lacy + contactBand * 0.38) * contactBand;
#else
float w1 = dot(wp, float2(0.31, 0.14)) - 1.45 * t;
float w2 = dot(wp, float2(0.54, -0.37)) - 2.05 * t;
float gust = 0.7;
float2 slope = (float2(0.31, 0.14) * 0.06 * cos(w1) + float2(0.54, -0.37) * 0.05 * cos(w2)) * shoreFade * distAtten;
float lacy = 0.5;
float contactFoam = (1.0 - smoothstep(0.02, 0.18, depthM)) * 0.25;
#endif

// Spillway whitewater outfall plume below the sluice gate.
float2 boil = (p - float2(-99.814, -119.22)) * float2(0.42, 0.62);
float boilDist = length(boil);
float froth = (1.0 - smoothstep(0.22, 2.15, boilDist + 0.22 * (lacy - 0.5))) * smoothstep(0.18, 0.72, lacy + 0.35 * (1.0 - saturate(boilDist * 0.5)));
float foam = saturate(contactFoam * 0.66 + froth * 0.88);

// World-space normal (bTangentSpaceNormal = false on M_Reservoir).
bump = normalize(float3(-slope.x * (0.65 + 0.35 * deep), -slope.y * (0.65 + 0.35 * deep), 1.0));

// Subtle alpine glacial mineral subsurface reflectance so shadowed lake water receives natural Lumen sky GI
// (rich deep teal-sapphire instead of pitch-black ink), blending into aerated whitewater foam.
float3 bodyScatter = lerp(float3(0.014, 0.046, 0.050), float3(0.008, 0.028, 0.040), deep) * shoreFade;
hue = lerp(bodyScatter, float3(0.78, 0.83, 0.85), foam);
coverage = 1.0;

// Realistic ripple slope roughness: broadens sun specular into a natural shimmering sun-glitter path
// instead of a synthetic mirror pinpoint, and softens distant wave reflections naturally.
float distVar = saturate(footprint * 0.075) * 0.068;
float waterRough = clamp(0.036 + 0.026 * gust + distVar, 0.032, 0.132);
finish = float3(0.0, lerp(waterRough, 0.84, foam), lerp(0.255, 0.14, foam));

#if defined(UE_MATERIAL) && defined(SINGLE_LAYER_WATER_NO_DISCARD) && defined(UseBasePassSkylight)
{
    float3 twPos = Parameters.WorldPosition_CamRelative;
    float3 V = normalize(CamVecWS);
    float3 camToPix = -V;
    float3 reflN = normalize(lerp(float3(0.0, 0.0, 1.0), bump, 0.52 * distAtten + 0.18));

    float3 skyFallback = max(float3(0.0, 0.0, 0.0), TextureCubeSampleLevel(
        OpaqueBasePass.Shared.Reflection.SkyLightCubemap,
        OpaqueBasePass.Shared.Reflection.SkyLightCubemapSampler,
        reflect(camToPix, reflN), 1.35).rgb * ResolvedView.SkyLightColor.rgb);

    float3 reflCol = skyFallback;
    if (abs(dot(OpaqueBasePass.Shared.PlanarReflection.ReflectionPlane.xyz, 1.0)) > 0.0001)
    {
        float3 planeN = OpaqueBasePass.Shared.PlanarReflection.ReflectionPlane.xyz;
        float planeDist = dot(OpaqueBasePass.Shared.PlanarReflection.ReflectionPlane, float4(twPos, -1.0));
        float distFade = 1.0 - saturate(abs(planeDist) * OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionParameters.x
                                        + OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionParameters.y);

        float3 toOrigin = twPos - OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionOrigin.xyz;
        float xDist = dot(toOrigin, OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionXAxis.xyz);
        float yDist = dot(toOrigin, OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionYAxis.xyz);
        float xFade = saturate((OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionXAxis.w - abs(xDist))
                               * OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionParameters.x);
        float yFade = saturate((OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionYAxis.w - abs(yDist))
                               * OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionParameters.x);
        float prFade = distFade * xFade * yFade;

        if (prFade > 0.001)
        {
            float3 mirroredCam = reflect(camToPix, -planeN);
            float3 mirroredN = normalize(mul(reflN, OpaqueBasePass.Shared.PlanarReflection.InverseTransposeMirrorMatrix).xyz);
            float3 mirroredRefl = reflect(mirroredCam, mirroredN);
            float3 spherePos = twPos + mirroredRefl * OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionParameters.z;
            float3 viewSphere = mul(float4(spherePos, 1.0), ResolvedView.TranslatedWorldToView).xyz;
            float4 clipSphere = mul(float4(viewSphere, 1.0), OpaqueBasePass.Shared.PlanarReflection.ProjectionWithExtraFOV[0]);

            float2 rawNDC = clipSphere.xy / max(0.0001, clipSphere.w);
            float2 bound = OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionScreenBound;
            float2 edgeMargin = saturate((bound - abs(rawNDC)) * 9.0);
            float guardFade = smoothstep(0.0, 1.0, min(edgeMargin.x, edgeMargin.y));
            float2 ndc = clamp(rawNDC, -bound, bound);
            float4 sb = OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionScreenScaleBias[0];
            float2 prUV = ndc * sb.xy + sb.zw;

            // CRITICAL: Do NOT mask by prSample.a! PlanarReflectionTexture RGB already contains the exact rendered
            // SkyAtmosphere, sun glow, VolumetricClouds & HeightFog.
            float3 prRGB = max(float3(0.0, 0.0, 0.0), Texture2DSampleLevel(
                OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionTexture,
                OpaqueBasePass.Shared.PlanarReflection.PlanarReflectionSampler,
                prUV, 0.0).rgb);

            reflCol = lerp(skyFallback, prRGB, prFade * guardFade);
        }
    }

    // Wave-facet effective dielectric Fresnel (IOR 1.333): tilted micro-ripples preserve ~6.5% sky reflection
    // at steeper look-down angles while roughness & aerial distance cap grazing reflection naturally.
    float NoV = clamp(dot(bump, V), 0.02, 1.0);
    float camDistM = length(twPos) * 0.01;
    float eta2 = 1.333 * 1.333;
    float trans = sqrt(eta2 - 1.0 + NoV * NoV);
    float2 inc = NoV * float2(1.0, eta2);
    float2 r = (inc - trans) / (inc + trans);
    float rawFresnel = 0.5 * dot(r, r);
    float waveFacetFresnel = max(rawFresnel, 0.062 + 0.19 * pow(1.0 - NoV, 2.6));
    float grazingCap = lerp(0.70, 0.36, saturate(waterRough * 5.2)) * lerp(1.0, 0.62, smoothstep(110.0, 460.0, camDistM));
    float effFresnel = min(waveFacetFresnel, grazingCap);

    float shoreClarity = smoothstep(0.02, 0.30, depthM);
    waterReflect = reflCol * float3(0.91, 0.96, 1.0) * (effFresnel * shoreClarity * (1.0 - foam * 0.90));
}
#endif
