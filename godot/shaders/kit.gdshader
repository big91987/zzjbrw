shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"
#include "res://shaders/rain_beads.gdshaderinc"

// Calibrated in metres so the grain matches on the pack, glove and receiver.
uniform vec3 base : source_color;
uniform float metal = .0;
uniform float polish = .46;
uniform float light = .0;
uniform bool leather = false;
uniform bool bluing = false;
uniform sampler2D hide_relief : hint_normal,filter_linear_mipmap_anisotropic,repeat_enable;
uniform sampler2D hide_gloss : filter_linear_mipmap_anisotropic,repeat_enable;
uniform bool walnut = false;
uniform bool checkering = false;
uniform float enamel = 0.;
uniform float wetness = 0.;
uniform float road_dirt = 0.;
uniform sampler2D scuffs : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fibers : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX;
	n = NORMAL;
}

void fragment() {
	vec3 w = pow(abs(n),vec3(4.));
	w /= max(.001, dot(w,vec3(1.)));
	vec3 q = p*2.57;
	float brushed = dot(w,vec3(texture(scuffs,q.yz).r,texture(scuffs,q.zx).r,texture(scuffs,q.xy).r));
	vec2 uv = p.xy * 4.27 + p.z * vec2(.73,4.13);
	if(walnut){
		bool grip=p.z<.083 && p.z>-.052;
		vec2 strand=grip?vec2(p.z+.253*p.y+p.x*.393,p.y):vec2(p.y+.328*p.x,p.z);
		uv=strand*vec2(2.353,1.374);
		uv.x+=.013*sin(15.7*uv.y+.763*cos(uv.x*14.417))+.007*brushed;
	}
	float grain = texture(fibers,uv).r;
	float grooves=0.;
	if(checkering){
		vec2 d=vec2(p.y+p.z,p.y-p.z)*281.;
		vec2 ridge=1.-abs(fract(d)*2.-1.);
		grooves=min(ridge.x,ridge.y)*(1.-smoothstep(.11,.84,length(fwidth(d))));
	}
	float dusty = smoothstep(.765,.918,brushed);
	float ao = mix(.371,1.,COLOR.g);
	float rubbed = COLOR.r * smoothstep(.692,.883,brushed) * (.026+.097*metal);
	vec3 albedo = base*(.613 + brushed*.423 + grain*.375);
	float pore=0.;
	float patina=0.;
	if(leather){
		vec3 an=abs(n);
		vec2 skin=an.x>max(an.y,an.z)?p.zy:(an.y>an.z?p.xz:p.xy);
		skin=skin*1.683+p.yz*vec2(.137,.171);
		vec3 hide=texture(fibers,skin).rgb;
		float gloss=texture(hide_gloss,skin).r;
		patina=clamp((gloss-.49)*1.49,-.196,.258);
		pore=(texture(hide_relief,skin).r-.5)*.212+(gloss-.491)*.467;
		float fold=smoothstep(.767,.91,brushed)*(.32+.68*COLOR.r);
		float polish_mark=smoothstep(.293,.476,hide.r);
		albedo=base*clamp(.644+(hide.r-.24)*2.81+polish_mark*.276,.431,1.681);
		albedo=mix(albedo,base*vec3(1.821,2.062,2.403),fold*.485);
	}
	if(walnut){
		float figure=clamp(.94+(grain-.457)*4.321,.293,2.161);
		albedo=base*vec3(figure,pow(figure,1.2),pow(figure,1.53))*(1.-.72*grooves);
	}
	if(metal>.65){
		float score=texture(scuffs,p.zy*vec2(.369,11.617)+p.x*vec2(.57,3.619)).r;
		float blue=texture(scuffs,p.xy*1.434+p.z*vec2(2.911,.217)).r;
		albedo*=mix(vec3(.463,.542,.639),vec3(.966,.927,.856),.5*brushed+.5*blue);
		rubbed*=.29+.712*smoothstep(.721,.887,score);
		brushed=mix(brushed,score,.361);
		// Heat tint changes from straw to blue at the hot exhaust port.
		if(bluing){
			float heat=smoothstep(.257,.525,p.y+.061*(blue-.736)+.012*sin(p.z*69.));
			vec3 oxide=mix(vec3(1.),vec3(.94,.618,.287),smoothstep(.01,.43,heat));
			oxide=mix(oxide,vec3(.423,.369,.64),smoothstep(.39,.716,heat));
			oxide=mix(oxide,vec3(.27,.461,.613),smoothstep(.722,.93,heat));
			albedo*=oxide;
		}
	}
	albedo = mix(albedo,vec3(.418,.418,.368),rubbed);
	float rain=wetness*clamp(.681+.449*n.y+.17*grain,.04,1.);
	vec2 beads=rain_beads(p,n,rain,TIME);
	if(leather) beads*=.32;
	float film=road_dirt*smoothstep(.37,.89,brushed*.64+grain*.46+road_dirt*.166)*(.59+.22*n.y);
	albedo=mix(albedo,vec3(.361,.225,.114)*(.51+grain),film);
	ALBEDO = mix(albedo,vec3(.362,.308,.211),dusty*(.071+.094*metal))*ao*(1.-.241*rain);
	AO = COLOR.g;
	float rough=polish+brushed*.2+grain*.16-.163-.19*rubbed-.237*rain+.13*film+patina;
	ROUGHNESS=mix(clamp(rough,.093,.98),.067,beads.x);
	METALLIC = max(0.,metal-.37*dusty-.48*film);
	CLEARCOAT = clamp(enamel+.38*rain,0.,1.)*(1.-dusty*.48);
	CLEARCOAT_ROUGHNESS = .113+brushed*.073-.104*rain;
	float fabric = .047*(1.-metal);
	float bump = brushed*(metal>.65?.048:.103)+grain*fabric-.242*grooves+pore+beads.y*4.37;
	vec3 dp1 = dFdx(VERTEX);
	vec3 dp2 = dFdy(VERTEX);
	vec3 r1 = cross(dp2,NORMAL);
	vec3 r2 = cross(NORMAL,dp1);
	float d = dot(dp1,r1);
	vec3 slope = sign(d)*(dFdx(bump)*r1+dFdy(bump)*r2);
	NORMAL = normalize(max(.000000001,abs(d))*NORMAL - .00089*slope);
	EMISSION = base * light + albedo * vec3(.044,.049,.054)*ao;
	RADIANCE = local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
}
