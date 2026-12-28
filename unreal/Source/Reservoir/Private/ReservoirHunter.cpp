#include "ReservoirRun.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

bool FReservoirHunter::Load(AActor& Owner, const Reservoir::FDocument& Hero)
{
    using namespace Reservoir;
    if (!FFileHelper::LoadFileToArray(Stream, *(DataDir() / TEXT("hunter.bin")))) return false;
    const auto Data = Bytes(Stream);
    const int32 Channels = Hero->GetIntegerField(TEXT("channels"));
    if (Channels < 1 || Channels > 256) return false;
    Palette.SetNum(Channels);
    const auto& Clips = Hero->GetObjectField(TEXT("clips"));
    auto ReadClip = [&](const TCHAR* Key, ridge::Clip& Clip)
    {
        const auto& Item = Clips->GetObjectField(Key);
        Clip = {size_t(Item->GetIntegerField(TEXT("offset"))), size_t(Item->GetIntegerField(TEXT("frames"))),
                Item->GetNumberField(TEXT("time"))};
        return Clip.valid(Data, Channels);
    };
    if (!ReadClip(TEXT("Idle_Loop"), Rest) || !ReadClip(TEXT("Walk_Loop"), Walk) ||
        !ReadClip(TEXT("Jog_Fwd_Loop"), Jog) || !ReadClip(TEXT("Sprint_Loop"), Run)) return false;

    Body = Part<UProceduralMeshComponent>(Owner, Owner.GetRootComponent());
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetCanEverAffectNavigation(false);
    Body->SetCastShadow(true);
    Body->RegisterComponent();
    for (const auto& Value : Hero->GetArrayField(TEXT("parts")))
    {
        const auto& Item = Value->AsObject();
        if (Item->HasField(TEXT("rigid")))
        {
            const int32 Channel = Item->GetIntegerField(TEXT("rigid"));
            if (!Palette.IsValidIndex(Channel)) return false;
            if (Equipment.Contains(Channel)) continue;
            UStaticMesh* Mesh = LoadMesh(GearName(Channel));
            if (!Mesh) return false;
            auto* Gear = Part<UStaticMeshComponent>(Owner, Body);
            Gear->SetStaticMesh(Mesh);
            Gear->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Gear->SetCanEverAffectNavigation(false);
            Gear->RegisterComponent();
            Equipment.Add(Channel, Gear);
            continue;
        }
        ridge::Skin Skin;
        Skin.surface = Section(Data, Item);
        Skin.joints = size_t(Item->GetIntegerField(TEXT("joints")));
        Skin.weights = size_t(Item->GetIntegerField(TEXT("weights")));
        if (Item->HasField(TEXT("blink"))) Skin.blink = size_t(Item->GetIntegerField(TEXT("blink")));
        if (!Skin.valid(Channels)) return false;
        const auto& S = Skin.surface;
        for (size_t J = 0; J < S.indices; ++J) if (S.index(J) >= S.count) return false;
        const FString Id = Item->GetStringField(TEXT("material"));
        auto* Material = LoadObject<UMaterialInterface>(nullptr, *ObjectPath(SurfacePath(Id)));
        if (!Material) return false;
        Body->SetMaterial(Sections.Add(Skin), Material);
    }
    Body->SetVisibility(false, true);
    return !Sections.IsEmpty() && !Equipment.IsEmpty();
}

void FReservoirHunter::Pose(const ridge::Motion& Motion, const ridge::Ground& Map, double Dt)
{
    using namespace Reservoir;
    if (!Motion.walking)
    {
        if (Body->IsVisible()) Body->SetVisibility(false, true);
        Gait = 0.;
        return;
    }
    Age += Dt;
    Gait += (Motion.stepSpeed - Gait)*(1.-std::exp(-18.*Dt));
    const auto Data = Bytes(Stream);
    const int32 Channels = Palette.Num();
    const float Moving = float(FMath::SmoothStep(.012, 1.48, Gait));
    const float Jogging = float(FMath::SmoothStep(1.91, 4.35, Gait));
    const float Sprinting = float(FMath::SmoothStep(4.83, 6.92, Gait));
    const double Phase = Motion.walkPhase;
    for (int32 I = 0; I < Channels; ++I)
    {
        const auto Idle = Rest.sample(Data, Channels, I, Age/Rest.duration);
        auto Stride = Walk.sample(Data, Channels, I, Phase);
        if (Jogging > 0.f) Stride = Stride.blend(Jog.sample(Data, Channels, I, Phase), Jogging);
        if (Sprinting > 0.f) Stride = Stride.blend(Run.sample(Data, Channels, I, Phase), Sprinting);
        Palette[I] = Idle.blend(Stride, Moving);
    }
    const float Blink = float(1.-FMath::SmoothStep(.008,.079, std::abs(std::fmod(Age,4.317)-3.7)));
    Body->SetWorldLocationAndRotation(At(Motion.walker, Map.height(Motion.walker)+.008), View(Motion.facing,0.));
    for (const auto& Piece : Equipment)
    {
        Piece.Value->SetRelativeTransform(Transform(Palette[Piece.Key]));
    }
    for (int32 Id = 0; Id < Sections.Num(); ++Id)
    {
        const auto& Skin = Sections[Id];
        const auto& S = Skin.surface;
        Positions.SetNumUninitialized(int32(S.count), EAllowShrinking::No);
        Normals.SetNumUninitialized(int32(S.count), EAllowShrinking::No);
        for (int32 I = 0; I < Positions.Num(); ++I)
        {
            ridge::Vec3f P, N;
            Skin.deform(I, Palette.GetData(), Blink, P, N);
            Positions[I] = Vector(P.cm());
            Normals[I] = Vector(N.axes());
        }
        if (!bInitialized)
        {
            TArray<FVector2D> UV;
            TArray<FColor> Colors;
            TArray<int32> Triangles;
            UV.Reserve(int32(S.count));
            Colors.Reserve(int32(S.count));
            Triangles.Reserve(int32(S.indices));
            for (size_t I = 0; I < S.count; ++I)
            {
                auto T = S.uv(I);
                auto P = S.color(I);
                UV.Emplace(T.x,T.y);
                Colors.Add(FLinearColor(P.r,P.g,P.b,P.a).ToFColor(false));
            }
            for (size_t I = 0; I < S.indices; ++I) Triangles.Add(S.unrealIndex(I));
            Body->CreateMeshSection(Id, Positions, Triangles, Normals, UV, Colors, {}, false);
        }
        else
        {
            // The geometry, index buffers, UVs and painted colours are constant.
            Body->UpdateMeshSection(Id, Positions, Normals, {}, {}, {});
        }
    }
    bInitialized = true;
    if (!Body->IsVisible()) Body->SetVisibility(true, true);
}
