// The physics field uses metres. WPO and the material read the same texels.
float2 lakeXY = WorldCm.xy * 0.01;
float2 fieldUV = SurfaceUV.xy + lakeXY * SurfaceUV.zw;
float4 waterState = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, fieldUV, 0);
float swellMetres = waterState.r;
