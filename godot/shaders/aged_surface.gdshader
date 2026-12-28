shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/shelter.gdshaderinc"
#include "res://shaders/reflection.gdshaderinc"

uniform sampler2D finish : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D worn : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D grain : filter_linear_mipmap,repeat_enable;
uniform sampler2D bumps : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D gloss : filter_linear_mipmap,repeat_enable;
uniform vec3 tint : source_color;
uniform float scale;
uniform float metal;
uniform float weather;
uniform float age;
varying vec3 world;
varying vec3 local;
varying vec3 n;
varying vec3 model_x;
varying vec3 model_y;
varying vec3 model_z;

void vertex(){
	world = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	local = VERTEX;
	n = NORMAL;
	model_x=MODELVIEW_MATRIX[0].xyz;
	model_y=MODELVIEW_MATRIX[1].xyz;
	model_z=MODELVIEW_MATRIX[2].xyz;
}

void fragment(){
	if(world.y<.74 && water_reflection(CAMERA_VISIBLE_LAYERS) && !IN_SHADOW_PASS) discard;
	// Use the wall's own axes. Runoff follows gravity on damaged sloping surfaces.
	vec3 a = abs(n);
	vec2 uv;
	vec3 s;
	vec3 t;
	if (a.y>max(a.x,a.z)){
		uv = local.xz;
		s = model_x;
		t = model_z;
	} else if(a.x>a.z) {
		uv = vec2(local.z,-local.y);
		s = model_z;
		t = -model_y;
	} else {
		uv = vec2(local.x,-local.y);
		s = model_x;
		t = -model_y;
	}
	vec2 wall_uv = vec2(world.x+world.z*.71,-world.y);
	vec2 xy = mix(wall_uv,world.xz,smoothstep(.58,.92,a.y));
	// The coarse rust scan is centred on 0.78. Work relative to its median,
	// so most of the original finish survives even after mip filtering.
	float drip = texture(grain,xy*vec2(.277,.036)).r;
	float macro = texture(grain,xy*.036+vec2(.26,.57)).r;
	float chips = texture(grain,uv*.71).r;
	vec2 q = uv*scale;
	vec3 finish_rgb = texture(finish,q).rgb;
	float lightness = dot(finish_rgb,vec3(.285,.635,.08));
	vec3 paint = mix(finish_rgb,vec3(lightness)*1.44,min(1.,metal*2.8)) * tint;
	paint *= 1.05 + 3.1*metal;
	vec3 raw = texture(worn,uv*.38+vec2(.23,.18)).rgb;
	float foot = 1.-smoothstep(-.18,1.35,local.y+1.74*(chips-.78));
	float wet = max(exposed(world,weather),1.-smoothstep(1.,1.83,world.y-.31*chips));
	wet=mix(wet,.388+.327*chips,1.-smoothstep(-3.,-.63,world.y));
	float score=(.78-drip)*.75+(.78-macro)*.35+(.78-chips)*.65+.077*foot;
	float damage = smoothstep(.111,.171,score+age*.53+.057*(1.-COLOR.a));
	float patina = min(1.,damage*(.39+1.45*metal));
	float soot = clamp(.947+1.34*(drip-.78)-.3*foot-.25*wet+.74*(macro-.78),.38,1.22);
	AO=COLOR.g;
	ALBEDO = mix(paint,raw*.8,patina)*soot*COLOR.g;
	vec2 normal = texture(bumps,q).rg*2.-1.;
	NORMAL = normalize(NORMAL + (normal.x*s+normal.y*t)*(.47+.45*damage));
	float rough = texture(gloss,q).r;
	ROUGHNESS = clamp(mix(.43 + .51*rough, .21, .72*wet)+damage*.14-.15*metal,.22,.98);
	METALLIC = metal*(1.-damage*.84);
}
