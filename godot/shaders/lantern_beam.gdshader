shader_type spatial;
render_mode unshaded, blend_add, cull_front, depth_test_disabled, depth_draw_never;

// The cone faces -Z. Integrate a smooth elliptical section between the first
// and last intersection of the viewing ray, clipped at the actual opaque bed.
uniform sampler2D depth_buffer : hint_depth_texture,filter_nearest,repeat_disable;
uniform float strength=.55;
uniform sampler2D haze : filter_linear_mipmap,repeat_enable;
varying vec3 eye;
varying vec3 local;
uniform float extent=143.;
uniform float spread=.063;
uniform float core=.591;

void vertex(){
    eye=(inverse(MODEL_MATRIX)*vec4(CAMERA_POSITION_WORLD,1.)).xyz;
    local=VERTEX;
    local.z-=extent*.5;
    eye.z-=extent*.5;
}
void fragment(){
    vec3 d=normalize(local-eye);
    float z=textureLod(depth_buffer,SCREEN_UV,0.).r;
    vec4 end=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,z,1.);
    float near_side=0.;
    float far_side=min(length(end.xyz)/max(.0001,end.w),length(local-eye));
    float iz=sign(d.z)/max(abs(d.z),.00001);
    float front=(-.713-eye.z)*iz;
    float back=(-extent-eye.z)*iz;
    near_side=max(near_side,min(front,back));
    far_side=min(far_side,max(front,back));
    float radius=core-eye.z*spread;
    float slope=-d.z*spread;
    float a=dot(d.xy,d.xy)-slope*slope;
    float b=dot(d.xy,eye.xy)-radius*slope;
    float c=dot(eye.xy,eye.xy)-radius*radius;
    float disc=b*b-a*c;
    if (disc<=0. || far_side<=near_side)discard;
    float root=sqrt(disc);
    if(abs(a)>.000001) {
        float u=(-b-root)/a;
        float v=(-b+root)/a;
        if(a>0.){
            near_side=max(near_side,u);
            far_side=min(far_side,v);
        } else if(d.z<0.) {
            near_side=max(near_side,u);
        } else {
            far_side=min(far_side,v);
        }
    }
    if(far_side<=near_side)discard;
    float optical=.0;
    for(int i=0;i<5;++i) {
        vec3 p=eye+d*mix(near_side,far_side,(float(i)+.5)*.2);
        float r=core-spread*p.z;
        float density=1.-smoothstep(.0,1.,dot(p.xy,p.xy)/(r*r));
        vec3 at=(MODEL_MATRIX * vec4(p+vec3(0.,0.,extent*.5),1.)).xyz;
        float mist=textureLod(haze,(at.xz+at.y*vec2(.137,.568))*vec2(.041,.025)+vec2(-.025,.007)*TIME,1.).r;
        density*=.58+.931*mist;
        optical+=density*(1.-smoothstep(extent*.497,extent,-p.z))/(r*r);
    }
    float thickness=optical*(far_side-near_side)*.2;
    float scatter=1.-exp(-thickness*.238);
    float toward=pow(max(.0,d.z),21.);
    float lateral=.148+.079*pow(abs(d.z),4.)+.423*toward;
    ALBEDO=vec3(1.,.781,.455)*strength;
    ALPHA=min(.489,lateral*scatter);
}
