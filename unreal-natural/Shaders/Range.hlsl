// Weathered bedrock on steep faces, broken rock beneath them. The solver
// stores debris thickness and soil cover on the actual drainage mesh.
float3 n = normalize(PixNormalWS);
float3 w = pow(abs(n), 4.);
w /= max(.001, w.x + w.y + w.z);
float3 p = WorldCm * .01;
float2 a = float2(p.y,-p.z)*.38;
float2 b = float2(-p.x,-p.z)*.38;
float2 c = float2(p.y,-p.x)*.38;
float3 xRock = Texture2DSample(Cliff,CliffSampler,a).rgb;
float3 yRock = Texture2DSample(Cliff,CliffSampler,b).rgb;
float3 zRock = Texture2DSample(Cliff,CliffSampler,c).rgb;
float2 dx = Texture2DSample(CliffN,CliffNSampler,a).rg*2.-1.;
float2 dy = Texture2DSample(CliffN,CliffNSampler,b).rg*2.-1.;
float2 dz = Texture2DSample(CliffN,CliffNSampler,c).rg*2.-1.;
float3 gradient = float3(0.,dx.x,dx.y)*w.x + float3(-dy.x,0.,dy.y)*w.y + float3(dz.yx,0.)*w.z;
hue = xRock*w.x + yRock*w.y + zRock*w.z;
float debris = saturate(VertexTint.r + smoothstep(.57,.93,n.z)*.68);
float soil = saturate(VertexTint.g);
hue = lerp(hue,Texture2DSample(Rock,RockSampler,c).rgb,debris);
hue = lerp(hue,Texture2DSample(Loam,LoamSampler,c).rgb,soil);
gradient = lerp(gradient,float3(Texture2DSample(RockN,RockNSampler,c).gr*2.-1.,0.),debris);
gradient = lerp(gradient,float3(Texture2DSample(LoamN,LoamNSampler,c).gr*2.-1.,0.),soil);
bump = normalize(n + (gradient - dot(gradient,n)*n));
float rough = Texture2DSample(Rough,RoughSampler,c).r;
finish = float3(0.,lerp(rough,Coating.y,max(debris,soil)),.40);
