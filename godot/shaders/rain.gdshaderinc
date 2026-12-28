// A sparse independent sequence of expanding capillary rings in each cell.
// Derivatives suppress sub-pixel rings as the eye approaches grazing incidence.
vec2 impact_slope(vec2 p, float t, float footprint) {
	vec2 cell=floor(p);
	vec3 seed=fract(cell.xyx*vec3(.1031,.1030,.0973));
	seed+=dot(seed,seed.yxz+33.33);
	vec3 r=fract((seed.xxy+seed.yzz)*seed.zyx);
	float phase=fract(r.x+t*(.94+r.y*.59));
	vec2 offset=fract(p)-.234-.532*r.yz;
	float d=length(offset);
	float outer=phase*.394;
	float a=(d-outer)*48.;
	float wave=sin(a)*exp(-a*a*.078)*(1.-phase)*smoothstep(0.,.059,phase);
	float mask=smoothstep(0.,.077,d)*(1.-smoothstep(.208,.225,d));
	return offset/max(d,.001)*(wave*mask)*(1.-smoothstep(.05,.21,footprint));
}

vec2 rain_rings(vec2 meters) {
	vec2 p=meters*2.34;
	float footprint=length(fwidth(p));
	return impact_slope(p,TIME,footprint)+impact_slope(p.yx*1.253+4.17,TIME+14.4,footprint*1.253).yx;
}
