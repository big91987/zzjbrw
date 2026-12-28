shader_type spatial;
render_mode unshaded, blend_mix, cull_front, depth_draw_never, depth_test_disabled;

uniform sampler3D turbulence : filter_linear,repeat_enable;
uniform sampler2D scene_depth : hint_depth_texture,filter_nearest,repeat_disable;
instance uniform float age=0.;
instance uniform float offset=0.;
varying vec3 camera_local;
varying vec3 local;
varying float radius;

void vertex(){
	radius=length(MODEL_MATRIX[0].xyz);
	camera_local=(CAMERA_POSITION_WORLD-MODEL_MATRIX[3].xyz)/radius;
	local=VERTEX;
}

void fragment(){
	// Limit the ray to the glowing gas in front of the first opaque surface.
	// This handles flanks, bunkers and a camera that has entered the smoke.
	vec3 ray=normalize(local-camera_local);
	float closest=-dot(ray,camera_local);
	float d2=dot(camera_local,camera_local)-closest*closest;
	float span=sqrt(max(0.,1.-d2));
	float start=max(0.,closest-span);
	float depth=textureLod(scene_depth,SCREEN_UV,0.).r;
	vec4 scene=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,depth,1.);
	float finish=min(closest+span,length(scene.xyz)/(max(.000001,scene.w)*radius));
	if(start>=finish || d2>.989){discard;}
	float step_length=(finish-start)/16.;
	float noise=fract(52.982*fract(dot(FRAGCOORD.xy,vec2(.06711,.005838))));
	vec3 p=camera_local+ray*(start+step_length*noise);
	vec3 advance=ray*step_length;
	vec3 color=vec3(0.);
	float weight=0.;
	float hot=1.-smoothstep(.047,.491,age);
	float fade=1.-smoothstep(.281,1.,age);
	vec3 flow=vec3(.043*age+offset,-age*.57,.037*age+offset*.816);
	for(int i=0;i<16;i++){
		vec3 puff=p*vec3(1.,1.052,1.);
		float dist=length(puff);
		if(dist<.958){
			vec3 q=puff*(.619+.22*age)+flow;
			float billow=textureLod(turbulence,q,0.).r;
			float wisps=textureLod(turbulence,q*2.78+vec3(.0,age*.246,.317),0.).r;
			float grit=billow*.74+wisps*.26;
			float cloud=.631-dist+(grit-.527)*.991+.066*p.y;
			float density=smoothstep(-.079,.367,cloud)*(1.-smoothstep(.72,.977,dist));
			float a=1.-exp(-density*fade*step_length*6.41);
			float burn=clamp(.239+.61*hot+.66*cloud+.782*(wisps-.5)-age*2.13,.0,1.);
			vec3 smoke=mix(vec3(.018,.014,.012),vec3(.279,.217,.164),
				smoothstep(.04,1.11,.43+p.y*.32+grit*.311-cloud*.76));
			vec3 fire=vec3(6.42,.76,.045)*pow(burn,3.35)+vec3(6.12,4.61,1.69)*pow(burn,10.);
			vec3 value=smoke*(1.-burn)+fire;
			color+=(1.-weight)*a*value;
			weight+=(1.-weight)*a;
			if(weight>.969){break;}
		}
		p+=advance;
	}
	ALBEDO=color/max(.0001,weight);
	ALPHA=weight;
}
