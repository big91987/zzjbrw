float2 texel = UvA * max(0.1, Coating.z);
hue = InkColor.rgb * Texture2DSample(Diffuse, DiffuseSampler, texel).rgb;
finish = float3(Coating.x, Coating.y, .32);
