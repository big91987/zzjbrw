// Dynamic volume in metres. UE integrates extinction and emission along
// the ray in centimetres and applies incident lighting and shadowing.
float3 uv = (WorldCm - CenterCm) * InvExtentCm + 0.5;
float4 voxel = Texture3DSampleLevel(Aerosol, AerosolSampler, saturate(uv), 0);
float density = max(0., voxel.r);
float2 scatter = saturate(voxel.gb / max(density, 1.e-5));
extinction = density * 0.01;
radiance = FlameRGB * (voxel.a * 10.0);
return float3(scatter.x, (scatter.x + scatter.y)*.5, scatter.y);
