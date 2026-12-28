shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D casting : filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D surface : hint_normal, filter_linear_mipmap_anisotropic,repeat_enable;
uniform float weather;
varying vec3 local;
varying vec3 n;
varying mat3 to_eye;

void vertex(){
	local=VERTEX;
	n=NORMAL;
	to_eye=mat3(MODELVIEW_MATRIX);
}

void fragment(){
	vec3 normal=normalize(n);
	vec3 w=pow(abs(normal),vec3(4.));
	w/=dot(w,vec3(1.));
	vec3 p=local*2.39;
	vec3 pits=vec3(texture(casting,p.yz).r,texture(casting,p.xz).r,texture(casting,p.xy).r);
	float rough=dot(pits,w);
	float streak=texture(casting,vec2(p.x+.761*p.z,p.y*.284)*.37).r;
	float recess=1.-COLOR.g;
	float polish=clamp((1.-COLOR.a)*.61+.216*normal.y,0.,1.);
	float oxide=smoothstep(.03,.205,.72-streak+.583*(.812-rough)+recess*.382-.164*polish);
	vec3 bronze=mix(vec3(.241,.118,.056),vec3(.524,.306,.139),polish+.111);
	vec3 verdigris=mix(vec3(.047,.109,.093),vec3(.148,.27,.187),max(.0,normal.y));
	ALBEDO=mix(bronze,verdigris,oxide)*COLOR.g*(.656+.517*rough);
	METALLIC=mix(.817,.288,oxide);
	ROUGHNESS=clamp(.41+.19*oxide+.4*(rough-.75)-.162*polish-.202*weather,.19,.81);
	AO=COLOR.g;
	vec2 a=texture(surface,p.yz).rg*2.-1.;
	vec2 b=texture(surface,p.xz).rg*2.-1.;
	vec2 c=texture(surface,p.xy).rg*2.-1.;
	vec3 grain=vec3(0.,a.x,a.y)*w.x+vec3(b.x,0.,b.y)*w.y+vec3(c.x,c.y,0.)*w.z;
	NORMAL=normalize(NORMAL+to_eye*grain*.218);
}
