coverage = Texture2DSample(Cutout, CutoutSampler, UvA).r;
hue = Texture2DSample(Diffuse, DiffuseSampler, UvA).rgb * InkColor.rgb;
finish = float3(0., Coating.y, .30);
