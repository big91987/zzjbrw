shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/shelter.gdshaderinc"
#include "res://shaders/reflection.gdshaderinc"

#include "res://shaders/rain.gdshaderinc"
#include "res://shaders/swell.gdshaderinc"

uniform sampler2D tex_grass_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_grass_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_grass_rgh : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D tex_dirt_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt_rgh : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D tex_rock_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock_rgh : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D tex_sand_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_sand_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_sand_rgh : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D tex_asphalt_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_asphalt_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_asphalt_rgh : filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_slab_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_slab_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_slab_rgh : hint_roughness_r,filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_beach_alb : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_beach_nor : hint_normal,filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_beach_rgh : filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_red_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_red_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_red_rgh : filter_linear_mipmap,repeat_enable;
uniform sampler2D tex_clay_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_clay_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_clay_rgh : filter_linear_mipmap,repeat_enable;
uniform sampler2D broken_stones : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D forest : filter_linear_mipmap, repeat_disable;
uniform sampler2D tex_needles_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_needles_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_needles_rgh : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_brick_alb : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_brick_nor : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_brick_rgh : hint_roughness_r,filter_linear_mipmap,repeat_enable;
uniform vec4 roads[80];
uniform int total_segments;
uniform vec2 fort;
// Keep the road index independent of the loop bound in swell.gdshaderinc.
// Sharing a name made the bank read past the eight wave modes on Metal.
uniform int paved_segments;
uniform sampler2D packed_soil : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D tex_scree_alb : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_scree_nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_scree_rgh : filter_linear_mipmap, repeat_enable;
uniform float uv_scale = 0.19;
uniform float rock_uv_scale = 0.045;
uniform vec2 tanker;
uniform vec2 trailer;
uniform vec2 crash;
uniform vec4 downed_span;
uniform float hull_yaw;
uniform float water_level = 0.0;
uniform float swell_strength = 1.;
uniform vec4 pond_modes[3];
uniform vec4 shore_limits[4];
varying vec4 high_water;
uniform float wetness = 0.0;
instance uniform bool terrace_cap = false;
uniform float irrigation = 0.0;

varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec4 v_splat;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Dual-scale anti-tiling sample
vec3 sample_alb_2x(sampler2D t, vec2 uv, float macro) {
	vec3 c1 = texture(t, uv).rgb;
	vec3 c2 = texture(t, uv * 0.27 + vec2(0.37, 0.61)).rgb;
	return mix(c1, c2, 0.32 + macro * 0.18);
}

vec3 sample_nor_2x(sampler2D t, vec2 uv) {
	vec3 n1 = texture(t, uv).rgb;
	vec3 n2 = texture(t, uv * 0.27 + vec2(0.37, 0.61)).rgb;
	return mix(n1, n2, 0.28);
}

// Triplanar rock for cliffs so steep mountains never stretch
vec3 triplanar_rock(sampler2D t, vec3 wp, vec3 wn) {
	vec3 w = pow(abs(wn), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	vec3 cx = texture(t, wp.zy * rock_uv_scale).rgb;
	vec3 cy = texture(t, wp.xz * rock_uv_scale).rgb;
	vec3 cz = texture(t, wp.xy * rock_uv_scale).rgb;
	return cx * w.x + cy * w.y + cz * w.z;
}

vec2 road_position(vec2 p, int begin, int end) {
	// Keep all four coordinates in one compact uniform array. Carry the
	// stripe phase around bends but restart it at a disconnected road.
	vec2 result = vec2(4096.,0.);
	float run = 0.;
	vec2 tail = vec2(0.);
	for (int i=begin;i<end;i++){
		vec2 a = roads[i].xy;
		vec2 ab = roads[i].zw-a;
		float span2 = max(.001,dot(ab,ab));
		float t = clamp(dot(p-a,ab)/span2,0.,1.);
		vec2 delta = p-a-t*ab;
		float d2 = dot(delta,delta);
		float len = sqrt(span2);
		if (a!=tail) run=0.;
		if (d2<result.x) result=vec2(d2,run+t*len);
		tail=roads[i].zw;
		run+=len;
	}
	return vec2(sqrt(result.x),result.y);
}

// Use the water's wave clock, even while paused. Interpolating the four
// recent heights over the terrain averages out individual ripples in the
// film. The finer, instantaneous edge belongs to the actual water mesh.
vec4 wash_history(vec2 at){
	vec4 seconds=swell_time-vec4(0.,.254,.533,.867);
	if(at.x<shore_limits[1].z){
		return vec4(swell_at(at,1.,seconds.x).z,swell_at(at,1.,seconds.y).z,
			swell_at(at,1.,seconds.z).z,swell_at(at,1.,seconds.w).z)*swell_strength;
	}
	vec4 h=vec4(0.);
	for(int i=0;i<3;i++){
		vec4 mode=pond_modes[i];
		h+=sin(dot(at,mode.xy)-seconds*mode.w)*mode.z;
	}
	return h*swell_strength;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_splat = COLOR;
	// This sentinel is below the largest trough, including storm surge.
	high_water=vec4(-1.35);
	if(!IN_SHADOW_PASS && abs(v_world_pos.y-water_level)<2.45){
		for(int i=0;i<4;i++){
			vec4 box=shore_limits[i];
			if(all(greaterThan(v_world_pos.xz,box.xy)) && all(lessThan(v_world_pos.xz,box.zw))){
				high_water=wash_history(v_world_pos.xz);
				break;
			}
		}
	}
	if (terrace_cap) {
		// Ground over the battered face of a dry stone bank. Its local
		// axes point along the wall, the UV basis below stays world-aligned.
		UV = vec2(0.0);
		UV2 = vec2(64.0);
		TANGENT = vec3(0.,0.,1.);
		BINORMAL = vec3(-1.,0.,0.);
		v_splat = vec4(.273,.643,.0,.0);
	}
}

void fragment() {
	if (water_reflection(CAMERA_VISIBLE_LAYERS) && v_world_pos.y < water_level - 0.03 && !IN_SHADOW_PASS) discard;
	vec2 uv = v_world_pos.xz * uv_scale;
	float macro = vnoise(v_world_pos.xz * 0.018);
	float micro = vnoise(v_world_pos.xz * 0.14);

	// Blend weights from vertex splatmap (R=dirt, G=grass, B=sand, A=rock)
	float w_dirt = v_splat.r;
	float w_grass = v_splat.g;
	float w_sand = v_splat.b;
	float w_rock = v_splat.a;

	// Automatic slope-driven cliff rock & altitude rock
	float slope = 1.0 - clamp(v_world_norm.y, 0.0, 1.0);
	float slope_rock = smoothstep(0.18, 0.42, slope);
	float alt_rock = smoothstep(19.0, 34.0, v_world_pos.y) * 0.85;
	w_rock = max(w_rock, max(slope_rock, alt_rock));

	// Break up grass/dirt transitions with natural noise (like real wasteland meadows)
	float grass_break = smoothstep(0.25, 0.72, w_grass + (macro - 0.5) * 0.35 + (micro - 0.5) * 0.16);
	w_grass = mix(w_grass, grass_break, 0.65) * (1.0 - w_rock * 0.92);
	w_dirt *= (1.0 - w_rock * 0.75);
	w_sand *= (1.0 - w_rock * 0.82);

	float wsum = max(w_dirt + w_grass + w_sand + w_rock, 0.001);
	w_dirt /= wsum;
	w_grass /= wsum;
	w_sand /= wsum;
	w_rock /= wsum;

	vec3 alb_grass = sample_alb_2x(tex_grass_alb, uv * 1.15, macro) * mix(vec3(0.44, 0.76, 0.34), vec3(0.86, 0.98, 0.58), micro);
	vec3 alb_dirt = sample_alb_2x(tex_dirt_alb, uv * 1.05, macro) * vec3(0.56,0.69,0.71);
	vec3 alb_sand = sample_alb_2x(tex_sand_alb, uv * 0.9, macro) * vec3(1.06, 0.96, 0.82);
	vec3 alb_rock = triplanar_rock(tex_rock_alb, v_world_pos, v_world_norm) * mix(vec3(0.76, 0.72, 0.68), vec3(0.96, 0.88, 0.80), macro);

	vec3 alb = alb_dirt * w_dirt + alb_grass * w_grass + alb_sand * w_sand + alb_rock * w_rock;

	// Subtle macro tonal variation so wide landscapes feel rich and organic
	alb *= mix(0.63, 1.18, macro * 0.65 + micro * 0.35);

	vec2 p = v_world_pos.xz;
	float grit = vnoise(p*1.4);
	float flakes = vnoise(p*6.91);
	float dist = distance(CAMERA_POSITION_WORLD,v_world_pos);
	float red = smoothstep(51.,137.,p.y)*smoothstep(-102.,74.,p.x);
	float coast_ochre = smoothstep(134.,182.,p.y)*smoothstep(-135.,-74.,p.x)*(1.-smoothstep(-24.,65.,p.x));
	alb_sand *= mix(vec3(1.),vec3(.687,.485,.311),coast_ochre);
	alb *= mix(vec3(1.),vec3(.687,.485,.311),coast_ochre*w_sand);
	alb *= mix(vec3(1.),vec3(1.27,.746,.456),red*w_sand);
	// Broken rock under the bluffs and both sides of the mountain cut.
	vec2 flank=vec2((p.x-62.)*.0129,(p.y+9.+p.x*.161)*.0213);
	float cut=(1.-smoothstep(.553,1.,length(flank)))*smoothstep(3.39,7.56,UV2.x);
	float shore=smoothstep(-202.,-244.,p.x)*smoothstep(1.406,6.063,v_world_pos.y+micro*1.63);
	float stony=max(cut,shore)*smoothstep(.244,.682,.422*grit+.14*macro+.392*micro+.643*slope+.175);
	vec2 scree_uv=(p+vec2(.61*micro-.24*grit,.27*macro+.164*micro))*.237;
	if(stony>.01){
		vec3 clasts=texture(tex_scree_alb,scree_uv).rgb;
		vec3 mantled=texture(tex_scree_alb,p*.092).rgb;
		vec3 granite=mix(clasts,mantled,smoothstep(.273,.912,micro)*.532);
		vec3 tint=mix(vec3(.761,.605,.597),vec3(.638,.624,.662),shore);
		alb=mix(alb,granite*tint*(.686+.53*macro+.267*flakes),stony);
	}
	// Intertidal gravel dries out on the upper beach; the opposite bank stays grassy.
	float beach = (1.-smoothstep(.92,3.42,v_world_pos.y+.64*(micro-.5)))*
		(.48+.43*grit)*mix(.76,1.,1.-smoothstep(-246.,-185.,p.x));
	alb = mix(alb,texture(tex_beach_alb,p*.245).rgb*vec3(1.35,1.17,.94),beach);
	// Streaks of coal and iron in the walls of the drowned pit.
	if (p.x>119. && p.y<19.) {
		float mine=smoothstep(119.,168.,p.x)*(1.-smoothstep(-28.,19.,p.y));
		float strata=cos(v_world_pos.y*4.1+p.y*.228+micro*3.516+grit*.73);
		float ore=smoothstep(.412,.746,.37*micro+.47*macro+.16*grit+.073*strata);
		vec3 slag=mix(vec3(.408,.417,.451),vec3(.843,.596,.373),ore);
		alb=mix(alb,mix(alb,alb_rock*.918,smoothstep(.0,.22,slope))*slag*(.912+.343*grit),mine);
	}
	float lane = 0.;
	float tar = 0.;
	float rubble = 0.;
	float paint = 0.;
	float crossing = 0.;
	float slabs = 0.;
	float pavers = 0.;
	vec2 brick_uv=p*.359;
	float stains=0.;
	float abrasion=0.;
	vec2 pad_uv = p*.239;
	float yard = 1.-smoothstep(17.,40.,UV2.y+micro*5.);
	if (UV2.x<6.8 || yard>.001) {
		vec2 road = UV2.x<6.8 ? road_position(p,0,paved_segments) : vec2(UV2.x,0.);
		// The old metalled road still survives where it hasn't been washed
		// away beside the lake, buried by dune sand or patched with earth.
		float edge = road.x+(grit-.5)*.804+(micro-.5)*1.36+(flakes-.5)*.32;
		lane = 1.-smoothstep(3.34,5.696,edge);
		float rut = 1.-smoothstep(.21,.596,abs(road.x-1.34+.094*(grit-.5)));
		float chip = (grit-.5)*.3+(flakes-.5)*.179;
		float intact = smoothstep(.183,.52,micro+chip+.23*macro);
		float yard_tar = smoothstep(.55,.79,micro+chip+.127*grit)*yard;
		float lakeside = 1.-smoothstep(21.,52.,p.y);
		float bury = max(smoothstep(.28,.73,w_sand)*.91,smoothstep(.46,.86,w_grass)*.678);
		bury = max(bury,lakeside*(1.-smoothstep(-96.,-64.,p.x)));
		tar = max(yard_tar,.96*(1.-smoothstep(3.14,3.86,edge))*intact)*(1.-bury);
		rubble = max(lane,yard)*smoothstep(.38,.674,chip+micro)*(.16+.52*grit);
		if (p.x>118. && p.y>12. && yard>.0){
			// Bobu. Blown sand collects against the edges of the raised bazaar.
			vec2 d=p-vec2(175.,65.);
			float wind=.471*grit+.327*micro+.234*flakes;
			float street=1.-smoothstep(2.62,3.89,edge+2.23*(wind-.5));
			float wear=smoothstep(.303,.698,wind);
			float market=min(length((d+vec2(12.,6.9))*vec2(1.,.843))-8.327,
							length((d-vec2(.6,-9.1))*vec2(.72,1.))-4.11);
			float arcade=min(market,length((d+vec2(.4,-11.3))*vec2(.65,1.))-4.17);
			pavers=(1.-smoothstep(-1.91,1.26,arcade+3.54*(grit-.5)+.418*(flakes-.5)))*yard;
			pavers*=.41+.548*wear;
			slabs=yard*wear*(1.-smoothstep(6.82,13.67,length((d-vec2(17.,2.))*vec2(.967,.607))));
			tar=max(tar*.57,street*(.511+.36*wear));
			rubble*=.348;
			stains=yard*wear*(1.-smoothstep(1.43,4.51,length((d+vec2(14.36,-1.97))*vec2(1.,.63))+grit));
		}else if (p.x>128. && p.y< -171. && yard>.0){
			// Old grain elevator. The concrete beneath the hoppers is
			// oil-dark, scuffed by tank turns and worn down to aggregate.
			vec2 d=p-fort;
			float fractured=smoothstep(.16,.674,micro*.436+grit*.54+flakes*.191);
			float lot=max(abs(d.x)-29.72,abs(d.y)-36.9);
			float hard=(1.-smoothstep(-.56,.95,lot+(grit-.5)*1.675))*yard;
			float turn=length((d-vec2(2.26,-5.17))*vec2(1.,1.317));
			// Brake into the turn, pivot on one track and accelerate out.
			float loop=abs(turn-14.86+1.228*sin(d.x*.183+d.y*.059)+.615*sin(d.y*.377));
			float entry=abs(d.x+sin(d.y*.095)*2.34)+max(.0,9.-d.y);
			float way=min(loop,entry);
			float marks=abs(way-1.463)+(micro-.5)*.241;
			float scuff=smoothstep(.261,.665,grit*.514+flakes*.38+micro*.211);
			float worn=(1.-smoothstep(.106,.414,marks))*scuff;
			worn*=mix(1.,smoothstep(-9.47,2.1,d.y)+.211,step(loop,entry));
			float bays=max(abs(abs(d.x)-21.16)-6.318,abs(d.y+15.81)-9.89);
			float sump=1.-smoothstep(-1.57,1.61,bays+(grit-.38)*2.76);
			tar=mix(tar,smoothstep(.52,.681,grit*.458+.562*micro)*.4,hard);
			slabs=hard*(.514+fractured*.429);
			abrasion=hard*worn*(.061+.218*fractured);
			stains=hard*max(.21*worn,sump*.853)*(.568+grit*.264);
			rubble+=hard*smoothstep(.209,.91,grit)*(.27+.334*fractured);
			float strip=abs(abs(d.x)-5.331)+max(abs(d.y-24.73)-9.317,.0);
			paint+=hard*(1.-smoothstep(.047,.127,strip))*fractured;
		}else if (p.x>128. && p.y< -37. && yard>.0){
			// A concrete apron surrounds the island where coaches turned.
			vec2 delta=p-vec2(187.927,-96.);
			float loop=abs(length(vec2(delta.x,delta.y*.449))-5.291);
			float turning=1.-smoothstep(2.18,3.33,loop+(micro+grit-1.)*.89);
			float wear=smoothstep(.16,.74,micro*.48+grit*.36+flakes*.135);
			tar=max(tar*.535,turning*yard*(.203+.635*wear));
			slabs=yard*(1.-.919*turning)*smoothstep(.22,.638,wear+grit*.346);
			rubble=max(rubble,yard*(1.-tar)*(.284+.494*grit));
			paint=(1.-smoothstep(.071,.158+dist*.0017,abs(loop-1.9)))*wear*yard;
		}else if (p.y< -115. && yard>.0){
			vec2 depot=abs(p+vec2(21.4,176.));
			float track=min(max(depot.x-22.,depot.y-3.08),max(depot.x-6.25,depot.y-6.591));
			track=min(track,max(abs(p.x+41.)-3.651,abs(p.y+175.)-14.328));
			float turning=abs(length((p+vec2(23.,166.61))*vec2(.74,1.24))-10.91)-2.634;
			float edge_noise=(grit-.5)*1.654+(flakes-.5)*.872+(micro-.5)*2.06;
			float court=1.-smoothstep(-.193,1.447,min(track,turning)+edge_noise);
			float plant=(1.-smoothstep(-53.,-40.,p.x))*(1.-smoothstep(-173.99,-162.94,p.y));
			float houses=1.-smoothstep(-181.,-177.,p.y);
			float gravel=smoothstep(.299,.628,micro*.371+grit*.573+flakes*.149);
			float roadbed=court*(.43+.44*gravel+.12*macro)*yard;
			tar=max(tar*(.41+.36*plant),roadbed*intact);
			slabs=yard*clamp(.75*plant+houses*.74+gravel*.887-.385*court-.262,0.,1.);
			rubble=max(rubble,(1.-tar*.85)*(.217+gravel*.581)*yard);
			float roadline=1.-smoothstep(.037,.116+dist*.0016,abs(turning+1.024)+.082*(flakes-.5));
			paint=roadline*intact*smoothstep(.346,.652,grit*.717+flakes*.34)*yard;
		}else if (p.x< -94. && p.y>136. && yard>.0){
			// Warped street paving, a worn zebra crossing and a scar under
			// the tram wires. Oil and the road crown respond to the rain.
			vec2 d=p-vec2(-166.,203.);
			float wear=smoothstep(.24,.66,micro*.46+.283*grit+.27*flakes);
			float street=min(abs(d.x),abs(d.y-.31))+.54*(micro+grit-1.);
			float roadbed=1.-smoothstep(4.97,5.61,street);
			float court=1.-smoothstep(8.,14.,length(d*vec2(.782,1.314)));
			float hole=length((d-vec2(25.,.31))*vec2(.81,1.15))+(micro+grit-1.)*2.24;
			float lip=smoothstep(7.6,13.84,hole);
			slabs=yard*(1.-.32*wear)*lip;
			pavers=yard*max(court,.58*roadbed)*(.37+.54*wear)*lip;
			tar=max(tar*.17,roadbed*(.893+.097*wear)*lip)*yard;
			rubble=max(rubble,(1.-lip)*yard);
			float track=abs(abs(d.y-.31)-.756);
			float stripe=1.-smoothstep(.197,.251,abs(fract(1.13*d.x+.064*(flakes-.5))-.5));
			float zebra=1.-smoothstep(1.12,1.281,max(abs(d.y+9.287),abs(d.x)-3.412));
			float stop=1.-smoothstep(.117,.154,max(abs(d.y+11.869),abs(d.x-2.41)-1.661));
			float channels=min(abs(abs(d.x)-1.534),abs(abs(d.x)-3.063));
			float lane_ruts=(1.-smoothstep(.12,.486,channels+.042*(micro-.5)))*(1.-smoothstep(-7.,-4.,d.y));
			crossing=max(stripe*zebra,stop)*yard*(.2+.76*wear)*(1.-.78*lane_ruts);
			abrasion=yard*lip*max(1.-smoothstep(.097,.358,track),lane_ruts*.631)*wear;
			float spill=length((d-vec2(4.22,-19.91))*vec2(1.43,.571))+1.17*(micro-.5);
			stains=yard*max(1.-smoothstep(.094,1.289,track),1.-smoothstep(.164,1.94,spill))*.776*wear;
		}else if (p.x< -94. && yard>.0){
			// Lado was built around a narrow-gauge turntable. The yard has
			// sett paving under the grit, and a concrete pad at the workshop.
			vec2 d=p-vec2(-150.,85.);
			float plate=length(d+vec2(0.,2.5));
			float ring=abs(plate-6.921);
			float lane_edge=min(edge-3.277,ring-2.276+1.179*(grit-.5));
			float wear=smoothstep(.196,.741,.51*micro+.345*grit+.231*flakes);
			float traffic=1.-smoothstep(-1.432,1.467,lane_edge);
			float industry=min(max(abs(d.y-9.68)-5.14,abs(d.x-17.1)-7.12),
						max(abs(d.x-2.)-7.67,abs(d.y-18.12)-8.133));
			float apron=1.-smoothstep(-.17,1.421,industry+(micro+grit-1.)*2.24);
			tar=max(tar*.456,.743*traffic*intact)*(1.-apron*.827);
			slabs=yard*max(.263*wear,apron*(.863+.137*wear));
			float path=length((d+vec2(2.2,1.93))*vec2(.816,.858));
			float cobbles=1.-smoothstep(13.37,16.88,path+1.771*(micro+grit-1.));
			pavers=max(.963*(1.-smoothstep(3.86,6.281,plate+grit)),cobbles*(.278+.534*wear));
			pavers*=yard*(1.-.91*traffic)*(1.-apron);
			float shine=abs(ring-1.334)+.097*(flakes-.5);
			abrasion=yard*max(rut,1.-smoothstep(.128,.527,shine))*(.171+.224*wear);
			float slot=abs(d.x-.667)+.14*(grit-.5);
			float track=(1.-smoothstep(.611,1.381,slot))*smoothstep(.163,2.06,d.y);
			stains=max(track*.722,apron*max(.0,2.46*(wear-.547)))*yard;
			rubble=max(rubble*.62,track*yard*.88);
			float rim=1.-smoothstep(.05,.122+dist*.0008,abs(plate-4.56)+.061*(flakes-.5));
			paint=rim*smoothstep(.34,.636,wear)*yard;
		}
		vec3 soil = texture(packed_soil,uv*.72).rgb;
		vec3 graded = mix(alb_dirt,soil*vec3(.89,.83,.74),.38+.32*grit);
		graded = mix(graded,alb_sand,red*.46);
		alb = mix(alb,graded*(.77+micro*.5),max(lane,yard*.95));
		alb = mix(alb,texture(broken_stones,p*.307).rgb*vec3(.59,.533,.444),rubble);
		vec3 road_rgb = texture(tex_asphalt_alb,p*.173).rgb;
		road_rgb *= vec3(1.01,.943,.88)*(.729+.377*macro+.251*grit);
		// Worn yellow centre dashes, chalky edge stripes and cooling patches.
		float footprint = max(.012,dist*.00095);
		float scuff = .024*(flakes-.5);
		float middle = 1.-smoothstep(.078-footprint,.096+footprint,road.x+scuff);
		float dash = 1.-smoothstep(1.93-footprint,1.98+footprint,abs(mod(road.y,7.21)-3.605)+scuff);
		float rim = 1.-smoothstep(.046-footprint,.069+footprint,abs(road.x-3.064)+scuff);
		paint += max(middle*dash,rim)*smoothstep(.237,.48,grit*.327+flakes*.349+micro*.311);
		paint *= smoothstep(.026,.119,road_rgb.r)*(p.y< -115. ? .81 : smoothstep(11.,26.,UV2.y));
		road_rgb = mix(road_rgb,mix(vec3(.634,.343,.063),vec3(.614,.564,.414),rim),paint*.61);
		// A few rectangular repairs cover the old paint. Thermal cracks
		// run across the wheel tracks, then break up in the loose shoulder.
		float age_band = floor(road.y*.09);
		float seed = fract((age_band*.771+.289)*(age_band*2.17+.747));
		float along = mod(road.y,11.111111)-3.02-4.42*seed+scuff*4.;
		float seal = abs(along+.14*sin(road.x*7.1+age_band)+.29*(grit-.5));
		float open_road = lane * smoothstep(10.,27.,UV2.y);
		float joint = open_road * (1.-smoothstep(.014,.03+footprint,seal));
		float repair = max(abs(along)-.37-seed*.67,abs(road.x-1.67)-.937);
		float patch = open_road * (1.-smoothstep(-footprint,footprint,repair+scuff*2.1))*step(.641,seed);
		road_rgb *= 1.-.31*joint;
		road_rgb = mix(road_rgb,vec3(.071,.063,.055)*(.471+grit*.57+flakes*.293),patch*.694);
		// Local traffic paint survives on the square after highway markings end.
		road_rgb=mix(road_rgb,vec3(.561,.514,.393),crossing*smoothstep(.179,.52,grit*.36+flakes*.68)*.72);
		if(slabs>.004){
			vec2 seam=abs(fract((p+vec2(2.1,0.3))*.253+.003*(flakes-.5))-.5);
			float joint=1.-smoothstep(.001,.007+dist*.00015,min(seam.x,seam.y));
			vec3 pavement=texture(tex_slab_alb,pad_uv).rgb*vec3(.687,.656,.59)*(.813+.22*micro);
			alb=mix(alb,pavement*(1.-joint*.565),slabs);
		}
		if(pavers>.005){
			vec3 stones=texture(tex_brick_alb,brick_uv).rgb;
			vec3 tint=p.x<0. ? vec3(.634,.553,.483) : vec3(1.31,1.08,.804);
			alb=mix(alb,stones*tint*mix(.724,1.307,grit),pavers);
		}
		alb = mix(alb,road_rgb,tar);
		pavers*=1.-tar;
		alb*=1.-abrasion;
		alb=mix(alb,alb*vec3(.232,.184,.157),clamp(stains,0.,1.));
		slabs*=1.-tar;
		alb *= 1.-rut*lane*(.13+.136*grit);
	}
	// The pan and wash are clay, not submerged beach sand. A shallow,
	// wind-shifted crust encroaches on the broken shoulder of the salt road.
	float dry=max(red,coast_ochre*.848)*w_sand;
	float pan=length((p-vec2(109.,181.))/vec2(37.,26.));
	float wash=abs(p.x-184.+.31*(p.y-194.)+6.57*sin(p.y*.087));
	float salt=max(1.-smoothstep(.59,1.29,pan),smoothstep(149.,194.,p.y)*(1.-smoothstep(1.81,9.56,wash)));
	float patch=.28*macro+.36*micro+.26*grit+.1*flakes;
	float playa=smoothstep(.456,.658,salt*.477+patch*.757)*(1.-smoothstep(.07,.221,slope));
	float fresh=clamp(dry*(1.-tar*.756)*(1.-.966*max(slabs,pavers)),0.,1.);
	vec2 clay_uv=mat2(vec2(.391,.261),vec2(-.261,.391))*p+.013*grit;
	vec2 dune_uv=vec2(.256,.25)*p;
	if(fresh>.01){
		vec3 clay=texture(tex_clay_alb,clay_uv).rgb;
		vec3 oxide=texture(tex_red_alb,dune_uv).rgb;
		vec3 ochre=mix(oxide*vec3(2.14,1.72,1.19),alb_sand*vec3(1.04,.577,.309),.273+micro*.388);
		ochre*=mix(vec3(1.08,.86,.697),vec3(.932,1.121,1.169),smoothstep(.263,.732,.67*micro+.33*macro));
		vec3 crust=clay*mix(vec3(1.173,.916,.771),vec3(1.832,1.944,2.062),smoothstep(.22,.671,patch));
		vec3 desert=mix(ochre,crust,playa);
		alb=mix(alb,desert*mix(.813,1.176,patch),fresh);
	}
	// Paired ruts through the solar field. Wind has covered long sections
	// of ballast. The same surveyed profile grades the collision surface.
	float salt_ruts=0.;
	float track_edge=0.;
	if(p.x>112. && p.x<221. && p.y>164. && p.y<251.){
		vec2 path=road_position(p,paved_segments,total_segments);
		float drift=.214*(grit-.54)+.282*(micro-.5)+.061*sin(path.y*1.148);
		float rut=path.x+drift;
		float falloff=smoothstep(4.,27.,path.y)*(1.-smoothstep(121.63,124.,path.y));
		float lost=smoothstep(.31,.661,micro*.39+macro*.38+grit*.23);
		float embankment=(1.-smoothstep(1.75,3.128,rut+.372*flakes))*falloff;
		float wheels=abs(rut-.962-.041*sin(path.y*.733));
		float edge=1.-smoothstep(.144,.343,wheels);
		float ridges=sin(path.y*31.33+rut*4.1+.57*grit);
		ridges*=1.-smoothstep(.8,2.65,fwidth(path.y)*31.33);
		float worn=(1.-smoothstep(.094,.274,wheels))*(1.-.206*ridges);
		salt_ruts=falloff*clamp(.65*worn+.27*edge,.0,1.)*(1.-lost*.74);
		track_edge=falloff*(.19+lost*.59)*smoothstep(.134,.233,wheels)*(1.-smoothstep(.23,.383,wheels));
		if(embankment>.001){
			vec3 gravel=texture(tex_scree_alb,scree_uv).rgb*vec3(.874,.526,.321);
			vec3 bed=mix(texture(tex_clay_alb,clay_uv).rgb*.794,gravel,.462+grit*.313);
			alb=mix(alb,bed,embankment*(.682-lost*.377));
			alb*=1.-.48*salt_ruts+track_edge*.319;
		}
	}
	// The tailings ravine between the town and the high ore line. Dark
	// beds dip through the pale seams and oxidize at the edge of the wash.
	float silt=0.;
	if(UV.x>.002){
		float rim=abs(UV.y+grit*.54-.38*micro);
		float valley=UV.x*smoothstep(3.6,9.,UV2.x);
		float fan=(1.-smoothstep(4.,15.4,rim+2.31*patch))*valley;
		float level=v_world_pos.y+.14*p.y-.045*p.x+2.6*micro+.37*grit;
		float bands=sin(1.53*level)+.62*cos(3.614*level)+.34*grit;
		vec3 metal=mix(vec3(.318,.347,.374),vec3(.918,.511,.284),smoothstep(-.24,1.06,bands));
		vec3 stone=alb_rock*metal*(.652+.834*macro+.237*flakes);
		float exposure=smoothstep(.062,.33,slope+.211*w_rock-.043);
		alb=mix(alb,stone,valley*(.26+.739*exposure));
		float gravel=valley*(1.-exposure)*smoothstep(.411,.723,patch+.113*micro);
		vec3 boulders=texture(tex_scree_alb,scree_uv).rgb;
		alb=mix(alb,boulders*mix(metal,vec3(.73,.48,.377),.61),gravel*.81);
		float flow=rim+.616*cos(p.y*.671+.19*p.x)+1.276*micro;
		float salt_line=1.-smoothstep(.18,.714,abs(flow-3.843));
		silt=fan*(1.-smoothstep(2.2,6.96,flow+1.623*grit));
		vec3 chalk=texture(tex_clay_alb,clay_uv).rgb;
		vec3 deposit=chalk*mix(vec3(.817,.474,.243),vec3(1.73,1.59,1.346),patch+salt_line*.22);
		alb=mix(alb,boulders*vec3(.797,.452,.253),fan*.873);
		alb=mix(alb,deposit,silt);
		alb+=fan*salt_line*vec3(.169,.141,.109)*(.29+grit);
		stony=max(stony,max(gravel,fan)*(1.-silt));
		fresh*=1.-valley;
	}
	float oil=clamp(stains*.628,0.,.75);
	// The buckled tower carved two parallel channels and a fan of
	// scorched earth where its upper cross-arm slammed into the bank.
	vec2 debris=p-downed_span.xy;
	if(dot(debris,debris)<879.){
		vec2 route=downed_span.zw;
		float crossfall=dot(debris,vec2(route.y,-route.x));
		float chain=-dot(debris,route);
		float reach=smoothstep(1.5,4.7,chain)*(1.-smoothstep(17.8,22.8,chain));
		float foot=abs(abs(crossfall)-mix(2.27,.92,smoothstep(1.,16.,chain)));
		float gouge=(1.-smoothstep(.133,.781,foot+.328*grit-.237*flakes))*reach;
		float scar=length(vec2(crossfall*.234,(chain-19.11)*.79));
		float blast=1.-smoothstep(.726,3.2,scar+micro*.91+grit*.869-.936*flakes);
		float charred=max(gouge*.727,blast)*(.616+.409*grit);
		vec3 bed=texture(tex_scree_alb,scree_uv).rgb;
		alb=mix(alb,bed*.212+vec3(.022,.015,.011)*flakes,charred);
		stony=max(stony,charred);
		oil=max(oil,blast*.52);
	}
	if(abs(p.x-crash.x)<38. && abs(p.y-crash.y)<37.){
		vec2 d=p-crash;
		float cs=cos(hull_yaw),sn=sin(hull_yaw);
		vec2 local=vec2(cs*d.x-sn*d.y,sn*d.x+cs*d.y);
		float fan=1.-smoothstep(16.,34.,length(d)+2.*grit);
		float wind=vnoise(p*vec2(.278,.031)+sin(p.y*.174)*.246+.143*grit);
		float runout=abs(local.x+.0084*pow(max(.0,local.y-8.),2.)+.194*micro);
		float slide=abs(runout-2.36)+.13*(grit-.531);
		float tread=(1.-smoothstep(.124,.53,slide))*smoothstep(3.,8.,local.y);
		float scrape=1.-smoothstep(1.86,4.73,runout+.671*(grit-.5));
		float sooted=1.-smoothstep(.98,6.157,length((local+vec2(6.63,2.21))*vec2(.864,.59))+micro*1.159+grit);
		vec3 pale=mix(alb_sand*vec3(.816,.721,.586),texture(tex_red_alb,dune_uv).rgb*vec3(2.18,2.157,1.917),wind*.766);
		pale=mix(pale,alb_rock*vec3(1.313,1.,.761),smoothstep(.12,.34,slope+.086*grit));
		alb=mix(alb,pale*mix(.76,1.172,patch),fan*(1.-lane*.59));
		oil=max(oil,fan*sooted*mix(.47,.89,patch));
		alb*=1.-fan*(.62*sooted+.35*scrape+.48*tread)*(.36+.56*patch);
	}
	if(abs(p.x-tanker.x)<38. && abs(p.y-tanker.y)<32.){
		vec2 d=p-tanker;
		vec2 a=p-trailer;
		float axle=abs(d.y+.174*d.x+.038*d.x*max(d.x,0.)+sin(d.x*.66)*.043);
		float skid=abs(axle-1.063)+.019*(flakes-.5);
		float trail=(1.-smoothstep(.084,.276,skid))*smoothstep(-5.,-2.8,d.x)*(1.-smoothstep(9.,17.,d.x));
		float tread=step(.38,fract(d.x*6.+axle*1.61))*(1.-smoothstep(.44,1.9,fwidth(d.x*6.)));
		float patchiness=.216+flakes*.36+grit*.28+tread*.172;
		float scatter=1.-smoothstep(.78,6.47,length(a)+1.38*(grit-.58));
		float worn=1.-smoothstep(1.,4.31,length(vec2(d.x*.352,d.y+.153*d.x))+1.6*(grit-.5));
		float spill=length((d+vec2(1.27,1.28))*vec2(.783,1.29))+1.44*(grit-.5)+1.29*(micro-.5)+.363*(flakes-.5);
		oil=(1.-smoothstep(1.141,2.388,spill))*.86;
		oil=max(oil,(1.-smoothstep(.297,1.261,length(a+vec2(.61,-.782))+.584*grit))*.78);
		alb*=1.-clamp((scatter*.748+worn*.63+trail*.624)*patchiness,0.,.75);
		alb=mix(alb,alb*vec3(.163,.116,.093),oil);
	}
	// The creek bed from the remains of the northern forest down to the
	// salt marsh. Graded gravel runs out into bands of black volcanic sand.
	if(UV.x<-.001) {
		float reach=-UV.x;
		float d=abs(UV.y+.472*(micro-.39)+.313*(grit-.471));
		float braid=abs(d-1.942-.8*micro-.96*sin(p.x*.41+.17*UV.y));
		float wet=(1.-smoothstep(.4,2.483,braid))*(1.-smoothstep(.011,.21,slope));
		float shoreward=1.-smoothstep(-259.,-222.,p.x);
		float porous=smoothstep(.367,.654,.241*grit+.676*micro+.316*flakes-.085);
		float bank=1.-smoothstep(4.16,10.41,d+2.398*(macro-.46));
		float intensity=reach*clamp(bank+shoreward*.73+smoothstep(.172,.32,slope),.0,1.);
		vec3 scree=texture(tex_scree_alb,scree_uv).rgb;
		vec3 dust=mix(alb_dirt*vec3(.643,.632,.612),alb_sand*vec3(.263,.249,.241),shoreward);
		vec3 gravel=mix(dust,scree*vec3(.433,.489,.517),.358+.628*porous);
		gravel*=1.-.373*wet;
		alb=mix(alb,gravel,intensity*(.824+.157*wet));
		stony=max(stony,intensity*porous);
	}
	float rain_wet=exposed(v_world_pos,wetness);
	// Loose gravel drains before the darker sand underneath dries. Only
	// the film left by a passing crest smooths the specular response.
	float beach_h=v_world_pos.y-water_level;
	float beside_water=smoothstep(-1.34,-.81,max(max(high_water.x,high_water.y),max(high_water.z,high_water.w)));
	float shore_wet=beside_water*(1.-smoothstep(-.04,1.01,beach_h+.176*(grit-.5)));
	// Only the exposed swash zone holds a reflective film. A submerged
	// bed stays wet, but its glints must not move through the water a
	// second time. Fade across the mean waterline, independent of phase.
	float exposed_bank=smoothstep(-.048,.16,beach_h);
	float sheen=0.;
	if (shore_wet>0. && exposed_bank>0. && dist<93.){
		float breaker=float(p.x<shore_limits[1].z);
		float grain=(grit-.5)*.096+(micro-.46)*.051;
		float sill=beach_h+grain;
		vec4 depth=vec4(sill)-high_water;
		vec4 trail=1.-smoothstep(vec4(-.017),vec4(.066+.071*breaker),depth);
		sheen=max(max(trail.x,.834*trail.y),max(.568*trail.z,.27*trail.w));
		sheen*=exposed_bank*(1.-smoothstep(.072,.482,slope))*(1.-smoothstep(51.,93.,dist));
	}
	float wet_total=max(max(shore_wet*.74,sheen),rain_wet);
	alb *= mix(1.0, 0.58, wet_total);

	vec3 nor_grass = sample_nor_2x(tex_grass_nor, uv * 1.15);
	vec3 nor_dirt = sample_nor_2x(tex_dirt_nor, uv * 1.05);
	vec3 nor_sand = sample_nor_2x(tex_sand_nor, uv * 0.9);
	vec3 nor_rock = triplanar_rock(tex_rock_nor, v_world_pos, v_world_norm);
	vec3 nor = nor_dirt * w_dirt + nor_grass * w_grass + nor_sand * w_sand + nor_rock * w_rock;

	float rgh_grass = texture(tex_grass_rgh, uv * 1.15).r;
	float rgh_dirt = texture(tex_dirt_rgh, uv * 1.05).r;
	float rgh_sand = texture(tex_sand_rgh, uv * 0.9).r;
	float rgh_rock = texture(tex_rock_rgh, uv * 0.5).r;
	float rgh = clamp(rgh_dirt * w_dirt + rgh_grass * w_grass + rgh_sand * w_sand + rgh_rock * w_rock, 0.35, 0.98);
	if(stony>.01){
		nor=mix(nor,texture(tex_scree_nor,scree_uv).rgb,stony);
		rgh=mix(rgh,texture(tex_scree_rgh,scree_uv).r,stony);
	}
	if(slabs>.005){
		nor=mix(nor,texture(tex_slab_nor,pad_uv).rgb,slabs);
		rgh=mix(rgh,texture(tex_slab_rgh,pad_uv).r,slabs);
	}
	if(pavers>.005){
		nor=mix(nor,texture(tex_brick_nor,brick_uv).rgb,pavers);
		rgh=mix(rgh,texture(tex_brick_rgh,brick_uv).r,pavers);
	}
	rgh = mix(rgh,texture(tex_beach_rgh,p*.245).r,beach);
	rgh = mix(rgh,texture(tex_asphalt_rgh,p*.173).r-.083*paint,tar);
	float puddle = (1.-smoothstep(.024,.16,slope))*smoothstep(.48,.623,.56*micro+.38*grit+.1*macro);
	wet_total=max(max(shore_wet*.552,sheen),rain_wet*mix(.56,1.,puddle));
	rgh = mix(rgh, .081, wet_total*.963);

	ALBEDO = alb;
	nor = mix(nor,texture(tex_beach_nor,p*.245).rgb,beach);
	nor = mix(nor,texture(tex_asphalt_nor,p*.173).rgb,tar);
	if(fresh>.01){
		// Lee slopes preserve short trains of wind ripples. Let the crests
		// drift, merge and peter out instead of striping the entire salt pan.
		vec2 flow=vec2(dot(p,vec2(.821,.571)),dot(p,vec2(-.571,.821)));
		float curl=vnoise(flow*vec2(.537,1.28)+micro*2.6);
		float break_up=vnoise(flow*vec2(1.246,.713)+grit*.352);
		float phase=flow.x*33.53+14.1*micro+4.15*curl+3.63*break_up+1.778*grit;
		float fine=flow.x*49.42-flow.y*7.87+9.37*curl+5.38*grit;
		float washout=(1.-smoothstep(5.6,14.3,dist))*(1.-smoothstep(.59,1.83,fwidth(phase)));
		float train=smoothstep(.34,.78,break_up*.65+micro*.48)*(1.-playa);
		float lip=cos(phase)+.22*cos(phase*2.+.52)+.41*cos(fine);
		vec3 loose=texture(tex_red_nor,dune_uv).rgb;
		loose.xy+=vec2(.026,.018)*lip*train*washout;
		loose.xy+=vec2(-.029,.053)*(track_edge-salt_ruts);
		loose.xy=mix(loose.xy,vec2(.5),salt_ruts*.46);
		vec3 crust=texture(tex_clay_nor,clay_uv).rgb;
		nor=mix(nor,mix(loose,crust,playa),fresh);
		rgh=mix(rgh,mix(texture(tex_red_rgh,dune_uv).r,texture(tex_clay_rgh,clay_uv).r,playa),fresh*(1.-rain_wet*.91));
	}
	if (silt>.01){
		nor=mix(nor,texture(tex_clay_nor,clay_uv).rgb,silt);
		rgh=mix(rgh,texture(tex_clay_rgh,clay_uv).r,silt*(1.-rain_wet*.91));
	}
	if (rain_wet>.35 && dist<28. && puddle>.18){
		vec2 ripples=rain_rings(v_world_pos.xz);
		nor=mix(nor,vec3(.5+ripples*.18,1.),puddle*rain_wet*.86);
		rgh=mix(rgh,.063,puddle*rain_wet);
	}
	vec2 plot=vec2(112.5-p.y,-212.5-p.x);
	if (abs(plot.x)<21.0 && plot.y>0.0 && plot.y<23.2) {
		// A trodden picking path along each contour, leaf litter and
		// scattered wet patches below the individual spinning heads.
		float row=mod(plot.y,7.5);
		float inside=1.-smoothstep(15.08,19.97,abs(plot.x)+micro*1.276);
		float bed=inside*smoothstep(.44,.913,plot.y)*(1.-smoothstep(21.48,23.1,plot.y));
		float edge=texture(tex_needles_rgh,p*.213).r;
		float path=abs(row-1.351+.284*(micro-.5)+.72*(edge-.49));
		float worn=bed*(1.-smoothstep(.28,1.491,path));
		float row_grit=bed*smoothstep(.121,1.0,1.2-path*.37+grit*.73-edge*.42);
		float damp=irrigation*bed*(1.-smoothstep(.34,3.11,abs(row-4.271)+.949*(edge-.5)));
		vec2 mulch_uv=p*.454;
		vec3 leaf=texture(tex_needles_alb,mulch_uv).rgb*vec3(.946,.797,.568);
		ALBEDO=mix(ALBEDO,leaf*(1.-.44*rain_wet),row_grit*.847);
		ALBEDO=mix(ALBEDO,alb_dirt*(1.-.47*rain_wet),worn*.719);
		ALBEDO*=1.-.48*damp;
		nor=mix(nor,texture(tex_needles_nor,mulch_uv).rgb,row_grit*.69);
		rgh=mix(rgh,.265,damp);
	}
	vec2 canopy=texture(forest,p/640.+.5).rg;
	if(canopy.r>.01){
		float shade=smoothstep(.056,.81,canopy.r+.321*(micro-.49)+.134*(grit-.5));
		vec2 litter_uv=p*.328;
		vec3 mulch=texture(tex_needles_alb,litter_uv).rgb*mix(vec3(.993,.762,.513),vec3(.312,.316,.323),canopy.g);
		ALBEDO=mix(ALBEDO, mulch*(1.-.48*rain_wet),shade);
		nor=mix(nor,texture(tex_needles_nor,litter_uv).rgb,shade);
		rgh=mix(rgh,texture(tex_needles_rgh,litter_uv).r,shade*(1.-rain_wet*.7));
	}
	NORMAL_MAP=mix(nor,vec3(.5,.5,1.),sheen*.652);
	NORMAL_MAP_DEPTH=mix(1.25,.65,wet_total);
	ROUGHNESS=mix(mix(rgh,.26,oil),.073+.056*grit,sheen);
	SPECULAR=mix(mix(.42,.72,wet_total),.279,sheen);
}
