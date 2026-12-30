// A material point is labelled by its position across the sill and its
// release time. The two capillary bands travel with it as the sheet stretches.
float flight = UvB.x + FlightTime.x;
// Project across two directions in the original section. When a rim
// rolls over, its two sides still have different release coordinates.
float2 span = float2(UvA.x+.5*Discharge.y,UvA.y)*Discharge.w;
float along = (flight-TickTime)*Discharge.z*Discharge.w;
float2 uv = float2(dot(span,float2(2.25,-.84)),1.05*along);
float4 wave = Texture2DSample(RippleField, RippleFieldSampler, uv);
float2 fineUV = float2(-along,dot(span,float2(1.92,1.56)))*2.15 + .065*wave.gb;
float4 rim = Texture2DSample(RippleField, RippleFieldSampler, fineUV);
float air = saturate(VertexTint.r);
float breakup = saturate(VertexTint.g);
float stretch = rsqrt(1.+pow(9.81*max(0.,flight)/Discharge.z,2.));
float2 fine = float2(rim.b,-rim.g);
float2 slope = wave.gb + fine*(.60+.50*breakup);
bump = normalize(PixNormalWS);
float3 lateral = float3(0.,1.,0.) - bump.y*bump;
lateral *= rsqrt(max(.00001,dot(lateral,lateral)));
float3 stream = cross(bump,lateral);
bump = normalize(bump - (1.45+1.5*breakup+2.*air)*(lateral*slope.x + .76*stream*stretch*slope.y));

// Snell's law gives the path through the liquid. Keep the air between the
// falling water and the wall out of both the absorption and the lens power.
float cosI = saturate(abs(dot(bump,ToViewer)));
float filmCm = clamp(UvB.y,.01,35.) * rsqrt(1.-(1.-cosI*cosI)/(1.333*1.333));
float refraction = .044*(1.-exp(-min(filmCm,WaterDepthCm)*.16));

// The solver supplies the aerated part of the path. Unresolved air collects
// in the breaking crests. Relative capillary energy redistributes it without
// introducing a second clock or a painted foam texture. The last mip is the
// mean square slope of the same spectrum, also in sheltered weather.
float meanPower = Texture2DSampleLevel(RippleField, RippleFieldSampler, uv, 16.).a;
float2 steep = .8*wave.gb+.6*fine;
float variance = .64*max(0.,wave.a-dot(wave.gb,wave.gb)) + .36*max(0.,rim.a-dot(rim.gb,rim.gb));
// A steep crest can break while the adjacent trough is almost transparent.
// Retain unresolved energy in the mean as the view recedes.
float excess = max(0.,dot(steep,steep)-.42*meanPower);
float concentration = min(4.,.055+(1.4*excess+variance+.00005)/(meanPower+.00005));
// Only a fraction of entrained air has dispersed into fine bubbles at
// the lip. That fraction grows with the falling sheet's extension.
float dispersed = 1.-stretch*stretch;
float voidFraction = lerp(.023,.064,breakup)*air*concentration*dispersed;
// Hinze size scaling with We/(1+We) carried in the green vertex channel.
float diameter = max(.025,.105*pow(saturate(1.-breakup),.6));
float opticalDepth = filmCm * 3. * (1. - .78) * voidFraction / diameter;
coverage = 1. - exp(-opticalDepth);
hue = float3(.47,.51,.52);
float clearRough = sqrt(.003 + sqrt(.25*variance));
finish = float3(0.,lerp(clearRough,.36+.12*breakup,coverage),lerp(.255,.205,coverage));
