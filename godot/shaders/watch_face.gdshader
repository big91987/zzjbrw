shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 returns[16]; // east, north, persistence, cross-section
uniform int echoes;
uniform float bearing;
uniform bool linked;
varying vec2 at;

void vertex(){
	at=VERTEX.xy/.319;
}

void fragment(){
	float r=length(at);
	float a=atan(at.x,at.y+.00001);
	float delta=mod(bearing-a,TAU);
	float pixel=max(fwidth(r),.001);
	float falloff=1.-smoothstep(.886,1.,r);
	float bloom=.34*exp(-delta*2.316)+.54*exp(-delta*49.);
	float rings=abs(fract(4.*r+.5)-.5)*.25;
	float circles=.29*(1.-smoothstep(.0003,pixel*1.66,rings));
	float axis=1.-smoothstep(.0004,pixel*1.23,min(abs(at.x),abs(at.y)));
	float az=abs(fract(a/TAU*12.+.5)-.5)*r*.524;
	float ticks=1.-smoothstep(.0005,pixel*1.361,az);
	float ink=max(circles,max(.22*axis,.19*ticks*smoothstep(.177,.24,r)));
	float contact=0.;
	for(int i=0;i<echoes;++i){
		vec4 ret=returns[i];
		vec2 diff=at-ret.xy;
		float sep=dot(diff,diff)/(ret.w*ret.w);
		contact+=ret.z*(2.4*exp(-sep*1575.)+.39*exp(-sep*151.));
	}
	float grain=fract(sin(dot(floor(at*318.+.5),vec2(167.52,97.83)))*24317.221);
	float raster=sin(at.y*736.+floor(TIME*30.)*1.564);
	float crt=(.062+ink+contact+bloom*falloff)*(.973+.063*raster+.104*grain);
	EMISSION=vec3(.12,.959,.378)*crt*mix(.812,1.06,step(.5,grain))*(1.-smoothstep(.914,1.,r));
	EMISSION+=vec3(.13,.837,.419)*.864*exp(-r*74.);
	if(linked){
		float led=length(at-vec2(.605,.567));
		EMISSION+=vec3(1.,.49,.036)*1.49*(1.-smoothstep(.017,.026,led));
	}
	ALBEDO=vec3(.003,.016,.011);
	ROUGHNESS=.288;
	SPECULAR=.239;
	CLEARCOAT=.58;
	CLEARCOAT_ROUGHNESS=.206;
}
