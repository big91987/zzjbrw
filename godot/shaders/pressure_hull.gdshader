shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/reflection.gdshaderinc"
#include "res://shaders/shelter.gdshaderinc"

uniform sampler2D tex_paint_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_paint_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_paint_rgh : filter_linear_mipmap,repeat_enable;
uniform sampler2D oxide : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D pit : filter_linear_mipmap, repeat_enable;
uniform float weather;
uniform float datum;
varying vec3 world;
varying vec3 local;
varying vec3 normal_model;
varying vec3 longitudinal;
varying vec3 athwart;
varying vec3 vertical;

void vertex(){
	local=VERTEX;
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	normal_model=NORMAL;
	longitudinal=MODELVIEW_MATRIX[0].xyz;
	athwart=MODELVIEW_MATRIX[2].xyz;
	vertical=MODELVIEW_MATRIX[1].xyz;
}

void fragment(){
	if(water_reflection(CAMERA_VISIBLE_LAYERS)&&world.y<datum-.032&&!IN_SHADOW_PASS)discard;
	vec3 a=abs(normalize(normal_model));
	vec2 p=vec2(local.x,-local.y);
	vec3 s=longitudinal;
	vec3 t=vertical;
	if (a.y>max(a.x,a.z)) {
		p=local.xz;
		t=-athwart;
	}else if (a.x>a.z){
		p=vec2(local.z,-local.y);
		s=athwart;
	}
	vec2 plated=p*vec2(.246,.244);
	vec3 coat=texture(tex_paint_alb,plated).rgb;
	vec3 rust=texture(oxide,p*.453).rgb;
	float pits=texture(pit,p*.756).r;
	float film=texture(tex_paint_rgh,plated).r;
	float marks=texture(pit,p*vec2(.484,.062)).r;
	float run=texture(pit,p*vec2(1.163,.157)).r;
	float h=world.y-datum;
	float line=h+.361*(pits-.78)+.064*sin(2.161*local.x);
	float wet=max(exposed(world,weather),1.-smoothstep(.062,1.312,line));
	float scaling=(1.-smoothstep(.021,.254,abs(line-.496)));
	float under=1.-smoothstep(.074,.099,h);
	float chalk=1.-smoothstep(.061,.076,abs(h-.993));
	vec3 enamel=mix(vec3(.065,.126,.148),vec3(.237,.072,.038),under);
	enamel=mix(enamel,vec3(.571,.523,.396),chalk*.877);
	float pigment=dot(coat,vec3(.297,.647,.056));
	// Vertical trails start at the scuppers, while riveted seams along
	// the lower strake corrode from salt left in the splash zone.
	float streak=abs(fract((local.x+13.302)/.511+.5)-.5);
	float drain=(1.-smoothstep(.083,.463,streak+1.17*(pits-.78)))*step(.3,a.z);
	drain*=smoothstep(.753,1.912,h)*step(h,1.828);
	float joint=1.-smoothstep(.017,.077,abs(h-1.124)+.198*(run-.78));
	enamel*=.503+1.856*pigment;
	float stain=clamp((.78-marks)*2.131+(.78-pits)*1.843+(.78-run)*1.94,0.,1.);
	float erosion=smoothstep(.327,.543,stain+.248*scaling+.183*drain+.227*joint+.179*(1.-COLOR.a));
	vec3 skin=mix(enamel,rust*vec3(1.175,.789,.542),erosion);
	skin*=1.-.263*stain;
	float weed=1.-smoothstep(.093,.643,line+1.41*(marks-.78));
	ALBEDO=mix(skin,skin*vec3(.247,.539,.347),weed*.917)*COLOR.g*(1.-wet*.346);
	METALLIC=(.434-.314*erosion)*(1.-weed);
	ROUGHNESS=mix(.483+.276*film+.143*erosion,.129+.247*erosion+.061*film,wet);
	SPECULAR=.493;
	AO=COLOR.g;
	vec2 bumps=texture(tex_paint_nor,plated).rg*2.-1.;
	vec3 perturb=bumps.x*s+bumps.y*t;
	NORMAL=normalize(NORMAL+(perturb-NORMAL*dot(NORMAL,perturb))*(.389+.626*erosion));
}
