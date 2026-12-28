shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"

uniform sampler2D face : source_color, filter_linear, repeat_disable;
uniform float light = 0.;
uniform float wetness = 0.;
varying vec2 disk;

void vertex(){
	vec3 at=VERTEX-vec3(0.,.187,.017);
	disk=vec2(at.x,-dot(at.yz,vec2(cos(.991),-sin(.991))))/.077;
}

void fragment(){
	vec3 print_color=texture(face,disk*.5+.5).rgb;
	float rim=smoothstep(.722,.998,dot(disk,disk));
	vec3 lit=print_color*(1.-.673*rim);
	ALBEDO=lit;
	ROUGHNESS=.198-.064*wetness;
	SPECULAR=.32;
	RADIANCE=local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
	EMISSION=lit*(.206+light*vec3(.931,.83,.533));
}
