shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap;
#include "res://shaders/ground_pressure.gdshaderinc"

uniform sampler2D forest : filter_linear_mipmap, repeat_disable;
uniform float wind = .64;
varying vec3 pigment;
varying float tip;
void vertex(){
	vec3 p = MODEL_MATRIX[3].xyz;
	float dist = distance(CAMERA_POSITION_WORLD,p);
	float fade = 1.0 - smoothstep(32.0,51.0,dist);
	float hue = 0.5 + 0.21*sin(p.x*0.53+p.z*0.63)+0.19*sin(p.x*1.72-p.z*0.76)+0.1*cos(p.x*4.8);
	float shade = textureLod(forest,p.xz/640.+.5,0.).r;
	tip = UV.y;
	pigment = mix(vec3(0.062,0.081,0.017),vec3(0.334,0.249,0.059),hue);
	pigment *= mix(.54,1.146,UV.x);
	pigment *= mix(vec3(1.),vec3(.771,.761,.558),shade);
	pigment *= mix(vec3(1.),vec3(.631,.51,.368), textureLod(forest,p.xz/640.+.5,0.).g);
	vec2 root=(MODEL_MATRIX*vec4(UV2.x,0.,UV2.y,1.)).xz;
	vec3 pressed=impression(root);
	vec2 breeze=vec2((sin(p.x*.82+p.z*.39+TIME*1.9)+.42*sin(TIME*3.6+p.z))*(.014+.045*wind),.0);
	float patch=clamp(.752+.244*sin(p.x*1.783+p.z*.818)+.259*sin(p.x*.842-p.z*.482),.297,1.02);
	breeze+=vec2(.114,.038)*wind*(.538+.353*sin(p.z*.331+TIME*.936));
	VERTEX.y *= patch*fade*(1.-.971*smoothstep(.213,.858,shade));
	float flatten=pressed.z*(.58+.42*tip);
	float lift=1.-.876*flatten*flatten;
	vec2 drag=pressed.xy*VERTEX.y*sqrt(max(0.,1.-lift*lift));
	VERTEX.xz=mix(VERTEX.xz,UV2,flatten*.72);
	VERTEX.xz+=in_tuft(drag+breeze*tip*tip*(1.-flatten),MODEL_MATRIX);
	VERTEX.y*=lift;
	pigment*=1.-.336*flatten;
	VERTEX.y -= 0.025;
}
void fragment(){
	NORMAL = normalize((VIEW_MATRIX*vec4(0.0,1.0,0.0,0.0)).xyz+0.18*NORMAL);
	ALBEDO = pigment * mix(0.28,1.406,tip);
	BACKLIGHT = ALBEDO*0.54;
	SPECULAR = 0.13;
	ROUGHNESS = 0.89;
}
