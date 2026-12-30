// Differentiate the shared displacement, including wakes and wave shoaling.
float2 du = float2(SurfaceUV.z * SurfaceStep, 0.0);
float2 dv = float2(0.0, SurfaceUV.w * SurfaceStep);
float hx = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV + du, 0).r
         - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV - du, 0).r;
float hy = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV + dv, 0).r
         - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV - dv, 0).r;
float2 slope = float2(hx, hy) / (2.0 * SurfaceStep) + boil.yz;

// The two wave-number bands share the solver clock and the bank's
// wind fetch. Keep UVs continuous across wraps so the footprint is valid.
float4 chop = Texture2DSample(Chop, ChopSampler, lakeXY * WindUV.x + WindUV.z);
float4 ripples = Texture2DSample(RippleField, RippleFieldSampler, lakeXY * WindUV.y + WindUV.w);
float exposure = waterState.g;
// The short capillary band responds to local wind even in a short fetch.
float shortExposure = sqrt(max(0.0, exposure));
slope += exposure * chop.gb + shortExposure * ripples.gb;
// Bilinear reconstruction mixes adjacent slopes even at vanishing pixel
// width. For a locally linear slope its mean squared interpolation spread
// is 1/6 texel². A pixel box contributes only width²/12 per axis. Use the
// actual footprint for resolved waves and retain full mip moments offshore.
float2 rate = WindUV.xy/(2.*WindUV.zw);
float2 pixelX = ddx(lakeXY), pixelY = ddy(lakeXY);
float2 unresolved = saturate(.25*(dot(pixelX,pixelX)+dot(pixelY,pixelY))*rate*rate);
float variance = exposure*exposure*unresolved.x*max(0., chop.a - dot(chop.gb, chop.gb))
               + exposure*unresolved.y*max(0., ripples.a - dot(ripples.gb, ripples.gb));
float turbulence = saturate(waterState.a);
// Breakers steepen the local short waves even in a sheltered reach.
slope += (1.25 * turbulence) * ripples.gb;

// Whitewater depends on air entrained by the solver. Strain breaks up a
// patch as the disturbed surface relaxes, including in still air.
float churn = max(0.0, waterState.b - swellMetres) * 1.6 + length(slope) * 2.3;
float core = 1. - exp(-5.*boil.x);
float foam = (1.0 - exp(-1.65*turbulence*turbulence)) * (.14 + .86*smoothstep(.13, .94, churn));
// Only where bubbles surface, resolve the capillary crests riding the
// hydraulic jump. A low, smooth trough exposes the underlying water.
if (boil.x + boil.w > 0.)
{
    float2 capUV = lakeXY * WindUV.y + WindUV.w;
    float footprint = 2.25*rate.y*max(length(pixelX),length(pixelY));
    float4 shortWave = Texture2DSampleLevel(RippleField, RippleFieldSampler,
        2.25*capUV.yx + .18*boil.zy + .07*ripples.bg, log2(max(1.,footprint)));
    float2 tips = ripples.gb + .71*shortWave.bg;
    float unresolvedTips = .5*max(0.,shortWave.a-dot(shortWave.gb,shortWave.gb))
                           *saturate(footprint*footprint*.25);
    // The transported film is an area fraction. Long crests gather it
    // into patches, while capillary waves open gaps within each patch.
    // Squared Gaussian slopes have an exponential tail. Its rank gives
    // the covered fraction, independent of the absolute wave amplitudes.
    float meanPower = Texture2DSampleLevel(RippleField, RippleFieldSampler,capUV,16.).a;
    float longPower = Texture2DSampleLevel(Chop,ChopSampler,capUV,16.).a;
    float2 ridges = .6*tips*rsqrt(.0001+1.5*meanPower)+.8*chop.gb*rsqrt(.0001+longPower);
    float rank = exp(-dot(ridges,ridges));
    float resolved = saturate((longPower+meanPower-unresolvedTips)/(longPower+meanPower+.0004));
    float streaks = smoothstep(rank-.22,rank+.22,boil.w);
    float filmCover = lerp(boil.w,streaks,.8*resolved*min(1.,boil.w*8.));
    float white = core*(.33+.67*(1.-rank));
    foam = max(foam*(1.-.72*core*rank),1.-(1.-white)*(1.-filmCover));
    slope += core*(3.3*tips + .65*chop.gb);
    variance += 3.3*3.3*core*core*unresolvedTips;
}
bump = normalize(float3(-slope, 1.0));
hue = float3(.49,.54,.53);
coverage = foam * .89;
// UE squares perceptual roughness to get the microfacet width. Transfer
// unresolved directional slope variance to the two axes of the specular lobe.
float width = sqrt(.5 * variance);
// Across a thin film on grains, include unresolved grain-scale slopes.
// Only affect the microfacet lobe. Preserve the measured surface normal.
float film = 1.0 - smoothstep(.15, 5.0, WaterDepthCm);
float rough = sqrt(max(.003, width) + .071*film);
finish = float3(0.0, lerp(rough, 0.67, foam), lerp(0.255, 0.18, foam));

// SingleLayerWater integrates attenuation along the camera ray. Also
// account for the solar path to the scattering point. The incident beam
// narrows at grazing incidence and bends towards the normal underwater.
const float ior = 1.333;
float mu = saturate(dot(ToSun,bump));
float muT = sqrt(1.-(1.-mu*mu)/(ior*ior));
float rs = (mu-ior*muT)/(mu+ior*muT);
float rp = (ior*mu-muT)/(ior*mu+muT);
float entering = (1.-.5*(rs*rs+rp*rp))*mu/muT;
float3 incident = refract(-ToSun,bump,1./ior);
float3 sight = refract(-ToViewer,bump,1./ior);
float path = 1.+abs(sight.z)/max(.05,abs(incident.z));
float depth = max(.001, .001725*WaterDepthCm);
float integral = (1.-exp(-path*depth))/(path*(1.-exp(-depth)));

// The engine evaluates the directional Schlick phase against the light
// in air. Supply the equivalent g for the two refracted directions. Sky
// irradiance, Fresnel reflection and the direct shadow remain UE's.
const float g = .79;
const float k = g*(1.55-.55*g*g);
float d = 1.+k*dot(incident,sight);
float phase = entering*integral*(1.-k*k)/(d*d);
float c = clamp(dot(-ToSun,sight),-1.,1.);
float fit = (sqrt(saturate(1.-phase*(1.-c*c)))-phase*c)/(1.+phase*c*c);
const float radius = sqrt(1.55/(3.*.55));
float phaseG = 2.*radius*sin(asin(saturate(1.5*fit/(1.55*radius)))/3.);
