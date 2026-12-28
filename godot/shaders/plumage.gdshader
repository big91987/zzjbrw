shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
varying vec3 body;
varying vec3 facing;

void vertex(){
	body=VERTEX;
	facing=NORMAL;
}

// Submillimetre barb texture fades before the projected ridges alias.
float seed(vec3 cell){
	cell=fract(cell*vec3(.1327,.1318,.0973));
	cell+=dot(cell,cell.yzx+19.19);
	return fract((cell.x+cell.y)*cell.z);
}
float plumule(vec3 p) {
	vec3 i=floor(p);
	vec3 w=smoothstep(vec3(.0),vec3(1.),fract(p));
	return mix(mix(mix(seed(i),seed(i+vec3(1,0,0)),w.x),
		mix(seed(i+vec3(0,1,0)),seed(i+vec3(1,1,0)),w.x),w.y),
		mix(mix(seed(i+vec3(0,0,1)),seed(i+vec3(1,0,1)),w.x),
		mix(seed(i+vec3(0,1,1)),seed(i+1.),w.x),w.y),w.z);
}
void fragment(){
	float distance_m=length(VERTEX);
	float occlusion=1.;
	if(distance_m<6.){
		vec3 p=body+normalize(facing)*.003;
		p.y+=.182*p.z;
		p.x+=sign(p.x)*.097*p.z;
		float fleck=plumule(p*vec3(323.,392.,112.));
		float fine=1.-smoothstep(.00071,.00226,length(fwidth(p)));
		float quill=plumule(p*vec3(717.,746.,94.));
		occlusion+=((fleck-.5)*.184+(quill-.5)*fine*.23)*(1.-smoothstep(2.,6.,distance_m));
	}
	ALBEDO=COLOR.rgb*occlusion;
	ROUGHNESS=.827;
	SPECULAR=.192;
}
