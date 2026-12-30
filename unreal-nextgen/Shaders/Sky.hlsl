// Aim the bright cloud bank at the actual directional light in the scene.
float3 dir = normalize(float3(WorldCm.y,WorldCm.z,-WorldCm.x));
float3 sun = normalize(InkColor.rgb);
float heading = atan2(dir.x,dir.z)-atan2(sun.x,sun.z);
float height = asin(clamp(dir.y,-1.,1.))*.318309886;
float shoulder = smoothstep(0.,max(.03,sun.y*.84), dir.y);
float y = .5-height-(.21094-asin(saturate(sun.y))*.318309886)*shoulder;
float2 panoramaUV = float2(frac(.59961+heading*.159154943),clamp(y,.003,.997));
float3 day = min(Texture2DSampleLevel(Panorama, PanoramaSampler, panoramaUV, 0).rgb,3.2);
day *= lerp(float3(1.08,1.,.94),float3(.58,.87,1.19),smoothstep(.04,.22,day.b-day.r));
float facing = saturate(dot(dir,sun));
day += float3(1.,.84,.63)*(.57*pow(facing,110.)+9.2*smoothstep(.99992,.999984,facing));
hue = 12300.*lerp(float3(.194,.229,.258),day,smoothstep(-.14,.025,dir.y));
