shader_type spatial;
render_mode unshaded, shadows_disabled;

// Ray-cast the actual dune profile behind distant panels. The largest near
// reflection uses an asymmetric camera, including the observer and vehicles.
uniform sampler2D bed_height : filter_linear,repeat_disable;
uniform float terrain_size;
uniform sampler2D sand : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D panorama : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D sunset : source_color,filter_linear_mipmap,repeat_enable;
uniform sampler2D grime : filter_linear_mipmap,repeat_enable;
uniform sampler2D mirror : filter_linear,repeat_disable;
uniform float weight=0.;
uniform vec3 to_sun;
uniform float cloud;
uniform float night;
uniform float dusk;
varying vec2 p;
varying vec3 at;
varying vec2 seed;

void vertex() {
	p=VERTEX.xy;
	at=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	seed=fract(MODEL_MATRIX[3].xz*.361);
}

float ground(vec2 q) {
	float side=float(textureSize(bed_height,0).x);
	return textureLod(bed_height,.5+q*((side-1.)/(side*terrain_size)),0.).r;
}

vec3 environment_at(vec3 ray, float tarnish) {
	if(ray.y<.47){
		float dist=.32;
		float last=.0;
		for(int i=0;i<13;i++){
			vec3 hit=at+ray*dist;
			if(max(abs(hit.x),abs(hit.z))>terrain_size*.5)break;
			if(hit.y<ground(hit.xz)){
				for(int j=0;j<4;j++){
					float t=(last+dist)*.5;
					hit=at+ray*t;
					if(hit.y<ground(hit.xz))dist=t;
					else last=t;
				}
				vec2 q=at.xz+ray.xz*dist;
				vec2 dx=vec2(1.,0.);
				vec3 n=normalize(vec3(ground(q-dx)-ground(q+dx),2.,ground(q-dx.yx)-ground(q+dx.yx)));
				vec3 soil=textureLod(sand,q*.164,clamp(log2(max(1.,dist)),1.,6.)+tarnish).rgb;
				return mix(soil*(.18+.63*max(.0,dot(n,to_sun))),vec3(.41,.331,.267),smoothstep(8.,176.,dist));
			}
			last=dist;
			dist=dist*1.476+.493;
		}
	}
	float az=atan(ray.x,ray.z)-atan(to_sun.x,to_sun.z);
	float pitch=asin(clamp(to_sun.y,-1.,1.))/PI;
	float altitude=asin(clamp(ray.y,-1.,1.))/PI;
	float bend=smoothstep(0.,max(.03,to_sun.y*.84),ray.y);
	vec2 sky_uv=vec2(.59961+az/TAU,clamp(.5-altitude-(.21094-pitch)*bend,.004,.992));
	vec3 sky=textureLod(panorama,sky_uv,1.56+tarnish*2.).rgb;
	if(dusk>.001){
		vec2 gold_uv=vec2(.60449+az/TAU,clamp(.5-altitude-(.01172-pitch)*bend,.004,.992));
		sky=mix(sky,textureLod(sunset,gold_uv,1.72+tarnish*2.).rgb*.218,dusk);
	}
	return mix(vec3(.127,.102,.078),min(sky,vec3(3.1)),smoothstep(-.092,.131,ray.y));
}

void fragment() {
	vec2 uv=vec2(.5)-p/vec2(5.372,3.228);
	vec2 cell=fract((p/vec2(1.324,1.037))+vec2(0.,.5));
	vec2 b=min(cell,1.-cell);
	float dust=texture(grime,p*vec2(.394,.221)+seed).r;
	float film=texture(grime,p*vec2(.772,.091)-seed).r;
	float streak=texture(grime,p*vec2(4.369,.302)+seed).r;
	float rim=min(b.x,b.y);
	float tarnish=smoothstep(.668,.872,dust*.51+film*.33+streak*.16+.063*uv.y);
	float decay=1.-smoothstep(.032,.084,rim+.096*(film-.77)+.081*(streak-.811));
	vec3 ray=normalize(mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL));
	vec2 wave=vec2(streak-.75,film-.77);
	ray.xy+=wave*.021;
	vec3 reflected=environment_at(ray,tarnish)*(1.-cloud*.569)*(1.-night*.97);
	if(weight>.001){
		vec3 local=texture(mirror,uv+wave*.009).rgb;
		reflected=mix(reflected,local,weight);
	}
	float glint=pow(max(.0,dot(normalize(ray),to_sun)),743.);
	reflected+=glint*vec3(4.73,3.482,2.18)*(1.-cloud)*(1.-night);
	vec3 oxide=mix(vec3(.061,.034,.023),vec3(.259,.184,.105),streak);
	vec3 patina=mix(vec3(.24,.174,.113),oxide,decay)*(1.-.893*night);
	ALBEDO=mix(reflected*vec3(.801,.864,.871),patina,clamp(decay*.931+.34*tarnish+.057,.0,1.));
}
