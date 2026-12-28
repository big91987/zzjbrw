shader_type spatial;
render_mode depth_draw_never, blend_mix, specular_schlick_ggx, diffuse_burley;

// The metal nozzles rotate. Each section of water was released from the
// *earlier* arm position and retains that nozzle's tangential velocity.
uniform float pressure = 0.;
instance uniform float spin = 3.;
uniform sampler2D background : hint_screen_texture, repeat_disable, filter_linear;
varying float flight;
varying float along;

void vertex() {
	float u=VERTEX.y+.5;
	along=u;
	flight=u*(.113+.139*pressure);
	float omega=spin*pressure;
	float turn=omega*flight;
	vec3 radial=vec3(cos(turn),0.,sin(turn));
	vec3 across=vec3(-radial.z,0.,radial.x);
	float rim=.181*omega;
	float run=4.09*pressure*flight;
	vec3 center=radial*(.181+run)-across*(rim*flight);
	center.y=.029+flight*(1.824*pressure-4.905*flight);
	vec3 velocity=radial*(4.09*pressure+omega*rim*flight)+across*omega*run;
	velocity.y=1.824*pressure-9.81*flight;
	vec3 axis=normalize(velocity);
	vec3 side=normalize(cross(axis,vec3(.0,1.,.0)));
	float ripple=sin((flight-TIME)*79.+MODEL_MATRIX[3].z*3.14);
	NORMAL=normalize(cross(axis,side)*VERTEX.x+side*VERTEX.z);
	float radius=(.0113+.014*u*u)*(.72+.28*pressure+.123*u*ripple);
	VERTEX=center+radius*NORMAL+side*ripple*.0037*u;
}

void fragment() {
	float u=along;
	float ridge=sin(6.28318*UV.x*3.+(flight-TIME)*93.72);
	vec3 n=normalize(NORMAL+vec3(.117*ridge,.144*ridge,.0));
	float fresnel=.022+.978*pow(1.-clamp(dot(n,VIEW),.0,1.),5.);
	vec2 shift=n.xy*clamp(.0135/max(.11,-VERTEX.z),.0002,.011);
	vec3 scene=textureLod(background,SCREEN_UV-shift,0.).rgb;
	NORMAL=n;
	ALBEDO=mix(vec3(.108,.151,.176),vec3(.57,.681,.742),fresnel);
	EMISSION=scene*(.79-.56*fresnel);
	ROUGHNESS=.114+.096*u;
	SPECULAR=.58;
	ALPHA=smoothstep(.08,.24,pressure)*(1.-smoothstep(.43,.994,u))*(.87+.096*ridge);
}
