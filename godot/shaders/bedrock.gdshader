shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://shaders/reflection.gdshaderinc"
uniform sampler2D diffuse:source_color,filter_linear_mipmap_anisotropic;
uniform sampler2D arm:filter_linear_mipmap;
uniform sampler2D detail:hint_normal,filter_linear_mipmap_anisotropic;
uniform float sea_level;
uniform float weather;
uniform bool rim=false;
uniform bool loose=false;
uniform sampler2D talus:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D fissure:hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 axis;
varying vec3 place;
varying float up;
varying float contact;

void vertex() {
	place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	axis=normalize(MODEL_NORMAL_MATRIX*NORMAL);
	up=axis.y;
	contact=loose ? smoothstep(.006,.098,VERTEX.y) : 1.;
}

void fragment(){
	float h=place.y-sea_level;
	if(water_reflection(CAMERA_VISIBLE_LAYERS) && h<-.054) discard;
	vec3 base=texture(diffuse,UV).rgb;
	vec3 packed=texture(arm,UV).rgb;
	vec3 bumps=texture(detail,UV).rgb;
	if(rim){
		vec3 n=normalize(axis);
		vec3 w=pow(abs(n),vec3(4.));
		w/=max(.01,w.x+w.y+w.z);
		vec3 q=vec3(place.x,-place.y+sin(place.z*.61)*.21,place.z)*.132;
		vec3 stone=texture(talus,q.zy).rgb*w.x+texture(talus,q.xz).rgb*w.y+texture(talus,q.xy).rgb*w.z;
		// Keep the original UV exactly on the lip, then reveal exposed
		// strata as the photo folds into the unscanned surface.
		float weight=smoothstep(.0,.012,UV2.x);
		float bedding=.5+.5*cos(place.y*3.267+place.z*.367+stone.g*4.113);
		stone*=.849+.208*bedding;
		stone=mix(stone,texture(talus,q.xy*vec2(.221,.46)+q.zy*.12).rgb,.191);
		stone*=mix(vec3(.492,.523,.578),vec3(1.12,1.057,1.179),smoothstep(-192.,-149.,place.x));
		// Do not drag the last row of texels several metres inland.
		base=mix(base,stone,weight);
		packed=mix(packed,vec3(.849,.753,0.),weight);
		vec2 a=texture(fissure,q.zy).xy*2.-1.;
		vec2 b=texture(fissure,q.xz).xy*2.-1.;
		vec2 c=texture(fissure,q.xy).xy*2.-1.;
		vec3 dent=w.x*vec3(0.,a.y,a.x)+w.y*vec3(b.x,0.,b.y)+w.z*vec3(c.x,c.y,0.);
		NORMAL=normalize((VIEW_MATRIX*vec4(normalize(n+dent*.813*weight),0.)).xyz);
		bumps=mix(bumps,vec3(.5,.5,1.),weight);
	}
	// A partly buried stone picks up the colour and contact shadow
	// of the soil. Damp faces and darker crevices hold more dust.
	if (loose) {
		float cover=1.-smoothstep(-224.,-162.,place.x);
		cover*=smoothstep(56.,93.,place.z)*(1.-smoothstep(159.,183.,place.z));
		float tone=.72+.19*sin(place.x*2.46+place.z*3.41);
		base*=mix(vec3(.893,.782,.741),vec3(.406,.334,.231),cover);
		float igneous=(1.-smoothstep(-218.,-192.,place.z))*(1.-smoothstep(-122.,-88.,place.x));
		base*=mix(vec3(1.),vec3(.49,.627,.704),igneous);
		base*=mix(.45,1.,contact)*tone;
	}
	// In the iron belt, oxidation bands cut through the exposed face,
	// continuing at the same dip as the adjacent weathered slopes.
	float belt=smoothstep(72.,111.,place.z)*(1.-smoothstep(224.,258.,place.z))*
		smoothstep(-131.,-82.,place.x)*(1.-smoothstep(17.,48.,place.x));
	float pore=1.-packed.r;
	if(belt>.002) {
		float level=place.y+.14*place.z-.045*place.x+1.38+.63*base.g+packed.g*.346;
		float band=sin(1.53*level)+.62*cos(3.614*level)+.59*bumps.g;
		vec3 oxide=mix(vec3(.492,.499,.551),vec3(1.22,.611,.294),smoothstep(-.4,.978,band));
		base*=mix(vec3(1.),oxide*(.938-.43*pore),belt*.826);
	}
	float band=h-pore*.328-.226*packed.g-.07*sin(2.48*place.z+place.x);
	float brine=1.-smoothstep(.068,.651,band);
	float growth=smoothstep(-.24,.113,band)*(1.-smoothstep(.244,.893,band));
	float damp=max(brine,weather*(.563+.437*smoothstep(.095,.823,up)));
	vec3 algae=vec3(.46,.636,.352)*(.724+base.g);
	ALBEDO=mix(base,base*algae,growth*.846)*(1.-damp*.457);
	ROUGHNESS=mix(max(.341,packed.g),.114+.164*packed.g,damp);
	AO=packed.r;
	NORMAL_MAP=bumps;
	NORMAL_MAP_DEPTH=.917-damp*.15;
}
