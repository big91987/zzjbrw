// The patch below the falling water shares its simulation clock, current
// and previous buffers. Skip the extra read over the rest of the basin.
float2 localPool = (lakeXY - PoolUV.xy) * PoolUV.z;
float4 boil = 0.;
if (all(localPool > .01) && all(localPool < .99))
{
    boil = Texture2DSampleLevel(PoolField, PoolFieldSampler, localPool, 0);
    swellMetres = min(.45, swellMetres + boil.x);
}
