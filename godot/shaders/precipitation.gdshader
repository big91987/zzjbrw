shader_type particles;
render_mode keep_data;

// The volume moves with the observer. Individual drops continue at their
// own world velocities even when a bike passes them or the camera reverses.
uniform bool dust;
uniform vec2 drift;
uniform vec3 half_size;
uniform sampler2D bed_height : filter_linear, repeat_disable;
uniform float terrain_size;
uniform float sea_level;
uniform vec2 desert;

vec3 sample3(float key) {
	vec3 p=fract(key*vec3(.11653,.17391,.15171));
	p+=dot(p,p.zyx+29.47);
	return fract((p.xxy+p.yzz)*p.zyx);
}

void start(){
	// Keep both position and velocity over the emitter's lifetime boundary.
	if(CUSTOM.w==0.){
		vec3 a=sample3(float(INDEX+1u));
		vec3 b=sample3(float(INDEX+64723u));
		TRANSFORM=mat4(1.);
		TRANSFORM[3].xyz=EMISSION_TRANSFORM[3].xyz+(a*2.-1.)*half_size;
		vec2 wind=drift+(b.xy-.5)*.057;
		float speed=mix(13.63,17.89,b.z);
		VELOCITY=vec3(wind.x,-1.,wind.y)*speed;
		bool sheet=dust && (INDEX%17u==0u);
		if(dust){
			VELOCITY=vec3(mix(12.7,22.72,b.z),0.,.713+b.y*2.18);
			if(sheet)VELOCITY*=.484;
		}
		CUSTOM=vec4(VELOCITY,(.59+.914*b.x)*(sheet?-1.:1.));
		COLOR=vec4(1.);
	}
}

void process(){
	vec3 origin=EMISSION_TRANSFORM[3].xyz-half_size;
	vec3 pos=origin+mod(TRANSFORM[3].xyz-origin,half_size*2.);
	float strength=COLLIDED ? 0. : 1.;
	if(dust){
		float phase=abs(CUSTOM.w)*89.+TIME*2.63;
		float swirl=sin(phase)+.51*cos(.91*TIME+pos.x*.183+pos.z*.61);
		VELOCITY.y=swirl*.829;
		VELOCITY.z=CUSTOM.z+swirl*1.413;
		if(CUSTOM.w<0.){
			// Fine dust rolls along the real bed and dies out at the beach.
			float cells=float(textureSize(bed_height,0).x);
			vec2 uv=.5+pos.xz*((cells-1.)/(cells*terrain_size));
			float ground=textureLod(bed_height,uv,0.).r;
			pos.y=ground+.287+.161*swirl+.139*abs(CUSTOM.w);
			float arid=1.-smoothstep(76.,159.,distance(pos.xz,desert));
			float gust=.617+.246*cos(pos.z*.741-pos.x*.217+1.687*TIME)+.136*sin(pos.z*1.802-.51*TIME);
			strength*=gust*mix(.419,1.,arid)*smoothstep(.11,.93,ground-sea_level);
		}
	}
	TRANSFORM[3].xyz=pos;
	COLOR.a=mix(COLOR.a,strength,min(1.,DELTA*mix(61.,9.5,float(CUSTOM.w<0.))));
}
