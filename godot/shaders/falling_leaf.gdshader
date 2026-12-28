shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_burley;

uniform float wind = .67;
varying vec3 tint;

// The instance transform is the exact landing pose on the terrain. Sweep
// back from that pose so a gust never pushes settled leaves through a bank.
void vertex() {
	vec3 base=MODEL_MATRIX[3].xyz;
	vec3 key=fract((base.zxx+base.y*.361)*vec3(.3456,.7241,.2181));
	key+=dot(key,key.yzx+31.321);
	vec3 seed=fract((key.xxy+key.yzz)*key.zyx);
	float t=fract(TIME*(.063+.027*seed.x)+seed.y);
	float flight=seed.z<.239 ? max(0.,1.-t/.52) : 0.;
	float free_fall=smoothstep(.0,.164,flight);
	float angle=t*37.4+seed.x*6.283;
	float roll=(.928*sin(angle)+.76*sin(angle*1.713)+t*12.56)*free_fall;
	float turn=(angle*.737+.722*cos(angle*.784))*free_fall;
	mat3 tip=mat3(vec3(cos(roll),sin(roll),0.),vec3(-sin(roll),cos(roll),0.),vec3(.0,.0,1.));
	mat3 spin=mat3(vec3(cos(turn),.0,sin(turn)),vec3(.0,1.,.0),vec3(-sin(turn),.0,cos(turn)));
	float scale=seed.z<.239 ? smoothstep(.0,.044,t)*(1.-smoothstep(.882,1.,t)) : 1.;
	vec3 p=base+spin*tip*(VERTEX-base)*scale;
	vec2 breeze=vec2(-.927,.377)*flight*flight*(.533+wind*1.061);
	p.xz+=breeze+vec2(.563*sin(angle*.71),.461*cos(angle*.515))*free_fall;
	p.y+=flight*(3.163+seed.x*3.442)+.117*free_fall*sin(angle*1.824);
	VERTEX=p;
	NORMAL=spin*tip*NORMAL;
	vec3 russet=mix(vec3(.23,.057,.009),vec3(.818,.424,.047),seed.y);
	tint=mix(russet,vec3(.327,.278,.019),smoothstep(.626,.989,seed.x));
	tint*=mix(.588+.243*seed.z,1.062,free_fall);
}

void fragment() {
	if(!FRONT_FACING) NORMAL=-NORMAL;
	float d=abs(UV.x-.5);
	float vein=abs(fract((UV.y-d*.63)*7.)-.5);
	float detail=1.-smoothstep(.006,.094,fwidth(UV.x));
	float midrib=1.-smoothstep(.0,.033,d);
	float veins=1.-smoothstep(0.,.09,vein);
	ALBEDO=tint*(1.043-.594*d+detail*(midrib*.48+veins*.192));
	ROUGHNESS=.788;
	SPECULAR=.19;
	BACKLIGHT=ALBEDO*.426;
}
