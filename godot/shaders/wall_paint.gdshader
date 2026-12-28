shader_type spatial;
render_mode cull_disabled, diffuse_burley;
#include "res://shaders/shelter.gdshaderinc"
#include "res://shaders/reflection.gdshaderinc"

// Old railway prints pasted directly onto brick. The torn edge and the
// deepest mortar joints reveal the same brickwork visible beyond the image.
uniform sampler2D print_atlas : source_color,filter_linear_mipmap_anisotropic;
uniform sampler2D brick : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D relief : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D worn : filter_linear_mipmap_anisotropic,repeat_enable;
uniform float weather;
varying vec3 wall;
varying vec3 position_world;

void vertex(){
	wall=VERTEX;
	position_world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}

void fragment(){
	vec2 panel=fract(UV*4.);
	vec2 edge=min(panel,1.-panel);
	vec2 stone=vec2(wall.x,-wall.y);
	float blot=texture(worn,stone*vec2(.276,.184)+.537).r;
	float grit=texture(worn,stone*1.164).r;
	float fall=texture(worn,stone*vec2(.924,.055)).r;
	float strength=min(edge.x,edge.y)-.024+.154*(blot-.78);
	float score=blot*.477+grit*.347+fall*.176;
	if(strength<.011+.217*(.84-grit)||score<.655)discard;
	vec2 q=stone/3.7;
	vec3 stone_rgb=texture(brick,q).rgb;
	vec3 pigment=texture(print_atlas,UV).rgb;
	vec2 ridges=texture(relief,q).rg*2.-1.;
	float coverage=smoothstep(.641,.817,score)*smoothstep(.011,.051,strength);
	coverage*=1.-.628*min(1.,length(ridges)*1.4);
	pigment*=vec3(.851,.786,.666)*(.923+.281*stone_rgb.r);
	float wet=exposed(position_world,weather);
	ALBEDO=mix(stone_rgb*.787,pigment,coverage)*(.739+.291*blot-.326*wet);
	ROUGHNESS=.824-.328*wet;
	SPECULAR=.186;
	NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*vec3(ridges.x,ridges.y,.0)*.688);
}
