shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;

uniform sampler2D noise_tex : filter_linear_mipmap,repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture,filter_nearest,repeat_disable;
uniform float brightness = 1.;
varying vec4 puff;

void vertex(){
	// A capture camera can look across the same trail as the player.
	// Face each droplet in the current pass, independent of exhaust yaw.
	MODELVIEW_MATRIX=mat4(vec4(1.,0.,0.,0.),vec4(0.,1.,0.,0.),vec4(0.,0.,1.,0.),MODELVIEW_MATRIX[3]);
	puff=INSTANCE_CUSTOM;
	VERTEX*=(.118+1.643*puff.y)*(.855+.413*puff.x);
}

void fragment(){
	vec2 p=UV-.5;
	vec2 uv=p*.361+vec2(puff.x,.37*puff.y+.44*puff.x);
	float swirls=texture(noise_tex,uv).r*.68+texture(noise_tex,uv*2.93+vec2(.03,.38*puff.y)).r*.32;
	float edge=smoothstep(.0,.371,.496-length(p)+.34*(swirls-.548));
	float z=texture(depth_tex,SCREEN_UV).r;
	vec4 scene=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,z,1.);
	float overlap=smoothstep(.0,.188,VERTEX.z-scene.z/max(scene.w,.00001));
	float fade=smoothstep(.0,.061,puff.y)*(1.-smoothstep(.071,.97,puff.y));
	ALBEDO=brightness*mix(vec3(.056,.052,.049),vec3(.518,.581,.624),puff.w)*(.816+.263*swirls);
	ALPHA=overlap*fade*edge*puff.z*smoothstep(.249,1.03,-VERTEX.z);
}
