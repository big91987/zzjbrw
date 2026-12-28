float2 p = float2(WorldCm.y,-WorldCm.x)*.01;
float2 wp = WorldCm.xy*.01;
float t = TickTime;
float gust = .62*sin(p.x*.36+p.y*.411+1.71*t)+.33*cos(.76*p.x-.51*p.y+2.93*t);
float3 offsetCm = float3(0,0,0);
#if defined(RW_Reservoir)
    // Synchronized in world XY with Reservoir.hlsl swell and damped cleanly to zero at the shoreline.
    float level = 1.5*sin(dot(wp,float2(.31,.14))-1.45*t)
        + .95*sin(dot(wp,float2(.54,-.37))-2.05*t)
        + .55*sin(dot(wp,float2(-.42,.78))-2.62*t);
    offsetCm.z = level * smoothstep(.06,.65,UvB.x);
#elif defined(RW_Leaves)
    float sway = VertexTint.b*(6.85*gust+1.04*sin(p.y+3.83*t+WorldCm.z*.013));
    offsetCm = float3(-.38*sway,sway,-.021*sway*sway);
#elif defined(RW_Grass)
    float blade = UvA.y*UvA.y;
    float sweep = (3.1*gust+1.76*sin(p.x*.82+.39*p.y+1.9*t)+2.02)*blade;
    offsetCm = float3(-.32*sweep,sweep,-1.28-.036*sweep*sweep);
#elif defined(RW_Fern)
    float tip = smoothstep(.023,.71,UvB.x);
    offsetCm = float3(-.94*gust,2.11*gust,0.)*tip;
#elif defined(RW_Rush)
    float stalk = UvB.y*UvB.y;
    float lean = (4.35*gust+1.8)*stalk;
    offsetCm = UvB.x>.5 ? float3(0.,0.,.85*sin(dot(wp,float2(.31,.14))-1.45*t))
                         : float3(-.311*lean,lean,-.012*lean*lean);
#elif defined(RW_Spillway)
    float stream = UvA.x*32.0+2.14*sin(UvA.x*9.31+t);
    offsetCm.x = -(.6+3.8*max(0.,UvB.x))*sin(stream+11.*(t-UvB.x));
#endif
return offsetCm;
