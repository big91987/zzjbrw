shader_type spatial;
render_mode specular_schlick_ggx, cull_back, depth_draw_never, diffuse_burley;

uniform float distance_xz;
uniform float drop;
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D turbulence : filter_linear_mipmap, repeat_enable;

varying vec3 radial;
varying float flight;
varying float phase;

void vertex(){
	// Follow a parcel of water from the pipe to the boil. The cross-section
	// contracts as speed increases, then fans out as the jet entrains air.
	float t=clamp(.5-.5*VERTEX.y,0.,1.);
	flight=t;
	phase=TIME-t*sqrt(2.*drop/9.81);
	float a=-UV.x*TAU;
	vec3 tangent=normalize(vec3(0.,-2.*drop*t,distance_xz));
	vec3 rim=vec3(cos(a),sin(a)*tangent.z,-sin(a)*tangent.y);
	vec3 outward=vec3(.426,.154,.154);
	vec2 coord=vec2(rim.x*.784+sin(a)*.064,phase*.64);
	float p=textureLod(turbulence,coord,.67).r-.5;
	float q=textureLod(turbulence,coord*vec2(2.37,1.71),.0).r-.5;
	float slip=.179*sin(a*5.+t*3.661+phase*7.)+.462*p+.187*q;
	float scale=inversesqrt(length(vec2(1.,2.*drop*t/distance_xz)))+.327*t*t;
	float bulge=1.+slip*(.431+1.16*t);
	vec3 axis=vec3(.036*sin(6.86*phase)*t+.061*p*t,-drop*t*t,distance_xz*t);
	VERTEX=axis+rim*outward*scale*bulge;
	NORMAL=normalize(rim/outward+tangent*(.17+.218*slip));
	radial=rim;
}

void fragment(){
	float t=flight;
	float lateral=radial.x+.146*(radial.y+radial.z);
	vec2 uv=vec2(lateral*.69,phase*.56);
	float drift=texture(turbulence,uv*.587).r-.5;
	uv.x+=.181*drift;
	float streaks=texture(turbulence,uv*vec2(2.831,.762)).r;
	float film=texture(turbulence,uv*vec2(5.328,2.317)+streaks*.26).r;
	float mist=texture(turbulence,uv*vec2(11.328,6.824)+drift*.22).r;
	float turbidity=.41*streaks+.337*film+.253*mist+.246*t+.136*drift;
	float foam=smoothstep(.577,.855,turbidity);
	foam=max(foam,smoothstep(.737,1.,t)*(.127+.617*film));
	vec3 n=normalize(NORMAL+vec3(.56*(film-.5)+.455*(streaks-.5),.718*(mist-.5),.19*drift));
	NORMAL=n;
	float edge=pow(1.-clamp(dot(VIEW,n),.0,1.),3.);
	vec3 scene=textureLod(screen,SCREEN_UV+n.xy*(.0087-.003*foam),1.12).rgb;
	ALBEDO=mix(vec3(.036,.083,.085),vec3(.537,.636,.619),foam)*(.821+.438*film);
	EMISSION=scene*vec3(.414,.671,.598)*(.823-.731*foam);
	ROUGHNESS=.088+.427*foam;
	SPECULAR=.727-.32*foam;
	float torn=smoothstep(.148,.47,mist*.53+streaks*.37+.17*film);
	float lip=mix(1.,torn,smoothstep(.215,.951,t)*(.385+.604*edge));
	float blend=1.-smoothstep(.934,.996,t);
	ALPHA=clamp(.389+.479*foam+.217*edge+.151*streaks,.15,.976)*lip*blend;
}
