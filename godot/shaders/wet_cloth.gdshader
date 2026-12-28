shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/reflection.gdshaderinc"
#include "res://shaders/shelter.gdshaderinc"

uniform float weather;
uniform bool skin=false;

uniform sampler2D cloth : source_color,filter_linear_mipmap_anisotropic;
uniform sampler2D grain : hint_normal,filter_linear_mipmap_anisotropic;
uniform sampler2D occlusion : hint_default_white,filter_linear_mipmap;
uniform vec3 dye : source_color;
uniform vec4 finish; // normal strength, roughness, metal, absorbency
uniform float wet_line = -1.;
uniform float surface = -100.;
varying vec3 world;
varying float altitude;

void vertex(){
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	altitude=VERTEX.y;
}

void fragment(){
	if(!IN_SHADOW_PASS && water_reflection(CAMERA_VISIBLE_LAYERS) && world.y<surface-.048)discard;
	if(!FRONT_FACING)NORMAL=-NORMAL;
	vec3 fabric=texture(cloth,UV).rgb*dye*COLOR.rgb;
	// The hem retains water. Folds and seams break the drying edge.
	float seam=texture(occlusion,UV).r;
	float relative=min(altitude-wet_line,world.y-surface);
	float damp=1.-smoothstep(-.039,.083,relative+.043*(seam-1.)+.141*(fabric.r-.099));
	damp=max(damp,exposed(world,weather)*(.59+.331*max(.0,(INV_VIEW_MATRIX*vec4(NORMAL,0.)).y)));
	ALBEDO=fabric*mix(1.,1.-finish.w,damp);
	NORMAL_MAP=texture(grain,UV).xyz;
	NORMAL_MAP_DEPTH=finish.x*(1.-.14*damp);
	AO=seam;
	METALLIC=finish.z;
	// Bare skin sheds rain, while cloth absorbs it into the weave.
	float slick=skin?.263:.276+.132*seam;
	ROUGHNESS=mix(finish.y,slick,damp);
	SPECULAR=skin?mix(.31,.395,damp):.5;
}
