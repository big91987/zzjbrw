// The roof image stores metres above sea level, viewed along the rain
// direction. Compare before filtering so a high parapet and an open door
// never blend into an imaginary roof at half the building's height.
uniform sampler2D roof_depth : hint_default_black, filter_nearest, repeat_disable;
uniform vec3 rain_path;

float exposed(vec3 world_pos, float wet){
	if(wet<=.0 || rain_path.z<1.)return wet;
	vec2 uv=.5+(world_pos.xz+rain_path.xy*world_pos.y)/rain_path.z;
	if(any(greaterThan(abs(uv-.5),vec2(.5))))return wet;
	vec2 resolution=vec2(textureSize(roof_depth,0));
	vec2 plane=uv*resolution-.5;
	vec2 cell=(floor(plane)+.5)/resolution;
	vec2 step_uv=1./resolution;
	vec4 y=vec4(textureLod(roof_depth,cell,.0).r,
		textureLod(roof_depth,cell+vec2(step_uv.x,0.),.0).r,
		textureLod(roof_depth,cell+vec2(.0,step_uv.y),.0).r,
		textureLod(roof_depth,cell+step_uv,.0).r);
	vec4 cover=smoothstep(.23,.542,y-world_pos.y);
	vec2 f=fract(plane);
	vec2 row=mix(cover.xz,cover.yw,f.x);
	return wet*(1.-.946*mix(row.x,row.y,f.y));
}
