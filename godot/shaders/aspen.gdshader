shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D tex_bark_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_bark_nor : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_bark_rgh : filter_linear_mipmap, repeat_enable;
uniform float weather;
varying float height;
varying vec2 seed;

void vertex(){
	height=VERTEX.y;
	seed=MODEL_MATRIX[3].xz;
}

void fragment(){
	// Young shoots are brown. Rough, dark ridges form around the foot
	// of the stem and the scars where shaded lower limbs have fallen.
	vec3 scale=texture(tex_bark_alb,UV).rgb;
	float rough=texture(tex_bark_rgh,UV).r;
	float flake=texture(tex_bark_rgh,vec2(UV.y*2.83,UV.x*.247)).r;
	float band=sin(UV.y*239.+.487*sin(UV.x*17.+seed.x)+.462*rough);
	float split=smoothstep(.328,.64,flake*.721+.269*band);
	float mature=smoothstep(.182,2.23,height+1.891*rough-.787*flake-.854);
	float heel=1.-smoothstep(.09,1.132,height+.274*flake-.16);
	float knot=smoothstep(.35,.72,3.8*scale.r+flake*.427+.17*rough);
	float white=mature*(.31+.69*knot)*(1.-.741*split);
	vec3 ivory=mix(vec3(.322,.283,.219),vec3(.731,.7,.623),rough);
	vec3 brown=vec3(.076,.061,.052)+scale*.657;
	vec3 wood=mix(brown,ivory,white);
	float wet=clamp(weather*(.416+.498*rough)+heel*.417,0.,1.);
	ALBEDO=wood*(1.-.53*wet)*(1.-.395*heel);
	ROUGHNESS=mix(.737+.203*rough,.233,wet);
	SPECULAR=.238;
	NORMAL_MAP=texture(tex_bark_nor,UV).rgb;
	NORMAL_MAP_DEPTH=.738-.53*white;
}
