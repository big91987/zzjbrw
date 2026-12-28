shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color;
uniform float opacity;
uniform bool burning = false;
varying float age;
varying float salt;
void vertex(){
	age=INSTANCE_CUSTOM.y;
	salt=fract(73.379*float(INSTANCE_ID));
	float swell=burning ? 1.-age*.193 : .44+age*1.87;
	VERTEX*=swell;
}
void fragment(){
	vec2 p=UV-.5;
	vec2 uv=p*.421+vec2(salt*.62,age*.516);
	float cloud=.71*texture(noise_tex,uv).r+.29*texture(noise_tex,uv*3.43+vec2(.1,age*.471)).r;
	float r=2.*length(p);
	float mask=smoothstep(.3,.72,.564-r*.534+cloud*.593);
	float fade=(1.-smoothstep(.15,1.,age))*smoothstep(0.,.15,age);
	if(burning){
		float core=clamp(cloud*1.324+.6-r*1.144-age*.628,.0,1.);
		ALBEDO=vec3(6.37,1.391,.115)*pow(core,1.97)+vec3(4.183,4.426,1.347)*pow(core,7.9);
		ALPHA=mask*fade*opacity*smoothstep(.02,.34,core);
	} else {
		ALBEDO=tint*(.59+cloud*.69);
		ALPHA=mask*fade*opacity*(1.-smoothstep(.53,1.,r));
	}
}
