shader_type spatial;
render_mode cull_disabled, depth_draw_never, blend_mix, diffuse_lambert_wrap, specular_disabled;

// A flared jet tears into ligaments as it approaches the steel. The
// downstream end is driven by the first collision along this nozzle's ray.
uniform sampler2D turbulence : filter_linear_mipmap, repeat_enable;
uniform float pressure = 0.;
varying float phase;
varying float along;
void vertex(){
	phase=fract(dot(MODEL_MATRIX[3].xyz,vec3(1.33371,.231,.24567)));
	along=.5-VERTEX.y;
	float shiver=sin(32.*along-40.2*TIME+phase*47.);
	VERTEX.xz*=.66+.34*pressure+(.042+along*.084)*shiver;
	VERTEX.xz+=vec2(shiver,cos(37.3*along-41.*TIME+phase*19.))*.011*along;
}
void fragment(){
	float t=TIME*(1.45+pressure*.771);
	vec2 drift=vec2(UV.x+phase,along-t);
	float sheet=texture(turbulence,drift*vec2(1.,.796)).r;
	float streaks=texture(turbulence,drift*vec2(5.,1.13)+sheet*.055).r;
	float drops=texture(turbulence,drift*vec2(9.,5.07)).r;
	float mist=smoothstep(.417,.851,sheet*.327+streaks*.61+drops*.31-.181*along);
	float rim=1.-pow(1.-abs(dot(VIEW,NORMAL)),1.87);
	ALBEDO=vec3(.68,.816,.888)*(.681+.43*streaks);
	EMISSION=vec3(.309,.393,.497)*drops;
	ALPHA=pressure*mist*(.109+.418*(1.-along)+.312*drops)*(.126+.874*rim);
}
