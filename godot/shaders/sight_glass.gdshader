shader_type spatial;
render_mode blend_mix, depth_draw_never, shadows_disabled;

// Only the lens held at the player's eye gets an illuminated reticle.
// The same mesh in a cabinet, on the character or in a mirror stays clear.
instance uniform vec2 reticle = vec2(0.0);

float segment(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b-a;
	return length(p-a-ab*clamp(dot(p-a,ab)/dot(ab,ab),0.0,1.0));
}

void fragment(){
	float edge=1.-clamp(dot(NORMAL,VIEW),.0,1.);
	vec3 reflected=reflect(-VIEW,NORMAL);
	float shift=.5+.5*sin(reflected.x*3.6+reflected.y*5.1);
	ALBEDO=mix(vec3(.018,.086,.135),vec3(.084,.26,.218),shift);
	METALLIC=.49;
	ROUGHNESS=.157;
	SPECULAR=.736;
	ALPHA=.091+.43*pow(edge,1.13);
	float power=max(reticle.x,reticle.y);
	if(power>0.0) {
		// Project the aiming ray at infinity. The housing and lens provide
		// the aperture, so recoil can carry the optic out of the eye line.
		float px=900.0/VIEWPORT_SIZE.y;
		vec2 p=(SCREEN_UV-vec2(.5))*VIEWPORT_SIZE*px;
		float r=length(p);
		float d=r-1.88;
		vec3 light=vec3(3.21,.057,.011);
		if(reticle.x>0.0) {
			// Four open arcs. Leave the centre of the target unobstructed.
			float arc=max(abs(r-15.5)-.84,3.3-min(abs(p.x),abs(p.y)));
			d=min(d,arc);
		} else {
			light=vec3(.006,1.03,.847);
			p.x=abs(p.x);
			float vee=segment(p,vec2(.0,5.6),vec2(9.8,13.85));
			float bar=segment(p,vec2(13.4,0.),vec2(27.5,0.));
			float tick=segment(p,vec2(20.45,.0),vec2(20.45,4.35));
			d=min(d,min(vee,min(bar,tick))-.88);
		}
		float ink=power*(1.-smoothstep(-.66*px,.66*px,d));
		float rim=power*(1.-smoothstep(.42*px,1.77*px,d));
		float bloom=power*exp(-abs(d)*.56);
		ALBEDO=mix(ALBEDO,vec3(.006,.009,.011),rim);
		SPECULAR*=1.-rim;
		EMISSION=light*(ink+.093*bloom);
		ALPHA=max(ALPHA,.57*rim+.43*ink);
	}
}

