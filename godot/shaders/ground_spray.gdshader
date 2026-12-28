shader_type spatial;
render_mode blend_mix,depth_draw_never,cull_disabled,specular_disabled;
// Tyre dust and fine spray share the same wake, with soft intersections
// against both the road surface and the moving vehicle.
uniform sampler2D noise_tex : filter_linear_mipmap,repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture,filter_nearest,repeat_disable;
uniform vec3 pigment : source_color;
uniform float density;
varying float age;
varying float phase;
void vertex() {
	age=INSTANCE_CUSTOM.y;
	phase=fract(float(INSTANCE_ID)*53.718);
	float scale=length(MODELVIEW_MATRIX[1].xyz);
	MODELVIEW_MATRIX=mat4(vec4(1.,0.,0.,0.),vec4(0.,1.,0.,0.),vec4(0.,0.,1.,0.),MODELVIEW_MATRIX[3]);
	VERTEX*=scale*(.33+age*2.38);
}
void fragment() {
	vec2 p=UV-.5;
	vec2 uv=p*.48+vec2(phase,age*.28);
	float rolling=texture(noise_tex,uv).r;
	float detail=texture(noise_tex,uv*3.+vec2(rolling*.297,age*.54)).r;
	float dust=smoothstep(.32,.674,.61*rolling+.39*detail+.308-1.31*length(p));
	float depth=textureLod(depth_tex,SCREEN_UV,0.).r;
	vec4 surface=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,depth,1.);
	float soft=smoothstep(.0,.45,VERTEX.z-surface.z/surface.w);
	float fade=smoothstep(.0,.082,age)*(1.-smoothstep(.18,1.,age));
	ALBEDO=pigment*(.759+.567*detail);
	ALPHA=density*dust*fade*soft*smoothstep(.176,.987,-VERTEX.z);
}
