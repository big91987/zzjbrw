shader_type spatial;
render_mode cull_disabled;

uniform sampler2D ground : filter_nearest,repeat_disable;
uniform sampler2D ochre : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D cracked : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap,repeat_enable;
uniform float extent;
uniform float force;
uniform float ripple;
varying vec3 grit;
varying float crest;

// Match the triangle split of the driving surface so the skirt dips below
// the actual dune instead of cutting the intervening ridges with a flat quad.
float elevation(vec2 p) {
	ivec2 n = textureSize(ground,0)-ivec2(1);
	vec2 at = (p/extent+.5)*vec2(n);
	ivec2 i = clamp(ivec2(floor(at)),ivec2(0),n-ivec2(1));
	vec2 k = fract(at);
	ivec2 middle = k.x>k.y ? ivec2(1,0) : ivec2(0,1);
	return dot(vec3(1.-max(k.x,k.y),abs(k.x-k.y),min(k.x,k.y)),
		vec3(texelFetch(ground,i,0).r,texelFetch(ground,i+middle,0).r,texelFetch(ground,i+ivec2(1),0).r));
}

void vertex() {
	vec2 p = VERTEX.xz;
	vec2 world=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
	float t = clamp((p.y+4.)/14.3,0.,1.);
	float bow = length(vec2(p.x,p.y*.71+1.54));
	float broken = textureLod(noise_tex,world*.071+vec2(0.,ripple*.073),1.61).r;
	float wall = abs(p.x)-.483-max(p.y+3.19,0.)*.323-.582*(broken-.5);
	float ridge = .91*exp(-wall*wall*1.47)*smoothstep(-3.8,-1.8,p.y);
	float swell = .393*exp(-bow*bow*.56)+ridge;
	crest=swell*(1.-smoothstep(.42,.962,t))*(.382+.86*broken+.165*sin(p.x*3.65+ripple*6.41+p.y*1.86));
	crest *= force;
	VERTEX.y=elevation(world)-MODEL_MATRIX[3].y+crest-.037;
	grit=vec3(world.x,VERTEX.y,world.y);
}
void fragment(){
	vec2 scroll=grit.xz*.34+grit.y*vec2(.186,.172)+vec2(.0,ripple*.066);
	float fine=texture(noise_tex,scroll*.931).r;
	float chaff=texture(noise_tex,scroll*3.72+vec2(.012,ripple*.124)).r;
	vec3 crust=texture(cracked,grit.xz*.497).rgb;
	vec3 sand=texture(ochre,scroll).rgb;
	float detail=fine*.772+chaff*.577;
	float clod=clamp(.626-.364*crest+detail*.242,.13,.964);
	ALBEDO=mix(sand*vec3(1.974,1.738,1.57),crust*vec3(1.569,1.485,1.444),clod)*(.731+.285*detail);
	vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
	vec3 n=normalize(cross(dx,dy));
	n=dot(n,VIEW)>0.?n:-n;
	vec3 a=cross(dy,n), b=cross(n,dx);
	float d=dot(a,dx);
	vec3 slope=sign(d)*(dFdx(detail)*a+dFdy(detail)*b);
	NORMAL=normalize(max(abs(d),1e-8)*n-.063*slope);
	ROUGHNESS=.891;
}
