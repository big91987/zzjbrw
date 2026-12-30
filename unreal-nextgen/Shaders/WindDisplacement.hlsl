// The vertical displacement is sampled at mesh scale. The fragment
// shader retains finer components of the same field for the water normal.
float2 uv = lakeXY * WindUV.x + WindUV.z;
float mip = log2(lerp(.12,.24,smoothstep(1.2, 2.8, UvB.x)) * WindUV.x/(2.*WindUV.z));
float height = Texture2DSampleLevel(Chop, ChopSampler, uv, mip).r;
return float3(0, 0, (swellMetres + waterState.g * height) * 100.);
