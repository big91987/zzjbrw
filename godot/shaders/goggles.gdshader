shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"

// The filter sits over a black cup. The sky band moves across the curved
// surface, while the colour deepens with the length of the path in glass.
uniform bool ruby;

void fragment(){
	float incidence=clamp(dot(NORMAL,VIEW),.0,1.);
	vec3 reflected=reflect(-VIEW,NORMAL);
	float h=dot(reflected,vec3(.47,.868,-.159));
	float sky=smoothstep(.24,.75,h);
	float glint=smoothstep(.966,.998,dot(reflected,normalize(vec3(-.49,.65,.69))));
	vec3 filter_color=ruby?vec3(.211,.008,.007):vec3(.018,.019,.025);
	float through=pow(incidence,3.)*(1.-.39*sky);
	vec3 coat=vec3(.033,.043,.059)*sky+vec3(.185,.211,.228)*glint;
	ALBEDO=filter_color*(.21+through)+coat;
	ROUGHNESS=.286;
	METALLIC=.22;
	SPECULAR=.14;
	EMISSION=coat*.153+filter_color*.131*through;
	RADIANCE=local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
}
