// Capillary beads stay attached to a panel as it moves. Water runs down
// upright panels. Filter out droplets smaller than a pixel before bumping.
vec2 bead_field(vec2 uv,float water,float streak,float t){
	vec2 cell=floor(uv);
	vec3 q=fract(cell.xyx*vec3(.1767,.1129,.1361));
	q+=dot(q,q.yzx+17.531);
	vec3 hash=fract((q.xxy+q.yzz)*q.zyx);
	float radius=.068+.153*hash.z;
	float slide=streak*smoothstep(.823,.991,hash.y)*smoothstep(.61,.97,water);
	float run=fract(t*(.147+.162*hash.z)+hash.x);
	vec2 at=fract(uv)-.5-(hash.xy-.5)*.524*(1.-slide);
	at.y+=slide*(smoothstep(.21,.86,run)-.5)*.388;
	at.y*=1.-.342*slide;
	float footprint=clamp(length(fwidth(uv))*.537,.004,.255);
	float density=smoothstep(hash.z*.771,hash.z*.771+.215,water)*(.82+.18*hash.x);
	density*=1.-smoothstep(radius*.63,radius*1.841,footprint);
	float r=length(at);
	float rim=density*(1.-smoothstep(radius-footprint,radius+footprint,r));
	return vec2(rim,rim*sqrt(max(.0,1.-r*r/(radius*radius)))*radius);
}
vec2 rain_beads(vec3 p,vec3 n,float wet,float time){
	if(wet<.061)return vec2(0.);
	vec3 an=abs(n);
	bool top=an.y>max(an.x,an.z);
	vec2 uv=top?p.xz:(an.x>an.z?p.zy:p.xy);
	float run=top?.0:1.-smoothstep(.22,.781,an.y);
	vec2 beads=bead_field(uv*66.,wet,run,time);
	vec2 fine=bead_field(uv*141.8+23.67,wet*.842,.0,time);
	return max(beads,fine*vec2(.87,.46));
}
