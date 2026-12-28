shader_type spatial;
render_mode specular_disabled;

uniform sampler2D ochre : source_color, filter_linear_mipmap, repeat_enable;
varying flat float grain;

void vertex() {
	grain = fract(float(INSTANCE_ID) * .618034);
	vec3 axis = normalize(vec3(grain - .5, .41, fract(grain * 13.) - .5));
	// Break up the silhouette in local space so a chip keeps its shape as it tumbles.
	float ridge = dot(NORMAL, axis);
	vec3 chip = VERTEX * vec3(.81 + .27 * grain, .61, 1.);
	chip *= .91 + .16 * sin(7. * ridge + 26. * grain);
	float angle = INSTANCE_CUSTOM.x;
	float c = cos(angle);
	VERTEX = c * chip + sin(angle) * cross(axis, chip) + (1. - c) * dot(axis, chip) * axis;
	// Use the particle centre, not individual vertices. The whole chip vanishes
	// before reaching the lens, including on a tight over-the-shoulder shot.
	VERTEX *= smoothstep(.65, 2.45, -MODELVIEW_MATRIX[3].z);
}

void fragment() {
	NORMAL = normalize(cross(dFdy(VERTEX), dFdx(VERTEX)));
	ALBEDO = texture(ochre, UV * .24 + vec2(grain, fract(7. * grain))).rgb * (.51 + .62 * grain);
	ROUGHNESS = .93;
}
