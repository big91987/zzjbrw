shader_type spatial;
render_mode cull_back;

// Molded amber lenses send local headlamp light back along the incident ray.
// An ordinary overcast sky or the sun alone cannot turn them into lamps.
void fragment() {
	ALBEDO = vec3(.678,.173,.012)*COLOR.g;
	ROUGHNESS = .37;
}

void light() {
	float fall = max(dot(NORMAL,LIGHT),0.);
	float retro = LIGHT_IS_DIRECTIONAL ? 0. : pow(max(dot(LIGHT,VIEW),0.),76.);
	DIFFUSE_LIGHT += fall * LIGHT_COLOR * ATTENUATION * (.318+retro*7.5);
}
