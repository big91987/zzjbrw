#include "ReservoirArt.h"

#include <cmath>
#include "AssetCompilingManager.h"
#include "Engine/Texture2D.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "MaterialDomain.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionCameraVectorWS.h"
#include "Materials/MaterialExpressionComponentMask.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionMax.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionPixelDepth.h"
#include "Materials/MaterialExpressionPixelNormalWS.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionSceneDepth.h"
#include "Materials/MaterialExpressionSceneDepthWithoutWater.h"
#include "Materials/MaterialExpressionSingleLayerWaterMaterialOutput.h"
#include "Materials/MaterialExpressionSubtract.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/MaterialParameters.h"

namespace Reservoir
{
using FMaps = TMap<FString, UTexture2D*>;

static UTexture2D* ReadTexture(const FString& Relative)
{
    const FString Source = FPaths::ConvertRelativePathToFull(
        FPaths::ProjectDir() / TEXT("../godot/assets") / Relative);
    FImage Image;
    if (!FImageUtils::LoadImage(*Source, Image))
    {
        UE_LOG(LogTemp, Error, TEXT("Cannot decode %s"), *Source);
        return nullptr;
    }
    const FString Lower = Relative.ToLower();
    const bool bHDR = Lower.EndsWith(TEXT(".hdr"));
    const bool bNormal = Lower.EndsWith(TEXT("normal.jpg")) || Lower.Contains(TEXT("_nor_")) || Lower.Contains(TEXT("_normal"));
    const bool bData = bNormal || Lower.EndsWith(TEXT("roughness.jpg")) || Lower.Contains(TEXT("_arm_")) ||
        Lower.Contains(TEXT("_rough")) || Lower.Contains(TEXT("_metal")) || Lower.Contains(TEXT("_ao_")) ||
        Lower.Contains(TEXT("_spec")) || Lower.EndsWith(TEXT(".png"));
    const FString Name = Relative.Replace(TEXT("/"), TEXT("_")).Replace(TEXT("."), TEXT("_"));
    UTexture2D* Texture = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_") + Name);
    if (bHDR)
    {
        Image.ChangeFormat(ERawImageFormat::RGBA16F, EGammaSpace::Linear);
    }
    else
    {
        // Keep mask and normal channel bytes. Only the colour samplers decode sRGB.
        Image.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
    }
    Texture->Source.Init(Image.SizeX, Image.SizeY, 1, 1, bHDR ? TSF_RGBA16F : TSF_BGRA8,
                         Image.RawData.GetData());
    Texture->SRGB = !bData && !bHDR;
    Texture->CompressionSettings = bHDR ? TC_HDR : (bData ? TC_Masks : TC_Default);
    Texture->LODGroup = bHDR ? TEXTUREGROUP_Skybox : TEXTUREGROUP_World;
    Texture->NeverStream = bHDR;
    Texture->PostEditChange();
    return SaveArt(Texture) ? Texture : nullptr;
}

namespace
{
// Periodic 2D hash & gradient/Worley noise on integer period P so [0,1)^2 tiles with zero seam.
uint32 TileHash(int32 X, int32 Y, int32 P, uint32 Seed)
{
    const uint32 Ux = uint32(((X % P) + P) % P);
    const uint32 Uy = uint32(((Y % P) + P) % P);
    uint32 H = Ux * 374761393u + Uy * 668265263u + Seed * 2246822519u;
    H = (H ^ (H >> 13)) * 1274126177u;
    return H ^ (H >> 16);
}

float PeriodicGradNoise(float U, float V, int32 P, uint32 Seed)
{
    const float X = U * float(P), Y = V * float(P);
    const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y);
    const float Fx = X - float(X0), Fy = Y - float(Y0);
    const float Sx = Fx * Fx * Fx * (Fx * (Fx * 6.f - 15.f) + 10.f);
    const float Sy = Fy * Fy * Fy * (Fy * (Fy * 6.f - 15.f) + 10.f);
    auto DotGrad = [&](int32 Ix, int32 Iy, float Dx, float Dy) {
        const float Ang = float(TileHash(Ix, Iy, P, Seed) & 0xFFFFu) * (2.f * PI / 65536.f);
        return FMath::Cos(Ang) * Dx + FMath::Sin(Ang) * Dy;
    };
    const float N00 = DotGrad(X0, Y0, Fx, Fy);
    const float N10 = DotGrad(X0 + 1, Y0, Fx - 1.f, Fy);
    const float N01 = DotGrad(X0, Y0 + 1, Fx, Fy - 1.f);
    const float N11 = DotGrad(X0 + 1, Y0 + 1, Fx - 1.f, Fy - 1.f);
    return FMath::Lerp(FMath::Lerp(N00, N10, Sx), FMath::Lerp(N01, N11, Sx), Sy);
}

float PeriodicWorley(float U, float V, int32 P, uint32 Seed)
{
    const float X = U * float(P), Y = V * float(P);
    const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y);
    float Best = 10.f;
    for (int32 Dy = -1; Dy <= 1; ++Dy)
    {
        for (int32 Dx = -1; Dx <= 1; ++Dx)
        {
            const uint32 H = TileHash(X0 + Dx, Y0 + Dy, P, Seed);
            const float Jx = float(H & 0xFFFu) / 4096.f;
            const float Jy = float((H >> 12) & 0xFFFu) / 4096.f;
            const float Rx = float(X0 + Dx) + Jx - X;
            const float Ry = float(Y0 + Dy) + Jy - Y;
            Best = FMath::Min(Best, FMath::Sqrt(Rx * Rx + Ry * Ry));
        }
    }
    return FMath::Clamp(Best, 0.f, 1.f);
}

float WaveHeightField(float U, float V)
{
    return 0.46f * PeriodicGradNoise(U, V, 4, 11u)
         + 0.28f * PeriodicGradNoise(U, V, 9, 29u)
         + 0.16f * PeriodicGradNoise(U, V, 19, 53u)
         + 0.09f * PeriodicGradNoise(U, V, 39, 97u)
         + 0.045f * PeriodicGradNoise(U, V, 79, 149u);
}

uint32 TileHash3D(int32 X, int32 Y, int32 Z, int32 P, uint32 Seed)
{
    const uint32 Ux = uint32(((X % P) + P) % P);
    const uint32 Uy = uint32(((Y % P) + P) % P);
    const uint32 Uz = uint32(((Z % P) + P) % P);
    uint32 H = Ux * 374761393u + Uy * 668265263u + Uz * 1442695041u + Seed * 2246822519u;
    H = (H ^ (H >> 13)) * 1274126177u;
    return H ^ (H >> 16);
}

float PeriodicValueNoise3D(float U, float V, float W, int32 P, uint32 Seed)
{
    const float X = U * float(P), Y = V * float(P), Z = W * float(P);
    const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y), Z0 = FMath::FloorToInt(Z);
    const float Fx = X - float(X0), Fy = Y - float(Y0), Fz = Z - float(Z0);
    const float Sx = Fx * Fx * (3.f - 2.f * Fx);
    const float Sy = Fy * Fy * (3.f - 2.f * Fy);
    const float Sz = Fz * Fz * (3.f - 2.f * Fz);
    auto Val = [&](int32 Dx, int32 Dy, int32 Dz) {
        return float(TileHash3D(X0 + Dx, Y0 + Dy, Z0 + Dz, P, Seed) & 0xFFFFu) / 65535.f;
    };
    const float C00 = FMath::Lerp(Val(0,0,0), Val(1,0,0), Sx);
    const float C10 = FMath::Lerp(Val(0,1,0), Val(1,1,0), Sx);
    const float C01 = FMath::Lerp(Val(0,0,1), Val(1,0,1), Sx);
    const float C11 = FMath::Lerp(Val(0,1,1), Val(1,1,1), Sx);
    return FMath::Lerp(FMath::Lerp(C00, C10, Sy), FMath::Lerp(C01, C11, Sy), Sz);
}

float PeriodicWorley3D(float U, float V, float W, int32 P, uint32 Seed)
{
    const float X = U * float(P), Y = V * float(P), Z = W * float(P);
    const int32 X0 = FMath::FloorToInt(X), Y0 = FMath::FloorToInt(Y), Z0 = FMath::FloorToInt(Z);
    float BestSq = 10.f;
    for (int32 Dz = -1; Dz <= 1; ++Dz)
    {
        for (int32 Dy = -1; Dy <= 1; ++Dy)
        {
            for (int32 Dx = -1; Dx <= 1; ++Dx)
            {
                const uint32 H = TileHash3D(X0 + Dx, Y0 + Dy, Z0 + Dz, P, Seed);
                const float Jx = float(H & 0x3FFu) / 1024.f;
                const float Jy = float((H >> 10) & 0x3FFu) / 1024.f;
                const float Jz = float((H >> 20) & 0x3FFu) / 1024.f;
                const float Rx = float(X0 + Dx) + Jx - X;
                const float Ry = float(Y0 + Dy) + Jy - Y;
                const float Rz = float(Z0 + Dz) + Jz - Z;
                BestSq = FMath::Min(BestSq, Rx * Rx + Ry * Ry + Rz * Rz);
            }
        }
    }
    return FMath::Clamp(FMath::Sqrt(BestSq), 0.f, 1.f);
}
}

static bool CreateBlastVolumeTexture(UTexture2D*& OutBlastVol)
{
    // 64x64x64 seamless 3D Perlin-Worley cauliflower billow + wisp volume packed in an 8x8 Z-slice atlas (512x512).
    constexpr int32 Dim = 64;
    constexpr int32 Atlas = 512;
    TArray<uint8> Bytes;
    Bytes.SetNumUninitialized(Atlas * Atlas * 4);
    const float Inv = 1.f / float(Dim);

    for (int32 Z = 0; Z < Dim; ++Z)
    {
        const float W = (float(Z) + 0.5f) * Inv;
        const int32 TileX = (Z % 8) * Dim;
        const int32 TileY = (Z / 8) * Dim;
        for (int32 Y = 0; Y < Dim; ++Y)
        {
            const float V = (float(Y) + 0.5f) * Inv;
            for (int32 X = 0; X < Dim; ++X)
            {
                const float U = (float(X) + 0.5f) * Inv;
                const float Fbm = 0.55f * PeriodicValueNoise3D(U, V, W, 4, 101u)
                                + 0.30f * PeriodicValueNoise3D(U, V, W, 8, 211u)
                                + 0.15f * PeriodicValueNoise3D(U, V, W, 16, 307u);
                const float Cell1 = 1.f - PeriodicWorley3D(U, V, W, 4, 409u);
                const float Cell2 = 1.f - PeriodicWorley3D(U, V, W, 9, 521u);
                const float Billow = FMath::Clamp(FMath::Lerp(Fbm, Cell1 * Cell1, 0.52f) * 1.12f, 0.f, 1.f);
                const float Wisps = FMath::Clamp(0.50f * PeriodicValueNoise3D(U, V, W, 10, 617u)
                                               + 0.32f * PeriodicValueNoise3D(U, V, W, 20, 733u)
                                               + 0.18f * Cell2, 0.f, 1.f);
                const float Grit = FMath::Clamp(Cell2 * 0.65f + Cell1 * 0.35f, 0.f, 1.f);

                const int32 Px = TileX + X;
                const int32 Py = TileY + Y;
                const int32 Idx = (Py * Atlas + Px) * 4;
                Bytes[Idx + 0] = uint8(FMath::RoundToInt(Grit * 255.f));    // B
                Bytes[Idx + 1] = uint8(FMath::RoundToInt(Wisps * 255.f));   // G
                Bytes[Idx + 2] = uint8(FMath::RoundToInt(Billow * 255.f));  // R
                Bytes[Idx + 3] = 255;
            }
        }
    }

    OutBlastVol = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_BlastVolume"));
    OutBlastVol->Source.Init(Atlas, Atlas, 1, 1, TSF_BGRA8, Bytes.GetData());
    OutBlastVol->SRGB = false;
    OutBlastVol->CompressionSettings = TC_Masks;
    OutBlastVol->MipGenSettings = TMGS_NoMipmaps;
    OutBlastVol->LODGroup = TEXTUREGROUP_EffectsNotFiltered;
    OutBlastVol->NeverStream = true;
    OutBlastVol->PostEditChange();
    return SaveArt(OutBlastVol);
}

static bool CreateWaterTextures(UTexture2D*& OutWaveN, UTexture2D*& OutNoise)
{
    constexpr int32 Size = 512;
    TArray<uint8> WaveBytes;
    TArray<uint8> NoiseBytes;
    WaveBytes.SetNumUninitialized(Size * Size * 4);
    NoiseBytes.SetNumUninitialized(Size * Size * 4);
    const float Step = 1.f / float(Size);

    for (int32 Y = 0; Y < Size; ++Y)
    {
        const float V = (float(Y) + 0.5f) * Step;
        for (int32 X = 0; X < Size; ++X)
        {
            const float U = (float(X) + 0.5f) * Step;
            const float Hx1 = WaveHeightField(U + Step, V), Hx0 = WaveHeightField(U - Step, V);
            const float Hy1 = WaveHeightField(U, V + Step), Hy0 = WaveHeightField(U, V - Step);
            const float SlopeX = (Hx1 - Hx0) * 3.8f;
            const float SlopeY = (Hy1 - Hy0) * 3.8f;
            const FVector3f N = FVector3f(-SlopeX, -SlopeY, 1.f).GetSafeNormal();

            const int32 Idx = (Y * Size + X) * 4;
            // BGRA8 layout: B=Z, G=Y, R=X, A=255
            WaveBytes[Idx + 0] = uint8(FMath::Clamp(FMath::RoundToInt((N.Z * 0.5f + 0.5f) * 255.f), 0, 255));
            WaveBytes[Idx + 1] = uint8(FMath::Clamp(FMath::RoundToInt((N.Y * 0.5f + 0.5f) * 255.f), 0, 255));
            WaveBytes[Idx + 2] = uint8(FMath::Clamp(FMath::RoundToInt((N.X * 0.5f + 0.5f) * 255.f), 0, 255));
            WaveBytes[Idx + 3] = 255;

            // R = lacy cellular foam, G = sharp Worley caustics filaments, B = smooth wind-gust patches.
            const float Cell1 = 1.f - PeriodicWorley(U, V, 10, 307u);
            const float Cell2 = 1.f - PeriodicWorley(U, V, 22, 613u);
            const float Foam = FMath::Clamp(FMath::Pow(Cell1, 2.2f) * 0.65f + FMath::Pow(Cell2, 2.6f) * 0.55f, 0.f, 1.f);
            const float CausticW = PeriodicWorley(U, V, 8, 911u);
            const float Caustic = FMath::Clamp(FMath::Pow(CausticW, 2.8f) * 1.45f, 0.f, 1.f);
            const float Gust = FMath::Clamp(0.5f + 0.35f * PeriodicGradNoise(U, V, 3, 1201u)
                                            + 0.20f * PeriodicGradNoise(U, V, 7, 1553u), 0.f, 1.f);

            NoiseBytes[Idx + 0] = uint8(FMath::RoundToInt(Gust * 255.f));     // B
            NoiseBytes[Idx + 1] = uint8(FMath::RoundToInt(Caustic * 255.f));  // G
            NoiseBytes[Idx + 2] = uint8(FMath::RoundToInt(Foam * 255.f));     // R
            NoiseBytes[Idx + 3] = 255;
        }
    }

    OutWaveN = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_WaterWaveN"));
    OutWaveN->Source.Init(Size, Size, 1, 1, TSF_BGRA8, WaveBytes.GetData());
    OutWaveN->SRGB = false;
    OutWaveN->CompressionSettings = TC_Masks;
    OutWaveN->LODGroup = TEXTUREGROUP_WorldNormalMap;
    OutWaveN->PostEditChange();
    if (!SaveArt(OutWaveN)) return false;

    OutNoise = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_WaterNoise"));
    OutNoise->Source.Init(Size, Size, 1, 1, TSF_BGRA8, NoiseBytes.GetData());
    OutNoise->SRGB = false;
    OutNoise->CompressionSettings = TC_Masks;
    OutNoise->LODGroup = TEXTUREGROUP_World;
    OutNoise->PostEditChange();
    return SaveArt(OutNoise);
}

template<class T>
static T* Expression(UMaterial* Parent, int32 X, int32 Y)
{
    return CastChecked<T>(UMaterialEditingLibrary::CreateMaterialExpression(Parent, T::StaticClass(), X, Y));
}

static bool Connect(UMaterialExpression* Node, EMaterialProperty Pin, const FString& OutName = FString())
{
    return UMaterialEditingLibrary::ConnectMaterialProperty(Node, OutName, Pin);
}

static UMaterialExpression* BuildWaterDepthCm(UMaterial* Parent)
{
    auto* BedDepth = Expression<UMaterialExpressionSceneDepthWithoutWater>(Parent, -2100, 1120);
    auto* SurfDepth = Expression<UMaterialExpressionPixelDepth>(Parent, -2100, 1260);
    auto* Diff = Expression<UMaterialExpressionSubtract>(Parent, -1860, 1180);
    Diff->A.Connect(0, BedDepth);
    Diff->B.Connect(0, SurfDepth);
    auto* Zero = Expression<UMaterialExpressionConstant>(Parent, -2100, 1380);
    Zero->R = 0.f;
    auto* Clamped = Expression<UMaterialExpressionMax>(Parent, -1680, 1200);
    Clamped->A.Connect(0, Diff);
    Clamped->B.Connect(0, Zero);
    return Clamped;
}

static void WaterVolume(UMaterial* Parent, UMaterialExpression* WaterNoiseTex, UMaterialExpression* WaterDepthCm,
                        UMaterialExpression* WorldPos, UMaterialExpression* Clock)
{
    // Natural alpine reservoir scattering & absorption: translucent jade-turquoise shallows transitioning smoothly into deep slate-sapphire water.
    auto* Water = Expression<UMaterialExpressionSingleLayerWaterMaterialOutput>(Parent, 0, 1180);
    auto* Scatter = Expression<UMaterialExpressionConstant3Vector>(Parent, -380, 1080);
    Scatter->Constant = FLinearColor(.00085f, .00265f, .00295f);
    auto* Absorb = Expression<UMaterialExpressionConstant3Vector>(Parent, -380, 1220);
    Absorb->Constant = FLinearColor(.00440f, .00152f, .00105f);
    auto* Phase = Expression<UMaterialExpressionConstant>(Parent, -380, 1360);
    Phase->R = .22f;

    // Animated dual-layer Worley underwater sunlight caustics modulated onto shallow riverbed!
    auto* Caustics = Expression<UMaterialExpressionCustom>(Parent, -620, 1500);
    Caustics->Description = TEXT("Shallow underwater Worley caustics");
    Caustics->OutputType = CMOT_Float3;
    Caustics->Inputs.Reset();
    auto AddIn = [&](FName Name, UMaterialExpression* Expr) {
        FCustomInput& Arg = Caustics->Inputs.AddDefaulted_GetRef();
        Arg.InputName = Name;
        Arg.Input.Connect(0, Expr);
    };
    AddIn(TEXT("WaterNoise"), WaterNoiseTex);
    AddIn(TEXT("WaterDepthCm"), WaterDepthCm);
    AddIn(TEXT("WorldCm"), WorldPos);
    AddIn(TEXT("TickTime"), Clock);
    Caustics->Code =
        TEXT("float2 wp = WorldCm.xy * 0.01;\n")
        TEXT("float c1 = Texture2DSample(WaterNoise, WaterNoiseSampler, wp * 0.24 + float2(TickTime * 0.032, TickTime * 0.019)).g;\n")
        TEXT("float c2 = Texture2DSample(WaterNoise, WaterNoiseSampler, float2(wp.x * 0.8 - wp.y * 0.6, wp.x * 0.6 + wp.y * 0.8) * 0.31 - float2(TickTime * 0.027, -TickTime * 0.024)).g;\n")
        TEXT("float net = pow(saturate(min(c1, c2) * 1.35 + (c1 + c2) * 0.25), 2.2);\n")
        TEXT("float depthM = WaterDepthCm * 0.01;\n")
        TEXT("float band = smoothstep(0.04, 0.35, depthM) * (1.0 - smoothstep(1.1, 3.6, depthM));\n")
        TEXT("return float3(0.90, 0.97, 1.0) + float3(0.42, 0.40, 0.30) * (net * band);\n");

    Water->ScatteringCoefficients.Connect(0, Scatter);
    Water->AbsorptionCoefficients.Connect(0, Absorb);
    Water->PhaseG.Connect(0, Phase);
    Water->ColorScaleBehindWater.Connect(0, Caustics);
}

static bool CreateExtraMaterials(UTexture2D* ConcreteAlb, UTexture2D* ConcreteNorm, UTexture2D* ConcreteRough,
                                 UTexture2D* RustRough, UTexture2D* BlastVolume)
{
    auto WirePin = [](UMaterialExpressionCustom* Node, FName Name, UMaterialExpression* In, int32 OutIndex = 0)
    {
        FCustomInput& Arg = Node->Inputs.AddDefaulted_GetRef();
        Arg.InputName = Name;
        Arg.Input.Connect(OutIndex, In);
    };

    // 1. Volumetric turbulent fireball / explosion core material (Daylight EV100 HDR).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_Glow"));
        Mat->BlendMode = BLEND_Masked;
        Mat->TwoSided = true;
        Mat->OpacityMaskClipValue = 0.28f;
        Mat->SetShadingModel(MSM_Unlit);

        auto* Color = Expression<UMaterialExpressionVectorParameter>(Mat, -900, -180);
        Color->ParameterName = TEXT("GlowColor");
        Color->DefaultValue = FLinearColor(36.f, 12.f, 2.f, 1.f);
        auto* Alpha = Expression<UMaterialExpressionScalarParameter>(Mat, -900, 40);
        Alpha->ParameterName = TEXT("Alpha");
        Alpha->DefaultValue = 1.0f;
        auto* Pos = Expression<UMaterialExpressionWorldPosition>(Mat, -900, 180);
        Pos->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
        auto* Clock = Expression<UMaterialExpressionTime>(Mat, -900, 320);
        auto* PixN = Expression<UMaterialExpressionPixelNormalWS>(Mat, -900, 440);
        auto* CamV = Expression<UMaterialExpressionCameraVectorWS>(Mat, -900, 560);
        auto* VtxN = Expression<UMaterialExpressionVertexNormalWS>(Mat, -900, 680);

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -420, -40);
        Node->Description = TEXT("Daylight HDR fireball single-pass");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("GlowColor"), Color);
        WirePin(Node, TEXT("Alpha"), Alpha);
        WirePin(Node, TEXT("WorldCm"), Pos);
        WirePin(Node, TEXT("TickTime"), Clock);
        WirePin(Node, TEXT("PixN"), PixN);
        WirePin(Node, TEXT("CamV"), CamV);
        Node->AdditionalOutputs.Reset();
        FCustomOutput& OutMask = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutMask.OutputName = TEXT("outMask");
        OutMask.OutputType = CMOT_Float1;
        Node->Code =
            TEXT("float3 q = WorldCm * 0.017 + float3(0.0, 0.0, -TickTime * 3.8);\n")
            TEXT("float n1 = sin(q.x * 1.7 + sin(q.y * 2.1 + TickTime * 5.2)) * cos(q.z * 1.9 + sin(q.x * 1.4));\n")
            TEXT("float n2 = sin(q.y * 3.9 - TickTime * 7.5 + q.z * 3.3) * cos(q.x * 4.1 - q.y * 2.7);\n")
            TEXT("float turb = saturate(0.52 + 0.30 * n1 + 0.18 * n2);\n")
            TEXT("float core = pow(saturate(abs(dot(normalize(PixN), normalize(CamV)))), 1.15);\n")
            TEXT("outMask = saturate(turb * 0.68 + core * 0.62 - (1.0 - Alpha) * 1.18);\n")
            TEXT("float heat = saturate(core * 0.72 + turb * 0.55) * saturate(0.35 + 0.65 * Alpha);\n")
            TEXT("float3 hotWhite = float3(1.0, 0.96, 0.88) * max(GlowColor.r, max(GlowColor.g, GlowColor.b));\n")
            TEXT("float3 col = lerp(GlowColor.rgb * 0.45, hotWhite, pow(heat, 2.2));\n")
            TEXT("return col * (1600.0 + 5200.0 * heat);\n");
        Node->RebuildOutputs();

        auto* Boil = Expression<UMaterialExpressionCustom>(Mat, -420, 320);
        Boil->Description = TEXT("Turbulent fireball displacement");
        Boil->OutputType = CMOT_Float3;
        Boil->Inputs.Reset();
        WirePin(Boil, TEXT("WorldCm"), Pos);
        WirePin(Boil, TEXT("TickTime"), Clock);
        WirePin(Boil, TEXT("VtxN"), VtxN);
        Boil->Code =
            TEXT("float3 p = WorldCm * 0.022 + float3(0.0, 0.0, -TickTime * 5.0);\n")
            TEXT("float b = sin(p.x * 2.1 + p.z * 1.8) * cos(p.y * 2.3 - TickTime * 6.5);\n")
            TEXT("return normalize(VtxN) * (b * 16.0);\n");

        if (!Connect(Node, MP_EmissiveColor)) return false;
        if (!Connect(Node, MP_OpacityMask, TEXT("outMask"))) return false;
        if (!Connect(Boil, MP_WorldPositionOffset)) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 2. Soft feathered additive energy / laser / lightning / shockwave / water spray material.
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_GlowAdd"));
        Mat->BlendMode = BLEND_Additive;
        Mat->TwoSided = true;
        Mat->SetShadingModel(MSM_Unlit);

        auto* Color = Expression<UMaterialExpressionVectorParameter>(Mat, -900, -140);
        Color->ParameterName = TEXT("GlowColor");
        Color->DefaultValue = FLinearColor(12.f, 24.f, 48.f, 1.f);
        auto* Alpha = Expression<UMaterialExpressionScalarParameter>(Mat, -900, 80);
        Alpha->ParameterName = TEXT("Alpha");
        Alpha->DefaultValue = 0.85f;
        auto* Pos = Expression<UMaterialExpressionWorldPosition>(Mat, -900, 220);
        Pos->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
        auto* Clock = Expression<UMaterialExpressionTime>(Mat, -900, 360);
        auto* PixN = Expression<UMaterialExpressionPixelNormalWS>(Mat, -900, 480);
        auto* CamV = Expression<UMaterialExpressionCameraVectorWS>(Mat, -900, 600);

        auto* Emissive = Expression<UMaterialExpressionCustom>(Mat, -400, 20);
        Emissive->Description = TEXT("Daylight HDR soft volumetric energy");
        Emissive->OutputType = CMOT_Float3;
        Emissive->Inputs.Reset();
        WirePin(Emissive, TEXT("GlowColor"), Color);
        WirePin(Emissive, TEXT("Alpha"), Alpha);
        WirePin(Emissive, TEXT("WorldCm"), Pos);
        WirePin(Emissive, TEXT("TickTime"), Clock);
        WirePin(Emissive, TEXT("PixN"), PixN);
        WirePin(Emissive, TEXT("CamV"), CamV);
        Emissive->Code =
            TEXT("float viewDot = saturate(abs(dot(normalize(PixN), normalize(CamV))));\n")
            TEXT("float softEdge = pow(viewDot, 1.45);\n")
            TEXT("float pulse = 0.78 + 0.22 * sin(WorldCm.z * 0.085 - TickTime * 26.0 + sin(WorldCm.x * 0.05 + WorldCm.y * 0.05) * 3.2);\n")
            TEXT("float3 core = lerp(GlowColor.rgb, float3(1.0, 0.98, 0.95) * max(GlowColor.r, max(GlowColor.g, GlowColor.b)), pow(viewDot, 4.0) * 0.65);\n")
            TEXT("return core * (softEdge * pulse * Alpha * 3400.0);\n");

        if (!Connect(Emissive, MP_EmissiveColor)) return false;
        if (!Connect(Alpha, MP_Opacity)) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 3. Plan 2 Deferred Decal Material: building-foundation damp moss/grime, road cracks, shoreline wetness.
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_Decal"));
        Mat->MaterialDomain = MD_DeferredDecal;
        Mat->BlendMode = BLEND_Translucent;
        Mat->DecalBlendMode = DBM_Translucent;

        auto* Tint = Expression<UMaterialExpressionVectorParameter>(Mat, -820, -140);
        Tint->ParameterName = TEXT("DecalTint");
        Tint->DefaultValue = FLinearColor(0.06f, 0.07f, 0.05f, 0.68f);
        auto* Rough = Expression<UMaterialExpressionScalarParameter>(Mat, -820, 80);
        Rough->ParameterName = TEXT("DecalRough");
        Rough->DefaultValue = 0.86f;
        auto* UV = Expression<UMaterialExpressionTextureCoordinate>(Mat, -820, 220);
        auto* Pos = Expression<UMaterialExpressionWorldPosition>(Mat, -820, 340);
        auto* Grime = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -820, 480);
        Grime->ParameterName = TEXT("GrimeTex");
        Grime->Texture = RustRough;
        Grime->SamplerType = SAMPLERTYPE_Masks;

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -360, 0);
        Node->Description = TEXT("Organic foundation/road/shore decal");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("DecalTint"), Tint, 0);
        WirePin(Node, TEXT("DecalAlpha"), Tint, 4);
        WirePin(Node, TEXT("UvA"), UV);
        WirePin(Node, TEXT("WorldCm"), Pos);
        WirePin(Node, TEXT("GrimeTex"), Grime);
        Node->AdditionalOutputs.Reset();
        FCustomOutput& OutAlpha = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutAlpha.OutputName = TEXT("outAlpha");
        OutAlpha.OutputType = CMOT_Float1;
        Node->Code =
            TEXT("float2 centered = UvA * 2.0 - 1.0;\n")
            TEXT("float radial = 1.0 - saturate(length(centered));\n")
            TEXT("float2 wp = WorldCm.xy * 0.0055;\n")
            TEXT("float n1 = Texture2DSample(GrimeTex, GrimeTexSampler, wp).r;\n")
            TEXT("float n2 = Texture2DSample(GrimeTex, GrimeTexSampler, wp * 3.7 + 0.31).r;\n")
            TEXT("float breakup = saturate(n1 * 0.65 + n2 * 0.55 - 0.25);\n")
            TEXT("outAlpha = saturate(smoothstep(0.05, 0.72, radial + (breakup - 0.5) * 0.42) * breakup * 1.35) * DecalAlpha;\n")
            TEXT("return DecalTint.rgb * (0.65 + 0.70 * n2);\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_BaseColor)) return false;
        if (!Connect(Rough, MP_Roughness)) return false;
        if (!Connect(Node, MP_Opacity, TEXT("outAlpha"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 4. World-aligned Triplanar Destructible Prop Material (fixes 16x UV stretch & white-VC bug!).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_TargetTriplanar"));
        Mat->BlendMode = BLEND_Opaque;
        Mat->SetShadingModel(MSM_DefaultLit);

        auto* Tint = Expression<UMaterialExpressionVectorParameter>(Mat, -950, -240);
        Tint->ParameterName = TEXT("BaseTint");
        Tint->DefaultValue = FLinearColor(0.52f, 0.50f, 0.47f, 1.f);
        auto* Coat = Expression<UMaterialExpressionVectorParameter>(Mat, -950, -40);
        Coat->ParameterName = TEXT("Coat"); // x=metal, y=rough, z=tileScale, w=stripeMode
        Coat->DefaultValue = FLinearColor(0.0f, 0.78f, 0.48f, 0.0f);
        auto* Pos = Expression<UMaterialExpressionWorldPosition>(Mat, -950, 140);
        auto* VtxN = Expression<UMaterialExpressionVertexNormalWS>(Mat, -950, 260);
        auto* UV = Expression<UMaterialExpressionTextureCoordinate>(Mat, -950, 380);

        auto MakeTex = [&](const TCHAR* Name, UTexture2D* T, int32 Y) {
            auto* Param = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -950, Y);
            Param->ParameterName = Name;
            Param->Texture = T;
            Param->SamplerType = T->SRGB ? SAMPLERTYPE_Color : SAMPLERTYPE_Masks;
            return Param;
        };
        auto* AlbT = MakeTex(TEXT("Diffuse"), ConcreteAlb, 500);
        auto* NormT = MakeTex(TEXT("NormalMap"), ConcreteNorm, 700);
        auto* RoughT = MakeTex(TEXT("Grain"), ConcreteRough, 900);

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -380, 40);
        Node->Description = TEXT("World triplanar destructible prop");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("BaseTint"), Tint);
        WirePin(Node, TEXT("Coat"), Coat, 0);
        WirePin(Node, TEXT("CoatStripe"), Coat, 4);
        WirePin(Node, TEXT("WorldCm"), Pos);
        WirePin(Node, TEXT("PixN"), VtxN);
        WirePin(Node, TEXT("UvA"), UV);
        WirePin(Node, TEXT("Diffuse"), AlbT);
        WirePin(Node, TEXT("NormalMap"), NormT);
        WirePin(Node, TEXT("Grain"), RoughT);
        Node->AdditionalOutputs.Reset();
        auto AddOut = [&](const TCHAR* Name, ECustomMaterialOutputType Type) {
            FCustomOutput& O = Node->AdditionalOutputs.AddDefaulted_GetRef();
            O.OutputName = Name;
            O.OutputType = Type;
        };
        AddOut(TEXT("outMetal"), CMOT_Float1);
        AddOut(TEXT("outRough"), CMOT_Float1);
        AddOut(TEXT("outNorm"), CMOT_Float3);
        Node->Code =
            TEXT("float3 wn = normalize(PixN);\n")
            TEXT("float3 tw = pow(max(abs(wn) - 0.15, 0.001), 4.0);\n")
            TEXT("tw /= (tw.x + tw.y + tw.z);\n")
            TEXT("float3 wm = WorldCm * 0.01 * max(0.1, Coat.z);\n")
            TEXT("float3 alb = Texture2DSample(Diffuse, DiffuseSampler, wm.yz).rgb * tw.x\n")
            TEXT("           + Texture2DSample(Diffuse, DiffuseSampler, wm.xz).rgb * tw.y\n")
            TEXT("           + Texture2DSample(Diffuse, DiffuseSampler, wm.xy).rgb * tw.z;\n")
            TEXT("float rgh = Texture2DSample(Grain, GrainSampler, wm.yz).r * tw.x\n")
            TEXT("          + Texture2DSample(Grain, GrainSampler, wm.xz).r * tw.y\n")
            TEXT("          + Texture2DSample(Grain, GrainSampler, wm.xy).r * tw.z;\n")
            TEXT("float2 nxy = (Texture2DSample(NormalMap, NormalMapSampler, wm.yz).rg * 2.0 - 1.0) * tw.x\n")
            TEXT("           + (Texture2DSample(NormalMap, NormalMapSampler, wm.xz).rg * 2.0 - 1.0) * tw.y\n")
            TEXT("           + (Texture2DSample(NormalMap, NormalMapSampler, wm.xy).rg * 2.0 - 1.0) * tw.z;\n")
            TEXT("// Beveled edge seam darkening & industrial barrel steel ribs from local UVs.\n")
            TEXT("float2 edge2 = min(UvA, 1.0 - UvA);\n")
            TEXT("float chamfer = smoothstep(0.0, 0.055, min(edge2.x, edge2.y));\n")
            TEXT("float rib = CoatStripe > 0.5 ? (1.0 - smoothstep(0.0, 0.045, abs(frac(UvA.y * 3.0) - 0.5))) : 0.0;\n")
            TEXT("float3 col = lerp(alb * BaseTint.rgb * (0.72 + 0.52 * rgh), float3(0.16, 0.17, 0.18), rib * 0.85);\n")
            TEXT("col *= lerp(0.58, 1.0, chamfer);\n")
            TEXT("outMetal = saturate(lerp(Coat.x, 0.88, rib));\n")
            TEXT("outRough = clamp(lerp(Coat.y * (0.75 + 0.45 * rgh), 0.34, rib), 0.18, 0.96);\n")
            TEXT("outNorm = normalize(float3(nxy * 0.85, 1.0));\n")
            TEXT("return col;\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_BaseColor)) return false;
        if (!Connect(Node, MP_Metallic, TEXT("outMetal"))) return false;
        if (!Connect(Node, MP_Roughness, TEXT("outRough"))) return false;
        if (!Connect(Node, MP_Normal, TEXT("outNorm"))) return false;
        Mat->SetUsageByFlag(MATUSAGE_Nanite, true);
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 5. Classic Metal Max 1 16-step 3D Raymarched Volumetric Fireball & Rolling Charcoal Mushroom Cloud (M_BlastCloud).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_BlastCloud"));
        Mat->BlendMode = BLEND_Translucent;
        Mat->TwoSided = false;
        Mat->SetShadingModel(MSM_Unlit);

        auto* CenterParam = Expression<UMaterialExpressionVectorParameter>(Mat, -1100, -240);
        CenterParam->ParameterName = TEXT("BlastCenter"); // XYZ = world center cm, W = radius cm
        CenterParam->DefaultValue = FLinearColor(0.f, 0.f, 200.f, 250.f);

        auto* Params = Expression<UMaterialExpressionVectorParameter>(Mat, -1100, -40);
        Params->ParameterName = TEXT("BlastParams"); // R = Age(0..1), G = Seed, B = SmokeLumScale, A = HeatBoost
        Params->DefaultValue = FLinearColor(0.15f, 0.f, 6800.f, 1.0f);

        auto* SunDir = Expression<UMaterialExpressionVectorParameter>(Mat, -1100, 160);
        SunDir->ParameterName = TEXT("SunDirWS");
        SunDir->DefaultValue = FLinearColor(0.55f, -0.62f, 0.56f, 1.f);

        auto* Pos = Expression<UMaterialExpressionWorldPosition>(Mat, -1100, 340);
        Pos->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
        auto* PixD = Expression<UMaterialExpressionPixelDepth>(Mat, -1100, 480);
        auto* ScnD = Expression<UMaterialExpressionSceneDepth>(Mat, -1100, 600);

        auto* VolTex = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -1100, 740);
        VolTex->ParameterName = TEXT("BlastVol");
        VolTex->Texture = BlastVolume;
        VolTex->SamplerType = SAMPLERTYPE_Masks;

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -420, 40);
        Node->Description = TEXT("16-step 3D volumetric blackbody fireball & rolling dieselpunk smoke");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("BlastCenter"), CenterParam, 0);
        WirePin(Node, TEXT("BlastRadius"), CenterParam, 4);
        WirePin(Node, TEXT("BlastParams"), Params, 0);
        WirePin(Node, TEXT("BlastHeat"), Params, 4);
        WirePin(Node, TEXT("SunDirWS"), SunDir, 0);
        WirePin(Node, TEXT("WorldCm"), Pos);
        WirePin(Node, TEXT("PixDepth"), PixD);
        WirePin(Node, TEXT("ScnDepth"), ScnD);
        WirePin(Node, TEXT("BlastVol"), VolTex);
        Node->AdditionalOutputs.Reset();
        FCustomOutput& OutAlpha = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutAlpha.OutputName = TEXT("outAlpha");
        OutAlpha.OutputType = CMOT_Float1;
        Node->Code =
            TEXT("float radCm = max(25.0, BlastRadius);\n")
            TEXT("float3 relPix = Parameters.WorldPosition_CamRelative;\n")
            TEXT("float pixDist = max(1.0, length(relPix));\n")
            TEXT("float3 ray = relPix / pixDist;\n")
            TEXT("float3 camPos = WorldCm - relPix;\n")
            TEXT("float3 camLocal = (camPos - BlastCenter.xyz) / radCm;\n")
            TEXT("float closest = -dot(ray, camLocal);\n")
            TEXT("float d2 = dot(camLocal, camLocal) - closest * closest;\n")
            TEXT("if (d2 >= 0.985) { outAlpha = 0.0; return float3(0.0, 0.0, 0.0); }\n")
            TEXT("float span = sqrt(max(0.0, 1.0 - d2));\n")
            TEXT("float tStart = max(0.0, closest - span);\n")
            TEXT("float sceneDistCm = pixDist * (ScnDepth / max(0.5, PixDepth));\n")
            TEXT("float tFinish = min(closest + span, sceneDistCm / radCm);\n")
            TEXT("if (tStart >= tFinish) { outAlpha = 0.0; return float3(0.0, 0.0, 0.0); }\n")
            TEXT("float age = saturate(BlastParams.x);\n")
            TEXT("float seed = BlastParams.y;\n")
            TEXT("float smokeScale = max(900.0, BlastParams.z);\n")
            TEXT("float heatBoost = max(0.0, BlastHeat);\n")
            TEXT("float stepLen = (tFinish - tStart) / 16.0;\n")
            TEXT("float jitter = frac(52.9829 * frac(dot(Parameters.SvPosition.xy, float2(0.06711, 0.005838))));\n")
            TEXT("float3 p = camLocal + ray * (tStart + stepLen * jitter);\n")
            TEXT("float3 adv = ray * stepLen;\n")
            TEXT("float3 accumCol = float3(0.0, 0.0, 0.0);\n")
            TEXT("float weight = 0.0;\n")
            TEXT("float hot = (1.0 - smoothstep(0.045, 0.50, age)) * heatBoost;\n")
            TEXT("float fade = 1.0 - smoothstep(0.30, 1.0, age);\n")
            TEXT("float3 flow = float3(0.043 * age + seed, 0.037 * age + seed * 0.816, -age * 0.58);\n")
            TEXT("float3 sunDir = normalize(SunDirWS.xyz + float3(0.0, 0.0, 0.001));\n")
            TEXT("for (int i = 0; i < 16; ++i)\n")
            TEXT("{\n")
            TEXT("    float3 puff = p * float3(1.0, 1.0, 1.06);\n")
            TEXT("    float dist = length(puff);\n")
            TEXT("    if (dist < 0.96)\n")
            TEXT("    {\n")
            TEXT("        float3 q1 = frac(puff * (0.62 + 0.22 * age) + flow);\n")
            TEXT("        float zS1 = q1.z * 64.0; float z0 = floor(zS1); float z1 = fmod(z0 + 1.0, 64.0);\n")
            TEXT("        float2 xy1 = clamp(q1.xy, 0.5 / 64.0, 63.5 / 64.0) * 0.125;\n")
            TEXT("        float3 v0 = Texture2DSampleLevel(BlastVol, BlastVolSampler, float2(fmod(z0, 8.0), floor(z0 * 0.125)) * 0.125 + xy1, 0.0).rgb;\n")
            TEXT("        float3 v1 = Texture2DSampleLevel(BlastVol, BlastVolSampler, float2(fmod(z1, 8.0), floor(z1 * 0.125)) * 0.125 + xy1, 0.0).rgb;\n")
            TEXT("        float3 sLow = lerp(v0, v1, zS1 - z0);\n")
            TEXT("        float3 q2 = frac(q1 * 2.75 + float3(0.0, 0.317, age * 0.25));\n")
            TEXT("        float zH = floor(q2.z * 64.0);\n")
            TEXT("        float2 xy2 = clamp(q2.xy, 0.5 / 64.0, 63.5 / 64.0) * 0.125;\n")
            TEXT("        float wisps = Texture2DSampleLevel(BlastVol, BlastVolSampler, float2(fmod(zH, 8.0), floor(zH * 0.125)) * 0.125 + xy2, 0.0).g;\n")
            TEXT("        float grit = sLow.r * 0.72 + wisps * 0.28;\n")
            TEXT("        float cloud = 0.635 - dist + (grit - 0.52) * 0.99 + 0.072 * p.z;\n")
            TEXT("        float density = smoothstep(-0.08, 0.36, cloud) * (1.0 - smoothstep(0.72, 0.975, dist));\n")
            TEXT("        float a = 1.0 - exp(-density * fade * stepLen * 6.6);\n")
            TEXT("        float burn = saturate(0.24 + 0.62 * hot + 0.66 * cloud + 0.78 * (wisps - 0.5) - age * 2.08);\n")
            TEXT("        float sunLit = saturate(0.5 + 0.5 * dot(normalize(puff + float3(0.0, 0.0, 0.08)), sunDir));\n")
            TEXT("        float shade = smoothstep(0.03, 1.08, 0.34 + p.z * 0.28 + sunLit * 0.32 + grit * 0.28 - cloud * 0.74);\n")
            TEXT("        float3 smokeNits = lerp(float3(0.024, 0.021, 0.019), float3(0.33, 0.27, 0.21), shade) * smokeScale;\n")
            TEXT("        float3 fireNits = (float3(7.4, 0.96, 0.06) * pow(burn, 3.25) + float3(10.5, 7.8, 3.1) * pow(burn, 9.2)) * (smokeScale * 2.2);\n")
            TEXT("        float3 val = smokeNits * (1.0 - burn) + fireNits;\n")
            TEXT("        accumCol += (1.0 - weight) * a * val;\n")
            TEXT("        weight += (1.0 - weight) * a;\n")
            TEXT("        if (weight > 0.972) break;\n")
            TEXT("    }\n")
            TEXT("    p += adv;\n")
            TEXT("}\n")
            TEXT("outAlpha = saturate(weight);\n")
            TEXT("return accumCol / max(0.0001, weight);\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_EmissiveColor)) return false;
        if (!Connect(Node, MP_Opacity, TEXT("outAlpha"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 6. Classic Metal Max 1 Cruciform Artillery Muzzle Starburst / Mach Shockwave Ring / Velocity Ember Streak (M_MuzzleStar).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_MuzzleStar"));
        Mat->BlendMode = BLEND_Additive;
        Mat->TwoSided = true;
        Mat->SetShadingModel(MSM_Unlit);

        auto* Color = Expression<UMaterialExpressionVectorParameter>(Mat, -900, -180);
        Color->ParameterName = TEXT("GlowColor");
        Color->DefaultValue = FLinearColor(28.f, 13.f, 2.8f, 1.f);

        auto* Params = Expression<UMaterialExpressionVectorParameter>(Mat, -900, 20);
        Params->ParameterName = TEXT("StarParams"); // R = Alpha, G = Mode(0=Star,1=ShockRing,2=Streak), B = Phase, A = Sharpness
        Params->DefaultValue = FLinearColor(1.0f, 0.0f, 0.0f, 1.0f);

        auto* UV = Expression<UMaterialExpressionTextureCoordinate>(Mat, -900, 200);

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -380, 0);
        Node->Description = TEXT("Metal Max 1 cruciform artillery starburst, Mach ring & ember streak");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("GlowColor"), Color);
        WirePin(Node, TEXT("StarParams"), Params, 0);
        WirePin(Node, TEXT("StarSharp"), Params, 4);
        WirePin(Node, TEXT("UvA"), UV);
        Node->Code =
            TEXT("float2 p = UvA * 2.0 - 1.0;\n")
            TEXT("float r = length(p) + 0.0001;\n")
            TEXT("float ang = atan2(p.y, p.x);\n")
            TEXT("float alpha = saturate(StarParams.x);\n")
            TEXT("float mode = StarParams.y;\n")
            TEXT("float phase = StarParams.z;\n")
            TEXT("float shape = 0.0;\n")
            TEXT("float coreHot = 0.0;\n")
            TEXT("if (mode < 0.5)\n")
            TEXT("{\n")
            TEXT("    // 4-point primary artillery cross spikes + 45-deg secondary spikes + fine Mach needles.\n")
            TEXT("    float s4 = pow(saturate(1.0 - min(abs(p.x), abs(p.y)) * (5.6 * max(0.6, StarSharp))), 2.3) * (1.0 - smoothstep(0.04, 0.98, r));\n")
            TEXT("    float d1 = abs(p.x - p.y) * 0.7071; float d2 = abs(p.x + p.y) * 0.7071;\n")
            TEXT("    float s8 = pow(saturate(1.0 - min(d1, d2) * 8.8), 2.5) * (1.0 - smoothstep(0.04, 0.72, r));\n")
            TEXT("    float needles = pow(0.5 + 0.5 * cos(ang * 12.0 + phase), 8.0) * exp(-r * 3.8) * (1.0 - smoothstep(0.4, 0.96, r));\n")
            TEXT("    coreHot = exp(-r * 8.2);\n")
            TEXT("    shape = s4 * 1.15 + s8 * 0.72 + needles * 0.48 + coreHot * 1.65;\n")
            TEXT("}\n")
            TEXT("else if (mode < 1.5)\n")
            TEXT("{\n")
            TEXT("    // Crisp expanding supersonic shockwave condensation ring.\n")
            TEXT("    float ring = exp(-pow((r - 0.74) * 14.5, 2.0)) * (1.0 - smoothstep(0.90, 0.99, r));\n")
            TEXT("    float spokes = 0.72 + 0.28 * cos(ang * 10.0 + phase);\n")
            TEXT("    coreHot = ring * 0.55;\n")
            TEXT("    shape = ring * spokes * 1.4;\n")
            TEXT("}\n")
            TEXT("else\n")
            TEXT("{\n")
            TEXT("    // Velocity-stretched incandescent cinder / armor-piercing tracer needle.\n")
            TEXT("    float taper = 16.0 + 18.0 * saturate(0.5 - p.x * 0.5);\n")
            TEXT("    float needle = exp(-abs(p.y) * taper) * smoothstep(-0.98, -0.10, p.x) * (1.0 - smoothstep(0.38, 0.98, p.x));\n")
            TEXT("    coreHot = needle * smoothstep(0.0, 0.65, p.x);\n")
            TEXT("    shape = needle * 1.7;\n")
            TEXT("}\n")
            TEXT("float maxC = max(GlowColor.r, max(GlowColor.g, GlowColor.b));\n")
            TEXT("float3 hotWhite = float3(1.0, 0.97, 0.90) * maxC;\n")
            TEXT("float3 col = lerp(GlowColor.rgb, hotWhite, saturate(coreHot * 1.25));\n")
            TEXT("return col * (shape * alpha * 4200.0);\n");

        if (!Connect(Node, MP_EmissiveColor)) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 7. Billowing Propellant Gun-Smoke Ring & ATM Missile Contrail Puff Material (M_SmokePlume).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_SmokePlume"));
        Mat->BlendMode = BLEND_Translucent;
        Mat->TwoSided = true;
        Mat->SetShadingModel(MSM_Unlit);

        auto* Tint = Expression<UMaterialExpressionVectorParameter>(Mat, -950, -180);
        Tint->ParameterName = TEXT("SmokeTint"); // RGB = linear smoke albedo, A = SunSmokeScale nits
        Tint->DefaultValue = FLinearColor(0.34f, 0.32f, 0.29f, 6800.f);

        auto* Params = Expression<UMaterialExpressionVectorParameter>(Mat, -950, 20);
        Params->ParameterName = TEXT("SmokeParams"); // R = Alpha, G = Age(0..1), B = Seed, A = InnerGlow(0..1)
        Params->DefaultValue = FLinearColor(0.75f, 0.2f, 0.f, 0.f);

        auto* UV = Expression<UMaterialExpressionTextureCoordinate>(Mat, -950, 200);
        auto* PixD = Expression<UMaterialExpressionPixelDepth>(Mat, -950, 320);
        auto* ScnD = Expression<UMaterialExpressionSceneDepth>(Mat, -950, 440);
        auto* VolTex = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -950, 560);
        VolTex->ParameterName = TEXT("BlastVol");
        VolTex->Texture = BlastVolume;
        VolTex->SamplerType = SAMPLERTYPE_Masks;

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -400, 40);
        Node->Description = TEXT("Sunlit billowing propellant & contrail smoke puff");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("SmokeTint"), Tint, 0);
        WirePin(Node, TEXT("SmokeScale"), Tint, 4);
        WirePin(Node, TEXT("SmokeParams"), Params, 0);
        WirePin(Node, TEXT("InnerGlow"), Params, 4);
        WirePin(Node, TEXT("UvA"), UV);
        WirePin(Node, TEXT("PixDepth"), PixD);
        WirePin(Node, TEXT("ScnDepth"), ScnD);
        WirePin(Node, TEXT("BlastVol"), VolTex);
        Node->AdditionalOutputs.Reset();
        FCustomOutput& OutAlpha = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutAlpha.OutputName = TEXT("outAlpha");
        OutAlpha.OutputType = CMOT_Float1;
        Node->Code =
            TEXT("float2 p = UvA * 2.0 - 1.0;\n")
            TEXT("float r = length(p);\n")
            TEXT("if (r >= 0.99) { outAlpha = 0.0; return float3(0.0, 0.0, 0.0); }\n")
            TEXT("float alpha = saturate(SmokeParams.x);\n")
            TEXT("float age = saturate(SmokeParams.y);\n")
            TEXT("float seed = SmokeParams.z;\n")
            TEXT("float slice = floor(frac(seed * 0.37 + age * 0.12) * 64.0);\n")
            TEXT("float2 tile = float2(fmod(slice, 8.0), floor(slice * 0.125)) * 0.125;\n")
            TEXT("float2 q1 = clamp(frac(UvA * 0.85 + float2(seed, -age * 0.28)), 0.5 / 64.0, 63.5 / 64.0) * 0.125;\n")
            TEXT("float2 q2 = clamp(frac(UvA * 1.90 + float2(-seed * 0.7, age * 0.42)), 0.5 / 64.0, 63.5 / 64.0) * 0.125;\n")
            TEXT("float3 n1 = Texture2DSampleLevel(BlastVol, BlastVolSampler, tile + q1, 0.0).rgb;\n")
            TEXT("float3 n2 = Texture2DSampleLevel(BlastVol, BlastVolSampler, tile + q2, 0.0).rgb;\n")
            TEXT("float billow = n1.r * 0.66 + n2.g * 0.34;\n")
            TEXT("float puff = smoothstep(0.0, 0.42, 0.74 - r + (billow - 0.5) * 0.64) * (1.0 - smoothstep(0.64, 0.98, r));\n")
            TEXT("float softDepth = saturate((ScnDepth - PixDepth) / 45.0);\n")
            TEXT("outAlpha = saturate(puff * alpha * softDepth);\n")
            TEXT("float topLit = saturate(0.46 - p.y * 0.36 + (billow - 0.46) * 0.58);\n")
            TEXT("float3 shaded = lerp(SmokeTint.rgb * 0.22, SmokeTint.rgb * 1.25, topLit) * max(900.0, SmokeScale);\n")
            TEXT("float3 ember = float3(1.0, 0.42, 0.08) * (max(0.0, InnerGlow) * exp(-r * 3.4) * max(900.0, SmokeScale) * 5.5);\n")
            TEXT("return shaded + ember;\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_EmissiveColor)) return false;
        if (!Connect(Node, MP_Opacity, TEXT("outAlpha"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 8. Persistent Charred Blast Crater & Bullet-Pit Scorch Decal (M_CraterDecal).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_CraterDecal"));
        Mat->MaterialDomain = MD_DeferredDecal;
        Mat->BlendMode = BLEND_Translucent;
        Mat->DecalBlendMode = DBM_Translucent;

        auto* Params = Expression<UMaterialExpressionVectorParameter>(Mat, -850, -120);
        Params->ParameterName = TEXT("CraterParams"); // R = Alpha, G = Seed, B = RimDust, A = Roughness
        Params->DefaultValue = FLinearColor(0.92f, 0.f, 0.14f, 0.94f);
        auto* UV = Expression<UMaterialExpressionTextureCoordinate>(Mat, -850, 100);
        auto* Grime = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -850, 260);
        Grime->ParameterName = TEXT("GrimeTex");
        Grime->Texture = RustRough;
        Grime->SamplerType = SAMPLERTYPE_Masks;

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -360, 0);
        Node->Description = TEXT("Charred blast crater & radial soot ejecta decal");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("CraterParams"), Params, 0);
        WirePin(Node, TEXT("CraterRough"), Params, 4);
        WirePin(Node, TEXT("UvA"), UV);
        WirePin(Node, TEXT("GrimeTex"), Grime);
        Node->AdditionalOutputs.Reset();
        FCustomOutput& OutAlpha = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutAlpha.OutputName = TEXT("outAlpha");
        OutAlpha.OutputType = CMOT_Float1;
        FCustomOutput& OutRough = Node->AdditionalOutputs.AddDefaulted_GetRef();
        OutRough.OutputName = TEXT("outRough");
        OutRough.OutputType = CMOT_Float1;
        Node->Code =
            TEXT("float2 p = UvA * 2.0 - 1.0;\n")
            TEXT("float r = length(p);\n")
            TEXT("float ang = atan2(p.y, p.x);\n")
            TEXT("float n1 = Texture2DSample(GrimeTex, GrimeTexSampler, UvA * 2.1 + CraterParams.y).r;\n")
            TEXT("float n2 = Texture2DSample(GrimeTex, GrimeTexSampler, float2(ang * 0.6366, r * 1.4) + CraterParams.y * 1.7).r;\n")
            TEXT("float rays = pow(0.5 + 0.5 * cos(ang * 14.0 + n1 * 5.5 + CraterParams.y * 6.28), 2.2) * (1.0 - smoothstep(0.28, 0.96, r));\n")
            TEXT("float pit = 1.0 - smoothstep(0.14, 0.48, r + (n1 - 0.5) * 0.18);\n")
            TEXT("float rim = smoothstep(0.20, 0.36, r) * (1.0 - smoothstep(0.42, 0.72, r + (n2 - 0.5) * 0.16));\n")
            TEXT("float mask = saturate((pit * 1.05 + rim * 0.72 + rays * n2 * 0.78) * (1.0 - smoothstep(0.76, 0.99, r)));\n")
            TEXT("outAlpha = mask * saturate(CraterParams.x);\n")
            TEXT("outRough = clamp(CraterRough, 0.75, 0.98);\n")
            TEXT("float3 soot = float3(0.012, 0.011, 0.010);\n")
            TEXT("float3 scorchRim = float3(0.14, 0.12, 0.10) * (0.65 + 0.75 * n1) + CraterParams.z * float3(0.12, 0.10, 0.08);\n")
            TEXT("return lerp(soot, scorchRim, saturate(rim * 0.85 * (1.0 - pit)));\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_BaseColor)) return false;
        if (!Connect(Node, MP_Roughness, TEXT("outRough"))) return false;
        if (!Connect(Node, MP_Opacity, TEXT("outAlpha"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // 9. Machined 3D Ordnance PBR + Incandescent Tracer/Rocket-Throat Material (M_Ordnance).
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_Ordnance"));
        Mat->BlendMode = BLEND_Opaque;
        Mat->SetShadingModel(MSM_DefaultLit);
        Mat->SetUsageByFlag(MATUSAGE_Nanite, true);

        auto* VCol = Expression<UMaterialExpressionVertexColor>(Mat, -800, -120);
        auto* Aux = Expression<UMaterialExpressionTextureCoordinate>(Mat, -800, 80);
        Aux->CoordinateIndex = 1; // X = Metallic, Y = Roughness

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -360, 0);
        Node->Description = TEXT("Machined artillery shell, finned ATM missile & brass casing PBR");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("VCol"), VCol, 0);
        WirePin(Node, TEXT("TracerHeat"), VCol, 4);
        WirePin(Node, TEXT("Aux"), Aux);
        Node->AdditionalOutputs.Reset();
        auto AddOut = [&](const TCHAR* Name, ECustomMaterialOutputType Type) {
            FCustomOutput& O = Node->AdditionalOutputs.AddDefaulted_GetRef();
            O.OutputName = Name;
            O.OutputType = Type;
        };
        AddOut(TEXT("outMetal"), CMOT_Float1);
        AddOut(TEXT("outRough"), CMOT_Float1);
        AddOut(TEXT("outEmit"), CMOT_Float3);
        Node->Code =
            TEXT("outMetal = saturate(Aux.x);\n")
            TEXT("outRough = clamp(Aux.y, 0.12, 0.95);\n")
            TEXT("float h = saturate(TracerHeat);\n")
            TEXT("outEmit = float3(1.0, 0.48, 0.10) * (h * h * 85000.0);\n")
            TEXT("return VCol.rgb;\n");
        Node->RebuildOutputs();

        if (!Connect(Node, MP_BaseColor)) return false;
        if (!Connect(Node, MP_Metallic, TEXT("outMetal"))) return false;
        if (!Connect(Node, MP_Roughness, TEXT("outRough"))) return false;
        if (!Connect(Node, MP_EmissiveColor, TEXT("outEmit"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }
    return true;
}

static UMaterial* Master(const FString& Kind, const FMaps& Maps, UTexture2D* WaterWaveN, UTexture2D* WaterNoise)
{
    const FString Folder = FPaths::ProjectDir() / TEXT("Shaders");
    FString Code;
    if (!FFileHelper::LoadFileToString(Code, *(Folder / (Kind + TEXT(".hlsl"))))) return nullptr;
    UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_") + Kind);
    const bool bSky = Kind == TEXT("Sky"), bWater = Kind == TEXT("Reservoir");
    const bool bMask = Maps.Contains(TEXT("Cutout"));
    const bool bFoliage = bMask || Kind == TEXT("Grass") || Kind == TEXT("Rush");
    const bool bAnimate = bFoliage || bWater || Kind == TEXT("Spillway");
    const bool bHasNormal = bWater || Kind == TEXT("Terrain") || Kind == TEXT("Patina") ||
        Kind == TEXT("Bedrock") || Kind == TEXT("Spillway") || Kind == TEXT("Range") ||
        Kind == TEXT("Grass") || Kind == TEXT("Canvas") || Kind == TEXT("Glass") || Kind == TEXT("Heliostat");

    Mat->BlendMode = bMask ? BLEND_Masked : BLEND_Opaque;
    Mat->TwoSided = bFoliage || bSky || Kind == TEXT("Canvas") || Kind == TEXT("Cloth") || Kind == TEXT("Hair") ||
        Kind == TEXT("Face") || Kind == TEXT("Eyes") || Kind == TEXT("Ink") || Kind == TEXT("Spillway");
    Mat->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes, bFoliage || Kind == TEXT("Patina") ||
        Kind == TEXT("Bedrock") || Kind == TEXT("Armor") || Kind == TEXT("Solid") ||
        Kind == TEXT("Canvas") || Kind == TEXT("Glass") || Kind == TEXT("Heliostat"));
    Mat->SetUsageByFlag(MATUSAGE_Nanite, !bSky && !bWater && !bMask && !bAnimate);
    Mat->bIsSky = bSky;
    Mat->OpacityMaskClipValue = .34f;
    if (bWater)
    {
        // Fix 90-degree wave normal rotation & enable true shallow-feathered 1.333 refraction!
        Mat->bTangentSpaceNormal = false;
        Mat->RefractionMethod = RM_IndexOfRefraction;
    }
    Mat->SetShadingModel(bSky ? MSM_Unlit : (bWater ? MSM_SingleLayerWater :
                          (bFoliage ? MSM_TwoSidedFoliage : MSM_DefaultLit)));

    auto* V = Expression<UMaterialExpressionTextureCoordinate>(Mat, -1650, -280);
    auto* Aux = Expression<UMaterialExpressionTextureCoordinate>(Mat, -1650, -120);
    Aux->CoordinateIndex = 1;
    auto* Paint = Expression<UMaterialExpressionVertexColor>(Mat, -1650, 50);
    auto* Clock = Expression<UMaterialExpressionTime>(Mat, -1650, 330);
    auto* Position = Expression<UMaterialExpressionWorldPosition>(Mat, -1650, 460);
    Position->WorldPositionShaderOffset = WPT_ExcludeAllShaderOffsets;
    auto* PixNormal = Expression<UMaterialExpressionVertexNormalWS>(Mat, -1650, 560);
    auto* Tint = Expression<UMaterialExpressionVectorParameter>(Mat, -1650, 680);
    Tint->ParameterName = TEXT("BaseTint");
    Tint->DefaultValue = FLinearColor::White;
    auto* Coat = Expression<UMaterialExpressionVectorParameter>(Mat, -1650, 910);
    Coat->ParameterName = TEXT("Coat");
    Coat->DefaultValue = FLinearColor(0.f, .7f, 1.f);

    TMap<FString, UMaterialExpressionTextureObjectParameter*> Textures;
    int32 Y = -420;
    for (const auto& Pair : Maps)
    {
        auto* Input = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -2020, Y);
        Input->ParameterName = FName(*Pair.Key);
        Input->Texture = Pair.Value;
        Input->SamplerType = Pair.Value->SRGB ? SAMPLERTYPE_Color :
            (Pair.Value->CompressionSettings == TC_HDR ? SAMPLERTYPE_LinearColor : SAMPLERTYPE_Masks);
        Textures.Add(Pair.Key, Input);
        Y += 240;
    }

    UMaterialExpression* WaterDepthCm = nullptr;
    UMaterialExpression* WaterCamVec = nullptr;
    UMaterialExpressionTextureObjectParameter* WaterWaveParam = nullptr;
    UMaterialExpressionTextureObjectParameter* WaterNoiseParam = nullptr;
    if (bWater)
    {
        WaterDepthCm = BuildWaterDepthCm(Mat);
        WaterCamVec = Expression<UMaterialExpressionCameraVectorWS>(Mat, -1650, 1040);
        WaterWaveParam = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -2020, 760);
        WaterWaveParam->ParameterName = TEXT("WaterWaveN");
        WaterWaveParam->Texture = WaterWaveN;
        WaterWaveParam->SamplerType = SAMPLERTYPE_Masks;

        WaterNoiseParam = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -2020, 980);
        WaterNoiseParam->ParameterName = TEXT("WaterNoise");
        WaterNoiseParam->Texture = WaterNoise;
        WaterNoiseParam->SamplerType = SAMPLERTYPE_Masks;

        WaterVolume(Mat, WaterNoiseParam, WaterDepthCm, Position, Clock);
    }

    // Single-pass Custom node with AdditionalOutputs: executes shader math & texture fetches 1x per pixel!
    auto* Base = Expression<UMaterialExpressionCustom>(Mat, -900, -180);
    Base->Description = Kind + TEXT(" single-pass PBR");
    Base->OutputType = CMOT_Float3;
    Base->Inputs.Reset();
    auto Pin = [&](UMaterialExpressionCustom* Node, FName Name, UMaterialExpression* In, int32 Index = 0)
    {
        FCustomInput& Arg = Node->Inputs.AddDefaulted_GetRef();
        Arg.InputName = Name;
        Arg.Input.Connect(Index, In);
    };
    Pin(Base, TEXT("UvA"), V);
    Pin(Base, TEXT("UvB"), Aux);
    Pin(Base, TEXT("VertexTint"), Paint);
    Pin(Base, TEXT("Fourth"), Paint, 4);
    Pin(Base, TEXT("TickTime"), Clock);
    Pin(Base, TEXT("WorldCm"), Position);
    Pin(Base, TEXT("PixNormalWS"), PixNormal);
    Pin(Base, TEXT("InkColor"), Tint);
    Pin(Base, TEXT("Coating"), Coat);
    for (const auto& T : Textures) Pin(Base, FName(*T.Key), T.Value);
    if (bWater)
    {
        Pin(Base, TEXT("WaterDepthCm"), WaterDepthCm);
        Pin(Base, TEXT("CamVecWS"), WaterCamVec);
        Pin(Base, TEXT("WaterWaveN"), WaterWaveParam);
        Pin(Base, TEXT("WaterNoise"), WaterNoiseParam);
    }

    Base->AdditionalOutputs.Reset();
    auto AddOut = [&](const TCHAR* Name, ECustomMaterialOutputType Type) {
        FCustomOutput& Out = Base->AdditionalOutputs.AddDefaulted_GetRef();
        Out.OutputName = Name;
        Out.OutputType = Type;
    };
    AddOut(TEXT("outFinish"), CMOT_Float3);
    AddOut(TEXT("outBump"), CMOT_Float3);
    AddOut(TEXT("outCoverage"), CMOT_Float1);
    AddOut(TEXT("outAO"), CMOT_Float1);
    AddOut(TEXT("outIOR"), CMOT_Float1);
    AddOut(TEXT("outReflect"), CMOT_Float3);

    Base->Code =
        TEXT("#define UE_MATERIAL 1\n")
        TEXT("float3 hue = InkColor.rgb;\n")
        TEXT("float3 finish = float3(Coating.xy, 0.41);\n")
        TEXT("float coverage = 1.0;\n")
        TEXT("float ao = 1.0;\n")
        TEXT("float3 bump = float3(0,0,1);\n")
        TEXT("float3 waterReflect = float3(0,0,0);\n")
        + Code +
        TEXT("\n#undef UE_MATERIAL\n")
        TEXT("outFinish = finish;\n")
        TEXT("outBump = bump;\n")
        TEXT("outCoverage = coverage;\n")
        TEXT("outAO = ao;\n")
        TEXT("outReflect = waterReflect;\n")
        + (bWater ? FString(TEXT("outIOR = lerp(1.0, 1.333, saturate(WaterDepthCm / 22.0));\n"))
                  : FString(TEXT("outIOR = 1.0;\n")))
        + TEXT("return hue;\n");
    Base->RebuildOutputs();

    if (!Connect(Base, bSky ? MP_EmissiveColor : MP_BaseColor)) return nullptr;
    if (!bSky)
    {
        if (bWater && !Connect(Base, MP_EmissiveColor, TEXT("outReflect"))) return nullptr;
        const EMaterialProperty Channels[] = {MP_Metallic, MP_Roughness, MP_Specular};
        for (int32 I = 0; I < 3; ++I)
        {
            auto* Mask = Expression<UMaterialExpressionComponentMask>(Mat, -330, 80 + 130 * I);
            Mask->R = I == 0;
            Mask->G = I == 1;
            Mask->B = I == 2;
            Mask->A = false;
            if (!UMaterialEditingLibrary::ConnectMaterialExpressions(Base, TEXT("outFinish"), Mask, FString()))
                return nullptr;
            if (!Connect(Mask, Channels[I])) return nullptr;
        }
        if (bHasNormal && !Connect(Base, MP_Normal, TEXT("outBump"))) return nullptr;
        if (!bWater && !Connect(Base, MP_AmbientOcclusion, TEXT("outAO"))) return nullptr;
        if (bMask && !Connect(Base, MP_OpacityMask, TEXT("outCoverage"))) return nullptr;
        if (bWater && !Connect(Base, MP_Refraction, TEXT("outIOR"))) return nullptr;
        if (bFoliage)
        {
            auto* Half = Expression<UMaterialExpressionConstant>(Mat, -420, 620);
            Half->R = 0.51f;
            auto* Sub = Expression<UMaterialExpressionMultiply>(Mat, -260, 560);
            Sub->A.Connect(0, Base);
            Sub->B.Connect(0, Half);
            if (!Connect(Sub, MP_SubsurfaceColor)) return nullptr;
        }
    }
    if (bAnimate)
    {
        FString Offset;
        if (!FFileHelper::LoadFileToString(Offset, *(Folder / TEXT("Motion.hlsl")))) return nullptr;
        Offset = TEXT("#define RW_") + Kind + TEXT(" 1\n") + Offset + TEXT("\n#undef RW_") + Kind + TEXT("\n");
        auto* Movement = Expression<UMaterialExpressionCustom>(Mat, -900, -760);
        Movement->Description = TEXT("Displacement in cm");
        Movement->OutputType = CMOT_Float3;
        Movement->Inputs.Reset();
        Pin(Movement, TEXT("UvA"), V);
        Pin(Movement, TEXT("UvB"), Aux);
        Pin(Movement, TEXT("VertexTint"), Paint);
        Pin(Movement, TEXT("Fourth"), Paint, 4);
        Pin(Movement, TEXT("TickTime"), Clock);
        Pin(Movement, TEXT("WorldCm"), Position);
        Movement->Code = Offset;
        if (!Connect(Movement, MP_WorldPositionOffset)) return nullptr;
    }
    Mat->PostEditChange();
    return SaveArt(Mat) ? Mat : nullptr;
}

bool CreateSurfaces(const FDocument& Catalog, FSurfaces& Materials)
{
    FMaps Cache;
    TMap<FString, UMaterial*> Masters;
    UTexture2D* WaterWaveN = nullptr;
    UTexture2D* WaterNoise = nullptr;
    UTexture2D* BlastVolume = nullptr;
    if (!CreateWaterTextures(WaterWaveN, WaterNoise)) return false;
    if (!CreateBlastVolumeTexture(BlastVolume)) return false;

    auto EnsureTex = [&](const FString& Path) -> UTexture2D* {
        if (UTexture2D** Found = Cache.Find(Path)) return *Found;
        UTexture2D* Tex = ReadTexture(Path);
        if (Tex) Cache.Add(Path, Tex);
        return Tex;
    };

    for (const auto& Pair : Catalog->Values)
    {
        const FString MaterialId(Pair.Key.ToView());
        const auto& Spec = Pair.Value->AsObject();
        const FString Kind = Spec->GetStringField(TEXT("type"));
        FMaps Maps;
        for (const auto& Source : Spec->GetObjectField(TEXT("textures"))->Values)
        {
            const FString Path = Source.Value->AsString();
            UTexture2D* Texture = EnsureTex(Path);
            if (!Texture) return false;
            Maps.Add(FString(Source.Key.ToView()), Texture);
        }
        if (!Masters.Contains(Kind))
        {
            UMaterial* Parent = Master(Kind, Maps, WaterWaveN, WaterNoise);
            if (!Parent)
            {
                UE_LOG(LogTemp, Error, TEXT("Failed to create master %s"), *Kind);
                return false;
            }
            Masters.Add(Kind, Parent);
        }
        auto* Instance = NewArt<UMaterialInstanceConstant>(SurfacePath(MaterialId));
        Instance->SetParentEditorOnly(Masters.FindChecked(Kind), false);
        const auto& RGB = Spec->GetArrayField(TEXT("tint"));
        const FLinearColor Tint(float(RGB[0]->AsNumber()), float(RGB[1]->AsNumber()), float(RGB[2]->AsNumber()));
        const FLinearColor Coat(float(Spec->GetNumberField(TEXT("metal"))), float(Spec->GetNumberField(TEXT("rough"))),
                                float(Spec->GetNumberField(TEXT("scale"))));
        Instance->SetVectorParameterValueEditorOnly(FMaterialParameterInfo(TEXT("BaseTint")), Tint);
        Instance->SetVectorParameterValueEditorOnly(FMaterialParameterInfo(TEXT("Coat")), Coat);
        for (const auto& Map : Maps)
        {
            Instance->SetTextureParameterValueEditorOnly(FMaterialParameterInfo(FName(*Map.Key)), Map.Value);
        }
        Instance->PostEditChange();
        if (!SaveArt(Instance)) return false;
        Materials.Add(MaterialId, Instance);
    }

    UTexture2D* ConcAlb = EnsureTex(TEXT("textures/chipped_concrete/albedo.jpg"));
    UTexture2D* ConcNorm = EnsureTex(TEXT("textures/chipped_concrete/normal.jpg"));
    UTexture2D* ConcRough = EnsureTex(TEXT("textures/chipped_concrete/roughness.jpg"));
    UTexture2D* RustRough = EnsureTex(TEXT("textures/rust_coarse_01/roughness.jpg"));
    if (!ConcAlb || !ConcNorm || !ConcRough || !RustRough || !BlastVolume) return false;
    if (!CreateExtraMaterials(ConcAlb, ConcNorm, ConcRough, RustRough, BlastVolume)) return false;

    FAssetCompilingManager::Get().FinishAllCompilation();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_ART masters=%d textures=%d"), Masters.Num(), Cache.Num() + 3);
    return true;
}
}
