shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D plates : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D fibres : filter_linear_mipmap, repeat_enable;
uniform bool folded = false;

varying vec2 sheet;

void vertex() {
    sheet = UV;
    if (folded) {
        sheet.x = (sheet.x-.5)*1152./2136.+.5;
    }
    // Four old folds. The edges of the sheet lift off the backing board.
    float curl = pow(abs(2.*UV.x-1.),15.)+pow(abs(2.*UV.y-1.),15.);
    float wrinkle = sin(UV.x*31.4+UV.y*3.)*.0016+.00081*cos(UV.y*36.-UV.x*4.);
    VERTEX.z += .002 + (.003+.003*sin(UV.y*38.))*curl+wrinkle;
}

void fragment() {
    vec2 xy = (sheet-.5)*vec2(2136.,1152.);
    vec2 uv = xy/1064.+.5;
    float grain = texture(fibres,xy*.00312).r;
    float stain = texture(fibres,xy*.000917+vec2(.177,.486)).r;
    vec3 ink = texture(plates,sheet).rgb;
    vec2 edge = min(uv,1.-uv);
    if (min(edge.x,edge.y) > 0.) {
        vec2 folds = abs(fract(uv*4.+.5)-.5)*266.;
        float crease = min(folds.x,folds.y);
        ink *= .894+.106*smoothstep(.0,3.,crease);
        ink += .052*(1.-smoothstep(.1,.9,abs(crease-3.)));
    } else if (abs(xy.x)>575.) {
        float tone = dot(ink,vec3(.2126,.7152,.0722));
        vec3 silver = mix(vec3(.025,.021,.021),vec3(.862,.794,.625),pow(tone,.768));
        ink = mix(ink,silver,.712);
    }
    vec2 margin = min(UV,1.-UV);
    float worn = 1.-smoothstep(.0,.037,min(margin.x,margin.y));
    vec3 pulp = vec3(.949,.864,.694);
    ALBEDO = ink * mix(pulp,vec3(.61,.412,.244),.427*worn+.433*stain) * (1.121-.264*grain);
    ROUGHNESS = .891;
    SPECULAR = .212;
    NORMAL_MAP = normalize(vec3(dFdx(grain)*.582,dFdy(grain)*.582,1.))*.5+.5;
}
