float2 thread = UvA*float2(318.,224.);
float level = 1.-smoothstep(.18,1.4,length(fwidth(thread)));
float weave = 1.+.052*sin(thread.x*6.283)*sin(thread.y*6.283)*level;
hue = VertexTint.rgb * float3(.814,.798,.771)*weave;
float leather = smoothstep(.021,.098,VertexTint.r-VertexTint.g)*smoothstep(.011,.095,VertexTint.r);
finish = float3(.0,lerp(.83,.51,leather),.26+.123*leather);
