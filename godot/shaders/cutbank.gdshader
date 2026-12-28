shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/reflection.gdshaderinc"
#include "res://shaders/shelter.gdshaderinc"

uniform sampler2D tex_scree_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_scree_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float waterline;
uniform float weather;
varying vec3 point;
varying vec3 slope;

void vertex(){
	point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	slope=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}

void fragment(){
	float h=point.y-waterline;
	if(h<-.053 && water_reflection(CAMERA_VISIBLE_LAYERS) && !IN_SHADOW_PASS)discard;
	vec3 n=normalize(slope);
	vec3 weights=pow(abs(n),vec3(3.2));
	weights/=max(.001,dot(weights,vec3(1.)));
	// Road ballast above iron-stained clay, ending in broken beds of
	// limestone. The height follows the folds in the mesh, not a UV strip.
	vec3 q=vec3(point.x,-UV.x,point.z);
	vec2 a=q.zy*.227;
	vec2 b=q.xy*.227;
	vec2 c=point.xz*.318;
	vec3 fine=texture(tex_scree_alb,a*1.47).rgb*weights.x+texture(tex_scree_alb,b*1.47).rgb*weights.z+
		texture(tex_scree_alb,c).rgb*weights.y;
	vec3 slab=texture(tex_rock_alb,a*vec2(.581,.977)).rgb*weights.x+
		texture(tex_rock_alb,b*vec2(.581,.977)).rgb*weights.z+texture(tex_rock_alb,c*.731).rgb*weights.y;
	vec3 soil=texture(tex_dirt_alb,a).rgb*weights.x+texture(tex_dirt_alb,b).rgb*weights.z+fine*weights.y;
	float strata=UV.x+.131*soil.r+.086*COLOR.b;
	float band=sin(9.17*strata+.61*sin(strata*3.51))+sin(27.931*strata)*.168;
	float ballast=1.-smoothstep(1.13,1.647,UV.y+.467*COLOR.b);
	float clay=smoothstep(3.93,4.691,strata+fine.r+.123*band)*(1.-ballast);
	vec3 limestone=mix(slab*vec3(1.183,1.197,1.386),fine*1.046,.296+.274*band);
	limestone=mix(limestone,vec3(dot(limestone,vec3(.277,.619,.104)))*vec3(1.082,.984,.926),.586);
	vec3 base=mix(limestone,soil*vec3(.84,.992,1.021),clay*.837);
	base=mix(base,fine*vec3(.763,.719,.693),ballast);
	float damp=1.-smoothstep(-.11,1.512,h+.635*(fine.g-.326));
	float tide=1.-smoothstep(.04,.191,abs(h-.453+.156*(fine.r-.276)));
	base=mix(base,vec3(.048,.082,.033)*(.52+fine.r*1.874),damp*.763);
	base*=1.+.261*tide;
	float wet=max(damp,exposed(point,weather));
	base*=.78+.46*COLOR.r;
	ALBEDO=base*(1.-.29*wet);
	AO=clamp(.563+COLOR.r*.586,.0,1.);
	ROUGHNESS=mix(.891,.292,wet);
	// Texture perturbations in each projected plane, no pole at the curve.
	vec2 u=mix(texture(tex_rock_nor,a*vec2(.581,.977)).xy,texture(tex_dirt_nor,a).xy,clay);
	vec2 v=mix(texture(tex_rock_nor,b*vec2(.581,.977)).xy,texture(tex_dirt_nor,b).xy,clay);
	u=mix(u,texture(tex_scree_nor,a*1.47).xy,ballast)*2.-1.;
	v=mix(v,texture(tex_scree_nor,b*1.47).xy,ballast)*2.-1.;
	vec2 w=texture(tex_scree_nor,c).xy*2.-1.;
	vec3 perturb=weights.x*vec3(.0,-u.y,u.x)+weights.z*vec3(v.x,-v.y,.0)+weights.y*vec3(w.x,.0,w.y);
	NORMAL=normalize(mat3(VIEW_MATRIX)*(n+perturb*.889));
}
