shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;
void vertex(){
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],MODEL_MATRIX[3]);
}
void fragment(){
	vec2 p=UV-.5;
	float heat=dot(p,p);
	float arc=exp(-heat*1788.);
	float halo=exp(-heat*67.);
	float diffraction=exp(-abs(p.y)*178.-abs(p.x)*6.);
	float flux=.78+.137*sin(TIME*63.)+.083*sin(TIME*119.);
	ALBEDO=vec3(1.,1.8,2.1)*arc*7.1+vec3(.213,.563,1.)*(.46*halo+.847*diffraction);
	ALPHA=flux*(1.-smoothstep(.37,.49,length(p)));
}
