// Full Godot aged_surface parity + fragment-level triplanar projection + dual-octave
// micro-normal + baked vertex crevice AO (VertexTint.g) & weathering mask (Fourth).
float scale = max(0.05, Coating.z);

// Smooth fragment-level triplanar eliminates all per-vertex axis-snap UV seams on buildings & rocks.
float3 wn = normalize(PixNormalWS);
float3 an = abs(float3(wn.y, wn.z, -wn.x));
float3 triW = pow(max(an - 0.18, 0.001), 4.0);
triW /= (triW.x + triW.y + triW.z);
// World metres in Godot axes: X = WorldCm.y*0.01, Y(up) = WorldCm.z*0.01, Z = -WorldCm.x*0.01.
float3 wm = float3(WorldCm.y, WorldCm.z, -WorldCm.x) * 0.01;
float2 uvX = float2(wm.z, -wm.y);
float2 uvY = float2(wm.x, wm.z);
float2 uvZ = float2(wm.x, -wm.y);

float3 coat = Texture2DSample(Diffuse, DiffuseSampler, uvX * scale).rgb * triW.x
            + Texture2DSample(Diffuse, DiffuseSampler, uvY * scale).rgb * triW.y
            + Texture2DSample(Diffuse, DiffuseSampler, uvZ * scale).rgb * triW.z;
float roughMap = Texture2DSample(Grain, GrainSampler, uvX * scale).r * triW.x
               + Texture2DSample(Grain, GrainSampler, uvY * scale).r * triW.y
               + Texture2DSample(Grain, GrainSampler, uvZ * scale).r * triW.z;
float3 rawSub = Texture2DSample(Worn, WornSampler, uvX * 0.38 + float2(0.23, 0.18)).rgb * triW.x
              + Texture2DSample(Worn, WornSampler, uvY * 0.38 + float2(0.23, 0.18)).rgb * triW.y
              + Texture2DSample(Worn, WornSampler, uvZ * 0.38 + float2(0.23, 0.18)).rgb * triW.z;

// Base normal + 5.7x high-frequency micro-grain normal for crisp close-up masonry/concrete/metal relief.
float2 nX = (Texture2DSample(NormalMap, NormalMapSampler, uvX * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvX * scale * 5.7).rg * 2.0 - 1.0);
float2 nY = (Texture2DSample(NormalMap, NormalMapSampler, uvY * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvY * scale * 5.7).rg * 2.0 - 1.0);
float2 nZ = (Texture2DSample(NormalMap, NormalMapSampler, uvZ * scale).rg * 2.0 - 1.0)
          + 0.32 * (Texture2DSample(NormalMap, NormalMapSampler, uvZ * scale * 5.7).rg * 2.0 - 1.0);
float2 seamSlope = 0.;

float2 wallXY = lerp(float2(wm.x + wm.z * 0.71, -wm.y), float2(wm.x, wm.z), smoothstep(0.58, 0.92, an.z));
float2 chipUV = uvX * triW.x + uvY * triW.y + uvZ * triW.z;

// Rain runoff drips, macro soot clouds, and edge chipping centred on rust scan median 0.78.
float drip = Texture2DSample(Rust, RustSampler, wallXY * float2(0.277, 0.036)).r;
float macro = Texture2DSample(Rust, RustSampler, wallXY * 0.036 + float2(0.26, 0.57)).r;
float chips = Texture2DSample(Rust, RustSampler, chipUV * 0.71).r;
bool concrete = Coating.x < .12 && VertexTint.r < .75;
bool shell = concrete && VertexTint.r < .25;
// UV0 on a cooling shell is azimuth in turns and distance below
// the surviving lip. Runoff continues around it without a planar seam.
if (shell)
{
    wallXY = float2(UvA.x*88.,UvB.y);
    drip = Texture2DSample(Rust,RustSampler,float2(UvA.x*19.,UvB.y*.019)).r;
    macro = Texture2DSample(Rust,RustSampler,float2(UvA.x*3.,UvB.y*.041)).r;
}

float lightness = dot(coat, float3(0.285, 0.635, 0.080));
float3 paint = lerp(coat, float3(lightness, lightness, lightness) * 1.38, saturate(Coating.x * 2.6)) * InkColor.rgb;
paint *= (1.03 + 0.55 * Coating.x);

float foot = 1.0 - smoothstep(-0.22, 1.45, UvB.y + 1.65 * (chips - 0.78));
float wet = wetness;
// Baked 3D architectural corner/crevice AO (VertexTint.g) & convex 90-degree edge chamfer wear (1 - VertexTint.b)!
float bakedAO = clamp(VertexTint.g, 0.24, 1.0);
float convexEdge = saturate(1.0 - VertexTint.b);
float score = (0.78 - drip) * 0.75 + (0.78 - macro) * 0.35 + (0.78 - chips) * 0.65 + 0.085 * foot + convexEdge * 0.14;
float damage = smoothstep(0.085, 0.185, score + 0.14 * (1.0 - Fourth));
float patinaMask = saturate(damage * (0.48 + 1.35 * Coating.x) + convexEdge * 0.30 * (0.55 + chips));
float soot = clamp(0.95 + 1.25 * (drip - 0.78) - 0.26 * foot - 0.24 * wet + 0.68 * (macro - 0.78), 0.42, 1.18);

// Subtle poured-concrete architectural formwork panel seams (2.4m x 1.2m) on large non-metallic industrial walls
// so distant power-plant & bridge structures read with crisp structural scale instead of flat boxes!
ao = bakedAO;
float3 pourSlope = 0.;
if (concrete)
{
    float3 along = normalize(float3(-wn.y,wn.x,.0001));
    float2 position = float2(shell ? wallXY.x : dot(WorldCm.xy*.01,along),UvB.y);
    float lift = shell ? 1.54 : 1.18;
    float2 pitch = float2(shell ? 2. : 2.42,lift);
    float2 d = (frac(position/pitch+.5)-.5)*pitch;
    float2 footprint = max(.002, fwidth(position));
    float2 width = float2(.009,.016) + .48*footprint;
    float2 joint = saturate(1.-abs(d)/width) * min(1.,float2(.009,.016)/width);
    float vertical = shell ? .22 : .82;
    float2 grad = joint * sign(d) * float2(vertical,.94);
    float face = 1.-smoothstep(.48,.91,abs(wn.z));
    pourSlope = -.37*face*(along*grad.x + float3(0,0,grad.y));
    // Form ties, weathered casting joints and streaks from the lip.
    float2 tie = (abs(d)-pitch*float2(.24,.23));
    float bore = 1.-smoothstep(.012,.024+footprint.x*.25,length(tie));
    bore *= saturate(.032/max(footprint.x,footprint.y));
    float seam = max(joint.x*vertical,joint.y);
    ao *= 1.-face*max(.52*bore,.19*seam);
    float leach = shell ? exp(-UvA.y/5.) : 0.;
    float run = smoothstep(.025,.17,.78-drip+.32*(.78-macro));
    float stain = saturate(run*(.64+leach)+.26*leach+.34*foot);
    paint = lerp(paint,coat*.83,.55);
    paint *= 1.-face*(.37*stain+.16*seam);
    patinaMask *= .44;
}
else if (Coating.x < 0.12)
{
    float wallMask = saturate(1.0 - abs(wn.z) * 1.45);
    if (wallMask > 0.05)
    {
        float2 formGrid = abs(frac(wallXY * float2(0.4167, 0.8333)) - 0.5);
        float seamX = 1.0 - smoothstep(0.478, 0.498, formGrid.x);
        float seamY = 1.0 - smoothstep(0.472, 0.498, formGrid.y);
        float2 seamGrad = float2((frac(wallXY.x * 0.4167) > 0.5 ? 1.0 : -1.0) * (1.0 - seamX),
                                 (frac(wallXY.y * 0.8333) > 0.5 ? 1.0 : -1.0) * (1.0 - seamY)) * (wallMask * 0.34);
        seamSlope = seamGrad;
    }
}

hue = lerp(paint, rawSub * 0.84, patinaMask) * soot;
float bumpGain = 0.82 + 0.44 * damage;
// Rotate the sampled slopes into the same axes used for projection.
float3 slopeWS = float3(-nX.x, 0., nX.y)*triW.x
               + float3(nY.y, nY.x, 0.)*triW.y
               + float3(0., nZ.x, nZ.y)*triW.z;
slopeWS.yz += seamSlope;
slopeWS += pourSlope;
bump = normalize(wn + (slopeWS - wn*dot(slopeWS,wn))*bumpGain);
float finalRough = clamp(lerp(0.38 + 0.54 * roughMap, 0.19, 0.70 * wet) + damage * 0.13 + convexEdge * 0.08 - 0.14 * Coating.x, 0.16, 0.98);
finish = float3(Coating.x * (1.0 - patinaMask * 0.82), finalRough, 0.42);
