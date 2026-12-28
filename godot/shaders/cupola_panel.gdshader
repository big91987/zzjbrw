shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D display : source_color, filter_linear, repeat_disable;

void fragment(){
	vec2 local=fract(UV*vec2(4.,2.))-.5;
	float shade=1.-.197*smoothstep(.125,.466,dot(local,local));
	ALBEDO=texture(display,UV).rgb*shade;
}
