shader_type spatial;
render_mode cull_front, unshaded, shadows_disabled;
#include "res://shaders/reflection.gdshaderinc"

// Extrude the back of the skinned surface in view space. Recede behind
// the actual face to leave the moving eyelids and lip seam unobstructed.
uniform float width = .0012;

void vertex(){
	vec3 n = mat3(MODELVIEW_MATRIX) * NORMAL;
	vec3 p = (MODELVIEW_MATRIX*vec4(VERTEX,1.)).xyz;
	float stroke = width*mix(clamp(sqrt(max(.0,-p.z)),.73,1.43),1.,PROJECTION_MATRIX[3][3]);
	p.xy += n.xy*stroke;
	p.z -= 2.85*stroke;
	POSITION=PROJECTION_MATRIX*vec4(p,1.);
}

void fragment(){
	if(IN_SHADOW_PASS || water_reflection(CAMERA_VISIBLE_LAYERS))discard;
	ALBEDO = vec3(.039,.013,.016);
}
