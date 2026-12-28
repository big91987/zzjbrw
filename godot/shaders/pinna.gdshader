shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform vec3 tint : source_color;
uniform float wind=.36;
varying float shade;
void vertex() {
	vec3 p = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	float lever = smoothstep(.26,4.3,length(VERTEX.xz));
	float gust = sin(.326*p.x+.314*p.z+2.41*TIME) + .371*cos(1.231*p.z+.719*p.x-4.147*TIME);
	float bend = (gust+1.376)*(.0147+.103*wind)*lever;
	VERTEX.y -= bend;
	VERTEX.x += bend*.586;
	shade=COLOR.g*(.918+.195*lever+.117*sin(19.2*VERTEX.z+VERTEX.x));
}
void fragment(){
	if(!FRONT_FACING) NORMAL=-NORMAL;
	ALBEDO=tint*shade;
	SPECULAR=.346;
	ROUGHNESS=.699;
	BACKLIGHT=tint*.673;
}
