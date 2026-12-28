shader_type spatial;
render_mode cull_disabled, depth_draw_never, blend_mix, diffuse_lambert_wrap;
uniform float age;
uniform float size;
uniform sampler2D foam : filter_linear_mipmap,repeat_enable;
varying float height;
varying float fold;
void vertex(){
	height=VERTEX.y+.5;
	float az=atan(VERTEX.x,VERTEX.z);
	float petal=sin(az*11.+height*1.77)*.25+cos(az*17.)*.29+sin(az*5.)*.39;
	fold=petal;
	float t=age;
	// Most of the mass stays close to the impact. Thin jets break away
	// at the lip and fall sooner than the inner column of spray.
	float impulse=max(.0,t*(1.-t)*4.);
	float rise=impulse*(1.127+.821*petal+.297*cos(az*29.61))*size;
	float flare=(.273+.941*t)*size;
	float radius=flare*(.328+.405*petal+.286*height*height+.221*sin(3.769*height+petal*1.946));
	VERTEX.xz*=radius*(.69+.328*impulse);
	VERTEX.y=-.226+rise*height;
}
void fragment(){
	vec2 p=vec2(UV.x*2.64,UV.y*.611+age*.486+fold*.094);
	float n=texture(foam,p).r*.57+texture(foam,p*2.339-vec2(.137,age*.271)).r*.43;
	float t=age;
	float foaminess=smoothstep(.153,.775,n+.187*height);
	float broken=smoothstep(.09,.173, n-.291*height-.386*t);
	ALBEDO=mix(vec3(.121,.278,.274),vec3(.816,.937,.958),foaminess);
	EMISSION=vec3(.164,.218,.233)*foaminess;
	ROUGHNESS=.293;
	NORMAL=normalize(.44*NORMAL+VIEW);
	ALPHA=broken*(1.-smoothstep(.65,1.,height))*(1.-smoothstep(.33,.893,t))*.68;
}
