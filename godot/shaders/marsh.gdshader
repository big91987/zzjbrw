shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, world_vertex_coords;

#include "res://shaders/swell.gdshaderinc"
#include "res://shaders/reflection.gdshaderinc"
uniform float wind = 1.;
varying float above;
varying float id;

void vertex(){
	vec2 p = VERTEX.xz;
	id = fract(sin(dot(MODEL_MATRIX[3].xz,vec2(13.41,94.31))) * 923.259);
	float t = TIME*(.83+.17*wind);
	if (UV2.x > .5) {
		vec3 h = swell(p,0.);
		VERTEX.y += wind*h.z;
		NORMAL = normalize(NORMAL - vec3(h.x,0.,h.y)*wind);
	} else {
		float breeze = sin(.411*p.x-.715*p.y-1.541*t)+.51*cos(p.x-.647*p.y-3.4*t);
		float sway = UV2.y*UV2.y*wind*(.053*breeze+.021);
		VERTEX.xz += vec2(sway,sway*.311);
		VERTEX.y -= .65*sway*sway;
	}
	above = VERTEX.y - .8;
}

void fragment(){
	if (above < -.026 && water_reflection(CAMERA_VISIBLE_LAYERS)) discard;
	float vein = 1. - smoothstep(.0,.083,abs(UV.x-.5));
	float fibre = .979+.021*sin(UV.x*40.81+UV.y*2.74);
	float wet = 1.0-smoothstep(.0,.108,above);
	vec3 sun = mix(vec3(1.044,.807,.776),vec3(.863,1.134,1.066),id);
	ALBEDO = COLOR.rgb*sun*fibre*(1.+.197*vein)*mix(1.,.722,wet);
	NORMAL = normalize((FRONT_FACING ? NORMAL : -NORMAL) + VIEW_MATRIX[1].xyz*.272);
	ROUGHNESS = mix(.721,.283,clamp(wet+UV2.x*.22,0.,1.));
	SPECULAR = .327+wet*.241;
	BACKLIGHT = ALBEDO*mix(.703,.242,UV2.x);
}
