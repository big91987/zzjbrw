// The current year's needles are carried by the terminal shoots.
float3 newGrowth = float3(.108,.158,.041);
hue = lerp(lerp(InkColor.rgb, newGrowth, VertexTint.r), float3(.109,.054,.023), saturate(UvB.y));
finish = float3(0., lerp(Coating.y,.82,saturate(UvB.y)), .31);
