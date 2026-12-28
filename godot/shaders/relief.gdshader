shader_type spatial;

// The surveyor's model shares the world mesh and paper atlas. Exaggerate
// elevation while keeping sea level flat and bury the edges under the rim.
uniform sampler2D chart : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform float sea;
uniform float span;
uniform float height_scale;
varying vec3 pos;

void vertex(){
	pos=VERTEX;
	float lip=1.-smoothstep(.476,.5,max(abs(pos.x),abs(pos.z))/span);
	VERTEX.y=height_scale*max(0.,pos.y-sea)*lip;
	NORMAL=normalize(mix(vec3(0.,1.,0.),NORMAL*vec3(height_scale,1.,height_scale),lip*step(sea,pos.y)));
}
void fragment(){
	vec2 uv=pos.xz/span+.5;
	float wet=1.-smoothstep(sea-.13,sea+.19,pos.y);
	float pith=texture(grain,uv*7.41).r;
	vec3 tint=texture(chart,uv).rgb*(.83+.37*pith);
	float band=1.-smoothstep(.02,.059,abs(fract(pos.y*.2+.5)-.5));
	tint*=1.-.23*band*(1.-wet);
	tint=mix(tint,vec3(.087,.241,.228),wet*.46);
	float route=1.-smoothstep(1.33,2.58,UV2.x);
	// Thin inked grid every 80 metres, not a floating planar overlay.
	vec2 cell=abs(fract(uv*8.+.5)-.5)*80.;
	float line=1.-smoothstep(.19,.74,min(cell.x,cell.y));
	vec3 colour=mix(tint,vec3(.116,.043,.018),route*.84);
	ALBEDO=colour*(1.-.25*line);
	EMISSION=colour*.244;
	ROUGHNESS=mix(.81,.36,wet);
	METALLIC=.13+.261*wet;
}
