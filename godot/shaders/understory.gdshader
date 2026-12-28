shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/ground_pressure.gdshaderinc"

// The botanical scans supply opacity independently of their RGB atlas.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D coverage : filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic;
uniform float wind = .73;
uniform bool woody = false;
varying float exposure;
varying float distance_m;

void vertex(){
	vec3 p = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
	float stem = smoothstep(.025,.76,VERTEX.y);
	float phase = p.x*.268+p.z*.421+TIME*(1.08+wind);
	float gust = .631*sin(phase)+.369*cos(2.128*phase+p.y*2.3);
	vec3 pressed=impression(MODEL_MATRIX[3].xz);
	float bend=pressed.z*(woody?.218:.81)*smoothstep(.006,.186,VERTEX.y);
	float lift=1.-.894*bend*bend;
	vec2 flow=vec2(.036,.015)*stem*wind*gust*(1.-bend);
	flow+=pressed.xy*max(.0,VERTEX.y)*sqrt(max(.0,1.-lift*lift));
	VERTEX.xz+=in_tuft(flow,MODEL_MATRIX);
	VERTEX.y*=lift;
	exposure = .613+.487*smoothstep(-.053,.416,VERTEX.y);
	distance_m = distance(MAIN_CAM_INV_VIEW_MATRIX[3].xyz,p);
}

void fragment(){
	float mask = texture(coverage,UV,.21).r;
	if(mask<mix(.394,.283,smoothstep(5.,42.,distance_m)))discard;
	vec3 base = texture(albedo_tex,UV).rgb;
	vec3 up = (VIEW_MATRIX*vec4(0.,1.,0.,0.)).xyz;
	vec3 leaf = normalize(NORMAL * (FRONT_FACING ? 1. : -1.) + up*.465);
	NORMAL = leaf;
	NORMAL_MAP = texture(relief,UV).xyz;
	NORMAL_MAP_DEPTH = .443;
	ALBEDO = base*exposure*(woody?vec3(1.382,1.63,1.151):vec3(1.083,1.185,.982));
	ROUGHNESS = .843;
	SPECULAR = .237;
	BACKLIGHT = ALBEDO*.761;
}
