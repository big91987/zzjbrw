shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/reflection.gdshaderinc"
#include "res://shaders/shelter.gdshaderinc"

// Shared by the skinned head in the field and the photographer's chair.
uniform int layer : hint_enum("Skin", "Eyes", "Ink", "Hair", "Coat");
uniform sampler2D linen : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool woven = false;
instance uniform vec2 eye_shift = vec2(0.);
instance uniform float lid_shadow = .0;
instance uniform vec3 face_right = vec3(1.,0.,0.);
instance uniform vec3 face_forward = vec3(0.,0.,1.);
uniform float weather;
uniform float wet_line = -1.;
uniform float surface = -100.;
varying vec3 world;
varying float altitude;
varying float gloss;
varying vec3 fiber;
varying vec2 face_mm;
varying flat vec3 head_x;
varying flat vec3 head_z;

void vertex(){
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	altitude=VERTEX.y;
	head_x=normalize(mat3(MODELVIEW_MATRIX)*face_right);
	head_z=normalize(mat3(MODELVIEW_MATRIX)*face_forward);
}

// Signed distance to an edge in the artist's coordinates. Keep the
// smallest marks filtered when the follow camera pulls away.
float edge(float d){
	float w=max(.0001,.69*fwidth(d));
	return 1.-smoothstep(-w,w,d);
}

vec3 face(vec2 p,vec3 skin){
	float x=abs(p.x);
	float y=p.y;
	// Work in the rest surface's millimetres, including during a smile.
	vec2 cheek=(vec2(x,y)-vec2(43.,13.))/vec2(23.,14.);
	skin*=mix(vec3(1.),vec3(.991,.847,.793),exp(-dot(cheek,cheek)));
	vec2 socket=vec2((x-32.)/26.,(y-43.-(x-29.)*.32)/11.);
	vec2 bone=vec2((x-38.)/23.,(y-24.-(x-38.)*.18)/6.);
	float inner=edge(abs(y-38.-(x-12.)*.56)-.42*x)*smoothstep(5.,13.,x)*(1.-smoothstep(14.,27.,x));
	float brow=exp(-dot(socket,socket))*.85+.47*smoothstep(47.,74.,y)+.54*inner;
	float temple=smoothstep(45.,67.,x)*smoothstep(-30.,38.,y);
	skin*=mix(vec3(1.),vec3(.54,.332,.317),min(1.,brow+.56*temple+.52*exp(-dot(bone,bone))));
	// Sculpt a short, wedge-shaped shadow under the nose. The bridge and
	// the cast shadow turn with the key light in face_light().
	float base=edge(max(y+3.62-.18*x,x+max(0.,-y-4.)*1.03-8.63));
	vec2 bridge=vec2((x-7.)/4.7,(y-13.)/15.);
	vec2 tip=vec2(x/9.,(y+4.)/5.5);
	float slope=.395*exp(-dot(bridge,bridge))+.41*exp(-dot(tip,tip));
	skin*=mix(vec3(1.),vec3(.52,.294,.226),slope+.48*base);
	skin+=vec3(.137,.101,.065)*edge(length((p-vec2(-1.11,1.71))/vec2(2.21,1.42))-1.);
	skin+=vec3(.065,.049,.031)*edge(x-.96)*smoothstep(3.,14.,y)*(1.-smoothstep(23.,29.,y));
	vec2 chin=vec2(x/10.8,(y+33.6)/2.12);
	float lower=exp(-dot(chin,chin));
	skin*=mix(vec3(1.),vec3(.438,.214,.186),.71*lower);
	float crease=edge(abs(y+33.1-.005*x*x)-.74)*edge(x-7.);
	skin*=1.-.245*crease;
	// Ink runs from just under the lashes and wraps beneath the jaw.
	float t=clamp((24.6-y)/80.5,0.,1.);
	float arc=32.+28.4*t-20.2*t*t;
	float line=min(abs(x-arc),abs(abs(x-arc)-5.53));
	float taper=1.-smoothstep(.756,.993,t);
	float stripes=edge(line-(1.1+.64*sin(2.55*t)+.12*t)*taper)*smoothstep(0.,.025,t)*smoothstep(.0,.25,taper);
	float crest=edge(abs(y-(56.7+.89*x))-3.05)*(1.-smoothstep(26.,33.,x));
	return mix(skin,vec3(.216,.009,.009),max(stripes,crest)*.99);
}

vec3 eye(vec2 p,float height){
	// The upper lid shades the iris as well as the sclera. Only the
	// lower crescent catches the warm light transmitted through the iris.
	vec2 q=p/vec2(11.48,12.12);
	float r=length(q);
	float shade=smoothstep(.5,.768,height+lid_shadow);
	vec3 white=mix(vec3(.421,.393,.36),vec3(.09,.067,.056),shade);
	float light=smoothstep(.2,.915,.5-.56*q.y);
	vec3 red=mix(vec3(.126,.004,.001),vec3(.359,.015,.005),light);
	float rays=cos(19.*atan(q.y,q.x+.00001)+r*2.4);
	red+=vec3(.137,.092,.018)*light*(.77+.23*rays)*edge(abs(r-.709)-.138);
	red*=1.-.71*shade;
	vec3 ink=vec3(.015,.003,.002);
	vec3 hue=mix(ink,red,edge(r-.832));
	hue=mix(hue,vec3(.004,.001,.001),edge(length(q*vec2(1.,.89))-.373));
	hue=mix(white,hue,edge(r-1.));
	float gleam=edge(length(p-vec2(-4.41,2.34))-1.37);
	float glint=edge(length(p-vec2(4.37,-5.65))-.76);
	return mix(hue,vec3(.99,.9,.745),max(gleam,glint*.53));
}

void fragment(){
	if(!IN_SHADOW_PASS && water_reflection(CAMERA_VISIBLE_LAYERS) && world.y<surface-.048)discard;
	if(!FRONT_FACING && layer!=2)NORMAL=-NORMAL;
	float wet=max(1.-smoothstep(-.047,.067,min(altitude-wet_line,world.y-surface)),exposed(world,weather));
	vec3 base=COLOR.rgb;
	gloss=.0;
	fiber=BINORMAL;
	face_mm=(UV-.5)*500.;
	if(layer==0){
		base=face(face_mm,base)*vec3(.392,.379,.322);
		base*=1.-.067*wet;
		gloss=.006+.053*wet;
	}else if(layer==1){
		vec2 gaze=(UV-.5)*64.;
		face_mm=gaze+vec2(COLOR.b>.5?31.53:-31.53,37.45);
		base=eye(gaze-eye_shift,COLOR.g);
	}else if(layer==3){
		float a=UV.x*TAU;
		float strand=sin(7.*a+UV.y*3.)+.58*sin(13.*a-UV.y*6.);
		float stroke=.045*sin(14.*a+UV.y*8.)+.036*cos(6.*a-UV.y*5.);
		fiber+=NORMAL*(stroke-.065);
		base*=vec3(.342,.466,.463)*(1.-.25*wet);
		base*=.936+.066*strand;
		// Thin, broken highlights run along the lock. Taper both ends
		// and let the light direction pick out the polished side.
		float tip=abs(UV.y-.546-.13*cos(a));
		float width=.27*(1.-smoothstep(.02,.218,tip));
		float streak=edge(abs(sin(2.*a-.47*UV.y)) - width)*smoothstep(.0,.1,width);
		base*=mix(vec3(.76,.78,.88),vec3(1.),smoothstep(.0,.61,UV.y));
		base+=vec3(.024,.002,.0005)*edge(abs(sin(3.*a-UV.y*2.1))-.048)*smoothstep(.07,.41,UV.y);
		base+=vec3(.003,.00036,.00026);
		float ridge=edge(abs(sin(a*2.5+.69*UV.y))-.12);
		base*=1.-.29*ridge*smoothstep(.14,.73,UV.y);
		float seam=1.-smoothstep(.067,.301,abs(dot(NORMAL,VIEW)));
		base*=mix(vec3(1.),vec3(.116,.117,.175),seam);
		gloss=(.076+.026*strand+.134*streak+.055*wet)*(1.-seam)*smoothstep(.18,.49,UV.y);
	}else if(layer==4){
		float crease=1.-smoothstep(.10,.36,abs(dot(NORMAL,VIEW)));
		float grain=1.;
		if(woven)grain=clamp(.86+.68*(texture(linen,UV).r-.73),.64,1.11);
		base *= vec3(.582,.578,.596)*grain*(1.-.36*wet)*(1.-crease*.42);
		gloss=(woven?.011:.062)+.147*wet;
	}
	ALBEDO=base;
	ROUGHNESS=mix(.84,.43,wet);
	SPECULAR=.0;
}

// Work in the animated skull frame. Shape the terminator over the
// cheekbone, orbit and chin instead of exposing the full nose topology.
float face_light(vec2 p,vec3 sun,float base){
	float side=dot(sun,head_x);
	float front=dot(sun,head_z);
	float up=dot(sun,cross(head_z,head_x));
	vec2 socket=vec2((abs(p.x)-31.)/28.,(p.y-34.)/15.);
	float eyes=exp(-dot(socket,socket));
	float jaw=1.-smoothstep(-55.,-14.,p.y);
	float plane=front+side*p.x*.0146+up*(.14-.37*eyes-.43*jaw);
	float height=p.y+3.;
	float bridge=1.-smoothstep(1.,8.,abs(height-.67*abs(p.x)));
	float shadow=smoothstep(0.,.57,abs(side))*(1.-smoothstep(5.,17.,abs(p.x)));
	float nose=bridge*shadow*(1.-smoothstep(-.6,1.,side*p.x));
	float band=smoothstep(.015,.171,plane-.14*eyes-.47*nose);
	float mask=(1.-smoothstep(52.,68.,abs(p.x)))*smoothstep(-68.,-49.,p.y);
	return mix(base,band,mask*.93);
}

void light(){
	float n=dot(NORMAL,LIGHT);
	float shade=smoothstep(-.18,.19,n);
	float bright=smoothstep(.48,.73,n);
	float level=.108+.456*shade+.216*bright+.17*max(n,0.);
	if(layer==1 || layer==2)level=.44+.46*smoothstep(-.36,.67,n);
	if(layer==1 && LIGHT_IS_DIRECTIONAL){
		shade=face_light(face_mm,LIGHT,shade);
		level*=.44+.56*shade;
	}
	if(layer==0){
		float cheek=smoothstep(-.065,.212,n);
		if(LIGHT_IS_DIRECTIONAL)cheek=face_light(face_mm,LIGHT,cheek);
		level=.216+.445*cheek+.119*max(.0,n);
		shade=cheek;
	}else if(layer==3){
		level=.179+.449*smoothstep(.012,.101,n)+.244*smoothstep(.506,.598,n)+.095*max(.0,n);
	}else if(layer==4){
		level=.166+.341*smoothstep(.087,.302,n)+.258*max(n,.0);
	}
	vec3 tint=mix(vec3(.849,.692,.638),vec3(1.),shade);
	vec3 direct=LIGHT_COLOR*ATTENUATION/PI;
	DIFFUSE_LIGHT+=tint*level*direct;
	// Warm skylight along the shadow-facing hair and cheek. Restrict the
	// wrap to sunlight, keeping short-range muzzle flashes and lamps local.
	if(LIGHT_IS_DIRECTIONAL && (layer==3 || layer==0)){
		float wrap=(layer==3?.108:.062)*(1.-ATTENUATION);
		DIFFUSE_LIGHT+=LIGHT_COLOR*vec3(1.,.684,.637)*wrap/PI;
	}
	float glint=dot(NORMAL,normalize(LIGHT+VIEW));
	if(layer==3){
		float rim=smoothstep(.55,.94,1.-dot(NORMAL,VIEW));
		// The lengthwise tangent runs from the root to the tip of each lock.
		float slope=abs(dot(fiber,normalize(LIGHT+VIEW)));
		float shine=(1.-smoothstep(.058,.119,slope))+.32*(1.-smoothstep(.19,.33,slope));
		float reflection=gloss*shine*smoothstep(.61,.932,glint);
		SPECULAR_LIGHT+=vec3(1.,.18,.069)*direct*(reflection+rim*.024*shade);
	}else if(layer==0 || layer==4){
		SPECULAR_LIGHT+=vec3(1.,.785,.666)*direct*gloss*smoothstep(.942,.982,glint);
	}
}
