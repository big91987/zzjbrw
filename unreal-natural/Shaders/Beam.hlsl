// The mesh bounds a finite, uniformly lit column of air. Integrate only
// the chord traversed by this viewing ray, with the live fog coefficients.
float3 segment = (EndCm - StartCm) * .01;
float lengthM = max(.001, length(segment));
float3 axis = segment / lengthM;
float3 start = (WorldCm - StartCm) * .01;
float axial = clamp(dot(start, axis), 0., lengthM);
float3 ray = normalize(WorldCm - EyeCm);
float ca = dot(ray, axis);
float3 q = start - axis * axial;
float3 radial = ray - axis * ca;
float a = max(1.e-8, dot(radial, radial));
float b = dot(q, radial);
float c = dot(q, q) - Radius * Radius;
float side = (sqrt(max(0., b*b - a*c)) - b) / a;
float cap = (ca > 0. ? lengthM - axial : axial) / max(1.e-6, abs(ca));
float chord = max(0., min(side, cap));
float s = clamp(axial + .5 * chord * ca, 0., lengthM);

// The first exponential height layer is the one used in this valley.
// Fog = extinction per metre, base-2 falloff per metre, layer altitude.
float sigma0 = Fog.x * exp2(clamp((Fog.z - StartCm.z*.01)*Fog.y, -16., 16.));
float slope = clamp(s * axis.z * Fog.y * .69314718, -16., 16.);
float sigma = sigma0 * exp(-slope);
float opticalDepth = abs(slope) < .001 ? sigma0*s : s * (sigma0-sigma) / slope;
float g = clamp(Anisotropy, -.95, .95);
float phase = (1.-g*g) / (12.566371 * pow(max(.0025, 1.+g*g+2.*g*ca), 1.5));
float irradiance = Flux * exp(-opticalDepth) / (3.14159265 * max(1.e-6, Radius * Radius));
float3 spectrum = float3(1.,.022,.004);
return spectrum / dot(spectrum, float3(.2126,.7152,.0722)) * irradiance * phase * sigma * chord;
