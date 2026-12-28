shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"

// Two convex disks use different sectors of one camera behind the saddle.
// The camera looks back along +Z, so horizontal image coordinates reverse.
uniform sampler2D panorama : filter_linear, repeat_disable;
uniform bool running = false;
varying vec3 in_yoke;

void vertex() {
	in_yoke = VERTEX;
}

void fragment(){
	float side = sign(in_yoke.x);
	vec3 at = in_yoke-vec3(side*.407,.393,.059);
	vec3 right = vec3(.94275,0.,.33349*side);
	vec3 up = vec3(.03562*side,.99428,-.10068);
	vec2 disk = vec2(dot(at,right),-dot(at,up))/.124;
	float r2 = dot(disk,disk);
	vec2 uv = vec2(.5-side*.209,.535)+disk*vec2(-.389,.825)*(.947+.513*r2);
	vec3 view = texture(panorama,uv).rgb;
	float edge = 1.-.352*smoothstep(.209,.249,r2);
	ALBEDO = running ? vec3(.009,.012,.012) : vec3(.371,.453,.5);
	ROUGHNESS = .137;
	METALLIC = .912;
	EMISSION = running ? edge*view*vec3(.831,.923,.976) : vec3(.0);
	RADIANCE = local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
}
