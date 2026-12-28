shader_type spatial;
render_mode cull_disabled;

uniform sampler2D scale_map : filter_linear_mipmap, repeat_enable;
uniform int part = 0;
uniform float heat : hint_range(0.,1.) = 1.;
uniform vec3 fall;
uniform float tilt;
uniform float level;
uniform float width = .086;
varying vec3 p;

void vertex(){
	if(part==1){
		// The free surface remains horizontal as the ladle tips.
		VERTEX.y+=level+tan(tilt)*VERTEX.x+.006*sin(VERTEX.x*8.+TIME*9.);
	}
	if(part==2){
		// Constant horizontal velocity, vertical acceleration and a thinning jet.
		float t=clamp(.5-VERTEX.y,0.,1.);
		float r=width*inversesqrt(1.+3.43*t);
		float waves=.063*sin(31.*t-TIME*37.)+.032*cos(33.*t-TIME*51.);
		VERTEX.xz*=r*(1.+waves);
		VERTEX.x+=fall.x*t+.019*sin(t*9.-TIME*14.)*t;
		VERTEX.z+=fall.z*t+.023*cos(t*17.-TIME*16.7)*t;
		VERTEX.y=fall.y*t*(.164+.836*t);
	}
	p=VERTEX;
}

void fragment(){
	vec2 uv=p.xz*1.869+vec2(p.y*.411,p.y*.731);
	if(part==2)uv=vec2((p.x+p.z)*1.78,p.y*.476+TIME*1.836);
	vec2 flow=vec2(-TIME*.181,TIME*.062)*heat;
	float grain=texture(scale_map,uv*.617+flow).r;
	float scale=texture(scale_map,uv*1.492-flow+grain*.117).r;
	float speck=texture(scale_map,uv*5.67).r;
	float oxide=smoothstep(.36,.881,grain*.616+scale*.28+speck*.251);
	float rim=clamp(max(abs(p.x)*1.466,abs(p.z)*.987),0.,1.);
	float loss=part==0?.113*smoothstep(.482,1.,rim):0.;
	float temp=clamp(heat*(.938+.047*sin(p.z*9.3+TIME*2.881))-loss-.473*(1.-oxide),0.,1.);
	vec3 glow=vec3(3.861,.832,.016)*pow(temp,3.59)+vec3(1.536,.071,.0)*pow(temp,1.36);
	ALBEDO=vec3(.146,.134,.117)*(.217+oxide*.97+speck*.719)*(1.-.95*temp);
	EMISSION=glow+vec3(.724,.941,.377)*pow(temp,11.9);
	METALLIC=.698;
	ROUGHNESS=.36+.191*scale;
}
