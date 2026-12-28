shader_type spatial;
render_mode unshaded, cull_back;
uniform sampler2D film : source_color, filter_linear, repeat_disable;
uniform float frame=-1.;
uniform float lamp=0.;

float jitter(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
void fragment() {
    vec2 gate = UV-.5;
    float wear=jitter(floor(UV*vec2(1840.,970.)));
    vec3 base=vec3(.124,.104,.078)*(.95+wear*.103-.26*dot(gate,gate));
    float wobble=jitter(vec2(floor(frame),61.));
    vec2 weave=vec2(wobble-.5,jitter(vec2(frame,8.))-.5)*.0029;
    vec3 rgb=texture(film,UV+weave).rgb;
    float y=dot(rgb,vec3(.27,.626,.104));
    rgb=mix(vec3(y),rgb,.496)*vec3(1.087,.934,.731)+vec3(.026,.016,.024);
    rgb=pow(max(rgb-0.029, vec3(.0017)),vec3(1.13));
    float grain=jitter(floor(UV*vec2(649.,369.))+frame);
    float nick=jitter(floor(UV*vec2(367.,213.))+frame);
    rgb+=(grain-.5)*.075+step(.99962,nick)*.624;
    float scratch=.316+.008*sin(.052*frame)+.001*cos(6.*UV.y+.139*frame);
    rgb+=.095*(1.-smoothstep(.00036,.00134,abs(UV.x-scratch)))*step(.599,wobble);
    float vignette=clamp(1.134-dot(gate,gate)*1.237,.414,1.);
    ALBEDO=mix(base,rgb*vignette*(1.069+.098*wobble),lamp);
}
