// Aerated whitewater spillway cascade with multi-frequency turbulent streaks
// and matte foam roughness so it looks like churning water rather than metal.
float x = (UvA.x - 0.5) * 4.107;
float t = TickTime - UvB.x * 1.15;
float edge = 1.0 - smoothstep(1.55, 2.04, abs(x));
float s1 = sin(x * 19.3 + sin(t * 7.4 + x * 3.1) * 1.8);
float s2 = cos(x * 43.7 - t * 14.2 + sin(x * 8.5) * 1.4);
float s3 = sin(x * 89.0 - t * 23.5);
float streak = saturate(0.50 + 0.26 * s1 + 0.16 * s2 + 0.10 * s3);
float aeration = saturate(0.32 + 0.44 * streak + 0.36 * saturate(UvB.x * 0.85) + 0.30 * (1.0 - smoothstep(0.0, 1.15, UvB.y)) + 0.22 * (1.0 - edge));
hue = lerp(float3(0.016, 0.068, 0.076), float3(0.76, 0.83, 0.86), aeration);
bump = normalize(float3(0.32 * (s1 * 0.6 + s2 * 0.4), 0.24 * s3, 1.0));
finish = float3(0.0, lerp(0.08, 0.80, aeration), lerp(0.255, 0.16, aeration));
