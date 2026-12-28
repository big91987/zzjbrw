shader_type spatial;
render_mode cull_disabled, diffuse_burley;
#include "res://shaders/reflection.gdshaderinc"

uniform sampler2D branches : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D opacity : filter_linear_mipmap_anisotropic;
uniform float wind = .67;
uniform float autumn = 0.;
varying float distance_m;
varying vec3 tone;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
	vec3 base = MODEL_MATRIX[3].xyz;
	float hue = .5+.24*sin(base.x*.61+base.z*.336)+.24*sin(base.x*.941);
	float phase = TIME*(.474+.689*wind) + p.x*.181 + p.z*.24;
	float k = COLOR.b*(.022+.116*wind);
	float height = smoothstep(.34,16.,p.y-base.y);
	VERTEX.x += sin(phase)*k + height*.106*wind*sin(phase*.739);
	VERTEX.z += k*.8*sin(phase+.694)*sin(phase*.681);
	distance_m = distance(p,MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
	tone = mix(vec3(.714,1.077,1.05),vec3(1.274,1.283,.941),hue)*COLOR.r;
	tone *= 1.-.331*smoothstep(20.,118.,distance_m);
	float leaf=.5+.25*sin(p.x*1.66+p.y*.68)+.25*cos(p.z*3.22+p.y*.378);
	float ochre=smoothstep(.181,.831,.572*hue+.274*leaf+.293*height);
	tone*=mix(vec3(1.),mix(vec3(1.653,1.228,.846),vec3(6.74,1.931,.612),ochre),autumn);
}

void fragment() {
	// One silhouette for the light cascades and the eye. The mask has
	// authored mipmaps. Keep subpixel needles on those levels during a pan.
	float mask = texture(opacity,UV,.27).r;
	float clip = mix(.363,.312,smoothstep(7.,47.,distance_m));
	if(mask<clip) discard;
	// A single spray can straddle the lens even when all four corners
	// are well outside it. Resolve that small volume per fragment, with a
	// stationary coverage pattern. Keep the whole crown in shadows and water.
	if (!IN_SHADOW_PASS && VERTEX.z> -1.0 && !water_reflection(CAMERA_VISIBLE_LAYERS)) {
		float keep=smoothstep(.38,1.0,length(VERTEX));
		float threshold=fract(52.982*fract(dot(FRAGCOORD.xy,vec2(.06711,.005838))));
		if (keep<=threshold) discard;
	}
	vec3 tex = texture(branches,UV).rgb;
	vec3 up = (VIEW_MATRIX * vec4(0.,1.,0.,0.)).xyz;
	NORMAL = normalize(up*.611 + NORMAL*.829);
	ALBEDO = tex*tone;
	ROUGHNESS = .876;
	SPECULAR = .211;
	BACKLIGHT = ALBEDO*.326;
}
