shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

uniform sampler2D mirror : filter_linear, repeat_disable;
uniform sampler2D patina : filter_linear_mipmap, repeat_enable;
uniform bool live = false;

void fragment() {
	vec2 uv = vec2(1.0 - UV.x, UV.y);
	vec2 scale = vec2(2.83,1.);
	vec2 wall = uv * scale;
	vec2 bevel = min(uv, 1.-uv) * scale;
	float edge = min(bevel.x,bevel.y);
	vec2 grunge = vec2(texture(patina,wall*.704).r,texture(patina,wall*4.173).r);
	float silver_loss = smoothstep(.42,.82,(.086-edge)*4.83+(grunge.g-.47)*.75+grunge.r*.347);
	float dust = clamp(.018 + .122*pow(grunge.x,4.) + .034 * grunge.y,0.,.19);
	vec3 pane = vec3(.127,.142,.148);
	if(live) {
		vec3 ray = texture(mirror,uv).rgb;
		pane = mix(ray * vec3(.843,.919,.887),vec3(.216,.198,.163),dust);
	}
	vec3 bronze = mix(vec3(.031,.017,.014),vec3(.239,.154,.074),grunge.y*grunge.x);
	ALBEDO = mix(pane,bronze,silver_loss) + .121*(1.-smoothstep(.0,.0014,abs(edge-.0083)));
}
