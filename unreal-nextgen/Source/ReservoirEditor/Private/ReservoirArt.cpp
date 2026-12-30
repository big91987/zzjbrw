#include "ReservoirArt.h"

#include <cmath>
#include "AssetCompilingManager.h"
#include "Engine/Texture2D.h"
#include "Engine/VolumeTexture.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "MaterialDomain.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionComponentMask.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionMax.h"
#include "Materials/MaterialExpressionMultiply.h"
#include "Materials/MaterialExpressionPixelDepth.h"
#include "Materials/MaterialExpressionPreviousFrameSwitch.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionSceneDepth.h"
#include "Materials/MaterialExpressionCameraVectorWS.h"
#include "Materials/MaterialExpressionSceneDepthWithoutWater.h"
#include "Materials/MaterialExpressionSkyAtmosphereLightDirection.h"
#include "Materials/MaterialExpressionSingleLayerWaterMaterialOutput.h"
#include "Materials/MaterialExpressionSubtract.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionThinTranslucentMaterialOutput.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/MaterialParameters.h"

namespace Reservoir
{
using FMaps = TMap<FString, UTexture2D*>;

// A scan's folder describes the material, never the encoding of its channels.
static TextureCompressionSettings TextureFormat(const FString& Slot)
{
    if (Slot == TEXT("Panorama")) return TC_HDR;
    if (Slot == TEXT("NormalMap") || Slot == TEXT("Bump") || Slot == TEXT("Fissure") ||
        Slot.EndsWith(TEXT("N"), ESearchCase::CaseSensitive)) return TC_Normalmap;
    if (Slot == TEXT("ARM") || Slot == TEXT("Rust") || Slot == TEXT("Grain") || Slot == TEXT("Rough") ||
        Slot == TEXT("Cutout")) return TC_Masks;
    return TC_Default;
}

static UTexture2D* ReadTexture(const FString& Relative, TextureCompressionSettings Format)
{
    const FString Source = FPaths::ConvertRelativePathToFull(
        FPaths::ProjectDir() / TEXT("../godot/assets") / Relative);
    FImage Image;
    if (!FImageUtils::LoadImage(*Source, Image))
    {
        UE_LOG(LogTemp, Error, TEXT("Cannot decode %s"), *Source);
        return nullptr;
    }
    const bool bHDR = Format == TC_HDR;
    const bool bColor = Format == TC_Default;
    const bool bNormal = Format == TC_Normalmap;
    const FString Name = Relative.Replace(TEXT("/"), TEXT("_")).Replace(TEXT("."), TEXT("_"));
    UTexture2D* Texture = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_") + Name);
    if (bHDR)
    {
        Image.ChangeFormat(ERawImageFormat::RGBA16F, EGammaSpace::Linear);
    }
    else
    {
        // Keep mask and normal channel bytes. Only the colour samplers decode sRGB.
        Image.ChangeFormat(ERawImageFormat::BGRA8, bColor ? EGammaSpace::sRGB : Image.GammaSpace);
    }
    Texture->Source.Init(Image.SizeX, Image.SizeY, 1, 1, bHDR ? TSF_RGBA16F : TSF_BGRA8,
                         Image.RawData.GetData());
    Texture->SRGB = bColor;
    Texture->CompressionSettings = Format;
    Texture->LODGroup = bHDR ? TEXTUREGROUP_Skybox : bNormal ? TEXTUREGROUP_WorldNormalMap : TEXTUREGROUP_World;
    Texture->NeverStream = bHDR;
    Texture->PostEditChange();
    return SaveArt(Texture) ? Texture : nullptr;
}

static UTexture2D* CreateSurfaceField()
{
    // A neutral field lets the material preview and cook with the runtime's
    // signed, linear half-float format before a lake component exists.
    auto* Field = NewArt<UTexture2D>(TEXT("/Game/Reservoir/Textures/T_SurfaceField"));
    uint8 Still[4*4*8] = {};
    Field->Source.Init(4, 4, 1, 1, TSF_RGBA16F, Still);
    Field->SRGB = false;
    Field->CompressionSettings = TC_HDR;
    Field->MipGenSettings = TMGS_NoMipmaps;
    Field->Filter = TF_Bilinear;
    Field->PostEditChange();
    return SaveArt(Field) ? Field : nullptr;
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

static bool WaterVolume(UMaterial* Parent, UMaterialExpressionCustom* Surface, bool bJet)
{
    // UE uses inverse centimetres. Red attenuates sooner than green and blue.
    auto* Water = Expression<UMaterialExpressionSingleLayerWaterMaterialOutput>(Parent, 0, 1180);
    auto* Scatter = Expression<UMaterialExpressionConstant3Vector>(Parent, -380, 1080);
    Scatter->Constant = FLinearColor(.000145f, .000205f, .000219f);
    auto* Absorb = Expression<UMaterialExpressionConstant3Vector>(Parent, -380, 1220);
    Absorb->Constant = FLinearColor(.00260f, .00152f, .00135f);

    // The submerged scene already includes the bed's material and lighting.
    auto* Transmission = Expression<UMaterialExpressionConstant3Vector>(Parent, -380, 1500);
    Transmission->Constant = FLinearColor::White;
    auto Coefficient = [&](UMaterialExpression* Value, int Y) -> UMaterialExpression*
    {
        if (!bJet) return Value;
        // The air gap to the sluice wall does not absorb or scatter light
        // like a full column of reservoir water.
        auto* Adjust = Expression<UMaterialExpressionMultiply>(Parent, -180, Y);
        Adjust->A.Connect(0,Value);
        if (!UMaterialEditingLibrary::ConnectMaterialExpressions(
                Surface,TEXT("outWaterFraction"),Adjust,TEXT("B"))) return nullptr;
        return Adjust;
    };
    auto* Scattering=Coefficient(Scatter,1080);
    auto* Absorption=Coefficient(Absorb,1220);
    if (!Scattering || !Absorption) return false;
    Water->ScatteringCoefficients.Connect(0, Scattering);
    Water->AbsorptionCoefficients.Connect(0, Absorption);
    const int32 Phase=Surface->AdditionalOutputs.IndexOfByPredicate(
        [](const FCustomOutput& Output) {return Output.OutputName==TEXT("outPhaseG");});
    if (Phase==INDEX_NONE) return false;
    Water->PhaseG.Connect(Phase+1, Surface);
    Water->ColorScaleBehindWater.Connect(0, Transmission);
    return true;
}

static bool CreateExtraMaterials()
{
    auto WirePin = [](UMaterialExpressionCustom* Node, FName Name, UMaterialExpression* In, int32 OutIndex = 0)
    {
        FCustomInput& Arg = Node->Inputs.AddDefaulted_GetRef();
        Arg.InputName = Name;
        Arg.Input.Connect(OutIndex, In);
    };

    // Rasterize only the entry face. A second pass on the back face
    // would account for the same scattering path twice.
    {
        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_Beam"));
        Mat->BlendMode = BLEND_Additive;
        Mat->SetShadingModel(MSM_Unlit);
        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -340, 0);
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("WorldCm"), Expression<UMaterialExpressionWorldPosition>(Mat, -900, -420));
        WirePin(Node, TEXT("EyeCm"), Expression<UMaterialExpressionCameraPositionWS>(Mat, -900, -230));
        auto Parameter = [&](const TCHAR* Name, const TCHAR* AlphaName, int32 Y)
        {
            auto* V = Expression<UMaterialExpressionVectorParameter>(Mat, -900, Y);
            V->ParameterName = FName(Name);
            WirePin(Node, FName(Name), V);
            WirePin(Node, FName(AlphaName), V, 4);
        };
        Parameter(TEXT("StartCm"), TEXT("Radius"), 0);
        Parameter(TEXT("EndCm"), TEXT("Flux"), 210);
        Parameter(TEXT("Fog"), TEXT("Anisotropy"), 420);
        if (!FFileHelper::LoadFileToString(Node->Code, *(FPaths::ProjectDir()/TEXT("Shaders/Beam.hlsl")))) return false;
        Node->RebuildOutputs();
        if (!Connect(Node, MP_EmissiveColor)) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // Additive radiance is used only for an emitting arc or hot cinder.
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
        auto* Emissive = Expression<UMaterialExpressionMultiply>(Mat, -400, 20);
        Emissive->A.Connect(0, Color);
        Emissive->ConstB = 1000.f; // incoming radiance in kcd/m²
        if (!Connect(Emissive, MP_EmissiveColor)) return false;
        if (!Connect(Alpha, MP_Opacity)) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // The neutral texture describes the format during cooking. The component
    // supplies its own 3D concentration grid, updated by the simulation.
    {
        auto* Field = NewArt<UVolumeTexture>(TEXT("/Game/Reservoir/Textures/T_Aerosol"));
        uint8 Air[4*4*4*8] = {};
        Field->Source.Init(4, 4, 4, 1, TSF_RGBA16F, Air);
        Field->CompressionSettings = TC_HDR;
        Field->SRGB = false;
        Field->NeverStream = true;
        Field->MipGenSettings = TMGS_NoMipmaps;
        Field->AddressMode = TA_Clamp;
        Field->PostEditChange();
        if (!SaveArt(Field)) return false;

        UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_SmokePlume"));
        Mat->MaterialDomain = MD_Volume;
        Mat->BlendMode = BLEND_Additive;
        Mat->SetShadingModel(MSM_DefaultLit);
        Mat->SetUsageByFlag(MATUSAGE_HeterogeneousVolumes, true);
        auto* Texture = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -960, -540);
        Texture->ParameterName = TEXT("Aerosol");
        Texture->Texture = Field;
        Texture->SamplerType = SAMPLERTYPE_LinearColor;
        auto* World = Expression<UMaterialExpressionWorldPosition>(Mat, -960, -340);
        auto* Center = Expression<UMaterialExpressionVectorParameter>(Mat, -960, -160);
        Center->ParameterName = TEXT("CenterCm");
        auto* Inverse = Expression<UMaterialExpressionScalarParameter>(Mat, -960, 30);
        Inverse->ParameterName = TEXT("InvExtentCm");
        auto* Flame = Expression<UMaterialExpressionVectorParameter>(Mat, -960, 220);
        Flame->ParameterName = TEXT("FlameRGB");

        auto* Node = Expression<UMaterialExpressionCustom>(Mat, -400, 0);
        Node->Description = TEXT("Aerosol scattering, extinction and thermal radiance");
        Node->OutputType = CMOT_Float3;
        Node->Inputs.Reset();
        WirePin(Node, TEXT("Aerosol"), Texture);
        WirePin(Node, TEXT("WorldCm"), World);
        WirePin(Node, TEXT("CenterCm"), Center);
        WirePin(Node, TEXT("InvExtentCm"), Inverse);
        WirePin(Node, TEXT("FlameRGB"), Flame);
        for (FName Name : { FName(TEXT("extinction")), FName(TEXT("radiance")) })
        {
            auto& Out = Node->AdditionalOutputs.AddDefaulted_GetRef();
            Out.OutputName = Name;
            Out.OutputType = CMOT_Float3;
        }
        if (!FFileHelper::LoadFileToString(Node->Code, *(FPaths::ProjectDir() / TEXT("Shaders/Smoke.hlsl")))) return false;
        Node->RebuildOutputs();
        if (!Connect(Node, MP_BaseColor) || !Connect(Node, MP_SubsurfaceColor, TEXT("extinction")) ||
            !Connect(Node, MP_EmissiveColor, TEXT("radiance"))) return false;
        Mat->PostEditChange();
        if (!SaveArt(Mat)) return false;
    }

    // Machined 3D Ordnance PBR + Incandescent Tracer/Rocket-Throat Material (M_Ordnance).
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

static UMaterial* Master(const FString& Kind, const FMaps& Maps, UTexture2D* SurfaceField)
{
    const FString Folder = FPaths::ProjectDir() / TEXT("Shaders");
    FString Code;
    if (!FFileHelper::LoadFileToString(Code, *(Folder / (Kind + TEXT(".hlsl"))))) return nullptr;
    UMaterial* Mat = NewArt<UMaterial>(TEXT("/Game/Reservoir/Materials/M_") + Kind);
    const bool bSky = Kind == TEXT("Sky"), bWater = Kind == TEXT("Reservoir");
    const bool bJet = Kind == TEXT("Spillway");
    const bool bVolume = bWater || bJet;
    const bool bBank = Kind == TEXT("Terrain") || Kind == TEXT("Bedrock") ||
                       Kind == TEXT("Patina") || Kind == TEXT("Rush");
    const bool bMask = Maps.Contains(TEXT("Cutout"));
    const bool bCrown = Kind == TEXT("Leaves");
    const bool bArmor = Kind == TEXT("Armor");
    const bool bFoliage = bCrown || bMask || Kind == TEXT("Grass") || Kind == TEXT("Rush");
    const bool bAnimate = bFoliage || bVolume;
    const bool bHasNormal = bWater || Kind == TEXT("Terrain") || Kind == TEXT("Patina") ||
        Kind == TEXT("Bedrock") || bJet || Kind == TEXT("Range") ||
        Kind == TEXT("Grass") || Kind == TEXT("Canvas") || bArmor;
    const bool bGlass = Kind == TEXT("Glass");

    Mat->BlendMode = bGlass ? BLEND_Translucent : (bMask ? BLEND_Masked : BLEND_Opaque);
    if (bGlass)
    {
        Mat->TranslucencyLightingMode = TLM_SurfacePerPixelLighting;
        Mat->bAllowFrontLayerTranslucency = true;
        Mat->bOutputTranslucentVelocity = true;
    }
    Mat->TwoSided = bFoliage || bSky || Kind == TEXT("Canvas") || Kind == TEXT("Cloth") || Kind == TEXT("Hair") ||
        Kind == TEXT("Face") || Kind == TEXT("Eyes") || Kind == TEXT("Ink") || bJet;
    Mat->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes, bFoliage || Kind == TEXT("Patina") ||
        Kind == TEXT("Bedrock") || Kind == TEXT("Armor") || Kind == TEXT("Solid") ||
        Kind == TEXT("Canvas") || Kind == TEXT("Glass") || Kind == TEXT("Heliostat"));
    Mat->SetUsageByFlag(MATUSAGE_Nanite, !bSky && !bGlass && !bMask && !bAnimate);
    if (bCrown || Kind == TEXT("Grass")) Mat->MaxWorldPositionOffsetDisplacement = 18.f;
    Mat->bIsSky = bSky;
    Mat->OpacityMaskClipValue = .34f;
    if (Kind == TEXT("Patina") || Kind == TEXT("Terrain") || Kind == TEXT("Range")) Mat->bTangentSpaceNormal = false;
    if (bVolume)
    {
        // Distort with the wave normal only, keeping the bank in place at grazing angles.
        Mat->bTangentSpaceNormal = false;
        Mat->MaxWorldPositionOffsetDisplacement = 46.f;
    }
    if (bVolume)
    {
        Mat->RefractionMethod = RM_PixelNormalOffset;
    }
    Mat->SetShadingModel(bGlass ? MSM_ThinTranslucent : bSky ? MSM_Unlit : bVolume ? MSM_SingleLayerWater :
                         bArmor ? MSM_ClearCoat : bFoliage ? MSM_TwoSidedFoliage : MSM_DefaultLit);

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
            Pair.Value->CompressionSettings == TC_HDR ? SAMPLERTYPE_LinearColor :
            Pair.Value->CompressionSettings == TC_Normalmap ? SAMPLERTYPE_Normal : SAMPLERTYPE_Masks;
        Textures.Add(Pair.Key, Input);
        Y += 240;
    }

    UMaterialExpression* WaterDepthCm = nullptr;
    FString LakeWaves;
    UMaterialExpressionVectorParameter* Wind = nullptr;
    if (bAnimate && !bVolume)
    {
        Wind = Expression<UMaterialExpressionVectorParameter>(Mat, -1650, -650);
        Wind->ParameterName = TEXT("Breeze");
        Wind->bUseCustomPrimitiveData = true;
        Wind->PrimitiveDataIndex = 0;
    }
    auto FieldParameter = [&](FName Name, int32 Y)
    {
        auto* Map = Expression<UMaterialExpressionTextureObjectParameter>(Mat, -2020, Y);
        Map->ParameterName = Name;
        Map->Texture = SurfaceField;
        Map->SamplerType = SAMPLERTYPE_LinearColor;
        return Map;
    };
    UMaterialExpressionTextureObjectParameter *Field = nullptr, *Chop = nullptr, *Pool = nullptr;
    UMaterialExpressionVectorParameter *SurfaceUV = nullptr, *WindUV = nullptr, *PoolUV = nullptr;
    if (bVolume) WaterDepthCm = BuildWaterDepthCm(Mat);
    if (bWater || bBank)
    {
        if (!FFileHelper::LoadFileToString(LakeWaves, *(Folder / TEXT("LakeWaves.hlsl")))) return nullptr;
        Field = FieldParameter(TEXT("SurfaceField"), -820);
        SurfaceUV = Expression<UMaterialExpressionVectorParameter>(Mat, -2020, -1040);
        SurfaceUV->ParameterName = TEXT("SurfaceUV");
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
    if (bVolume)
    {
        Pin(Base, TEXT("WaterDepthCm"), WaterDepthCm);
        Pin(Base, TEXT("ToViewer"), Expression<UMaterialExpressionCameraVectorWS>(Mat, -2060, -1380));
        if (bWater) Pin(Base, TEXT("ToSun"), Expression<UMaterialExpressionSkyAtmosphereLightDirection>(Mat, -2060, -1480));
        Pin(Base, TEXT("RippleField"), FieldParameter(TEXT("RippleField"), -1880));
    }
    UMaterialExpressionVectorParameter* FlightTime = nullptr;
    if (bJet)
    {
        auto* Flow = Expression<UMaterialExpressionVectorParameter>(Mat, -2020, -1260);
        Flow->ParameterName = TEXT("Discharge");
        Pin(Base,TEXT("Discharge"),Flow,5);
        FlightTime = Expression<UMaterialExpressionVectorParameter>(Mat, -2020, -1520);
        FlightTime->ParameterName = TEXT("FlightTime");
        Pin(Base,TEXT("FlightTime"),FlightTime,5);
    }
    if (bBank || bWater)
    {
        Pin(Base, TEXT("SurfaceField"), Field);
        Pin(Base, TEXT("SurfaceUV"), SurfaceUV, 5);
    }
    if (bBank)
    {
        auto* Level = Expression<UMaterialExpressionScalarParameter>(Mat, -2020, -1260);
        Level->ParameterName = TEXT("WaterLevel");
        Level->DefaultValue = -10000.f;
        Pin(Base, TEXT("WaterLevel"), Level);
        FString Shore;
        if (!FFileHelper::LoadFileToString(Shore, *(Folder / TEXT("Shore.hlsl")))) return nullptr;
        LakeWaves += Shore;
    }
    if (bWater)
    {
        FString Plunge;
        if (!FFileHelper::LoadFileToString(Plunge, *(Folder / TEXT("Plunge.hlsl")))) return nullptr;
        LakeWaves += Plunge;
        Pool = FieldParameter(TEXT("PoolField"),-2440);
        PoolUV = Expression<UMaterialExpressionVectorParameter>(Mat,-2020,-2650);
        PoolUV->ParameterName = TEXT("PoolUV");
        Pin(Base,TEXT("PoolField"),Pool);
        Pin(Base,TEXT("PoolUV"),PoolUV,5);
        auto* Step = Expression<UMaterialExpressionScalarParameter>(Mat, -2020, -1260);
        Step->ParameterName = TEXT("SurfaceStep");
        Step->DefaultValue = 1.f;
        Pin(Base, TEXT("SurfaceStep"), Step);
        Chop = FieldParameter(TEXT("Chop"), -1660);
        WindUV = Expression<UMaterialExpressionVectorParameter>(Mat, -2020, -2100);
        WindUV->ParameterName = TEXT("WindUV");
        Pin(Base, TEXT("Chop"), Chop);
        Pin(Base, TEXT("WindUV"), WindUV, 5);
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
    if (bVolume) AddOut(TEXT("outRefraction"), CMOT_Float1);
    if (bVolume) AddOut(TEXT("outPhaseG"), CMOT_Float1);
    if (bJet) AddOut(TEXT("outWaterFraction"), CMOT_Float1);

    Base->Code =
        TEXT("#define UE_MATERIAL 1\n")
        TEXT("float3 hue = InkColor.rgb;\n")
        TEXT("float3 finish = float3(Coating.xy, 0.41);\n")
        TEXT("float coverage = 1.0;\n")
        TEXT("float ao = 1.0;\n")
        TEXT("float3 bump = float3(0,0,1);\n")
        + LakeWaves + Code +
        TEXT("\n#undef UE_MATERIAL\n")
        TEXT("outFinish = finish;\n")
        TEXT("outBump = bump;\n")
        TEXT("outCoverage = coverage;\n")
        TEXT("outAO = ao;\n")
        + (bJet ? FString(TEXT("outPhaseG = .79;\noutWaterFraction = saturate(filmCm / max(.01,WaterDepthCm));\n")
                          TEXT("outRefraction = 1.0 + (1.0 - coverage) * refraction;\n")) :
           bWater ? FString(TEXT("outPhaseG = phaseG;\noutRefraction = 1.0 + 0.13 * smoothstep(0.0, 65.0, WaterDepthCm);\n")) : FString())
        + TEXT("return hue;\n");
    Base->RebuildOutputs();
    if (bVolume && !WaterVolume(Mat, Base, bJet)) return nullptr;

    if (!Connect(Base, bSky ? MP_EmissiveColor : MP_BaseColor)) return nullptr;
    if (!bSky)
    {
        if ((bVolume || bGlass) && !Connect(Base, MP_Opacity, TEXT("outCoverage"))) return nullptr;
        if (bGlass)
        {
            auto* Glass = Expression<UMaterialExpressionThinTranslucentMaterialOutput>(Mat, -440, 1060);
            Glass->TransmittanceColor.Connect(0, Tint);
        }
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
        if (!bGlass && !bVolume && !Connect(Base, MP_AmbientOcclusion, TEXT("outAO"))) return nullptr;
        if (bMask && !Connect(Base, MP_OpacityMask, TEXT("outCoverage"))) return nullptr;
        if (bVolume && !Connect(Base, MP_Refraction, TEXT("outRefraction"))) return nullptr;
        if (bArmor)
        {
            auto* CoatRoughness = Expression<UMaterialExpressionConstant>(Mat, -320, 1060);
            CoatRoughness->R = .277f;
            if (!Connect(Base, MP_CustomData0, TEXT("outCoverage")) ||
                !Connect(CoatRoughness, MP_CustomData1)) return nullptr;
        }
        if (bFoliage)
        {
            auto* Half = Expression<UMaterialExpressionConstant>(Mat, -420, 620);
            Half->R = .51f;
            auto* Sub = Expression<UMaterialExpressionMultiply>(Mat, -260, 560);
            Sub->A.Connect(0, Base);
            Sub->B.Connect(0, Half);
            if (!Connect(Sub, MP_SubsurfaceColor)) return nullptr;
        }
    }
    if (bJet)
    {
        auto* XY = Expression<UMaterialExpressionTextureCoordinate>(Mat,-1820,-850);
        auto* ZT = Expression<UMaterialExpressionTextureCoordinate>(Mat,-1820,-970);
        XY->CoordinateIndex = 2;
        ZT->CoordinateIndex = 3;
        auto* Offset=Expression<UMaterialExpressionPreviousFrameSwitch>(Mat,-1230,-1060);
        Offset->CurrentFrame.Connect(1,FlightTime);
        Offset->PreviousFrame.Connect(2,FlightTime);
        auto* Motion = Expression<UMaterialExpressionCustom>(Mat,-900,-900);
        Motion->OutputType=CMOT_Float3;
        Motion->Inputs.Reset();
        Pin(Motion,TEXT("VelocityXY"),XY);
        Pin(Motion,TEXT("VelocityAge"),ZT);
        Pin(Motion,TEXT("Delta"),Offset);
        if (!FFileHelper::LoadFileToString(Motion->Code,*(Folder/TEXT("Outflow.hlsl")))) return nullptr;
        if (!Connect(Motion,MP_WorldPositionOffset)) return nullptr;
    }
    else if (bAnimate)
    {
        FString Offset;
        if (bWater)
        {
            if (!FFileHelper::LoadFileToString(Offset, *(Folder / TEXT("WindDisplacement.hlsl")))) return nullptr;
            Offset = LakeWaves + Offset;
        }
        else
        {
            if (!FFileHelper::LoadFileToString(Offset, *(Folder / TEXT("Motion.hlsl")))) return nullptr;
            Offset = TEXT("#define RW_") + Kind + TEXT(" 1\n") + Offset + TEXT("\n#undef RW_") + Kind + TEXT("\n");
        }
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
        if (bWater || Kind == TEXT("Rush"))
        {
            Pin(Movement, TEXT("SurfaceField"), Field);
            Pin(Movement, TEXT("SurfaceUV"), SurfaceUV, 5);
        }
        if (bWater)
        {
            Pin(Movement, TEXT("WindUV"), WindUV, 5);
            Pin(Movement, TEXT("Chop"), Chop);
            Pin(Movement,TEXT("PoolField"),Pool);
            Pin(Movement,TEXT("PoolUV"),PoolUV,5);
        }
        if (Wind) Pin(Movement, TEXT("Breeze"), Wind);
        Movement->Code = Offset;
        UMaterialExpression* Displacement = Movement;
        if (bWater)
        {
            auto* Old = Expression<UMaterialExpressionCustom>(Mat, -900, -1080);
            Old->Inputs.Reset();
            Old->OutputType = CMOT_Float3;
            Pin(Old, TEXT("WorldCm"), Position);
            Pin(Old, TEXT("UvA"), V);
            Pin(Old, TEXT("UvB"), Aux);
            Pin(Old, TEXT("SurfaceField"), FieldParameter(TEXT("PreviousHeight"), -1440));
            Pin(Old, TEXT("SurfaceUV"), SurfaceUV, 5);
            Pin(Old, TEXT("Chop"), FieldParameter(TEXT("PreviousChop"), -2320));
            Pin(Old, TEXT("WindUV"), WindUV, 5);
            Pin(Old,TEXT("PoolField"),FieldParameter(TEXT("PreviousPool"),-2880));
            Pin(Old,TEXT("PoolUV"),PoolUV,5);
            Old->Code = Offset;
            auto* Select = Expression<UMaterialExpressionPreviousFrameSwitch>(Mat, -420, -780);
            Select->CurrentFrame.Connect(0, Movement);
            Select->PreviousFrame.Connect(0, Old);
            Displacement = Select;
        }
        if (!Connect(Displacement, MP_WorldPositionOffset)) return nullptr;
    }
    if (bVolume && (UMaterialEditingLibrary::GetMaterialPropertyInputNode(Mat, MP_Opacity) != Base ||
                   UMaterialEditingLibrary::GetMaterialPropertyInputNode(Mat, MP_Normal) != Base ||
                   UMaterialEditingLibrary::GetMaterialPropertyInputNode(Mat, MP_Refraction) != Base ||
                   UMaterialEditingLibrary::GetMaterialPropertyInputNode(Mat, MP_EmissiveColor)))
    {
        UE_LOG(LogTemp, Error, TEXT("Invalid reservoir water surface or transmission input"));
        return nullptr;
    }
    Mat->PostEditChange();
    return SaveArt(Mat) ? Mat : nullptr;
}

bool CreateSurfaces(const FDocument& Catalog, FSurfaces& Materials)
{
    FMaps Cache;
    TMap<FString, UMaterial*> Masters;
    UTexture2D* SurfaceField = CreateSurfaceField();
    if (!SurfaceField) return false;

    for (const auto& Pair : Catalog->Values)
    {
        const FString MaterialId(Pair.Key.ToView());
        const auto& Spec = Pair.Value->AsObject();
        const FString Kind = Spec->GetStringField(TEXT("type"));
        FMaps Maps;
        for (const auto& Source : Spec->GetObjectField(TEXT("textures"))->Values)
        {
            const FString Path = Source.Value->AsString();
            const FString Slot(Source.Key.ToView());
            const TextureCompressionSettings Format = TextureFormat(Slot);
            UTexture2D*& Texture = Cache.FindOrAdd(Path);
            if (!Texture) Texture = ReadTexture(Path, Format);
            if (!Texture) return false;
            if (Texture->CompressionSettings != Format || Texture->SRGB != (Format == TC_Default))
            {
                UE_LOG(LogTemp, Error, TEXT("Texture encoding conflict: %s in %s.%s"),
                       *Path, *MaterialId, *Slot);
                return false;
            }
            Maps.Add(Slot, Texture);
        }
        if (!Masters.Contains(Kind))
        {
            UMaterial* Parent = Master(Kind, Maps, SurfaceField);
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
        const FLinearColor Tint(float(RGB[0]->AsNumber()), float(RGB[1]->AsNumber()),
                                float(RGB[2]->AsNumber()), 1.f);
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

    if (!CreateExtraMaterials()) return false;

    FAssetCompilingManager::Get().FinishAllCompilation();
    int32 Colors = 0, Normals = 0, Masks = 0;
    for (const auto& Pair : Cache)
    {
        Colors += Pair.Value->SRGB;
        Normals += Pair.Value->CompressionSettings == TC_Normalmap;
        Masks += Pair.Value->CompressionSettings == TC_Masks;
    }
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_TEXTURES srgb=%d normals=%d masks=%d hdr=%d"),
           Colors, Normals, Masks, Cache.Num() - Colors - Normals - Masks);
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_ART masters=%d textures=%d"), Masters.Num(), Cache.Num() + 2);
    return true;
}
}
