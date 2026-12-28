shader_type spatial;
render_mode cull_disabled, depth_draw_never, blend_mix, specular_schlick_ggx, diffuse_lambert_wrap;

uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest, repeat_disable;
varying vec2 trajectory;
varying float fade;
varying float radius;

void vertex() {
	// The particle's Y axis follows its velocity. Reproject in each eye
	// and shorten the trail when the water comes straight at the lens.
	vec3 eye=MODELVIEW_MATRIX[3].xyz;
	float scale=length(MODELVIEW_MATRIX[1].xyz);
	vec3 direction=MODELVIEW_MATRIX[1].xyz/max(.00001,scale);
	vec2 axis=direction.xy+eye.xy*direction.z/max(.135,-eye.z);
	float length_on_screen=length(axis);
	trajectory=length_on_screen>.0001 ? axis/length_on_screen : vec2(0.,1.);
	vec2 normal=vec2(trajectory.y,-trajectory.x);
	float age=INSTANCE_CUSTOM.y;
	float stretch=mix(.437,1.,smoothstep(.0,.986,length_on_screen));
	float width=scale*(1.+min(.873,-eye.z*.062));
	radius=abs(VERTEX.x)*width;
	float size=max(.001,abs(VERTEX.y));
	vec2 delta=VERTEX.x*normal*width+VERTEX.y*trajectory*max(radius/size,stretch*scale);
	MODELVIEW_MATRIX=mat4(vec4(1.,0.,0.,0.),vec4(0.,1.,0.,0.),vec4(0.,0.,1.,0.),vec4(eye,1.));
	VERTEX.xy=delta;
	fade=smoothstep(.067,.397,-eye.z)*(1.-smoothstep(.519,.978,age))*smoothstep(.0,.068,age);
}

void fragment() {
	vec2 p=(UV-.5)*vec2(2.,-2.);
	float r2=dot(p,p);
	float coverage=1.-smoothstep(.148,.969,r2);
	vec2 side=vec2(trajectory.y,-trajectory.x);
	vec2 tilt=p.x*side+.686*p.y*trajectory;
	NORMAL=normalize(vec3(tilt,sqrt(max(.024,1.-r2))));
	vec2 offset=clamp(radius*1.86/max(.12,-VERTEX.z),.0,.012)*tilt;
	vec3 scene=textureLod(screen,SCREEN_UV-offset,.0).rgb;
	float z=textureLod(depth_texture,SCREEN_UV,.0).r;
	vec4 hit=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,z,1.);
	float soft=smoothstep(.0,radius*2.,VERTEX.z-hit.z/max(hit.w,.00001));
	float rim=pow(1.-max(.0,dot(VIEW,NORMAL)),3.);
	ALBEDO=mix(vec3(.184,.246,.264),vec3(.551,.649,.682),rim);
	EMISSION=scene*vec3(.57,.641,.676)*(1.-rim);
	ROUGHNESS=.137;
	SPECULAR=.62;
	ALPHA=(.813+rim*.161)*coverage*soft*fade;
}
