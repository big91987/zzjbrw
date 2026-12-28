shader_type spatial;
render_mode unshaded, blend_add, cull_front, depth_draw_never, depth_test_disabled;
uniform sampler2D depth_buffer:hint_depth_texture,filter_nearest,repeat_disable;
uniform float lamp=0.;
varying vec3 eye;
varying vec3 local;

void vertex(){
    eye=(inverse(MODEL_MATRIX)*vec4(CAMERA_POSITION_WORLD,1.)).xyz;
    local=VERTEX;
}
// Clip the view ray to the four sides of the projector's frustum in lens space.
void plane(vec3 n,float w,vec3 p,vec3 d,inout float start,inout float stop) {
    float denom=dot(d,n);
    float t=(w-dot(p,n))/denom;
    if(denom<0.){start=max(start,t);}
    else {stop=min(stop,t);}
}
void fragment(){
    vec3 ray=normalize(local-eye);
    vec3 p=eye+vec3(-1.097,2.275,-5.43);
    float z=textureLod(depth_buffer,SCREEN_UV,0.).r;
    vec4 world=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,z,1.);
    float a=.0,b=length(world.xyz)/max(.0001,world.w);
    plane(vec3(1.,0.,.294),.019,p,ray,a,b);
    plane(vec3(-1.,0.,.497),.019,p,ray,a,b);
    plane(vec3(0.,1.,.435),.019,p,ray,a,b);
    plane(vec3(0.,-1.,.014),.019,p,ray,a,b);
    plane(vec3(0.,0.,1.),0.,p,ray,a,b);
    plane(vec3(0.,0.,-1.),10.847,p,ray,a,b);
    if(b<=a)discard;
    float near=1.-(p.z+ray.z*a)*.626;
    float far=1.-(p.z+ray.z*b)*.626;
    float amount=(b-a)/max(.38,near*far);
    float flicker=sin(135.*TIME)*.049;
    ALBEDO=vec3(1.12,.944,.695);
    ALPHA=lamp*min(.36,amount*(.061+flicker*.12));
}
