shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_schlick_ggx;
uniform sampler2D picture:hint_screen_texture,filter_linear_mipmap,repeat_disable;
uniform sampler2D scene_z:hint_depth_texture,filter_nearest,repeat_disable;
uniform bool falling=false;
instance uniform int source=0;
instance uniform float reach=1.;
varying vec3 point;
varying vec3 position;
void vertex(){
	point=VERTEX;
	position=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	if(falling){
		float wave=sin(TIME*16.-UV.y*9.8+position.z*8.33)*.0024;
		VERTEX.xz+=wave*(1.+UV.y)+VERTEX.xz*.067*sin(46.*TIME-UV.y*48.+position.x*3.);
	}
}
vec2 ripple(vec2 p){
	float r=length(p);
	float h=.137*cos(r*49.-TIME*16.)*exp(-r*3.893);
	return p/max(r,.026)*h;
}
void fragment(){
	if (reach<1. && (source==3?.5-point.z/12.156:.5+point.z/8.629)>reach)discard;
	vec3 n=NORMAL;
	float foam=.0;
	if(!falling){
		vec2 q=position.xz;
		vec2 slope=vec2(cos(8.13*q.x+1.49*TIME+2.58*q.y),sin(24.4*q.y-2.31*TIME+9.6*q.x))*.018;
		slope+=vec2(sin(q.y*12.363+TIME*3.1),cos(q.x*27.65-TIME*2.1))*.017;
		if(source==1){
			vec2 f=mat2(vec2(.92388,-.382683),vec2(.382683,.92388))*point.xz;
			vec2 p=abs(f);
			vec2 d=(p.x>p.y?vec2(.711,0.):vec2(0.,.711))*sign(f);
			slope+=ripple(f-d);
			foam=1.-smoothstep(.022,.159,length(f-d));
		} else if(source==2){
			for(int j=0;j<3;j++){
				vec2 a=point.xz-vec2(j==0?-.811:(j==1?.084:.838),.074);
				slope+=ripple(a);
				foam+=1.-smoothstep(.03,.125,length(a));
			}
		} else if(source==3){
			slope+=ripple(point.xz-vec2(0.,5.733));
		}
		n=normalize(mat3(VIEW_MATRIX)*vec3(slope.x,1.,slope.y));
		NORMAL=n;
	}
	float edge=1.-max(.0,dot(n,VIEW));
	float fresnel=.033+.87*pow(edge,4.);
	vec2 uv=SCREEN_UV+n.xy*(falling?.008:.012)/max(1.,-VERTEX.z*.43);
	float depth=texture(scene_z,uv).x;
	vec4 w=INV_PROJECTION_MATRIX*vec4(uv*2.-1.,depth,1.);
	if(w.z/w.w>VERTEX.z)uv=SCREEN_UV;
	vec3 tile=textureLod(picture,uv,.327).rgb;
	vec3 transmitted=tile*vec3(.519,.821,.734)+vec3(.003,.012,.009);
	ALBEDO=falling?vec3(.006,.018,.019):vec3(.001,.006,.008);
	EMISSION=(falling?mix(tile,vec3(.174,.23,.283),.132):transmitted)*(1.-fresnel)+.073*foam;
	SPECULAR=falling?.31:.45;
	ROUGHNESS=.098+.142*foam;
	ALPHA=falling?.631:.819;
}
