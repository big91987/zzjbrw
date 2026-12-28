shader_type spatial;
render_mode cull_disabled, diffuse_burley;

// Every blade has its own base-to-tip UVs. The midrib stays attached to
// the stalk, and the curled margins react more strongly to each gust.
uniform vec3 tint : source_color;
uniform bool edible = true;
uniform float wind = .36;
varying vec3 field;
varying float shade;

void vertex(){
	field = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
	float draft = sin(dot(field.xz, vec2(1.19,.643)) - TIME*2.42)
		+ .32 * cos(8.43*field.y + 3.83*field.x + 4.26*TIME);
	float sway = UV.y*UV.y*(.005 + .024*wind);
	VERTEX.x += sway*(draft+1.);
	VERTEX.y += sway*draft*abs(UV.x-.5);
	shade = mix(COLOR.g,1.,.148);
}

void fragment(){
	if (!FRONT_FACING) NORMAL = -NORMAL;
	vec2 blade = vec2(abs(UV.x-.5),UV.y);
	float x = blade.x;
	float ripple = 6.*(blade.y - .355*x - .277*x*x);
	float rib = 1. - smoothstep(.0,.036,abs(fract(ripple+.494)-.5)*.24);
	float vein = 1. - smoothstep(.0, .034-.028*blade.y,x);
	float detail = 1. - smoothstep(.029,.38, fwidth(ripple));
	float lace = mix(1., .954 + .071*cos(41.*ripple + x*39.), detail);
	float edge = .86+.361*blade.y+.19*blade.x;
	float variation = sin(7.29*field.x-2.595*field.y+field.z*1.668);
	vec3 green=tint*vec3(1.+.19*variation,1.+.064*variation,1.-.093*variation);
	vec3 color=mix(green, vec3(.614,.633,.258), (vein*.811 + rib*.368*detail)*(edible?1.:.575));
	ALBEDO = color*edge*lace*shade;
	BACKLIGHT = color * (.64 + .31*blade.y)*shade;
	ROUGHNESS = .611 + .083*variation;
	SPECULAR = .332;
	AO = shade;
}
