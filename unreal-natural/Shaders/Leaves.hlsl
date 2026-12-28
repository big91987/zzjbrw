// Pigment follows leaf age, with a separate woody midrib and petiole.
float3 leaf = InkColor.rgb * lerp(float3(.86,.89,.86), float3(1.25,1.18,1.04), VertexTint.r);
hue = lerp(leaf, float3(.097,.057,.026), saturate(UvB.y));
finish = float3(0., lerp(Coating.y,.82,saturate(UvB.y)), .30);
