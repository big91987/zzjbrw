shader_type particles;

// Each puff retains the combustion state at the moment of emission.
// Later throttle and temperature changes affect new particles only.
uniform bool diesel;
uniform vec4 engine; // load, revolutions, cold fraction, condensation
uniform vec3 wind;

void start(){
	float seed=float(NUMBER)+float(RANDOM_SEED%977u);
	vec3 q=fract(vec3(seed)*vec3(.11731,.15271,.13957));
	q+=dot(q,q.zyx+27.81);
	vec3 h=fract((q.xxy+q.zxx)*q.yyz);
	TRANSFORM=mat4(1.);
	vec3 off=vec3(h.xy-.5,0.)*(diesel?.096:.032);
	TRANSFORM[3]=EMISSION_TRANSFORM*vec4(off,1.);
	float pulse=.68+.32*cos(TIME*(diesel?36.:45.)+h.y*.63);
	float force=(diesel?.82:.53)+(.47+1.61*engine.x+.523*engine.y+.37*engine.z)*pulse;
	vec3 jet=vec3((h.x-.5)*.21,(h.y-.5)*.22+.04,1.);
	VELOCITY=mat3(EMISSION_TRANSFORM)*jet*force+clamp(EMITTER_VELOCITY,vec3(-19.),vec3(19.))*.184;
	float soot=diesel ? .251+.55*engine.x+.159*engine.y : .124+.197*engine.x;
	float vapour=(.13+.73*engine.w)*engine.z;
	float density=(diesel?.026:.013)+.063*engine.z+.108*engine.x*float(diesel)+.044*vapour;
	CUSTOM=vec4(h.z,.0,density*(.67+.54*h.y)*pulse,clamp(.751+vapour-soot,.0,1.));
	COLOR=vec4(1.);
}

void process(){
	CUSTOM.y+=DELTA/LIFETIME;
	float t=CUSTOM.y;
	float phase=6.283*CUSTOM.x+3.3*t;
	vec3 current=wind+vec3(sin(phase)*.371,.489+.53*t,cos(phase)*.286);
	VELOCITY=mix(VELOCITY,current,1.-exp(-DELTA*(2.9+t)));
	if(t>=1.)ACTIVE=false;
}
