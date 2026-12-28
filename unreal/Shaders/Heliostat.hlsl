// Fresnel solar plant heliostat mirror panels: segmented silvered glass cells
// with weathered oxide frame borders so UE Lumen & Sky reflections gleam naturally.
float2 p = UvA;
float2 cell = frac(p / float2(1.324, 1.037) + float2(0.0, 0.5));
float2 b = min(cell, 1.0 - cell);
float rim = min(b.x, b.y);
float dust = Texture2DSample(Grime, GrimeSampler, p * float2(0.39, 0.22)).r;
float film = Texture2DSample(Grime, GrimeSampler, p * float2(0.77, 0.09)).r;
float streak = Texture2DSample(Grime, GrimeSampler, p * float2(4.37, 0.30)).r;
float tarnish = smoothstep(0.66, 0.88, dust * 0.51 + film * 0.33 + streak * 0.16);
float frameMask = 1.0 - smoothstep(0.030, 0.082, rim + 0.08 * (film - 0.77));
float3 mirrorTint = InkColor.rgb * (0.94 - 0.22 * tarnish);
float3 rustyFrame = lerp(float3(0.065, 0.038, 0.025), float3(0.22, 0.16, 0.10), streak);
hue = lerp(mirrorTint, rustyFrame, frameMask);
bump = normalize(float3((streak - 0.75) * 0.06, (film - 0.77) * 0.06, 1.0));
finish = float3(lerp(0.94, 0.25, frameMask), lerp(0.07 + 0.20 * tarnish, 0.78, frameMask), 0.65);
