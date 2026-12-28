// Millimetres in the head artist's UV space. Filter the thin strokes across
// a pixel so the cheek markings survive a transition from closeup to gameplay.
float2 p = (UvA-.5)*500.;
float x = abs(p.x);
float y = p.y;
float aa = clamp(.61*length(fwidth(p)),.21,3.4);
float2 orbit = float2((x-31.)/19.,(y-42.+.12*(31.-x))/9.);
float2 side = float2((x-8.)/5.,(y-12.)/16.);
float2 chin = float2(x/10.8,(y+33.6)/2.12);
float shade = .51*exp(-dot(orbit,orbit))+.27*exp(-dot(side,side))+.36*exp(-dot(chin,chin));
shade += .28*smoothstep(46.,69.,x)*smoothstep(-30.,31.,y);
float3 skin = VertexTint.rgb * float3(.947,.868,.821);
skin *= lerp(float3(1.,1.,1.),float3(.56,.307,.287),saturate(shade));
float nose = length((p-float2(-1.11,1.71))/float2(2.21,1.42));
skin += float3(.104,.067,.041)*(1.-smoothstep(.4,1.1,nose));
float u = saturate((24.6-y)/80.5);
float arc = 32.+28.4*u-20.2*u*u;
float bands = min(abs(x-arc),abs(abs(x-arc)-5.53));
float taper = 1.-smoothstep(.756,.993,u);
float width = (1.1+.64*sin(2.55*u)+.12*u)*taper;
float stripe = (1.-smoothstep(width-aa,width+aa,bands))*smoothstep(0.,.025,u)*smoothstep(0.,.25,taper);
float crest = (1.-smoothstep(3.05-aa,3.05+aa,abs(y-56.7-.89*x)))*(1.-smoothstep(26.,33.,x));
hue = lerp(skin,float3(.205,.011,.009),saturate(max(stripe,crest)));
finish = float3(0.,.72,.16);
