shader_type canvas_item;
render_mode unshaded;

uniform sampler2D walls : filter_linear_mipmap, repeat_disable;
uniform sampler2D tunnels : filter_linear_mipmap, repeat_disable;
uniform vec2 origin;
uniform float extent;
uniform bool underground;
uniform vec2 tunnel_center;
uniform float tunnel_span;
uniform float world_size;

void fragment(){
	vec2 st = UV - 0.5;
	float r = length(st) * 2.0;
	vec2 meters = origin + extent * st;
	vec2 uv = meters / world_size + .5;
	vec3 terrain = texture(TEXTURE, uv).rgb;
	float scale = 10.0;
	float ink = .0;
	if (underground) {
		uv = (meters - tunnel_center) / tunnel_span + .5;
		ink = texture(tunnels, uv).r;
		terrain = vec3(.091,.122,.123);
		scale = 5.0;
	} else {
		ink = texture(walls, uv).r;
		float sea = smoothstep(-.06,.06,terrain.b - terrain.r);
		float land = smoothstep(.24,.86, terrain.g);
		terrain = mix(mix(vec3(.057,.09,.084),vec3(.37,.354,.261),land),
			mix(vec3(.008,.112,.16),vec3(.133,.368,.386),terrain.g),sea);
	}
	if (any(greaterThan(abs(uv-.5),vec2(.5)))){
		terrain = vec3(.06,.074,.071);
		ink = .0;
	}
	vec2 edges = abs(fract(meters/scale+.5)-.5)*scale;
	float grid = 1.-smoothstep(.0,extent/190.,min(edges.x,edges.y));
	terrain += grid * .047;
	terrain = mix(terrain, vec3(.862,.863,.754), smoothstep(.055,.84, ink)*.856);
	terrain *= 1. - .39 * smoothstep(.78,1.,r);
	COLOR = vec4(terrain,(.876+.076*r)*(1.-smoothstep(.991,1.,r)));
}
