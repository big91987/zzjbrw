shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, ambient_light_disabled;

#include "res://shaders/rain.gdshaderinc"

uniform int impact_count;
uniform vec4 swimmer; // xz and the horizontal velocity of the swimmer
uniform vec4 impacts[8];
uniform sampler2D waterline : filter_linear_mipmap, repeat_disable;
uniform sampler2D bed_height : filter_linear, repeat_disable;
uniform float terrain_size;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D reflection_tex : filter_linear, repeat_disable;
uniform sampler2D water_noise : filter_linear_mipmap, repeat_enable;
uniform float overscan;
uniform bool reflect_scene;
uniform int ray_steps = 12;
uniform float night=0.;
uniform float wind = 1.0;
uniform float ocean = 0.0;
uniform float rain = 0.0;
uniform vec2 outfall=vec2(10000.);
uniform vec3 sluice=vec3(10000.,10000.,0.);
uniform vec3 haze_tint : source_color;
varying vec3 world;
varying vec3 geometric;
varying float breaking;
varying float whitecaps;
varying vec3 underwater_light;
varying vec3 wind_tangent;
varying vec2 slope_variance;

#include "res://shaders/swell.gdshaderinc"

void vertex(){
	world = (MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	vec3 h=swell(world.xz,ocean);
	float near_field = 1.-smoothstep(324.,548.,distance(world,CAMERA_POSITION_WORLD));
	h *= wind*near_field;
	VERTEX.y += h.z;
	world.y += h.z;
	geometric = vec3(-h.x,1.,-h.y);
	// Breaking occurs on the steep windward face, not at every maximum.
	breaking = h.z-.364*h.x-.151*h.y;
}

vec3 reconstruct(vec2 uv, mat4 inverse_projection) {
	vec4 p = inverse_projection*vec4(uv*2.-1.,textureLod(depth_tex,uv,0.).r,1.);
	return p.xyz/max(0.00001,p.w);
}

// March from the crest along its reflected ray. Reject screen edges,
// discontinuous depth and submerged hits. The planar view remains available
// for overhangs, distant hills and everything outside the main camera.
vec4 ray_reflection(vec3 start, vec3 direction, vec3 up, mat4 lens, mat4 inverse_lens) {
	float advance=.074;
	float step_m=ray_steps>14?.089:.154;
	float lower=.038;
	float angle=dot(up,direction);
	if(angle<.041)return vec4(0.);
	for(int i=0;i<ray_steps;i++){
		advance+=step_m;
		vec3 point=start+direction*advance;
		if(point.z>-.139)break;
		vec4 proj=lens*vec4(point,1.);
		vec2 at=proj.xy/proj.w*.5+.5;
		if(any(greaterThan(abs(at-.5),vec2(.499))))break;
		vec3 sample_p=reconstruct(at,inverse_lens);
		float gap=sample_p.z-point.z;
		if(gap>.0){
			if(gap>step_m*1.35+.237)break;
			float upper=advance;
			for(int j=0;j<4;j++){
				float middle=(lower+upper)*.5;
				point=start+direction*middle;
				proj=lens*vec4(point,1.);
				at=proj.xy/proj.w*.5+.5;
				sample_p=reconstruct(at,inverse_lens);
				if(point.z<sample_p.z)upper=middle;
				else lower=middle;
			}
			float plane=dot(sample_p-start,up);
			float accuracy=1.-smoothstep(.021,.117+step_m*.074,abs(sample_p.z-point.z));
			vec2 edges=min(at,1.-at);
			float fade=smoothstep(.01,.079,min(edges.x,edges.y))*smoothstep(.051,.308,plane);
			return vec4(textureLod(screen_tex,at,0.).rgb,accuracy*fade*(1.-smoothstep(10.,23.,upper)));
		}
		lower=advance;
		step_m*=ray_steps>14?1.185:1.387;
	}
	return vec4(0.);
}

float lake_bed(vec2 at) {
	float cells=float(textureSize(bed_height,0).x);
	vec2 grid=at/terrain_size*((cells-1.)/cells)+.5;
	float y=textureLod(bed_height,grid,0.).r;
	return mix(y,-18.,smoothstep(.496,.517,max(abs(grid.x-.5),abs(grid.y-.5))));
}

float detail(vec2 p, float t){
	return texture(water_noise,p*vec2(0.118,0.064)-vec2(0.035,0.009)*t).r*0.54+
		texture(water_noise,mat2(vec2(.14,-.085),vec2(.084,.123))*p+vec2(-.025,.018)*t).r*0.28+
		texture(water_noise,p.yx*vec2(.29,.39)+vec2(.009,.071)*t).r*0.18;
}

// Unpolarized air / water boundary. The same index controls the reflected
// sky, the transmitted bed and the fraction returned by each microfacet.
float water_fresnel(float cosine) {
	const float eta2=1.333*1.333;
	float transmitted=sqrt(eta2-1.+cosine*cosine);
	vec2 incident=cosine*vec2(1.,eta2);
	vec2 r=(incident-transmitted)/(incident+transmitted);
	return .5*dot(r,r);
}

void fragment() {
	float t = TIME * (0.79+wind*.21);
	vec2 p = world.xz;
	float distance_m = length(VERTEX);
	float ripple = detail(p,t);
	float e = clamp(.031+distance_m*.00053,.03,.175);
	vec2 slope = vec2(ripple-detail(p+vec2(e,0.),t),ripple-detail(p+vec2(0.,e),t));
	float power = wind*(0.27+ocean*.21)*mix(1.,.42,smoothstep(25.,154.,distance_m));
	vec2 chop = vec2(detail(p*.189,t*.59),detail(p*.233+23.,t*.73))-.5;
	vec3 n = normalize(geometric+vec3(slope.x,0.,slope.y)*power+
		vec3(chop.x,0.,chop.y)*(.061+ocean*.294)*wind);
	if (rain>.01 && distance_m<37.) {
		n.xz+=rain_rings(p)*.162*rain;
	}
	float wake=0.;
	vec2 delta=p-outfall;
	float distance_to_flow=length(delta);
	if(distance_to_flow<6.31){
		float disturbance=exp(-distance_to_flow*.746);
		float ripple_front=distance_to_flow*13.11-TIME*16.31+1.49*ripple;
		n.xz+=delta/max(.018,distance_to_flow)*disturbance*.327*cos(ripple_front);
		wake=min(1.,disturbance*(1.1+.426*ripple+.481*cos(ripple_front)));
	}
	// Break the current round the two piers. A widening, turbulent tail
	// carries the entrained bubbles away from the foot of the curtain.
	vec2 tail=p-sluice.xy;
	if (dot(tail,tail)<231.) {
		float spread=1.911+max(tail.y,.0)*.232;
		vec2 q=vec2(max(abs(tail.x+.254*chop.y)-spread,.0),tail.y);
		float jitter=texture(water_noise,tail*.338+chop*.181-vec2(.0,.265)*TIME).r;
		float trail=exp(-.216*max(.0,tail.y)-.561*q.x*q.x-1.26*pow(max(-tail.y,.0),2.));
		float crestline=cos(length(q*vec2(1.8,.971))*8.741-TIME*10.167+4.134*jitter);
		n.xz+=(chop*1.373+vec2(sign(tail.x)*.16,.186)*crestline)*trail;
		float intensity=1.117+sluice.z*.611;
		wake=max(wake,min(1.,trail*intensity*(.446+1.242*jitter+.171*crestline)));
	}
	// A leading bow wave parts around the chest. Only the short, broken
	// shoulders move with the swimmer. Each hand leaves its own free ring.
	vec2 to_body=p-swimmer.xy;
	float speed2=dot(swimmer.zw,swimmer.zw);
	if(speed2>.005 && dot(to_body,to_body)<12.) {
		vec2 fwd=swimmer.zw*inversesqrt(speed2);
		vec2 side=vec2(-fwd.y,fwd.x);
		float aft=.618-dot(to_body,fwd);
		float lateral=dot(to_body,side);
		float crossflow=.089*sin(aft*8.74+t*4.62+lateral*5.31);
		float spread=.198+.341*aft+crossflow+.081*(ripple-.51);
		float crestline=abs(lateral)+.41*chop.y-spread;
		float band=exp(-abs(crestline)*6.8)*smoothstep(-.054,.239,aft)*(1.-smoothstep(.31,2.732,aft));
		float surge=smoothstep(.041,3.95,speed2);
		float arc=(crestline+.053*ripple)*26.14+cos(3.341*TIME-aft);
		n.xz+=(side*sign(lateral)+fwd*.33)*cos(arc)*band*.171*surge;
		float eddy=exp(-lateral*lateral*6.5)*smoothstep(.637,.927,aft)*(1.-smoothstep(1.14,2.64,aft));
		wake=max(wake,surge*clamp(band*(.183+.715*ripple)+eddy*1.56*max(.0,ripple-.184),.0,1.));
	}
	for (int i=0;i<impact_count;i++){
		vec4 hit=impacts[i];
		vec2 v=p-hit.xy;
		float age=hit.z;
		float d=length(v);
		float size=hit.w;
		float span=.163+.127*size;
		float r=d-(1.08+1.13*sqrt(size))*age;
		float pulse=(r+span*.41)/span;
		float amp=exp(-pulse*pulse*.52-age*1.59)*smoothstep(0.,.03,age);
		n.xz+=v/max(.019,d)*sin(pulse*5.21)*amp*(.19+.227*size);
		wake=max(wake,amp*(.41+.31*size));
	}
	n=normalize(n);
	NORMAL = normalize((VIEW_MATRIX*vec4(n,0.)).xyz);
	// The longest wave sets the orientation of small wind ripples. Rain
	// adds nearly isotropic roughness. Unresolved normals broaden the lobe
	// over a pixel instead of turning into isolated blinking points.
	vec3 axis=mat3(VIEW_MATRIX)*vec3(spectrum[0].x,0.,spectrum[0].y);
	wind_tangent=normalize(axis-NORMAL*dot(axis,NORMAL));
	vec2 alpha=vec2(.021)+wind*mix(vec2(.016,.010),vec2(.035,.022),ocean)+.058*rain;
	vec3 dx=dFdx(n);
	vec3 dy=dFdy(n);
	float footprint=min(.039,(dot(dx,dx)+dot(dy,dy))/12.);
	slope_variance=alpha*alpha+vec2(footprint);
	float nv = clamp(dot(NORMAL,VIEW),0.,1.);
	vec3 bed = reconstruct(SCREEN_UV,INV_PROJECTION_MATRIX);
	float path = length(bed-VERTEX);
	// Screen depth can see the far bank through a near ripple. Trace the
	// refracted ray against world-space bathymetry even at grazing angles.
	float vertical=max(0.,world.y-lake_bed(p));
	vertical=mix(min(path,vertical),vertical,smoothstep(.06,.61,path));
	vec3 transmit=refract(-VIEW,NORMAL,1./1.333);
	vec3 ray=(INV_VIEW_MATRIX*vec4(transmit,0.)).xyz;
	float downward=max(.28,-ray.y);
	float optical=vertical/downward;
	float weight=0.;
	vec2 refr_uv=SCREEN_UV;
	if(distance_m<116. && vertical<14. && path>.012){
		for(int i=0;i<5;i++){
			float advance=(world.y-lake_bed(p+ray.xz*optical))/downward;
			optical=mix(optical,clamp(advance,.005,24.),.67);
		}
		// Refract against the nearest submerged object before falling
		// through to the bed. Otherwise a diver's sleeve or a mooring rope
		// vanishes whenever the far shore is inside the frame.
		float on_surface=dot(VERTEX-bed,VIEW_MATRIX[1].xyz)/downward;
		if(on_surface>.0 && on_surface<optical){
			optical=mix(optical,on_surface,1.-smoothstep(.271,1.66,path));
		}
		vec3 pt=VERTEX+transmit*optical;
		vec4 q=PROJECTION_MATRIX*vec4(pt,1.);
		vec2 uv=q.xy/q.w*.5+.5;
		float border=min(min(uv.x,uv.y),1.-max(uv.x,uv.y));
		vec3 hit=reconstruct(uv,INV_PROJECTION_MATRIX);
		float depth=dot(VERTEX-hit,VIEW_MATRIX[1].xyz);
		float agreement=1.-smoothstep(.363,2.37,abs(hit.z-pt.z));
		weight=smoothstep(.002,.052,border)*smoothstep(.0,.078,depth)*
			(1.-smoothstep(84.,116.,distance_m))*smoothstep(.014,.061,path);
		refr_uv=mix(SCREEN_UV,uv,weight);
		// Let nearer submerged geometry shorten the path (pier piles,
		// salvage and the freighter's hull) without admitting sky samples.
		optical=mix(optical,min(optical,length(hit-VERTEX)),agreement*weight);
	}
	optical=min(optical,path);
	vec3 bottom=textureLod(screen_tex,refr_uv,0.).rgb;
	vec3 absorption = exp(-vec3(.89,.46,.367)*min(optical,25.));
	float shallows = 1.0-smoothstep(0.1,1.84,vertical);
	float veins = 0.;
	if(shallows>.01 && distance_m<31.){
		float refraction=texture(water_noise,p*.071+vec2(.007,.014)*t).r;
		float caustic=texture(water_noise,p.yx*.149+refraction*.171-vec2(.016,.008)*t).r;
		veins=pow(1.-clamp(abs(caustic-.54)*7.,0.,1.),2.)*(1.-rain*.86)*(1.-smoothstep(24.,31.,distance_m));
	}
	vec3 tint = world.x>120. ? vec3(.029,.197,.168) : mix(vec3(.024,.128,.135),vec3(.016,.087,.12),ocean);
	if(outfall.x<1000.){
		tint=mix(vec3(.041,.079,.062),vec3(.059,.124,.103),ripple);
		absorption*=exp(-.571*optical);
	}
	vec3 volume = mix(vec3(.009,.027,.044), tint,exp(-min(optical,30.)*.113));
	volume*=mix(vec3(1.),vec3(.043,.076,.123),night);
	vec3 transmitted = bottom*absorption*(1.+veins*.36*shallows)+volume*(1.0-absorption);
	// Drifted foam rafts have a thin advancing edge, larger pockets and
	// much finer decaying bubbles. Most of the water stays clear between sets.
	vec2 drift=p+chop*.364-vec2(.231,-.052)*t;
	float spray=texture(water_noise,drift*vec2(.078,.096)).r;
	// Short lines of broken white water, dispersed by long gusts and
	// by orbital motion. Sheltered deep water retains very little foam.
	float gust=texture(water_noise,p*vec2(.019,.034)-vec2(.011,.002)*t).r;
	float shoal=1.-smoothstep(1.05,5.91,vertical);
	float ridge=breaking+.174*(gust-.499)+.076*(spray-.51);
	float crest=smoothstep(.181-.061*shoal,.319-.052*shoal,ridge)*ocean;
	crest*=mix(.773,.921,shoal)*(.63+.51*gust);
	float contact=(1.-smoothstep(.031,.376,path))*(.389+.515*spray);
	float runup=1.-smoothstep(.026,.173+.086*ripple,abs(ridge-.153));
	crest=max(crest,contact*ocean*(.457+.673*runup));
	vec2 sweep=(p+.157*chop+.098*vec2(spray-.5,ripple-.5))/terrain_size+.5;
	float seam=textureLod(waterline,sweep,.48).r;
	float wash=textureLod(waterline,sweep+chop*.000644,2.45).r;
	float collision=clamp(seam*.716+wash*.776,.0,1.);
	float churning=.581+.394*runup+spray*.31+.185*sin(2.72*t+p.y*3.47);
	crest=max(crest,collision*churning*(.633+.49*ocean));
	float swash=vertical+.216*(spray-.5)+.078*(ripple-.5);
	float tide=.5+.5*sin(p.y*.495-t*1.42+spray*3.13);
	float lip=.024+ocean*(.049+.089*tide);
	float breaker=1.-smoothstep(.0,.069+ocean*.147,abs(swash-lip));
	float reach=1.-smoothstep(.09,.34+.56*ocean,swash);
	float edge=1.-smoothstep(0.,.052,abs(vertical-.029));
	edge=max(edge,collision*(.338+.277*ocean));
	float foam=max(wake,max(crest*.91,max(breaker*.86,reach*(.35+.21*tide))));
	whitecaps=0.;
	if (foam>.045 || edge>.01) {
		vec2 swirl=(drift+vec2(spray,ripple)*.175);
		float fine=texture(water_noise,swirl*.486+vec2(t*.047,0.)).r;
		float fleck=texture(water_noise,swirl*1.32+vec2(.037,.009)*t).r;
		float fizz=texture(water_noise,p*.277+vec2(-.007,.032)*t).r;
		float lace=.38*spray+.27*fine+.13*fleck+.22*fizz;
		float tendril=1.-smoothstep(.009,.065,abs(fine-.52));
		float pockets=smoothstep(.619-.223*foam,.704-.205*foam,lace);
		float bubbles=smoothstep(.468,.751,fleck)*tendril;
		whitecaps=clamp(.76*foam*(pockets+.47*bubbles+.125*tendril)+.47*edge*fizz+.1*reach*fine,0.,.97);
	}
	vec2 uv = vec2(SCREEN_UV.x,1.-SCREEN_UV.y);
	vec3 perturb = (VIEW_MATRIX*vec4(n-vec3(0.,1.,0.),0.)).xyz;
	uv = (uv-.5)/overscan+.5;
	uv += clamp(vec2(perturb.x,perturb.z+perturb.y)*vec2(.31,.83),vec2(-.049),vec2(.049))*smoothstep(.01,1.3,path);
	vec3 reflected = haze_tint*mix(.71,.49,smoothstep(.0,.36,nv));
	if (reflect_scene) {
		vec3 mirror = texture(reflection_tex,uv).rgb;
		// Interpolate back to the overcast horizon instead of clamping a
		// screen-edge texel, even on a crest at maximum wind.
		vec2 margin=min(uv,1.-uv);
		reflected=mix(reflected,mirror,smoothstep(.002,.027,min(margin.x,margin.y)));
	}
	if(ray_steps>0 && reflect_scene && distance_m<46. && path>.051 && whitecaps<.756){
		vec3 bounce=normalize(reflect(-VIEW,NORMAL));
		vec4 hit=ray_reflection(VERTEX,bounce,VIEW_MATRIX[1].xyz,PROJECTION_MATRIX,INV_PROJECTION_MATRIX);
		reflected=mix(reflected,hit.rgb,hit.a*(1.-smoothstep(26.,46.,distance_m))*.878);
	}
	float fresnel=water_fresnel(nv);
	float clarity = smoothstep(.005,.24,path);
	vec3 body = mix(transmitted*(1.-.438*wash),reflected*vec3(.89,.96,1.),fresnel*clarity);
	// Water in the shadow of a vessel has less in-scattered sunlight.
	// Keep its reflected sky and ambient response even in full shade.
	underwater_light=volume*(1.-absorption)*(1.-fresnel*clarity)*(1.-whitecaps)*.572;
	EMISSION = max(vec3(0.),body*(1.-whitecaps)-underwater_light);
	ALBEDO = vec3(.72,.8,.74)*whitecaps+.004;
	EMISSION += vec3(.128,.143,.156)*whitecaps*(1.-.943*night);
	ROUGHNESS=mix(sqrt(.5*(alpha.x+alpha.y)),.84,whitecaps);
}

// Anisotropic GGX with correlated Smith masking. Work in the ripple
// frame for the half-vector and for visibility at grazing angles.
float glint(vec3 n,vec3 v,vec3 l,float nl,float nv,vec2 variance){
	vec3 h=normalize(l+v);
	vec3 across=cross(n,wind_tangent);
	vec2 slope=vec2(dot(h,wind_tangent),dot(h,across));
	float nh=max(dot(n,h),0.);
	float spread=dot(slope*slope,1./variance)+nh*nh;
	float density=1./(PI*sqrt(variance.x*variance.y)*spread*spread);
	vec2 sv=vec2(dot(v,wind_tangent),dot(v,across));
	vec2 sl=vec2(dot(l,wind_tangent),dot(l,across));
	float masking=nl*sqrt(nv*nv+dot(variance,sv*sv))+nv*sqrt(nl*nl+dot(variance,sl*sl));
	float visibility=.5/max(masking,.0001);
	return water_fresnel(clamp(dot(v,h),0.,1.))*density*visibility*nl;
}

void light(){
	float nl = max(dot(NORMAL,LIGHT),0.);
	DIFFUSE_LIGHT += ALBEDO*LIGHT_COLOR*ATTENUATION*nl/PI;
	if(LIGHT_IS_DIRECTIONAL){
		DIFFUSE_LIGHT += underwater_light*ATTENUATION*mix(.776,1.,nl);
	}
	float nv=dot(NORMAL,VIEW);
	if(nl>.0 && nv>.0 && ATTENUATION>.0){
		// Broaden the finite lamps along the quay and at the bow.
		vec2 variance=slope_variance;
		if(!LIGHT_IS_DIRECTIONAL)variance+=vec2(.012);
		float spec=glint(NORMAL,VIEW,LIGHT,nl,nv,variance);
		SPECULAR_LIGHT+=LIGHT_COLOR*ATTENUATION*spec*(1.-whitecaps);
	}
}
