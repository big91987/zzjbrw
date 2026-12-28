shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/reflection.gdshaderinc"

uniform sampler2D tex_stone_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_stone_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_stone_rgh : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_lichen_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_lichen_nor : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_lichen_rgh : filter_linear_mipmap, repeat_enable;
uniform float datum;
uniform float weather;
varying vec3 point;
varying vec3 normal_ws;

void vertex() {
	point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	normal_ws=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}

void fragment() {
	if(water_reflection(CAMERA_VISIBLE_LAYERS)&&point.y<datum-.036&&!IN_SHADOW_PASS)discard;
	vec3 n=normalize(normal_ws);
	vec3 axis=abs(n);
	// Cylindrical projection would squeeze the cap of each column. Use
	// the dominant plane of the fractured face and reconstruct its basis.
	vec3 east=axis.y>max(axis.x,axis.z) ? vec3(1.,0.,0.) :
		(axis.x>axis.z ? vec3(0.,0.,-sign(n.x)) : vec3(sign(n.z),0.,0.));
	vec3 up=axis.y>max(axis.x,axis.z) ? vec3(0.,0.,-sign(n.y)) : vec3(0.,1.,0.);
	vec2 p=vec2(dot(east,point),-dot(up,point));
	vec2 uv=p*vec2(.357,.332);
	vec2 tuft=p*.628;
	vec3 stone=texture(tex_stone_alb,uv).rgb;
	vec3 moss=texture(tex_lichen_alb,tuft).rgb;
	float variation=texture(tex_stone_rgh,p*.083+vec2(-.31,.17)).r;
	float rgh=texture(tex_stone_rgh,uv).r;
	float crust=texture(tex_lichen_rgh,tuft).r;
	float seam=point.y+.293*point.z-.14*point.x+1.21*rgh;
	float vein=smoothstep(.77,.99,cos(seam*2.37)*.692+.308*variation);
	float cap=smoothstep(.173,.831,n.y);
	float edge=1.-COLOR.a;
	float low=point.y-datum+.29*(crust-.4)+.11*sin(point.z*2.014+.164*point.x);
	float splash=1.-smoothstep(.018,1.132,low);
	float green=smoothstep(.26,1.089,.33*cap+.19*edge+.59*variation+.31*crust-.184);
	green*=smoothstep(.271,1.37,low);
	vec3 face=stone*vec3(2.34,2.861,3.322)+vec3(.017,.02,.022);
	face*=.64+.437*variation+.312*rgh;
	face=mix(face,vec3(.236,.19,.132),.264*vein);
	face=mix(face,moss*vec3(1.17,1.261,.963),green);
	face+=edge*vec3(.029,.025,.022);
	face=mix(face,face*vec3(.362,.534,.293),splash);
	float wet=max(splash,weather*(.48+.52*cap));
	ALBEDO=face*(1.-.289*wet)*COLOR.r;
	ROUGHNESS=mix(clamp(mix(rgh,crust,green)*1.21,.412,.934),.131+.136*crust,wet);
	SPECULAR=.285+wet*.221;
	AO=clamp(COLOR.r,.41,1.);
	vec2 bumps=mix(texture(tex_stone_nor,uv).xy,texture(tex_lichen_nor,tuft).xy,green)-.5;
	vec3 perturb=(east*bumps.x+up*bumps.y)*1.293;
	NORMAL=normalize((VIEW_MATRIX*vec4(n+perturb-n*dot(perturb,n),0.)).xyz);
}
