// The survey stores an independent maturity sample per blade.
float age = saturate(UvA.x);
hue = lerp(float3(.057, .098, .026), float3(.245, .180, .066), age * age);
finish = float3(0., Coating.y, .29);
