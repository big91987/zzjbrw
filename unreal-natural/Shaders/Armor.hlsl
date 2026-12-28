// Paint and bare metal are separate surfaces on the vehicle.
hue = InkColor.rgb;
float enamel = 1.0 - step(.5, Coating.x);
finish = float3(saturate(Coating.x), Coating.y, lerp(.50, .46, enamel));
