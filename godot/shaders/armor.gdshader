shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"
#include "res://shaders/rain_beads.gdshaderinc"

uniform vec3 base : source_color;
uniform float metal;
uniform float glow;
uniform bool enamel;
uniform bool glass;
uniform bool optic = false;
uniform bool woven = false;
uniform sampler2D weave : filter_linear_mipmap_anisotropic,repeat_enable;
uniform bool weathered = false;
uniform bool gunmetal = false;
uniform int pattern = 0;
uniform float sample_scale = 1.;
uniform vec3 undercoat : source_color;
uniform vec3 highlight : source_color;
uniform sampler2D wash : source_color,filter_linear_mipmap_anisotropic,repeat_enable;
instance uniform float raised = 0.;
uniform float wetness = 0.;
uniform float road_dirt = 0.;
uniform sampler2D grit : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D pits : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dust : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 local;
varying vec3 surface;

void vertex(){
	local = VERTEX;
	surface = NORMAL;
}

// Apply a continuous stencil in the coordinates of each rigid assembly.
// Edges, chips, wet streaks and ground dirt sit above this layer.
float lattice(vec3 p){
	p=fract(p*vec3(.157,.179,.131));
	p+=dot(p,p.yzx+19.318);
	return fract((p.x+p.z)*p.y);
}
float marbling(vec3 p){
	vec3 b=floor(p), t=fract(p);
	t=t*t*(3.-2.*t);
	vec2 a=vec2(lattice(b),lattice(b+vec3(0,0,1)));
	vec2 c=vec2(lattice(b+vec3(1,0,0)),lattice(b+vec3(1,0,1)));
	vec2 d=vec2(lattice(b+vec3(0,1,0)),lattice(b+vec3(0,1,1)));
	vec2 e=vec2(lattice(b+vec3(1,1,0)),lattice(b+vec3(1,1,1)));
	vec2 f=mix(mix(a,c,t.x),mix(d,e,t.x),t.y);
	return mix(f.x,f.y,t.z);
}
vec3 enamel_coat(vec3 p,float wear,float scratch){
	if(pattern==0)return base;
	p+=vec3(7.13,2.47,4.85);
	float coarse=marbling(p*1.083);
	float middle=marbling(p*3.793);
	float u=p.x*.721+p.z*.634+p.y*.954;
	float v=.477*p.x-.465*p.z+p.y*.731;
	float brush=.083*(wear-.733)+.047*(scratch-.644);
	if(pattern==4){
		float scour=marbling(vec3(u*5.,v*.886,p.z*4.21));
		float snow=coarse*.44+middle*.21+scour*.35+brush;
		return mix(mix(highlight,undercoat,smoothstep(.274,.389,snow)),base,smoothstep(.362,.527,snow));
	}
	float field;
	if(pattern==1){
		field=.63*coarse+.29*middle+.08*marbling(p*8.986)+brush;
	}else if(pattern==2){
		field=.5+.22*sin(u*3.22-v*2.251+4.287*coarse+middle)+.16*(middle-.5)+brush;
	}else{
		field=.5+.233*clamp(3.*(fract(u*.379+step(.56,fract(v*.826))*.34)-.5),-1.,1.)+brush;
	}
	float edge=min(.065,.008+.523*fwidth(field));
	vec3 finish=mix(undercoat,base,smoothstep(.349-edge,.349+edge,field));
	return mix(finish,highlight,smoothstep(.638-edge,.638+edge,field));
}

void fragment(){
	vec3 w = pow(abs(surface), vec3(5.));
	w /= max(dot(w,vec3(1.)),.001);
	vec3 p = local * .865;
	float grit_size = dot(w,vec3(texture(grit,p.zy).r,texture(grit,p.xz).r,texture(grit,p.xy).r));
	vec2 uv = p.xy + p.z*vec2(.873,.653);
	vec3 dirt = texture(dust,uv*1.16).rgb;
	vec3 mineral = texture(pits,uv*.687).rgb;
	float streak = texture(grit,vec2(2.12*(p.x+p.z),p.y*.32)).r;
	float cavity = 1.-COLOR.g;
	float edge = smoothstep(.45,.97,COLOR.r);
	float scratch = texture(grit,uv*3.79).r;
	float chip = smoothstep(.83,.983,scratch*.341+grit_size*.5+edge*.178);
	float rubbed = chip * edge;
	float sludge = clamp(.084+.335*cavity+(.32+.29*scratch)*(1.-smoothstep(.15,1.35,local.y+raised)),0.,.9);
	// Rust follows joints and vertical wash marks, polished steel breaks through
	// the edges of the enamel. Both coordinates travel with each moving part.
	vec3 paint = enamel_coat(local*sample_scale,grit_size,scratch)*(.643+.37*grit_size+.28*streak+.142*scratch);
	paint *= 1.-.15*smoothstep(.64,.83,streak);
	if(enamel){
		float rust = smoothstep(.827,.984,cavity*.27+grit_size*.4+streak*.41+scratch*.173);
		paint = mix(paint,mineral*.86,clamp(.055+.786*rust+.425*chip,.0,1.));
		paint = mix(paint,vec3(.318,.303,.257),rubbed*.652);
	}
	float runout=0.;
	float flecks=0.;
	if(enamel && !weathered){
		// Water runs down the cheeks and pools on horizontal armour.
		vec2 panel=vec2(local.x+.736*local.z,-local.y+abs(surface.y)*.783*local.z);
		vec2 offset=.039*vec2(grit_size-.756,scratch-.816);
		float mark=texture(wash,panel*vec2(.604,.367)+offset).r;
		float grain=texture(wash,panel*vec2(3.87,2.09)).g;
		float residue=texture(wash,panel.yx*vec2(1.421,1.189)+.327).r;
		runout=(1.-smoothstep(.022,.139,mark))*(.427+.516*grit_size);
		runout*=mix(1.,.42+.47*(1.-smoothstep(.026,.145,residue)),abs(surface.y));
		flecks=smoothstep(.588,.818,cavity*.282+.272*edge+.327*runout+.382*scratch+.256*grain);
		paint*=clamp(.871+.946*mark+.31*grain-.156*runout,.472,1.182);
		paint=mix(paint,mineral*vec3(.687,.596,.533),.73*flecks+.22*runout);
		paint=mix(paint,vec3(.251,.238,.204),rubbed*.52);
	}
	float thread=.0;
	if(woven){
		vec3 an=abs(surface);
		vec2 cloth=an.x>max(an.y,an.z)?local.zy:(an.y>an.z?local.xz:local.xy);
		thread=texture(weave,cloth*1.923).r-.537;
		paint=base*clamp(1.+thread*1.382-.384*cavity+.071*edge,.45,1.391);
	}
	if(weathered){
		vec2 panel = vec2(local.x+local.z*.871,-local.y+.242*local.z*abs(surface.y))*vec2(.386,.306);
		float drips=texture(wash,panel).r;
		float pores=texture(wash,panel*3.627+.36).g;
		float damage=smoothstep(.113,.237,.82*(.19-drips)+.653*(.78-grit_size)+.16*edge+.28*cavity);
		paint=mix(paint,mineral*(.391+grit_size*.432),damage*(enamel?.873:.433));
		paint*=clamp(.589+drips*1.776+.27*scratch-.366*edge+.877*pores,.344,1.217);
		sludge=clamp(sludge+.21*(1.-smoothstep(.047,.187,drips)),0.,.89);
	}
	if(gunmetal){
		// Blued steel. Only freshly rubbed edges catch the bare alloy.
		float burnish=smoothstep(.457,.854,.56*scratch+.44*grit_size);
		paint=mix(paint,vec3(.238,.254,.264),edge*burnish*.51);
		paint=mix(paint,mineral*.39,chip*mix(.39,.063,edge));
		sludge*=.28;
	}
	float ao = mix(.208,1.,COLOR.g);
	float rain = wetness*clamp(.54+.46*surface.y+.21*grit_size,.0,1.);
	vec3 coated = mix(paint,dirt*.664,sludge*(.59+.286*scratch));
	float settled=road_dirt*clamp(.88-.271*(local.y+raised)+.193*surface.y+.219*cavity,.18,.93);
	float deposits=settled*smoothstep(.268,.84,grit_size*.48+scratch*.29+streak*.31+settled*.294);
	coated=mix(coated,(vec3(.361,.225,.114)+dirt*.44)*(.571+.61*scratch),deposits*.863);
	ALBEDO = (glass ? base : coated*(1.-.414*rain))*ao;
	AO = COLOR.g;
	ROUGHNESS = glass ? .151 : clamp(.47+.236*grit_size+.15*scratch+.23*sludge-.418*metal-.193*rubbed+.14*deposits-.54*rain,.157,.957);
	METALLIC = glass ? .19 : mix(metal,.7,rubbed)*(1.-sludge*.8)*(1.-.79*deposits);
	vec2 beads=rain_beads(local,surface,rain,TIME);
	if(enamel && !weathered){
		ROUGHNESS=clamp(ROUGHNESS-.189+.246*flecks+.087*runout,.115,.926);
		CLEARCOAT=.246*(1.-flecks)*(1.-.69*sludge)+.435*rain;
		CLEARCOAT_ROUGHNESS=.277-.149*rain;
	}
	if(optic){
		float fresnel=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.);
		float film=.5+.5*sin(7.11*dot(NORMAL,VIEW)+2.76*surface.x);
		vec3 pigment=mix(vec3(.013,.039,.052),vec3(.097,.126,.128),film);
		pigment=mix(pigment,vec3(.188,.255,.297),fresnel);
		ALBEDO=mix(pigment,dirt,.207*deposits);
		ROUGHNESS=.082+.072*grit_size+.081*deposits;
		METALLIC=.693;
		CLEARCOAT=.84;
		CLEARCOAT_ROUGHNESS=.078;
	}
	ROUGHNESS=mix(ROUGHNESS,.089,beads.x);
	float bump = .282*grit_size+.11*scratch+dot(dirt,vec3(sludge*.78))-.156*chip;
	bump+=thread*.17-.053*flecks;
	vec3 dp1=dFdx(VERTEX),dp2=dFdy(VERTEX);
	vec3 r1=cross(dp2,NORMAL),r2=cross(NORMAL,dp1);
	float d=dot(dp1,r1);
	float relief=(glass?0.:.0021)*bump+beads.y*.0043;
	vec3 slope=sign(d)*(dFdx(relief)*r1+dFdy(relief)*r2);
	NORMAL=normalize(max(.000000001,abs(d))*NORMAL-slope);
	EMISSION = base * glow + ALBEDO * .023;
	RADIANCE = local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
}
