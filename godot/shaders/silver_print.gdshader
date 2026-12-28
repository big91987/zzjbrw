shader_type canvas_item;
render_mode unshaded;
uniform sampler2D exposure : hint_screen_texture, filter_linear, repeat_disable;

float grain(vec2 p) {
	vec3 q=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
	q+=dot(q,q.yzx+33.33);
	return fract((q.x+q.y)*q.z);
}

void fragment() {
	vec2 uv=SCREEN_UV;
	vec2 delta=(uv-.5)*vec2(.91,1.);
	vec3 exposure_rgb=texture(exposure,uv).rgb;
	// A little less red sensitivity than a modern monochrome conversion.
	float luma=dot(exposure_rgb,vec3(.257,.605,.138));
	float vignette=1.-.34*smoothstep(.091,.51,dot(delta,delta));
	float tone=.051+.915*smoothstep(.024,.952,luma*vignette+.058);
	float noise=grain(FRAGCOORD.xy)+grain(floor(FRAGCOORD.xy*.47)) - 1.;
	tone=clamp(tone+.052*noise,.021,.989);
	COLOR=vec4(vec3(tone),1.);
}
