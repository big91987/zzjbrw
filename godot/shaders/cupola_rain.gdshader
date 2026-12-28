shader_type canvas_item;
render_mode unshaded;
uniform sampler2D scene : hint_screen_texture, filter_linear, repeat_disable;
uniform vec2 pane_size;
uniform vec2 pane_origin;
uniform vec2 travel;
uniform vec2 cycle;
uniform float clock;
uniform float phase_time;
uniform float wetness;
varying float opacity;

void vertex(){
	opacity=COLOR.a;
}

vec3 seeds(vec2 cell){
	vec3 q=fract(vec3(cell.xyx)*vec3(.1094,.3187,.1226));
	q+=dot(q,q.yxz+34.83);
	return fract((q.yzx+q.zzx)*q.xzy);
}

// The time of the two blade passages is the inverse of the crank motion.
// Coordinates are in metres on the same plane as the moving blade.
float accumulation(vec2 p){
	float angle=atan(-p.x,p.y);
	float fraction=(angle-travel.x)/(travel.y-travel.x);
	float forward=acos(1.-2.*clamp(fraction,.0,1.))*cycle.x/TAU;
	float back=cycle.x-forward;
	float phase=phase_time;
	float last=phase>=back?back:(phase>=forward?forward:back-cycle.y);
	float radius=length(p);
	float swept=smoothstep(.195,.201,radius)*(1.-smoothstep(.444,.449,radius))
		*smoothstep(.0,.009,fraction)*(1.-smoothstep(.991,1.,fraction));
	float age=phase-last;
	float streak=.066+.044*sin(radius*1487.);
	return mix(1.,mix(streak,1.,smoothstep(.078,1.418,age)),swept);
}

vec3 beads(vec2 p,float scale,float age,float moving){
	vec2 grid=p*scale;
	grid.y+=clock*moving;
	vec2 box=floor(grid);
	vec3 s=seeds(box);
	float t=clock*(.213+s.y*.515)+s.x*591.;
	float life=fract(t);
	float visible=smoothstep(.0,.061,life)*(1.-smoothstep(.617,1.,life));
	vec2 offset=.223+.546*s.xy;
	offset.x+=.028*sin(t*5.9)*moving;
	vec2 d=fract(grid)-offset;
	d.y*=1.-.294*moving;
	float r=(.053+.168*s.z)*visible*smoothstep(.21,.43,s.x)*smoothstep(s.y*.81,.166+s.y*.81,age);
	float soft=min(.048,.068*scale*.008);
	float mask=(1.-smoothstep(max(.0,r-soft),r+soft,length(d)))*smoothstep(.008,.033,r);
	return vec3(d/max(.024,r),1.)*mask;
}

void fragment(){
	vec4 panel=texture(TEXTURE,UV);
	vec3 rgb=panel.rgb;
	if(panel.a<.999){
		vec2 p=pane_origin+(UV-.5)*pane_size;
		float age=accumulation(p)*wetness;
		vec3 drop=beads(p,56.,age,0.)+.651*beads(p-.275,136.,age,.0)+beads(p+.585,37.,age,1.091);
		vec2 aberration=drop.xy*vec2(.0048,.0085);
		vec3 bent=texture(scene,SCREEN_UV+aberration).rgb;
		float shine=pow(max(dot(drop.xy,vec2(.59,.757)),.0),4.)*drop.z;
		vec3 through=bent*(1.-.146*drop.z)+min(.561,shine)*vec3(.691,.784,.856);
		rgb=mix(through,panel.rgb,panel.a);
	}
	COLOR=vec4(rgb,opacity);
}
