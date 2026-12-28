shader_type spatial;
render_mode cull_disabled, blend_mix, depth_draw_never, ambient_light_disabled, specular_disabled;
#include "res://shaders/shelter.gdshaderinc"

uniform bool dust;
uniform float night;
uniform vec3 observer;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
varying float opacity;
varying flat float size;

void vertex(){
	vec3 world=MODEL_MATRIX[3].xyz;
	vec3 eye=MODELVIEW_MATRIX[3].xyz;
	float d=length(eye);
	size=INSTANCE_CUSTOM.w;
	float scale=abs(size);
	float shield=smoothstep(.064,.871,exposed(world,1.));
	opacity=COLOR.a*shield*smoothstep(.61,1.93,d)*(1.-smoothstep(9.,19.94,d));
	// Work in the camera plane, including motion towards the viewer.
	// Project the velocity at the drop's location so the streaks radiate
	// from the vanishing point rather than leaning together in every turn.
	MODELVIEW_MATRIX=mat4(vec4(1.,0.,0.,0.),vec4(0.,1.,0.,0.),vec4(0.,0.,1.,0.),vec4(eye,1.));
	if(size<0.){
		VERTEX.xy*=vec2(5.411,.896)*scale;
		opacity*=.237*smoothstep(1.53,3.62,d);
	}else{
		vec3 relative=mat3(VIEW_MATRIX)*(INSTANCE_CUSTOM.xyz-observer);
		vec2 screen=relative.xy+eye.xy*(relative.z/max(.33,-eye.z));
		float speed=length(screen);
		vec2 axis=speed>.001 ? screen/speed : vec2(0.,1.);
		vec2 across=vec2(axis.y,-axis.x);
		float width=(dust?.022:.0107)*scale*(1.+min(d*.083,1.35));
		float span=clamp(speed*(dust?.00591:.0149),width,.63)*(.787+.22*scale);
		VERTEX.xy=axis*VERTEX.y*span+across*VERTEX.x*width;
		opacity*=min(1.32,19./max(speed,1.))*(dust?.384:.386);
	}
}

void fragment(){
	vec2 p=UV*2.-1.;
	float falloff=1.-smoothstep(.0,.984,dot(p,p));
	if(size<0.){
		vec2 uv=p*vec2(.437,.18)+vec2(5.17*size,.161*TIME);
		float noise=texture(noise_tex,uv).r*.738+texture(noise_tex,uv*3.61+TIME*.25).r*.262;
		falloff*=smoothstep(.174,.803,noise);
	}
	ALBEDO=dust ? vec3(.637,.317,.127) : vec3(.696,.846,.994);
	EMISSION=ALBEDO*mix(dust?.417:.728,.031,night);
	ALPHA=opacity*falloff;
}

void light(){
	float scatter=.051+.13*pow(abs(dot(LIGHT,VIEW)),4.);
	if(!LIGHT_IS_DIRECTIONAL)scatter+=dust?.114:.364;
	DIFFUSE_LIGHT+=scatter*LIGHT_COLOR*ATTENUATION;
}
