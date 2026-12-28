hue = VertexTint.rgb * (1.0-.17*wetness);
finish = float3(0., lerp(.68, .26, wetness), lerp(.32, .255, wetness));
