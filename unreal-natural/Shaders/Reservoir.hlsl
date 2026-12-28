// Differentiate the shared displacement, including wakes and wave shoaling.
float2 du = float2(SurfaceUV.z * SurfaceStep, 0.0);
float2 dv = float2(0.0, SurfaceUV.w * SurfaceStep);
float hx = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV + du, 0).r
         - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV - du, 0).r;
float hy = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV + dv, 0).r
         - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV - dv, 0).r;
float2 slope = float2(hx, hy) / (2.0 * SurfaceStep);

// The two wave-number bands share the solver clock and the bank's
// wind fetch. Keep UVs continuous across wraps so the footprint is valid.
float4 chop = Texture2DSample(Chop, ChopSampler, lakeXY * WindUV.x + WindUV.z);
float4 ripples = Texture2DSample(RippleField, RippleFieldSampler, lakeXY * WindUV.y + WindUV.w);
float exposure = waterState.g;
slope += exposure * (chop.gb + ripples.gb);
float variance = max(0., chop.a - dot(chop.gb, chop.gb))
               + max(0., ripples.a - dot(ripples.gb, ripples.gb));
float turbulence = saturate(waterState.a);

// Whitewater depends on air entrained by the solver. Strain breaks up a
// patch as the disturbed surface relaxes, including in still air.
float churn = max(0.0, waterState.b - swellMetres) * 1.6 + length(slope) * 2.3;
float foam = turbulence * (0.35 + 0.65 * smoothstep(0.03, 0.68, churn));
bump = normalize(float3(-slope * smoothstep(0.2, 9.0, WaterDepthCm), 1.0));
hue = float3(0.49, 0.54, 0.53);
coverage = foam * 0.82;
// UE squares perceptual roughness to get the microfacet width. Transfer
// unresolved directional slope variance to the two axes of the specular lobe.
float width = exposure * sqrt(.5 * variance);
float rough = sqrt(max(.003, width));
finish = float3(0.0, lerp(rough, 0.67, foam), lerp(0.255, 0.18, foam));
