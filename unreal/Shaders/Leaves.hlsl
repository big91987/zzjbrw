float2 patch = WorldCm.xy*.01;
float variation = .5+.26*sin(dot(patch,float2(.243,.177)))+.24*cos(patch.y*.754);
float3 tone = lerp(float3(.761,1.055,.986),float3(1.195,1.053,.87),variation);
coverage = Texture2DSample(Cutout, CutoutSampler, UvA).r;
float3 spray = Texture2DSample(Diffuse, DiffuseSampler, UvA).rgb;
hue = spray * tone * VertexTint.r * InkColor.rgb * 1.23;
finish = float3(0.,.866,.215);
