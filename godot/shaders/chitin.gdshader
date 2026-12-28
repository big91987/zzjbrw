shader_type spatial;

uniform vec3 base : source_color;
uniform bool ivory;
uniform bool facets;
uniform float wetness = 0.;
uniform sampler2D skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ridges : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flecks : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 p;
varying vec3 n;

void vertex(){
	p=VERTEX;
	n=NORMAL;
}

float shell(sampler2D tex, vec3 pos, vec3 w) {
	return dot(w,vec3(texture(tex,pos.zy).r,texture(tex,pos.xz).r,texture(tex,pos.xy).r));
}

void fragment(){
	vec3 weight = pow(abs(n),vec3(4.));
	weight /= max(dot(weight,vec3(1.)),.001);
	vec3 f=p*vec3(2.36,2.14,1.43);
	float rough=shell(ridges,f,weight);
	float stain=shell(flecks,p*.573,weight);
	float crack=shell(skin,f*.743,weight);
	float grain=shell(ridges,f*3.37,weight);
	float band=sin(p.z*42.+p.x*5.6-3.318*stain+2.654*n.y+5.11*crack);
	float shine=pow(1.-max(dot(VIEW,NORMAL),0.),3.);
	float raised=smoothstep(.23,.91,COLOR.r);
	float speck=smoothstep(.34,.727,stain*.46+rough*.54+grain*.31-.248);
	float mottling=clamp(.237+stain*.83+crack*2.76-.46*speck+.107*band,.164,1.314);
	vec3 color=base*mottling*mix(.347,1.,COLOR.g);
	color=mix(color,vec3(.226,.106,.037),(.117+.073*raised)*speck);
	color*=clamp(.787+.306*n.y+.357*raised,.409,1.3);
	if(ivory){
		float tip=smoothstep(.283,.824,-p.z);
		color*=mix(vec3(1.,.884,.821),vec3(.193,.129,.076),tip);
	}
	AO=COLOR.g;
	ALBEDO=color*(1.-.26*wetness);
	ROUGHNESS=clamp(.043+rough*.537+.213*speck-.14*wetness,.143,.563);
	SPECULAR=.693;
	CLEARCOAT=.35+shine*.452;
	CLEARCOAT_ROUGHNESS=.309-.147*wetness;
	float detail=.46*rough+.354*grain+crack*1.285+.161*speck+.121*band;
	vec3 r1=cross(dFdy(VERTEX),NORMAL),r2=cross(NORMAL,dFdx(VERTEX));
	float det=dot(dFdx(VERTEX),r1);
	vec3 slope=sign(det)*(dFdx(detail)*r1+dFdy(detail)*r2);
	NORMAL=normalize(max(abs(det),1e-8)*NORMAL-(facets?.00021:.00338)*slope);
	if(facets){
		ROUGHNESS=.134;
		ALBEDO=base*.394;
		EMISSION=base*(.286+speck*.116);
	}
}
