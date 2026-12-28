shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D wall : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D fissures : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D roughness_map : filter_linear_mipmap,repeat_enable;
uniform sampler2D sand : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform float weather;
uniform bool slate=false;
uniform bool folds=false;
varying vec3 p;
varying vec3 face;

void vertex() {
	p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	face=normalize((MODEL_MATRIX*vec4(NORMAL,0.)).xyz);
}

vec3 project_rock(sampler2D map, vec3 uv, vec3 w) {
	return texture(map,uv.zy).rgb*w.x+texture(map,uv.xz).rgb*w.y+texture(map,uv.xy).rgb*w.z;
}

void fragment(){
	vec3 n=normalize(face);
	vec3 w=pow(abs(n),vec3(4.));
	w/=max(.01,w.x+w.y+w.z);
	float dip=sin(.127*p.x+.053*p.z)*.42+sin(.061*p.z)*.147;
	float bed=p.y+dip+p.z*.038-p.x*.061;
	if(folds){
		bed = p.y + dip * 1.27 + p.x * .267 + .173*p.z + 1.324*cos(p.z*.079);
	}
	vec3 u=vec3(p.x,-bed,p.z)*vec3(.153,.122,.153);
	vec3 c=project_rock(wall,u,w);
	vec3 broken=project_rock(wall,u*.376+vec3(.153,.07,-.295),w);
	vec3 base=mix(c,broken,.33);
	float stain=.59+.234*sin(bed*1.14+broken.r*1.38)+.081*sin(bed*6.43+broken.r*4.68)+.18*cos(bed*.367);
	float iron=smoothstep(.29,.77,stain);
	vec3 pigment=mix(vec3(1.19,.753,.619),vec3(1.51,1.31,1.063),iron);
	float drip=texture(roughness_map,vec2(p.x+p.z,-p.y*.248)*.103).r;
	float top=smoothstep(.51,.923,n.y+broken.g*.367);
	float powder=top*(.518+.36*iron);
	vec3 dust=texture(sand,p.xz*.147).rgb*vec3(2.16,2.31,2.08);
	if(folds){
		float streak=smoothstep(.23,.812,iron*.783+drip*.286);
		pigment=mix(vec3(.76,.537,.351),vec3(1.82,1.776,1.48),streak);
		pigment*=.785+.258*smoothstep(.1,.51,broken.g+drip*.36);
		dust*=vec3(.798,.969,1.124);
	}
	if(slate){
		pigment=mix(vec3(.526,.63,.763),vec3(1.217,.978,.716),iron);
		pigment*=.616+.541*smoothstep(.24,.749,drip*.692+.354*stain);
		dust*=vec3(.386,.372,.397);
		powder*=.544;
	}
	vec3 rock=base*pigment*(.926+.46*drip);
	ALBEDO=mix(rock,dust,powder)*(1.-weather*.251);
	vec3 a=texture(fissures,u.zy).rgb*2.-1.;
	vec3 b=texture(fissures,u.xz).rgb*2.-1.;
	vec3 cnormal=texture(fissures,u.xy).rgb*2.-1.;
	vec3 dent=w.x*vec3(0.,a.y,a.x)+w.y*vec3(b.x,0.,b.y)+w.z*vec3(cnormal.x,cnormal.y,0.);
	NORMAL=normalize((VIEW_MATRIX*vec4(normalize(n+dent*(.76-.43*powder)),0.)).xyz);
	ROUGHNESS=clamp(.482+(texture(roughness_map,u.zy).r*w.x+texture(roughness_map,u.xz).r*w.y+texture(roughness_map,u.xy).r*w.z)*.52-.196*weather,.31,.96);
	SPECULAR=.27;
}
