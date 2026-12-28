shader_type canvas_item;
render_mode unshaded;
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float magnification = 1.;
uniform bool coastal = false;
void fragment(){
    vec2 q=(SCREEN_UV-.5)*vec2(SCREEN_PIXEL_SIZE.y/SCREEN_PIXEL_SIZE.x,1.)/.471;
    float radius=length(q);
    vec3 result=vec3(.009,.012,.013);
    if(radius<1.016){
        float r2=radius*radius;
        vec2 dir=SCREEN_UV-.5;
        vec2 p=.5+dir*(.987+.013*r2);
        vec2 split=dir*.0046*r2*r2;
        vec3 image=vec3(texture(scene,p+split).r,texture(scene,p).g,texture(scene,p-split).b);
        // Slightly stronger mid-tone separation at long focal lengths.
        // Local contrast is bounded at bright edges and in deep shade.
        float power=smoothstep(4.,16.,magnification);
        vec3 field=textureLod(scene,p,4.8).rgb;
        float mid=smoothstep(.17,.381,field.g)*(1.-smoothstep(.66,.89,field.g));
        vec3 detail=clamp(image-field,vec3(-.067),vec3(.067));
        image+=power*mid*(detail*1.784+(image-.561)*.482);
        vec3 tint=coastal ? vec3(.977,1.023,1.012) : vec3(1.021,1.008,.951);
        result=image*tint*(1.-.451*smoothstep(.57,1.,radius));
        result+=vec3(.019,.046,.047)*smoothstep(.566,.999,radius);
        result*=1.-smoothstep(.962,1.006,radius);
        result+=vec3(.34,.24,.106)*(1.-smoothstep(.001,.004,abs(radius-1.004)))*clamp(.58+.417*q.x,.1,1.);
    } else {
        result+=vec3(.064,.051,.039)*exp(-28.*(radius-1.0));
    }
    COLOR=vec4(result,1.);
}
