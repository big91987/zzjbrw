// Differentiate the flight field at the parcel spacing. Adjacent fragments
// see the same tangent across a cell boundary, even when the sheet folds.
float2 du = float2(2.*SurfaceUV.x, 0.);
float2 dt = float2(0., 2.*SurfaceUV.y);
float3 crossFlow = (Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, gateUV + du, 0).xyz
                  - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, gateUV - du, 0).xyz) / (2.*du.x);
float3 downFlow = (Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, gateUV + dt, 0).xyz
                 - Texture2DSampleLevel(SurfaceField, SurfaceFieldSampler, gateUV - dt, 0).xyz) / (2.*dt.y);
float2 gx = ddx(gateUV), gy = ddy(gateUV);
float3 sx = ddx(WorldCm)*.01 + crossFlow*gx.x + downFlow*gx.y;
float3 sy = ddy(WorldCm)*.01 + crossFlow*gy.x + downFlow*gy.y;
float3 n = cross(sx, sy);
n *= dot(n,PixNormalWS) < 0. ? -1. : 1.;
bump = dot(n,n) > 1.e-16 ? normalize(n) : normalize(PixNormalWS);
float air = saturate(parcel.w);
hue = float3(.49, .54, .53);
coverage = air;
finish = float3(0., lerp(.075, .62, air), .255);
