#include "res://shaders/reflection.gdshaderinc"
uniform sampler2D granite : source_color,filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wall : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mist_color : source_color;
uniform vec3 to_sun;
uniform vec3 sun_color : source_color;
uniform float haze;
uniform float night;
uniform float clouds;
varying vec3 p;
varying vec3 n;
void vertex(){
	p = VERTEX;
	n = NORMAL;
}
void fragment(){
	if(p.y<.77 && water_reflection(CAMERA_VISIBLE_LAYERS) && !IN_SHADOW_PASS) discard;
	vec3 dir = normalize(p-CAMERA_POSITION_WORLD);
	vec3 normal = normalize(n);
	vec3 a = abs(normal);
	vec3 tex = (texture(granite,p.zy*.011).rgb * a.x+texture(granite,p.xz*.016).rgb * a.y+
				texture(granite,p.xy*.009).rgb * a.z)/max(.05,a.x+a.y+a.z);
	float rock = dot(tex,vec3(.29,.62,.09));
	float rake = dot(p.xz,vec2(.012,.019));
	float bands = sin(p.y*.35+rake+rock*4.)*.041+sin(.08*p.y+rock*6.)*.102;
	float warmth = smoothstep(-420.,160.,p.z+.26*p.x);
	vec3 cliff = texture(wall,vec2(.018*p.x+.022*p.z,.016*p.y)).rgb;
	float cut = smoothstep(.057,.372,cliff.g);
	float ledge = 1.-smoothstep(.362,.87,a.y);
	float light = clamp(dot(normal,to_sun)+.212*ledge*(cut-.5),0.,1.);
	vec3 stone = mix(vec3(.111,.118,.126),vec3(.371,.192,.102),warmth)*(0.39+rock*1.83+bands);
	stone *= 1.+ledge*(cut-.5)*.857;
	// Fine debris catches on benches of the northern divide. Leave the
	// steep dark ribs exposed even above the snowline.
	float alpine = 1.-smoothstep(-921.,-436.,p.z+.051*p.x);
	float drift = p.y + 96.*(a.y-.676) + 76.*(cut-.41) + 89.*(rock-.258) - 19.*normal.x;
	float snow = alpine*smoothstep(209.,272.,drift)*smoothstep(.161,.632,a.y+.31*rock);
	stone = mix(stone,vec3(.781,.839,.906)*(.641+.704*rock),snow);
	// The wooded foothills are separated from the barren cirques by scree.
	float belt = (1.-smoothstep(71.,141.,p.y+rock*27.))*(1.-warmth);
	stone = mix(stone,vec3(.035,.076,.050)*(.545+2.351*rock+cut*.096),belt*smoothstep(.451,.921,a.y)*.797);
	vec3 face = stone*(vec3(.31,.367,.456) + light*sun_color*1.47);
	float d = length(p-CAMERA_POSITION_WORLD);
#ifdef CLEAR_SUMMITS
	// Above the inversion the crest should retain some relief. Otherwise
	// dense weather turns the whole mountain into a flat luminous cutout.
	float stratum=exp(-max(p.y,0.)*.0115);
	float mist = 1.-exp(-d*haze*(.298+.751*stratum));
	mist=min(mist,1.-.153*clouds*(1.-stratum));
	face*=mix(vec3(1.),vec3(.044,.078,.13),night);
	float ambient=.536-.134*clouds+.061*clouds*stratum;
	vec3 air = mist_color*(ambient+.14*(1.-clouds)*pow(max(0.,dot(dir,to_sun)),4.));
	air*=mix(vec3(.863,.959,1.091),vec3(1.),max(warmth,night));
	ALBEDO = mix(face,air,mist);
#else
	// The same atmosphere used by the foreground also covers these ridges.
	// Add the low valley inversion locally, before the scene fog is applied.
	float stratum=exp(-max(p.y,0.)*.0126);
	float mist=1.-exp(-d*haze*(.041+.218*stratum));
	face*=mix(vec3(1.),vec3(.044,.078,.13),night);
	vec3 air=mist_color*(.472+.071*stratum+.165*(1.-clouds)*pow(max(0.,dot(dir,to_sun)),4.));
	ALBEDO=mix(face,air,mist);
#endif
}
