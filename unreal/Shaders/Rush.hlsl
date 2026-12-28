float vein = 1.-smoothstep(.0,.083,abs(UvA.x-.5));
float fibre = .979+.021*sin(UvA.x*40.81+UvA.y*2.74);
float wet = 1.-smoothstep(80.,91.,WorldCm.z);
float age = .5+.5*sin(dot(WorldCm.xy,float2(.016,.022)));
hue = VertexTint.rgb * lerp(float3(1.044,.807,.776),float3(.863,1.134,1.066),age);
hue *= fibre*(1.+.197*vein)*(1.-.28*wet);
finish = float3(.0,lerp(.721,.283,saturate(wet+UvB.x*.22)),.327+wet*.241);
