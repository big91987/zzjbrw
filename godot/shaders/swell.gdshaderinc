// The same wave vectors, frequencies and phases drive buoyancy on the CPU.
// xy = angular wave vector, z = amplitude (m), w = angular frequency.
uniform vec4 spectrum[8];
uniform float swell_time = 0.;

vec3 swell_at(vec2 point, float sea_factor, float seconds) {
	vec2 p=point;
	vec2 along_x=vec2(1.,0.);
	vec2 along_z=vec2(0.,1.);
	float shoal_slope=0.;
	if(sea_factor>.5) {
		// The ocean bends each wave train. Carry both derivatives of the
		// bent coordinates through the height field, including cross-swell.
		vec2 a=vec2(.156,-.081);
		vec2 b=vec2(.08,.165);
		float east=dot(point,a)+seconds*.208;
		float north=dot(point,b)-seconds*.19;
		p+=vec2(1.15*sin(east),1.4*cos(north));
		along_x+=1.15*cos(east)*a;
		along_z-=1.4*sin(north)*b;
	}
	vec3 h=vec3(0.);
	int wave_count=sea_factor>.5 ? 8 : 3;
	for(int i=0;i<wave_count;i++){
		vec4 mode=spectrum[i];
		float phase=dot(p,mode.xy)-seconds*mode.w;
		float amplitude=mode.z;
		if(i==7){
			float shoal=clamp((point.x+293.)/34.,0.,1.);
			shoal_slope=amplitude*sin(phase)*6.*shoal*(1.-shoal)/34.;
			amplitude*=shoal*shoal*(3.-2.*shoal);
		}
		h+=vec3(mode.xy*cos(phase),sin(phase))*amplitude;
	}
	h.xy=along_x*h.x+along_z*h.y;
	h.x+=shoal_slope;
	return h;
}

vec3 swell(vec2 point, float sea_factor) {
	return swell_at(point,sea_factor,swell_time);
}
