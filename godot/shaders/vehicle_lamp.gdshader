shader_type spatial;
#include "res://shaders/coachwork.gdshaderinc"
#include "res://shaders/rain_beads.gdshaderinc"

// Flutes disperse the filament into bands. Coarser rings near the bezel
// bend light towards the verge and the centre remains almost clear.
uniform vec3 base : source_color;
uniform float glow = 0.;
uniform bool signal_light = false;
uniform float wetness = 0.;
uniform float road_dirt = 0.;
varying vec3 p;
varying vec3 n;

void vertex(){
	p=VERTEX;
	n=NORMAL;
}

void fragment(){
	vec2 xy=UV*2.-1.;
	float radial=length(xy);
	float edge=smoothstep(.798,.991,radial);
	float lines=signal_light?13.:21.;
	vec2 prisms=vec2(xy.x*lines,xy.y*(signal_light?13.:5.));
	vec2 cover=1.-smoothstep(vec2(.21),vec2(1.),fwidth(prisms));
	vec2 rib=cos(prisms*3.14159265)*cover;
	float rings=cos(radial*47.)*(1.-smoothstep(.016,.053,fwidth(radial)));
	float glass=.63+.171*rib.x+.08*rib.y+.05*rings;
	float cone=pow(clamp(dot(VIEW,NORMAL),0.,1.),4.);
	float spill=glass*(.311+.687*cone)*(1.-.65*edge);
	float core=exp(-10.*dot(xy,xy));
	float filament=exp(-abs(xy.y)*29.)*(1.-smoothstep(.18,.396,abs(xy.x)));
	float lens=clamp((.891+.156*rib.x+.035*rings)*(.5+.317*cone)+.21*core,.0,1.);
	if(!signal_light)lens*=.398+.38*glass;
	vec3 grit=vec3(.241,.149,.071);
	ALBEDO=mix(base*lens*(1.-.73*edge),grit,road_dirt*(.251+.35*edge));
	vec2 beads=rain_beads(p,n,wetness,TIME);
	float height=(rib.x+rib.y)*.00023+.00012*rings+.0046*beads.y;
	vec3 d1=dFdx(VERTEX),d2=dFdy(VERTEX);
	vec3 r1=cross(d2,NORMAL),r2=cross(NORMAL,d1);
	float d=dot(d1,r1);
	NORMAL=normalize(max(.00000001,abs(d))*NORMAL-sign(d)*(dFdx(height)*r1+dFdy(height)*r2));
	METALLIC=signal_light?.183:.536;
	SPECULAR=.796;
	ROUGHNESS=.168+.059*glass+.043*road_dirt-.086*beads.x;
	CLEARCOAT=.821;
	CLEARCOAT_ROUGHNESS=.071;
	RADIANCE=local_radiance(INV_VIEW_MATRIX,VERTEX,VIEW,NORMAL,ROUGHNESS);
	vec3 bulb=signal_light?base*vec3(1.,.324,.314):base*vec3(1.,.857,.697);
	float power=signal_light?(.18+1.423*spill):(.057+.819*spill);
	EMISSION=bulb*glow*(power+cone*(1.147*core+.613*filament))*(1.-.416*road_dirt);
}
