// Rolled industrial & town window glass: subtle grime streaks, crisp reflection
// coat, and optional warm interior lantern glow (encoded in Coating.z).
float2 p = UvA;
float dust = Texture2DSample(Grime, GrimeSampler, p * float2(0.28, 0.18)).r;
float film = Texture2DSample(Grime, GrimeSampler, p * float2(0.69, 0.09)).r;
float streak = Texture2DSample(Grime, GrimeSampler, p * float2(1.33, 0.07)).r;
float grimeMask = smoothstep(0.62, 0.88, film * 0.55 + dust * 0.45);
float3 darkGlass = lerp(float3(0.015, 0.038, 0.046), float3(0.075, 0.095, 0.088), grimeMask);
float lamp = saturate(Coating.z);
hue = lerp(darkGlass, InkColor.rgb * (0.85 + 0.45 * film), lamp * 0.65);
bump = normalize(float3((streak - 0.75) * 0.08, (film - 0.77) * 0.08, 1.0));
finish = float3(saturate(Coating.x * (1.0 - 0.45 * grimeMask)), clamp(0.08 + grimeMask * 0.26, 0.06, 0.52), 0.55);
