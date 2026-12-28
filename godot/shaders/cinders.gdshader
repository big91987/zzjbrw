shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;
varying float t;
varying float strength;
void vertex(){
	t=INSTANCE_CUSTOM.y;
	strength=fract(float(INSTANCE_ID)*.381967);
	VERTEX.y*=1.18-.83*t;
}
void fragment(){
	vec2 delta=UV-.5;
	float line=smoothstep(.0,.152,.5-abs(delta.x))*smoothstep(.0,.334,.5-abs(delta.y));
	ALBEDO=mix(vec3(7.961,2.41,.39),vec3(2.964,.29,.038),smoothstep(.037,.72,t));
	ALPHA=line*(1.-smoothstep(.041+strength*.27,.89,t));
}
