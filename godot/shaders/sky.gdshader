shader_type sky;

uniform sampler2D panorama : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D sunset : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 to_sun;
uniform vec3 to_moon;
uniform float brightness = 1.;
uniform float dusk = 0.;
uniform float night = 0.;
uniform float cloud = 0.;
uniform vec3 haze : source_color;
uniform float sand;

vec3 hash33(vec3 p) {
	p=fract(p*vec3(.1031,.1030,.0973));
	p+=dot(p,p.yxz+33.33);
	return fract((p.xxy+p.yxx)*p.zyx);
}

float stars(vec3 ray, float scale) {
	vec3 p=ray*scale;
	vec3 id=hash33(floor(p));
	float v=length(fract(p)-(.21+.58*id));
	return (1.-smoothstep(.021,.167,v))*pow(id.z,38.)*(.46+id.y);
}

void sky(){
	float az = atan(EYEDIR.x,EYEDIR.z)-atan(to_sun.x,to_sun.z);
	float altitude = asin(clamp(EYEDIR.y,-1.,1.));
	float pitch = asin(clamp(to_sun.y,-1.,1.))/PI;
	float blend=smoothstep(0.,max(.03,to_sun.y*.84),EYEDIR.y);
	float toward = clamp(dot(EYEDIR,to_sun),0.,1.);
	// Place the bright spot in each panorama on the same azimuth as the shadows.
	vec3 day=vec3(0.);
	if(dusk<1. || night>0.) {
		float y=.5-altitude/PI-(.21094-pitch)*blend;
		day = min(textureLod(panorama,vec2(fract(.59961+az/TAU),clamp(y,.003,.997)),0.).rgb,vec3(2.8));
		day *= mix(vec3(1.06,.998,.94),vec3(.52,.83,1.25),smoothstep(.05,.193,day.b-day.r));
	}
	vec3 color=day;
	if(dusk>.001) {
		float y=.5-altitude/PI-(.01172-pitch)*blend;
		vec3 gold=textureLod(sunset,vec2(fract(.60449+az/TAU),clamp(y,.003,.997)),0.).rgb;
		gold = max(vec3(.01),gold*vec3(.235,.201,.19));
		gold *= mix(vec3(1.,.9,.79),vec3(.66,.74,.97),smoothstep(.04,.45,EYEDIR.y));
		gold = gold/(1.+gold*.21)+vec3(1.42,.64,.125)*pow(toward,135.);
		color=mix(color,gold,dusk);
	}
	if(!AT_CUBEMAP_PASS) {
		color += mix(vec3(13.),vec3(8.,5.81,2.4),dusk)*smoothstep(.99992,.999962,toward);
	}
	float grey = dot(color,vec3(.28,.62,.1));
	color = mix(color,mix(haze*.54,vec3(.91,.95,1.)*grey,.62),cloud);
	if(night>.001){
		float lunar=clamp(dot(EYEDIR,to_moon),0.,1.);
		float horizon=1.-smoothstep(-.04,.56,EYEDIR.y);
		vec3 midnight=mix(vec3(.006,.012,.032),vec3(.051,.084,.141),horizon);
		float cover=smoothstep(.51,1.71,dot(day,vec3(.308,.589,.103)));
		midnight+=vec3(.031,.044,.064)*cover;
		midnight+=vec3(.08,.136,.191)*(pow(lunar,48.)+.78*pow(lunar,617.));
		if(!AT_CUBEMAP_PASS){
			float field=stars(EYEDIR,112.)+.477*stars(EYEDIR.yzx,143.);
			midnight+=vec3(.73,.815,1.)*field*(1.-.96*cover)*smoothstep(.021,.326,EYEDIR.y);
			float disc=smoothstep(.999879,.999917,lunar)*smoothstep(.48,.84,night);
			float maria=sin(dot(EYEDIR,vec3(377.,631.,550.)))*cos(dot(EYEDIR,vec3(225.,385.,161.)));
			midnight+=vec3(2.32,2.79,3.16)*disc*(.886+.317*maria);
		}
		midnight=mix(midnight,vec3(.036,.053,.077)*(.671+cover*.481),cloud*.97);
		color=mix(color,midnight,night);
	}
	// A wet inversion hides the bases of the background ridges. Extend
	// the same air colour up into the lowest cloud deck at bad visibility.
	float bank=cloud*(1.-smoothstep(.036,.481,EYEDIR.y));
	color = mix(color,haze*.754,bank*(.835-.27*night));
	color = mix(color,haze*.72,.78*(1.-smoothstep(-.026,.051,EYEDIR.y)));
	vec3 sky=color*brightness;
	// A planet-wide dust veil would erase the blue zenith. Near the
	// horizon match the visible density of the ground-hugging sand.
	float suspended=sand*(1.-smoothstep(.045,.778,EYEDIR.y));
	COLOR=mix(sky,haze*(.721+.107*grey),suspended*.861);
}
