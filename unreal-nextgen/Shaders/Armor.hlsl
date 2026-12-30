// Panel coordinates in part-local metres. The source tank has no atlas
// for its procedural boxes. A moving wheel and turret keep their own finish.
float3 localP = float3(UvA.x - .873 * UvB.x, UvB.y, UvB.x);
float3 p = localP * .865;
float2 uv = UvA * .865;
float3 w = float3(VertexTint.b, Fourth, saturate(1. - VertexTint.b - Fourth));
w /= max(.001, w.x + w.y + w.z);
float grit = dot(w, float3(
    Texture2DSample(Grain, GrainSampler, p.zy).r,
    Texture2DSample(Grain, GrainSampler, p.xz).r,
    Texture2DSample(Grain, GrainSampler, p.xy).r));
float streak = Texture2DSample(Grain, GrainSampler, float2(2.12*(p.x+p.z), p.y*.32)).r;
float scratch = Texture2DSample(Grain, GrainSampler, uv*3.79).r;
float3 oxide = Texture2DSample(Oxide, OxideSampler, uv*.687).rgb;
float3 dust = Texture2DSample(Dust, DustSampler, uv*1.16).rgb;
float2 relief = Texture2DSample(PlateN, PlateNSampler, uv*1.37).rg*2.-1.;

// Exposed steel follows the meshed edges. Water stains collect on painted
// panels and in joints. No light direction or baked shadow enters the paint.
float cavity = saturate(1. - VertexTint.g);
float edge = smoothstep(.45,.97,VertexTint.r);
float enamel = Coating.z;
float2 panel = float2(localP.x + .736*localP.z, -localP.y + w.y*.783*localP.z);
float wash = Texture2DSample(Wash, WashSampler, panel*float2(.604,.367)+.039*(float2(grit,scratch)-.78)).r;
float runout = (1.-smoothstep(.022,.139,wash))*(.427+.516*grit);
float chip = smoothstep(.83,.983,scratch*.341+grit*.5+edge*.178);
float rubbed = chip*edge;
float corrosion = smoothstep(.83,.986,cavity*.27+grit*.4+streak*.41+scratch*.173);
float rust = saturate(.055+.70*corrosion+.34*chip+.25*runout)*enamel;
float silt = saturate(.07+.27*cavity+(.28+.21*scratch)*(1.-smoothstep(.12,1.35,localP.y)));
silt *= lerp(.38,.74,saturate(Coating.x+enamel));

float3 paint = InkColor.rgb*(.48+.44*grit+.22*streak+.10*scratch);
paint *= lerp(1.,clamp(.88+.94*wash-.14*runout,.62,1.16),enamel);
paint = lerp(paint,oxide*.87,rust);
paint = lerp(paint,float3(.317,.302,.26),rubbed*.71);
hue = lerp(paint,dust*.64,silt);
ao = 1. - .68*cavity;
float metal = lerp(Coating.x,.78,rubbed)*(1.-silt)*(1.-rust);
float rough = Coating.y+.34*(grit-.77)+.21*(scratch-.77)+.23*silt+.17*rust-.15*rubbed;
finish = float3(metal, clamp(rough,.19,.94), .48);
bump = normalize(float3(relief * float2(1.,-1.) * (.64+.66*rust), 1.));
coverage = .245*enamel*(1.-rust)*(1.-rubbed)*(1.-silt);
