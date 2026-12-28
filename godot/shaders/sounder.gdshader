shader_type spatial;
render_mode cull_disabled;

// North is up. The phosphor is painted by the antenna azimuth, not a
// second free-running clock. Shore returns sample the actual seabed.
uniform sampler2D bed_height : filter_linear, repeat_disable;
uniform float terrain_size;
uniform float datum;
uniform vec2 origin;
uniform vec2 marks[13];
uniform vec2 beam;
uniform float voltage = 0.;
uniform float range_m = 144.;

float noise_at(vec2 p){
	vec3 v=fract(p.xyx*vec3(.1031,.11369,.13787));
	v+=dot(v,v.yzx+19.19);
	return fract((v.x+v.y)*v.z);
}
float land(vec2 world) {
	float cells=float(textureSize(bed_height,0).x);
	vec2 at=world*((cells-1.)/(cells*terrain_size))+.5;
	return texture(bed_height,at).r-datum;
}
void fragment(){
	vec2 p=UV*2.-1.;
	float r=max(.0001,length(p));
	float edge=1.-smoothstep(.902,.99,r);
	vec2 target=origin+p*range_m;
	float bearing=atan(p.y,p.x);
	float delay=mod(atan(beam.y,beam.x)-bearing,TAU);
	float trail=exp(-delay*.66);
	float spoke=exp(-delay*24.);
	float dots=noise_at(floor(p*214.)+floor(TIME*19.1));
	float h=land(target);
	float beach=(.6+.4*noise_at(floor(p*127.)))*exp(-abs(h)*1.789);
	float coast=smoothstep(-.266,.415,h)*(.117+.139*dots);
	float grid=1.-smoothstep(.004,.027,abs(fract(r*4.+.5)-.5));
	float rings=grid*.093+(1.-smoothstep(.001,.007,min(abs(p.x),abs(p.y))))*.118;
	float rose=1.-smoothstep(.008,.069,abs(fract(bearing*36./TAU+.5)-.5));
	rings+=rose*.284*smoothstep(.86,.873,r);
	float contacts=0.;
	for(int i=0;i<13;i++){
		vec2 d=(marks[i]-target)/range_m;
		contacts=max(contacts,exp(-dot(d,d)*2741.));
	}
	float signal=rings+.039+.015*dots+(.37+trail)*(beach+.41*coast)
		+contacts*(.533+2.15*trail)+spoke*(.241+.537*dots);
	signal*=.876+.124*sin(823.*p.y);
	vec3 glow=vec3(.147,1.,.577)*signal*edge*voltage;
	glow+=vec3(.31,1.,.82)*exp(-r*r*669.)*voltage;
	ALBEDO=vec3(.013,.033,.027);
	EMISSION=glow*1.71;
	ROUGHNESS=.232;
	SPECULAR=.34;
}
