// UvB.x is the time a parcel has spent in free flight. The rows of
// the live field follow the water from the sill to the receiving pool.
float2 gateUV = SurfaceUV.xy + float2(UvA.x,max(0.,UvB.x))*SurfaceUV.zw;
float4 parcel = Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, gateUV, 0);
