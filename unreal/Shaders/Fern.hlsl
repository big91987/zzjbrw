float stem = smoothstep(-.04,.46,UvB.x);
coverage = Texture2DSample(Cutout, CutoutSampler, UvA).r;
float3 leaf = Texture2DSample(Diffuse, DiffuseSampler, UvA).rgb;
hue = leaf*float3(1.08,1.135,.933)*(.61+.49*stem);
finish = float3(.0,.843,.234);
