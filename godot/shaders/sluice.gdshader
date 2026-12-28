shader_type spatial;
render_mode specular_schlick_ggx, cull_disabled, depth_draw_never, diffuse_burley;

uniform sampler2D turbulence : filter_linear_mipmap, repeat_enable;
uniform sampler2D background : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float opening=.0;
varying float time_down;
varying vec3 local;
varying float spill;

void vertex() {
	// A thin sheet on the shutter sill, then free flight with a constant
	// horizontal exit velocity. The lower edge stays below the lowest chop.
	float x=(UV.x-.5)*4.107;
	float edge=UV.y-.267;
	float t=max(.0,edge)*1.203;
	float feed=2.937+opening*.596;
	float speed=2.866+opening*1.176;
	float flight=t+min(.0,edge)*2.437;
	float z=flight*speed;
	float fall=t*t*4.905;
	float roughness=textureLod(turbulence,vec2(x*.233,(TIME-flight)*.661),.68).r-.5;
	float plume=sin(x*7.336+1.583*sin(x*3.114)+.634*roughness+TIME*1.61);
	float curl=.52+roughness+.173*plume;
	vec3 tangent=normalize(vec3(.0,-9.81*t,speed));
	vec3 n=vec3(.0,tangent.z,-tangent.y);
	float bulge=(.124+.417*t)*(roughness+.313*plume);
	VERTEX=vec3(x*(1.-.074*t+.072*roughness*t),feed-fall,z)+n*bulge;
	NORMAL=normalize(n+vec3(.336*plume,-.242*roughness,.144*curl));
	local=VERTEX;
	time_down=flight;
	spill=t;
}

void fragment() {
	float t=TIME-time_down;
	float x=local.x;
	float drift=texture(turbulence,vec2(x*.361,t*.552)).r-.5;
	float groove=x+.057*sin(x*3.39+TIME*2.413)+.319*drift;
	float silk=sin(61.831*groove+2.74*sin(t*8.+groove*39.12)+drift*3.28);
	float strand=texture(turbulence,vec2(groove*1.317,.411*t)).r;
	float film=texture(turbulence,vec2(groove*3.61,.916*t+strand*.21)).r;
	float bead=texture(turbulence,vec2(groove*6.83,1.761*t)).r;
	float fringe=1.-smoothstep(.127,.398,2.061-abs(x));
	float air=clamp(.231*strand+.318*film+.197*bead+spill*.296+.027*opening+.068*silk+fringe*.124,.0,.998);
	float white=smoothstep(.434,.842,air);
	float foam=max(white,(1.-smoothstep(.024,1.086,local.y))*(.474+.601*film));
	vec3 n=normalize(NORMAL+vec3(.431*(film-.51)+.183*(bead-.5),.283*drift,.041));
	NORMAL=FRONT_FACING ? n : -n;
	vec3 scene=textureLod(background,clamp(SCREEN_UV+n.xy*.008,vec2(.0),vec2(1.)),1.28).rgb;
	vec3 tint=vec3(.018,.087,.091)*(.672+.541*film);
	ALBEDO=mix(tint,vec3(.594,.673,.691),foam);
	EMISSION=scene*vec3(.361,.615,.561)*(1.-foam)*.481;
	ROUGHNESS=.107+.485*foam;
	SPECULAR=.693-.351*foam;
	float rim=abs(UV.x-.5)*2.;
	float lip=smoothstep(.119,.236,UV.y);
	float leaks=smoothstep(.161,.465,air+.031-.091*rim);
	ALPHA=lip*(1.-smoothstep(.92+.071*bead,1.028,rim))*(.367+.594*foam)*mix(leaks,1.,.214+.418*opening);
}
