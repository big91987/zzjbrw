shader_type spatial;
render_mode specular_schlick_ggx;

uniform vec3 paint : source_color;
uniform sampler2D pitting : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D patina : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ridges : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool indicator;
uniform float metal;
uniform bool hide;
uniform bool enamel;
uniform float light;
varying vec3 metre;

void vertex(){
	metre=VERTEX;
}

void fragment(){
	// Attach the grain to each moving part. The leather uses a much finer
	// scale than the stamped plate. Edge wear and contact are baked in RG.
	vec2 st=vec2(metre.x+metre.z*.706,-metre.y+metre.z*.527);
	float rim=smoothstep(.486,.928,COLOR.r);
	float occlusion=clamp(COLOR.g,.135,1.);
	float grain=texture(pitting,st*8.71).r;
	float pores=texture(pitting,st*2.48+.13).r;
	vec3 stain=texture(patina,st*(hide?3.77:1.82)).rgb;
	float rub=rim*smoothstep(.681,.931,grain*.481+pores*.519);
	vec2 detail=texture(ridges,st*(hide?3.77:2.68)).xy*2.-1.;
	vec3 change=vec3(detail.x,-detail.y,0.);
	NORMAL=normalize(NORMAL+change*(hide?.824:(enamel?.237:.091)));
	vec3 albedo=paint*clamp(.611+(grain-.662)*1.152+(pores-.681)*1.458,.25,1.284);
	if(hide){
		albedo*=clamp(.458+stain.r*3.992,.537,1.69);
		albedo=mix(albedo,vec3(.266,.117,.041),.279*rub);
	}else if(enamel){
		float rust=smoothstep(.781,.931,pores*.558+grain*.408+(1.-occlusion)*.239+rim*.083);
		albedo*=.637+min(.481,stain.r*2.517);
		albedo=mix(albedo,albedo*vec3(.47,.43,.384),smoothstep(.831,.945,grain));
		albedo=mix(albedo,stain*.799,rust*.845);
		albedo=mix(albedo,vec3(.311,.315,.288),rub*.611);
	}
	ALBEDO=albedo*occlusion;
	if(indicator)ALBEDO=paint*.075;
	METALLIC=mix(metal,.72,rub*(enamel?.837:.0));
	ROUGHNESS=clamp(.285+pores*.342+grain*.095-metal*.258-.176*rub,.18,.91);
	if(indicator)ROUGHNESS=.212;
	// Broad reflection from the viewing slit, strongest along rounded lips.
	vec3 bounced=vec3(.315,.393,.451)*smoothstep(.36,.95,reflect(-VIEW,NORMAL).y);
	SPECULAR=.43;
	EMISSION=paint*light+ALBEDO*bounced*metal*.279;
	if(indicator){
		float centre=pow(clamp(dot(NORMAL,VIEW),.0,1.),2.7);
		EMISSION=paint*light*(.419+.632*centre)+.117*paint*bounced;
	}
}
