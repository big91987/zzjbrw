shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform float flux[12];
uniform sampler2D scale : filter_linear_mipmap,repeat_enable;
varying vec3 here;
varying vec3 normal_local;

void vertex() {
	here=VERTEX-vec3(0.,39.64,-1.137);
	normal_local=NORMAL;
}

void fragment(){
	float turn=atan(here.x,here.z)/TAU;
	int bank=int(mod(floor(turn*12.+.5),12.));
	vec2 st=vec2(turn*4.,here.y*.238);
	float oxide=texture(scale,st).r;
	float soot=texture(scale,st*vec2(2.37,1.22)).r;
	// Cylindrical tubes stand proud of the backing. The hot patch falls
	// away before the header at each end, with cooler grooves between pipes.
	float facing=max(.0,dot(normalize(here.xz),normalize(normal_local.xz+vec2(.00001))));
	float beam=flux[bank]*exp(-here.y*here.y*.233);
	float heat=(1.-exp(-beam*.682))*(.234+.766*pow(facing,.78))*(.749+.292*oxide);
	ALBEDO=mix(vec3(.027,.023,.018),vec3(.186,.124,.089),oxide*.781);
	METALLIC=.731;
	ROUGHNESS=.29+.326*soot;
	EMISSION=mix(vec3(.681,.116,.024),vec3(3.31,2.024,.827),heat)*heat;
}
