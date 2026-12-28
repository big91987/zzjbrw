// The probe camera looks down -Z for the +Z face, so the projection
// keeps the other five sets of edges continuous without flipping the image.
uniform samplerCube surroundings : filter_linear, repeat_disable;
uniform vec4 reflection_center = vec4(0.);

vec4 local_radiance(mat4 inv_view,vec3 vertex,vec3 view,vec3 n,float finish) {
	if (reflection_center.w==0. || finish>.72) return vec4(0.);
	vec3 origin=(inv_view*vec4(vertex,1.)).xyz;
	float range=length(reflection_center.xyz-origin);
	float energy=(1.-smoothstep(4.4,11.,range))*(1.-smoothstep(.29,.72,finish));
	if(energy<=.001) return vec4(0.);
	vec3 ray=(mat3(inv_view)*reflect(-view,n))*vec3(1.,1.,-1.);
	// Short cross filter softens the reflected horizon on machined steel.
	vec3 axis=abs(ray.y)>.957 ? vec3(0.,0.,1.) : vec3(0.,1.,0.);
	vec3 dx=normalize(cross(axis,ray))*(.003+finish*finish*.718);
	vec3 dy=cross(ray,dx);
	vec3 color=texture(surroundings,ray).rgb*.32;
	color+=.17*(texture(surroundings,ray+dx).rgb+texture(surroundings,ray-dx).rgb);
	color+=.17*(texture(surroundings,ray+dy).rgb+texture(surroundings,ray-dy).rgb);
	return vec4(color,energy*.971);
}
