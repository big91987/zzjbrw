shader_type canvas_item;
render_mode unshaded;

uniform sampler2D buildings : filter_linear_mipmap, repeat_disable;
uniform sampler2D elevation : filter_linear, repeat_disable;
uniform float sea;

void fragment(){
    vec3 base = texture(TEXTURE,UV).rgb;
    vec2 n = vec2(textureSize(elevation,0));
    vec2 p = (UV*(n-1.)+.5)/n;
    float h = texture(elevation,p).r;
    vec2 slope = vec2(dFdx(h),dFdy(h));
    float step_size = max(.012,length(slope));
    float contour = abs(fract(h/2.5+.5)-.5)*2.5/step_size;
    float heavy = abs(fract(h*.1+.5)-.5)*10./step_size;
    float coast = abs(h-sea)/step_size;
    float profile = 1.-smoothstep(.1,.962,contour);
    float bold = 1.-smoothstep(.2,1.126,heavy);
    vec3 ink = mix(base,vec3(.187,.215,.151),.178*profile+.116*bold);
    if(h<sea) ink=mix(base,vec3(.36,.562,.563),.174+.295*profile);
    ink = mix(vec3(.129,.265,.271),ink,smoothstep(.41,1.492,coast));
    // Section of the buildings at chest height, beneath road lettering.
    float strokes = texture(buildings,UV).r;
    COLOR = vec4(mix(ink,vec3(.117,.125,.092),min(1.,strokes*1.24)),1.);
}
