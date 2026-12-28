shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;
#include "res://shaders/shelter.gdshaderinc"

uniform sampler2D grime : filter_linear_mipmap,repeat_enable;
uniform float weather;
uniform bool open_view;
uniform float lamp = 0.;
uniform sampler2D panorama : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D sunset : source_color,filter_linear_mipmap,repeat_enable;
uniform vec3 to_sun;
uniform float night;
uniform float cloud;
uniform float dusk;
varying vec3 local;
varying vec3 position_world;
varying vec3 local_n;

void vertex() {
	local=VERTEX;
	position_world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	local_n=NORMAL;
}

void fragment() {
	vec3 n=abs(local_n);
	vec2 p=vec2(n.x>n.z ? local.z : local.x,local.y);
	float dust=texture(grime,p*vec2(.275,.18)).r;
	float film=texture(grime,p*vec2(.69,.086)).r;
	float streak=texture(grime,p*vec2(1.33,.068)+vec2(0.,TIME*.062)).r;
	float drips=(1.-smoothstep(.611,.727,streak+.28*(dust-.772)))*exposed(position_world,weather);
	float coating=smoothstep(.671,.873,film*.56+dust*.44);
	// Old rolled glass distorts the reflected panorama. Match the sun
	// azimuth and the two horizon heights used in the sky material.
	vec3 ray=normalize(mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL));
	ray.y+=.026*(film-.77)+.037*(dust-.79)+.031*drips;
	float az=atan(ray.x,ray.z)-atan(to_sun.x,to_sun.z);
	float pitch=asin(clamp(to_sun.y,-1.,1.))/PI;
	float altitude=asin(clamp(ray.y,-1.,1.));
	float blend=smoothstep(0.,max(.03,to_sun.y*.84),ray.y);
	float y=.5-altitude/PI;
	vec3 sky=min(textureLod(panorama,vec2(.59961+az/TAU,clamp(y-(.21094-pitch)*blend,.004,.993)),1.8+coating*2.).rgb,vec3(2.31));
	if(dusk>.001){
		vec3 gold=textureLod(sunset,vec2(.60449+az/TAU,clamp(y-(.01172-pitch)*blend,.004,.993)),2.5).rgb;
		sky=mix(sky,min(gold*.218,vec3(1.93)),dusk);
	}
	float skyward=smoothstep(-.012,.337,ray.y+.157*(film-.753));
	sky*=mix(.123,1.,skyward)*(1.-.965*night)*(1.-.441*cloud);
	float edge=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),4.);
	vec3 glass=mix(vec3(.018,.048,.054),vec3(.064,.102,.091),coating);
	ALBEDO=mix(glass,vec3(.208,.19,.13),coating*.22);
	METALLIC=open_view ? .05 : .29;
	SPECULAR=.29;
	ROUGHNESS=clamp(.246+coating*.28-drips*.16,.095,.68);
	EMISSION=vec3(1.,.52,.22)*lamp*(.7+.44*film);
	vec3 reflected=sky*vec3(.84,.959,1.094)*(.177+.513*edge)*(.979-.379*coating);
	EMISSION+=reflected*(open_view ? 1.31 : 1.);
	ALPHA=open_view ? min(.85,.107+.143*coating+.58*edge+drips*.095) : 1.;
}
