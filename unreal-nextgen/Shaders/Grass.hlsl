// A chart across the blade gives the midrib a real tangent frame. The
// original pigment variation and local height travel with each instance.
float2 p = float2(WorldCm.y, -WorldCm.x)*.01;
float patch = .5+.21*sin(p.x*.53+p.y*.63)+.19*sin(p.x*1.72-p.y*.76)+.10*cos(p.x*4.8);
float seed = VertexTint.r;
float lengthM = VertexTint.b;
float tip = saturate(UvA.y);
float2 fiberUV = float2(seed + UvA.x*.013, tip*lengthM + UvB.x);
float3 pigment = Texture2DSample(Blade, BladeSampler, fiberUV).rgb;
float2 grain = Texture2DSample(BladeN, BladeNSampler, fiberUV).rg*2.-1.;
// Older, exposed blades dry out earlier. Each shoot carries its own
// maturity so the transition from green to straw can vary within a tuft.
float maturity = smoothstep(.14,.89,.69*patch + .23*seed + .31*lengthM + .13*tip);
float3 meadow = lerp(float3(.048,.089,.019),float3(.318,.231,.069),maturity);
float3 tissue = lerp(meadow, pigment*float3(.93,1.07,.71),.30);
hue = tissue*lerp(.53,1.15,seed)*lerp(.66,1.06,tip);
// Fold about the long axis. Highlights follow the sun on either side.
float fold = (UvA.x*2.-1.) * (.35-.14*tip);
bump = normalize(float3(fold + grain.x*.23, grain.y*.19, 1.));
ao = lerp(.37,1.,tip);
finish = float3(0.,.83-.12*tip,.19);
