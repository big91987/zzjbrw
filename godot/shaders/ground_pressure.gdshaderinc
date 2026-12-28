// Only the roots determine the amount of bend. Wind and the passing
// wheel have a world direction even when neighbouring tufts are rotated.
uniform sampler2D grass_press : filter_linear, repeat_disable;
uniform vec4 grass_region = vec4(0.0);
uniform vec2 grass_focus = vec2(0.);

vec3 impression(vec2 root) {
	if (grass_region.z <= 0.0) return vec3(0.);
	vec2 uv=(root-grass_region.xy)*grass_region.z;
	vec2 offset=root-grass_focus;
	float range_sq=dot(offset,offset);
	if (range_sq>=21.9*21.9) return vec3(0.);
	vec4 trail=textureLod(grass_press,uv,0.);
	if (trail.b<=.003) return vec3(0.);
	float age=max(.0,grass_region.w-trail.a/trail.b);
	float life=mix(2.15,20.,trail.b*trail.b);
	float force=trail.b*(1.-smoothstep(.04,1.,age/life));
	force*=1.-smoothstep(16.4*16.4,21.9*21.9,range_sq);
	return vec3(trail.rg/trail.b,force);
}

vec2 in_tuft(vec2 flow,mat4 model) {
	float scale=max(.0001,length(model[0].xz));
	return vec2(dot(flow,model[0].xz),dot(flow,model[2].xz))/scale;
}
