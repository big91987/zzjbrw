float2 p = WorldCm.xy * .01;
float t = TickTime;
float3 offsetCm = float3(0,0,0);
// Use the same travelling gusts as the water, then bend each plant
// according to its rigidity and its distance from the anchored root.
float2 dir = Breeze.xy;
float along = dot(p, dir) - t * Breeze.z;
float across = dot(p, float2(-dir.y, dir.x));
float gust = 1.0 + .24 * sin(.19 * along + .09 * across) + .16 * sin(.36 * along - .23 * across);
float wind = Breeze.z * .25;
float flutter = sin(.91 * along - .83 * across + .014 * WorldCm.z);
#if defined(RW_Leaves) || defined(RW_Needles)
    // The stem and its attached foliage share a root and compliance.
    float sway = saturate(UvB.x) * wind * (3.35 * gust * gust + .82 * flutter);
    offsetCm = float3(dir * sway, -.006 * sway * sway);
#elif defined(RW_Grass)
    float blade = saturate(UvA.y);
    float lengthCm = max(1.,UvB.x);
    float load = wind*wind*(gust*gust + .14*flutter);
    float angle = min(.66, .094*load*pow(lengthCm/31.,1.65) / (1.+.34*UvB.y));
    float bend = blade*angle;
    offsetCm = lengthCm*blade*float3(dir*sin(bend), cos(bend)-1.);
#elif defined(RW_Fern)
    float tip = smoothstep(.023, .71, UvB.x);
    float bend = tip * wind * (2.45 * gust + .92 * flutter);
    offsetCm = float3(dir * bend, -.016 * bend * bend);
#elif defined(RW_Rush)
    float stalk = UvB.y * UvB.y;
    float lean = stalk * wind * (6.7 * gust * gust + .83 * flutter);
    float2 uv = SurfaceUV.xy + p * SurfaceUV.zw;
    float rise = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, uv, 0).r;
    offsetCm = UvB.x > .5 ? float3(0., 0., rise*100.) : float3(dir * lean, -.006 * lean * lean);
#endif
return offsetCm;
