#include "ReservoirArsenal.h"

#include <cmath>
#include "Camera/CameraComponent.h"
#include "Components/DecalComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ReservoirRun.h"
#include "ReservoirStudy.h"
#include "Sound/SoundWaveProcedural.h"

namespace
{
constexpr int32 kSampleRate = 44100;

float HashNoise(uint32& State)
{
    State = State * 1664525u + 1013904223u;
    return (float((State >> 8) & 0xFFFFFF) / 8388608.f) - 1.f;
}

TArray<int16> MakeClip(float DurationSec, TFunctionRef<float(float, float, uint32&)> Synth)
{
    const int32 Count = FMath::Max(1, FMath::RoundToInt(DurationSec * kSampleRate));
    TArray<int16> Out;
    Out.SetNumUninitialized(Count);
    uint32 Rng = 0x5A17BEEFu ^ uint32(Count * 2654435761u);
    for (int32 I = 0; I < Count; ++I)
    {
        const float T = float(I) / float(kSampleRate);
        const float Sample = FMath::Clamp(Synth(T, DurationSec, Rng), -0.98f, 0.98f);
        Out[I] = int16(Sample * 32000.f);
    }
    return Out;
}

bool IsBenchmarkOnly(const FReservoirRun& Run)
{
    return Run.Study.IsValid() && Run.Study->Mode != TEXT("verify_shots");
}
}

void FReservoirArsenal::SynthesizeAudio()
{
    AudioClips.SetNum(SfxCount);

    // 220mm Gaia Cannon: deep sub-bass punch + metallic breech slam + rolling canyon rumble.
    AudioClips[SfxCannon220] = MakeClip(1.25f, [](float T, float, uint32& R) {
        const float Crack = FMath::Exp(-T * 38.f) * HashNoise(R) * 0.95f;
        const float SubFreq = 95.f * FMath::Exp(-T * 5.2f) + 34.f;
        const float Boom = FMath::Sin(2.f * PI * SubFreq * T) * FMath::Exp(-T * 3.1f) * 0.95f;
        const float Tail = HashNoise(R) * FMath::Exp(-T * 2.4f) * (0.35f + 0.25f * FMath::Sin(T * 18.f));
        const float Metal = FMath::Sin(2.f * PI * 420.f * T) * FMath::Exp(-T * 28.f) * 0.25f;
        return std::tanh((Crack + Boom + Tail + Metal) * 1.35f);
    });

    // 45mm Rapid Autocannon: crisp punchy breech snap.
    AudioClips[SfxVulcan30] = MakeClip(0.14f, [](float T, float, uint32& R) {
        const float Snap = HashNoise(R) * FMath::Exp(-T * 42.f) * 0.85f;
        const float Body = FMath::Sin(2.f * PI * (210.f * FMath::Exp(-T * 18.f) + 75.f) * T) * FMath::Exp(-T * 22.f) * 0.8f;
        const float Ping = FMath::Sin(2.f * PI * 1180.f * T) * FMath::Exp(-T * 55.f) * 0.22f;
        return std::tanh((Snap + Body + Ping) * 1.25f);
    });

    // Thor Thunder S-E: high-voltage crack + ripping thunderbolt + electric 60/180Hz buzz.
    AudioClips[SfxThorZap] = MakeClip(0.85f, [](float T, float, uint32& R) {
        const float Whip = HashNoise(R) * FMath::Exp(-T * 20.f) * 0.95f;
        const float Arc = (FMath::Sin(2.f * PI * 120.f * T) + 0.6f * FMath::Sin(2.f * PI * 360.f * T) +
                           0.4f * FMath::Sin(2.f * PI * (1800.f - 1100.f * T) * T)) *
                          FMath::Exp(-T * 4.5f) * 0.55f;
        const float Crackle = (FMath::Abs(HashNoise(R)) > 0.72f ? HashNoise(R) : 0.f) * FMath::Exp(-T * 3.2f) * 0.8f;
        const float Thunder = FMath::Sin(2.f * PI * 48.f * T) * FMath::Exp(-T * 3.8f) * 0.7f;
        return std::tanh((Whip + Arc + Crackle + Thunder) * 1.3f);
    });

    // Noah High-Energy Laser: sci-fi resonant beam hum + high-frequency ion sear.
    AudioClips[SfxNoahLaser] = MakeClip(0.24f, [](float T, float D, uint32& R) {
        const float Env = FMath::Min(T / 0.025f, 1.f) * FMath::Min((D - T) / 0.04f, 1.f);
        const float Core = FMath::Sin(2.f * PI * 240.f * T) * 0.45f + FMath::Sin(2.f * PI * 725.f * T) * 0.30f;
        const float Harmonic = FMath::Sin(2.f * PI * (1480.f + 160.f * FMath::Sin(T * 45.f)) * T) * 0.22f;
        const float Sear = HashNoise(R) * 0.22f;
        return std::tanh((Core + Harmonic + Sear) * Env * 1.15f);
    });

    // ATM Missile Launch: sharp rocket ignition hiss + rising propulsion whoosh.
    AudioClips[SfxMissileLaunch] = MakeClip(0.45f, [](float T, float, uint32& R) {
        const float Pop = FMath::Sin(2.f * PI * 160.f * T) * FMath::Exp(-T * 32.f) * 0.65f;
        const float Whoosh = HashNoise(R) * (1.f - FMath::Exp(-T * 40.f)) * FMath::Exp(-T * 4.6f) * 0.78f;
        const float Whistle = FMath::Sin(2.f * PI * (520.f + 420.f * T) * T) * FMath::Exp(-T * 6.5f) * 0.22f;
        return std::tanh((Pop + Whoosh + Whistle) * 1.2f);
    });

    // Big Explosion: seismic shockwave + roaring low-end fireball.
    AudioClips[SfxExplosionBig] = MakeClip(1.65f, [](float T, float, uint32& R) {
        const float Shock = FMath::Sin(2.f * PI * (72.f * FMath::Exp(-T * 3.8f) + 26.f) * T) * FMath::Exp(-T * 2.0f) * 1.0f;
        const float Roar = HashNoise(R) * FMath::Exp(-T * 1.75f) * (0.65f + 0.35f * FMath::Sin(T * 11.f));
        const float Crackle = (FMath::Abs(HashNoise(R)) > 0.82f ? HashNoise(R) : 0.f) * FMath::Exp(-T * 1.5f) * 0.45f;
        return std::tanh((Shock + Roar + Crackle) * 1.45f);
    });

    // Small / Chain Barrel Explosion.
    AudioClips[SfxExplosionSmall] = MakeClip(0.85f, [](float T, float, uint32& R) {
        const float Boom = FMath::Sin(2.f * PI * (110.f * FMath::Exp(-T * 6.f) + 42.f) * T) * FMath::Exp(-T * 3.8f) * 0.85f;
        const float Blast = HashNoise(R) * FMath::Exp(-T * 3.4f) * 0.75f;
        return std::tanh((Boom + Blast) * 1.25f);
    });

    // Pine tree trunk snap + timber crack.
    AudioClips[SfxWoodSnap] = MakeClip(0.42f, [](float T, float, uint32& R) {
        const float Crack1 = HashNoise(R) * FMath::Exp(-T * 45.f) * 0.9f;
        const float Crack2 = T > 0.08f ? HashNoise(R) * FMath::Exp(-(T - 0.08f) * 32.f) * 0.75f : 0.f;
        const float Wood = FMath::Sin(2.f * PI * 310.f * T) * FMath::Exp(-T * 16.f) * 0.4f;
        return std::tanh((Crack1 + Crack2 + Wood) * 1.1f);
    });

    // Concrete / rock shatter clatter.
    AudioClips[SfxDebris] = MakeClip(0.55f, [](float T, float, uint32& R) {
        const float Grit = HashNoise(R) * FMath::Exp(-T * 5.2f) * (0.5f + 0.5f * FMath::Sin(T * 55.f));
        const float Thud = FMath::Sin(2.f * PI * 135.f * T) * FMath::Exp(-T * 14.f) * 0.45f;
        return std::tanh((Grit + Thud) * 1.0f);
    });

    // Towering water geyser splash.
    AudioClips[SfxWaterSplash] = MakeClip(1.25f, [](float T, float, uint32& R) {
        const float Plunge = FMath::Sin(2.f * PI * (120.f * FMath::Exp(-T * 8.f) + 55.f) * T) * FMath::Exp(-T * 6.f) * 0.65f;
        const float Spray = HashNoise(R) * (1.f - FMath::Exp(-T * 22.f)) * FMath::Exp(-T * 2.1f) * 0.85f;
        const float Rain = T > 0.35f ? HashNoise(R) * FMath::Exp(-(T - 0.35f) * 2.6f) * 0.38f : 0.f;
        return std::tanh((Plunge + Spray + Rain) * 1.1f);
    });

    // Brass artillery shell casing ringing metallic clink on ground bounce.
    AudioClips[SfxBrassClink] = MakeClip(0.24f, [](float T, float, uint32&) {
        const float Ring1 = FMath::Sin(2.f * PI * 2460.f * T) * FMath::Exp(-T * 22.f) * 0.55f;
        const float Ring2 = FMath::Sin(2.f * PI * 3890.f * T) * FMath::Exp(-T * 30.f) * 0.35f;
        const float Ring3 = FMath::Sin(2.f * PI * 5240.f * T) * FMath::Exp(-T * 42.f) * 0.22f;
        return std::tanh((Ring1 + Ring2 + Ring3) * 1.1f);
    });
}

void FReservoirArsenal::PlaySfx(FReservoirRun& Run, ESoundId Id, FVector WorldPos, float Volume, float Pitch)
{
    if (Run.Study.IsValid() || Id < 0 || Id >= AudioClips.Num() || AudioClips[Id].Num() == 0) return;
    const float Dist = FVector::Dist(Run.Camera.GetComponentLocation(), WorldPos);
    const float Atten = FMath::Clamp(1.f - (Dist - 1200.f) / 38000.f, 0.14f, 1.f);
    const float FinalVol = Volume * Atten;
    if (FinalVol <= 0.02f) return;

    auto* Wave = NewObject<USoundWaveProcedural>(GetTransientPackage());
    if (!Wave) return;
    const auto& Pcm = AudioClips[Id];
    Wave->SetSampleRate(kSampleRate);
    Wave->NumChannels = 1;
    Wave->Duration = float(Pcm.Num()) / float(kSampleRate);
    Wave->SoundGroup = SOUNDGROUP_Effects;
    Wave->bLooping = false;
    Wave->QueueAudio(reinterpret_cast<const uint8*>(Pcm.GetData()), Pcm.Num() * int32(sizeof(int16)));
    if (PlayingSounds.Num() >= 16) PlayingSounds.RemoveAt(0);
    PlayingSounds.Emplace(Wave);
    UGameplayStatics::PlaySound2D(&Run.Owner, Wave, FinalVol, Pitch);
}

float FReservoirArsenal::SmokeLumScale(const FReservoirRun& Run) const
{
    switch (Run.WeatherIndex)
    {
        case 1: return 8800.f;  // Sunny afternoon EV100 ~ 13.5
        case 2: return 5400.f;  // Misty dawn EV100 ~ 12.2
        case 3: return 9200.f;  // Original baseline
        default: return 6600.f; // Golden sunset EV100 ~ 12.8
    }
}

FVector FReservoirArsenal::CurrentSunDir(const FReservoirRun& Run) const
{
    if (Run.SunLight)
    {
        return (-Run.SunLight->GetForwardVector()).GetSafeNormal();
    }
    return FVector(0.55, -0.62, 0.56).GetSafeNormal();
}

void FReservoirArsenal::Init(FReservoirRun& Run)
{
    SynthesizeAudio();
    MeshCube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    MeshSphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    MeshCylinder = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    MeshCone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
    MeshPlane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
    MeshSpool = Reservoir::LoadMesh(TEXT("Spool_01"));

    // Custom baked 3D Metal Max 1 ordnance meshes.
    MeshCannonShell = Reservoir::LoadMesh(TEXT("CannonShell"));
    MeshAtmMissile = Reservoir::LoadMesh(TEXT("AtmMissile"));
    MeshBrassCase = Reservoir::LoadMesh(TEXT("BrassCase"));

    // Plan 3 high-poly photoscanned PolyHaven / Megascans destructible & fortification meshes.
    MeshBarrelScan = Reservoir::LoadMesh(TEXT("RefBarrel_01"));
    MeshPropaneScan = Reservoir::LoadMesh(TEXT("RefPropane_01"));
    MeshBarrierScan = Reservoir::LoadMesh(TEXT("RefBarrier_01"));
    MeshCrateScan = Reservoir::LoadMesh(TEXT("RefCrate_01"));
    MeshFortWall = Reservoir::LoadMesh(TEXT("RefFortWall_01"));
    MeshFortTower = Reservoir::LoadMesh(TEXT("RefFortTower_01"));
    MeshGeneratorScan = Reservoir::LoadMesh(TEXT("RefGenerator_01"));
    MeshCompressorScan = Reservoir::LoadMesh(TEXT("RefCompressor_01"));
    MeshCarScan = Reservoir::LoadMesh(TEXT("RefCar_01"));
    MeshPipeScan = Reservoir::LoadMesh(TEXT("RefPipe_01"));

    MatGlow = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Glow.M_Glow"));
    MatGlowAdd = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_GlowAdd.M_GlowAdd"));
    MatBlastCloud = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_BlastCloud.M_BlastCloud"));
    MatMuzzleStar = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_MuzzleStar.M_MuzzleStar"));
    MatSmokePlume = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_SmokePlume.M_SmokePlume"));
    MatCraterDecal = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_CraterDecal.M_CraterDecal"));
    MatTriplanarBase = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_TargetTriplanar.M_TargetTriplanar"));

    if (!IsBenchmarkOnly(Run)) RebuildDestructibles(Run);
}

void FReservoirArsenal::AddBlock(FReservoirRun& Run, UStaticMesh* Mesh, UMaterialInterface* Mat,
                                 const FVector& Pos, const FRotator& Rot, const FVector& Scale,
                                 bool bExplosive, float Health, float MassKg, bool bStaticFort)
{
    if (!FxActor || !Mesh) return;
    auto* Comp = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Comp->SetStaticMesh(Mesh);
    if (Mat) Comp->SetMaterial(0, Mat);
    Comp->SetWorldLocationAndRotation(Pos, Rot);
    Comp->SetWorldScale3D(Scale);
    Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    Comp->SetCollisionObjectType(bStaticFort ? ECC_WorldStatic : ECC_PhysicsBody);
    Comp->SetCollisionResponseToAllChannels(ECR_Block);
    Comp->SetSimulatePhysics(false);
    if (!bStaticFort)
    {
        Comp->SetMassOverrideInKg(NAME_None, MassKg, true);
        Comp->SetLinearDamping(0.22f);
        Comp->SetAngularDamping(0.35f);
    }
    Comp->SetCastShadow(true);
    Comp->bAffectDistanceFieldLighting = true;
    Comp->RegisterComponent();

    if (!bStaticFort)
    {
        FDestructibleProp P;
        P.Mesh = Comp;
        P.InitialPos = Pos;
        P.bExplosive = bExplosive;
        P.bStaticFort = false;
        P.Health = Health;
        Props.Add(P);
    }
}

void FReservoirArsenal::RebuildDestructibles(FReservoirRun& Run)
{
    if (IsValid(FxActor)) FxActor->Destroy();
    Props.Reset();
    FallingTrees.Reset();
    Projectiles.Reset();
    MeshPool.Reset();
    LightPool.Reset();
    Effects.Reset();
    SpentCases.Reset();
    CraterPool.Reset();
    NextCaseIdx = 0;
    NextCraterIdx = 0;
    LaserCore = LaserHalo = LaserHitOrb = nullptr;
    LaserLight = nullptr;
    bLaserActive = false;
    SalvoRemaining = 0;

    FxActor = Run.Owner.GetWorld()->SpawnActor<AActor>();
    if (!FxActor) return;
    auto* Root = Reservoir::Part<USceneComponent>(*FxActor, nullptr);
    Root->RegisterComponent();

    if (MatTriplanarBase)
    {
        auto MakeTri = [&](FLinearColor Tint, FLinearColor Coat) {
            auto* M = UMaterialInstanceDynamic::Create(MatTriplanarBase, FxActor);
            M->SetVectorParameterValue(TEXT("BaseTint"), Tint);
            M->SetVectorParameterValue(TEXT("Coat"), Coat);
            return M;
        };
        MatConcrete = MakeTri(FLinearColor(0.56f, 0.54f, 0.50f, 1.f), FLinearColor(0.0f, 0.84f, 0.46f, 0.f));
        MatSteel = MakeTri(FLinearColor(0.20f, 0.22f, 0.23f, 1.f), FLinearColor(0.78f, 0.42f, 0.62f, 0.f));
        MatWood = MakeTri(FLinearColor(0.42f, 0.29f, 0.16f, 1.f), FLinearColor(0.0f, 0.88f, 0.72f, 0.f));
        MatBarrel = MakeTri(FLinearColor(0.55f, 0.08f, 0.05f, 1.f), FLinearColor(0.48f, 0.36f, 0.80f, 1.f));
    }

    // Pre-allocate 150 multi-shader VFX components & 12 dynamic lights so combat runs with ZERO allocation hitches.
    if (MeshSphere && MatGlow && MatGlowAdd)
    {
        MeshPool.Reserve(150);
        for (int32 I = 0; I < 150; ++I)
        {
            auto* Comp = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
            Comp->SetStaticMesh(MeshSphere);
            Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Comp->SetCastShadow(false);
            Comp->SetVisibility(false);
            Comp->RegisterComponent();
            FPooledFxMesh Item;
            Item.Mesh = Comp;
            Item.MatOpaque = UMaterialInstanceDynamic::Create(MatGlow, Comp);
            Item.MatAdd = UMaterialInstanceDynamic::Create(MatGlowAdd, Comp);
            if (MatBlastCloud) Item.MatBlast = UMaterialInstanceDynamic::Create(MatBlastCloud, Comp);
            if (MatMuzzleStar) Item.MatStar = UMaterialInstanceDynamic::Create(MatMuzzleStar, Comp);
            if (MatSmokePlume) Item.MatSmoke = UMaterialInstanceDynamic::Create(MatSmokePlume, Comp);
            MeshPool.Add(Item);
        }
        LightPool.Reserve(12);
        for (int32 I = 0; I < 12; ++I)
        {
            auto* Pt = Reservoir::Part<UPointLightComponent>(*FxActor, Root);
            Pt->SetIntensityUnits(ELightUnits::Candelas);
            Pt->SetCastShadows(false);
            Pt->SetVisibility(false);
            Pt->RegisterComponent();
            FPooledLight L;
            L.Light = Pt;
            LightPool.Add(L);
        }
    }

    // Pre-allocate 28 gleaming brass cartridge casings (SM_BrassCase) for turret breech ejection.
    if (MeshBrassCase)
    {
        SpentCases.Reserve(28);
        for (int32 I = 0; I < 28; ++I)
        {
            auto* CaseComp = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
            CaseComp->SetStaticMesh(MeshBrassCase);
            CaseComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            CaseComp->SetCastShadow(true);
            CaseComp->SetVisibility(false);
            CaseComp->RegisterComponent();
            FSpentCase Slot;
            Slot.Mesh = CaseComp;
            SpentCases.Add(Slot);
        }
    }

    // Pre-allocate 36 persistent charred blast crater decals (M_CraterDecal).
    if (MatCraterDecal)
    {
        CraterPool.Reserve(36);
        for (int32 I = 0; I < 36; ++I)
        {
            auto* D = Reservoir::Part<UDecalComponent>(*FxActor, Root);
            auto* Dyn = UMaterialInstanceDynamic::Create(MatCraterDecal, D);
            D->SetDecalMaterial(Dyn);
            D->DecalSize = FVector(180.f, 260.f, 260.f);
            D->FadeScreenSize = 0.003f;
            D->SetVisibility(false);
            D->RegisterComponent();
            CraterPool.Add(FCraterSlot{D, Dyn});
        }
    }

    // Persistent beam meshes for the Noah High-Energy Laser (hidden until firing).
    if (MeshCylinder && MeshSphere && MatGlow && MatGlowAdd)
    {
        LaserCore = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
        LaserCore->SetStaticMesh(MeshCylinder);
        LaserCore->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        LaserCore->SetCastShadow(false);
        auto* CoreMat = UMaterialInstanceDynamic::Create(MatGlowAdd, LaserCore);
        CoreMat->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(95.f, 22.f, 16.f, 1.f));
        CoreMat->SetScalarParameterValue(TEXT("Alpha"), 1.0f);
        LaserCore->SetMaterial(0, CoreMat);
        LaserCore->SetVisibility(false);
        LaserCore->RegisterComponent();

        LaserHalo = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
        LaserHalo->SetStaticMesh(MeshCylinder);
        LaserHalo->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        LaserHalo->SetCastShadow(false);
        auto* HaloMat = UMaterialInstanceDynamic::Create(MatGlowAdd, LaserHalo);
        HaloMat->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(42.f, 3.5f, 1.8f, 1.f));
        HaloMat->SetScalarParameterValue(TEXT("Alpha"), 0.85f);
        LaserHalo->SetMaterial(0, HaloMat);
        LaserHalo->SetVisibility(false);
        LaserHalo->RegisterComponent();

        LaserHitOrb = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
        LaserHitOrb->SetStaticMesh(MeshPlane ? MeshPlane : MeshSphere);
        LaserHitOrb->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        LaserHitOrb->SetCastShadow(false);
        if (MatMuzzleStar)
        {
            auto* HitMat = UMaterialInstanceDynamic::Create(MatMuzzleStar, LaserHitOrb);
            HitMat->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(42.f, 10.f, 4.f, 1.f));
            HitMat->SetVectorParameterValue(TEXT("StarParams"), FLinearColor(1.f, 0.f, 0.4f, 1.2f));
            LaserHitOrb->SetMaterial(0, HitMat);
        }
        LaserHitOrb->SetVisibility(false);
        LaserHitOrb->RegisterComponent();

        LaserLight = Reservoir::Part<UPointLightComponent>(*FxActor, Root);
        LaserLight->SetLightColor(FLinearColor(1.f, 0.22f, 0.12f));
        LaserLight->SetIntensityUnits(ELightUnits::Candelas);
        LaserLight->SetIntensity(4500000.f);
        LaserLight->SetAttenuationRadius(3600.f);
        LaserLight->SetCastShadows(false);
        LaserLight->SetVisibility(false);
        LaserLight->RegisterComponent();
    }

    auto GroundPt = [&](double Gx, double Gz, double OffsetZCm = 0.0) {
        double X = Gx, Z = Gz;
        double H = Run.Map.height({X, Z});
        // Guarantee target fortifications & drums sit on dry shoreline ground, never submerged out in the lake!
        for (int32 Step = 0; Step < 12 && H < Run.Map.water + 0.55; ++Step)
        {
            X = FMath::Lerp(X, -130.0, 0.14);
            Z = FMath::Lerp(Z, 4.0, 0.18);
            H = Run.Map.height({X, Z});
        }
        return Reservoir::At({X, Z}, FMath::Max(H, Run.Map.water + 0.35)) + FVector(0., 0., OffsetZCm);
    };

    UStaticMesh* BarrelM = MeshBarrelScan ? MeshBarrelScan : MeshCylinder;
    UMaterialInterface* BarrelMat = MeshBarrelScan ? nullptr : MatBarrel;
    const double BarrelZ = MeshBarrelScan ? 0.0 : 62.0;
    const FVector BarrelS = MeshBarrelScan ? FVector(1.18f) : FVector(0.68f, 0.68f, 1.18f);

    UStaticMesh* PropaneM = MeshPropaneScan ? MeshPropaneScan : BarrelM;
    UMaterialInterface* PropaneMat = MeshPropaneScan ? nullptr : BarrelMat;
    const double PropaneZ = MeshPropaneScan ? 0.0 : BarrelZ;
    const FVector PropaneS = MeshPropaneScan ? FVector(1.30f) : BarrelS;

    UStaticMesh* BarrierM = MeshBarrierScan ? MeshBarrierScan : MeshCube;
    UMaterialInterface* BarrierMat = MeshBarrierScan ? nullptr : MatConcrete;
    const double BarrierZ = MeshBarrierScan ? 0.0 : 55.0;
    const FVector BarrierS = MeshBarrierScan ? FVector(1.15f) : FVector(1.8f, 0.65f, 1.0f);

    UStaticMesh* CrateM = MeshCrateScan ? MeshCrateScan : MeshCube;
    UMaterialInterface* CrateMat = MeshCrateScan ? nullptr : MatWood;
    const double CrateZ = MeshCrateScan ? 0.0 : 48.0;
    const FVector CrateS = MeshCrateScan ? FVector(1.35f) : FVector(0.95f, 0.95f, 0.85f);

    // Build 4 Plan 3 High-Poly Photoscanned PolyHaven / Megascans combat target zones ahead of the tank!
    // Zone 1 (Left-front Outpost, ~23m ahead): Scanned Fort Wall + 60k-tri Jersey Concrete Barriers + Generator + Fuel Drums.
    {
        const double Bx = -132.5, Bz = -0.5;
        if (MeshFortWall)
        {
            AddBlock(Run, MeshFortWall, nullptr, GroundPt(Bx - 0.8, Bz - 1.2, -12.),
                     FRotator(0., 16., 0.), FVector(0.46f), false, 9999.f, 2000.f, true);
        }
        for (int32 Col = -1; Col <= 1; ++Col)
        {
            AddBlock(Run, BarrierM, BarrierMat, GroundPt(Bx + Col * 2.35, Bz + 1.15, BarrierZ),
                     FRotator(0., 14. + Col * 5., 0.), BarrierS, false, 70.f, 360.f);
        }
        for (int32 K = 0; K < 3; ++K)
        {
            AddBlock(Run, CrateM, CrateMat, GroundPt(Bx - 1.6 + K * 1.15, Bz + 0.1, CrateZ + (K == 1 ? 62. : 0.)),
                     FRotator(0., 24. * K, 0.), CrateS, false, 32.f, 95.f);
        }
        if (MeshGeneratorScan)
        {
            AddBlock(Run, MeshGeneratorScan, nullptr, GroundPt(Bx - 2.9, Bz + 2.2, 0.),
                     FRotator(0., 42., 0.), FVector(1.35f), true, 35.f, 180.f);
        }
        else if (MeshSpool)
        {
            AddBlock(Run, MeshSpool, nullptr, GroundPt(Bx - 2.6, Bz + 2.5, 0.),
                     FRotator(0., 35., 0.), FVector(1.0f), false, 55.f, 220.f);
        }
        for (int32 I = 0; I < 4; ++I)
        {
            const double Ang = I * 1.57;
            AddBlock(Run, BarrelM, BarrelMat,
                     GroundPt(Bx + 1.7 + 0.92 * FMath::Cos(Ang), Bz + 2.35 + 0.92 * FMath::Sin(Ang), BarrelZ),
                     FRotator(0., I * 47., 0.), BarrelS, true, 18.f, 85.f);
        }
        for (int32 I = 0; I < 2; ++I)
        {
            AddBlock(Run, PropaneM, PropaneMat, GroundPt(Bx + 0.2 + I * 0.95, Bz + 2.6, PropaneZ),
                     FRotator(0., I * 75., 0.), PropaneS, true, 15.f, 70.f);
        }
    }

    // Zone 2 (Right-front Checkpoint, ~31m ahead): Round Fort Bunker + 79k-tri Military Compressor + Covered Car + Crates & Drums.
    {
        const double Tx = -114.5, Tz = -6.5;
        if (MeshFortTower)
        {
            AddBlock(Run, MeshFortTower, nullptr, GroundPt(Tx + 0.6, Tz - 1.6, -18.),
                     FRotator(0., -30., 0.), FVector(0.40f), false, 9999.f, 3000.f, true);
        }
        if (MeshCompressorScan)
        {
            AddBlock(Run, MeshCompressorScan, nullptr, GroundPt(Tx - 2.2, Tz + 0.8, 0.),
                     FRotator(0., 28., 0.), FVector(1.15f), true, 48.f, 320.f);
        }
        if (MeshCarScan)
        {
            AddBlock(Run, MeshCarScan, nullptr, GroundPt(Tx + 3.2, Tz + 1.9, 0.),
                     FRotator(0., -52., 0.), FVector(1.05f), false, 85.f, 620.f);
        }
        for (int32 I = 0; I < 2; ++I)
        {
            AddBlock(Run, BarrierM, BarrierMat, GroundPt(Tx - 1.1 + I * 2.5, Tz + 2.4, BarrierZ),
                     FRotator(0., -12. + I * 18., 0.), BarrierS, false, 68.f, 350.f);
        }
        for (int32 I = 0; I < 3; ++I)
        {
            AddBlock(Run, CrateM, CrateMat, GroundPt(Tx - 0.5 + I * 1.1, Tz + 0.9, CrateZ),
                     FRotator(0., 20.f * I, 0.), CrateS, false, 28.f, 95.f);
            AddBlock(Run, BarrelM, BarrelMat, GroundPt(Tx + 1.4 + I * 0.88, Tz + 2.6, BarrelZ),
                     FRotator(0., I * 63.f, 0.), BarrelS, true, 18.f, 85.f);
        }
    }

    // Zone 3 (Lakeshore Fortress, ~38m ahead on dry shoreline bank so blasted barriers & barrels splash into the lake!).
    {
        const double Fx = -123.0, Fz = -15.5;
        if (MeshFortWall)
        {
            AddBlock(Run, MeshFortWall, nullptr, GroundPt(Fx, Fz - 1.2, -15.),
                     FRotator(0., 4., 0.), FVector(0.48f), false, 9999.f, 2400.f, true);
        }
        for (int32 Col = -2; Col <= 1; ++Col)
        {
            AddBlock(Run, BarrierM, BarrierMat, GroundPt(Fx + (Col + 0.5) * 2.35, Fz + 1.1, BarrierZ),
                     FRotator(0., Col * 4.f, 0.), BarrierS, false, 72.f, 380.f);
        }
        if (MeshPipeScan)
        {
            for (int32 P = 0; P < 2; ++P)
            {
                AddBlock(Run, MeshPipeScan, nullptr, GroundPt(Fx - 2.4 + P * 3.8, Fz + 0.2, 20.),
                         FRotator(0., 90.f * P, 0.), FVector(1.25f), false, 60.f, 240.f);
            }
        }
        for (int32 I = 0; I < 6; ++I)
        {
            const bool bUsePropane = (I % 3 == 2);
            AddBlock(Run, bUsePropane ? PropaneM : BarrelM, bUsePropane ? PropaneMat : BarrelMat,
                     GroundPt(Fx - 2.7 + I * 1.08, Fz + 2.25 + (I % 2) * 0.72, bUsePropane ? PropaneZ : BarrelZ),
                     FRotator(0., I * 51.f, 0.), bUsePropane ? PropaneS : BarrelS, true, 18.f, 82.f);
        }
    }

    // Zone 4 (East Bluff Munitions Depot, ~48m ahead on dry bluff — prime target for 6-tube ATM missile carpet bombing!).
    {
        const double Dx = -104.5, Dz = -14.5;
        if (MeshFortTower)
        {
            AddBlock(Run, MeshFortTower, nullptr, GroundPt(Dx, Dz - 1.5, -18.),
                     FRotator(0., 12., 0.), FVector(0.42f), false, 9999.f, 3000.f, true);
        }
        for (int32 I = 0; I < 4; ++I)
        {
            AddBlock(Run, BarrierM, BarrierMat, GroundPt(Dx + (I - 1.5) * 2.5, Dz + 1.2, BarrierZ),
                     FRotator(0., (I - 1.5f) * 8.f, 0.), BarrierS, false, 65.f, 360.f);
            AddBlock(Run, CrateM, CrateMat, GroundPt(Dx + (I - 1.5) * 1.5, Dz + 2.1, CrateZ),
                     FRotator(0., I * 33.f, 0.), CrateS, false, 30.f, 95.f);
        }
        for (int32 I = 0; I < 5; ++I)
        {
            const bool bGas = (I % 2 == 1);
            AddBlock(Run, bGas ? PropaneM : BarrelM, bGas ? PropaneMat : BarrelMat,
                     GroundPt(Dx + (I - 2) * 1.55, Dz + 2.95, bGas ? PropaneZ : BarrelZ),
                     FRotator(0., I * 42.f, 0.), bGas ? PropaneS : BarrelS, true, 18.f, 80.f);
        }
    }
}

void FReservoirArsenal::ResetAll(FReservoirRun& Run)
{
    for (FTreeTrack& Track : TreeTracks)
    {
        if (!Track.Group) continue;
        bool bDirty = false;
        for (int32 I = 0; I < Track.Destroyed.Num(); ++I)
        {
            if (Track.Destroyed[I])
            {
                Track.Group->UpdateInstanceTransform(I, Track.OriginalTransforms[I], false, false, true);
                Track.Destroyed[I] = false;
                bDirty = true;
            }
        }
        if (bDirty) Track.Group->MarkRenderStateDirty();
    }
    if (!IsBenchmarkOnly(Run)) RebuildDestructibles(Run);
    Recoil = 0.f;
    CameraShake = 0.f;
    Cooldown = 0.f;
}

FString FReservoirArsenal::WeaponName() const
{
    switch (WeaponIndex)
    {
        case 0: return TEXT("220mm 盖亚加农炮");
        case 1: return TEXT("45mm 速射机关炮");
        case 2: return TEXT("S-E 雷神电击炮");
        case 3: return TEXT("S-E 诺亚高能激光");
        default: return TEXT("S-E ATM 六联导弹");
    }
}

FString FReservoirArsenal::WeaponTag() const
{
    switch (WeaponIndex)
    {
        case 0: return TEXT("主炮 · 重装初代最强重炮");
        case 1: return TEXT("副炮 · 高速穿甲曳光");
        case 2: return TEXT("特殊兵器 · 高压链式雷暴");
        case 3: return TEXT("特殊兵器 · 持续贯穿熔毁");
        default: return TEXT("特殊兵器 · 经典抛物线洗地");
    }
}

FLinearColor FReservoirArsenal::WeaponColor() const
{
    switch (WeaponIndex)
    {
        case 0: return FLinearColor(1.0f, 0.72f, 0.20f, 1.f);
        case 1: return FLinearColor(1.0f, 0.88f, 0.35f, 1.f);
        case 2: return FLinearColor(0.32f, 0.78f, 1.0f, 1.f);
        case 3: return FLinearColor(1.0f, 0.24f, 0.24f, 1.f);
        default: return FLinearColor(1.0f, 0.48f, 0.16f, 1.f);
    }
}

FVector FReservoirArsenal::MuzzleWorld(const FReservoirRun& Run, float SideOffset) const
{
    if (!Run.Gun) return Run.Camera.GetComponentLocation() + Run.Camera.GetForwardVector() * 400.f;
    const FTransform T = Run.Gun->GetComponentTransform();
    return T.TransformPosition(FVector(295.f, SideOffset, 18.f));
}

bool FReservoirArsenal::TraceAim(const FReservoirRun& Run, FVector& OutHit, bool& OutWater) const
{
    const FVector CamPos = Run.Camera.GetComponentLocation();
    const FVector CamDir = Run.Camera.GetForwardVector();
    const FVector End = CamPos + CamDir * 48000.f;
    FHitResult Hit;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ReservoirAim), true, &Run.Owner);
    const bool bSolid = Run.Owner.GetWorld()->LineTraceSingleByChannel(Hit, CamPos, End, ECC_Visibility, Query);
    FVector Best = bSolid ? Hit.ImpactPoint : End;
    OutWater = false;

    const double WaterZ = Run.Map.water * 100.0;
    if (CamDir.Z < -0.001 && CamPos.Z > WaterZ)
    {
        const double T = (WaterZ - CamPos.Z) / CamDir.Z;
        if (T > 50.0 && T < 48000.0)
        {
            const FVector WaterPt = CamPos + CamDir * T;
            if (!bSolid || FVector::DistSquared(CamPos, WaterPt) < FVector::DistSquared(CamPos, Best))
            {
                const double GroundH = Run.Map.height({WaterPt.Y * 0.01, -WaterPt.X * 0.01});
                if (GroundH <= Run.Map.water + 0.12)
                {
                    Best = WaterPt;
                    OutWater = true;
                }
            }
        }
    }
    OutHit = Best;
    return bSolid || OutWater;
}

void FReservoirArsenal::EjectBrassCase(FReservoirRun& Run, float Scale, float SpeedScale)
{
    if (SpentCases.IsEmpty()) return;
    FSpentCase& Slot = SpentCases[NextCaseIdx];
    NextCaseIdx = (NextCaseIdx + 1) % SpentCases.Num();
    if (!IsValid(Slot.Mesh)) return;

    const FTransform TurretXf = Run.Turret ? Run.Turret->GetComponentTransform() : FTransform::Identity;
    const FVector BreechWorld = TurretXf.TransformPosition(FVector(-52.f, 72.f, 56.f));
    const FVector RightDir = TurretXf.GetUnitAxis(EAxis::Y);
    const FVector BackDir = -TurretXf.GetUnitAxis(EAxis::X);

    Slot.Pos = BreechWorld;
    Slot.Vel = (RightDir * FMath::FRandRange(240.f, 360.f) + BackDir * FMath::FRandRange(85.f, 175.f) +
                FVector(0.f, 0.f, FMath::FRandRange(310.f, 440.f))) * SpeedScale;
    Slot.Rot = TurretXf.Rotator();
    Slot.AngVelDeg = FVector(FMath::FRandRange(-520.f, 520.f), FMath::FRandRange(480.f, 920.f), FMath::FRandRange(-640.f, 640.f));
    Slot.Age = 0.f;
    Slot.Life = 7.5f;
    Slot.bActive = true;
    Slot.bClinked = false;

    Slot.Mesh->SetWorldLocationAndRotation(Slot.Pos, Slot.Rot);
    Slot.Mesh->SetWorldScale3D(FVector(Scale));
    Slot.Mesh->SetVisibility(true);
}

void FReservoirArsenal::StampCraterDecal(FReservoirRun& Run, const FVector& WorldPos, float RadiusCm, float RimDust)
{
    if (CraterPool.IsEmpty()) return;
    FCraterSlot& Slot = CraterPool[NextCraterIdx];
    NextCraterIdx = (NextCraterIdx + 1) % CraterPool.Num();
    if (!IsValid(Slot.Decal) || !IsValid(Slot.Mat)) return;

    const double Gx = WorldPos.Y * 0.01, Gz = -WorldPos.X * 0.01;
    const double GroundZ = Run.Map.height({Gx, Gz}) * 100.0;
    const FVector StampPos(WorldPos.X, WorldPos.Y, FMath::Max(WorldPos.Z, GroundZ) + 12.0);
    Slot.Mat->SetVectorParameterValue(TEXT("CraterParams"),
        FLinearColor(0.92f, FMath::FRandRange(0.f, 10.f), RimDust, 0.94f));
    Slot.Decal->DecalSize = FVector(220.f, RadiusCm, RadiusCm);
    Slot.Decal->SetWorldLocationAndRotation(StampPos, FRotator(-90.f, FMath::FRandRange(0.f, 360.f), 0.f));
    Slot.Decal->SetVisibility(true);
}

void FReservoirArsenal::SpawnBlastCloud(FReservoirRun& Run, const FVector& Pos, float StartRadiusCm, float EndRadiusCm,
                                        const FVector& Vel, float Life, float HeatBoost, float Seed,
                                        float LightIntensity, float LightRadius)
{
    if (!FxActor || !MeshSphere) return;
    int32 MeshIdx = -1;
    for (int32 I = 0; I < MeshPool.Num(); ++I)
    {
        if (!MeshPool[I].bInUse && IsValid(MeshPool[I].Mesh) && IsValid(MeshPool[I].MatBlast))
        {
            MeshIdx = I;
            break;
        }
    }
    if (MeshIdx < 0) return;

    // Engine BasicShapes/Sphere has radius 50 cm at Scale 1.0.
    const FVector StartScale(StartRadiusCm / 50.f);
    const FVector EndScale(EndRadiusCm / 50.f);
    FPooledFxMesh& Slot = MeshPool[MeshIdx];
    Slot.bInUse = true;
    Slot.Mesh->SetStaticMesh(MeshSphere);
    Slot.Mesh->SetWorldLocationAndRotation(Pos, FRotator::ZeroRotator);
    Slot.Mesh->SetWorldScale3D(StartScale);

    const FVector Sun = CurrentSunDir(Run);
    const float SmokeLum = SmokeLumScale(Run);
    Slot.MatBlast->SetVectorParameterValue(TEXT("BlastCenter"), FLinearColor(Pos.X, Pos.Y, Pos.Z, StartRadiusCm));
    Slot.MatBlast->SetVectorParameterValue(TEXT("BlastParams"), FLinearColor(0.01f, Seed, SmokeLum, HeatBoost));
    Slot.MatBlast->SetVectorParameterValue(TEXT("SunDirWS"), FLinearColor(Sun.X, Sun.Y, Sun.Z, 1.f));
    Slot.Mesh->SetMaterial(0, Slot.MatBlast);
    Slot.Mesh->SetVisibility(true);

    int32 LightIdx = -1;
    if (LightIntensity > 1.f)
    {
        for (int32 I = 0; I < LightPool.Num(); ++I)
        {
            if (!LightPool[I].bInUse && IsValid(LightPool[I].Light))
            {
                LightIdx = I;
                break;
            }
        }
        if (LightIdx >= 0)
        {
            FPooledLight& LSlot = LightPool[LightIdx];
            LSlot.bInUse = true;
            LSlot.Light->SetWorldLocation(Pos + FVector(0., 0., 95.));
            LSlot.Light->SetLightColor(FLinearColor(1.f, 0.58f, 0.18f));
            LSlot.Light->SetIntensity(LightIntensity * 30.f);
            LSlot.Light->SetAttenuationRadius(LightRadius * 1.5f);
            LSlot.Light->SetVisibility(true);
        }
    }

    FTransientFx Fx;
    Fx.PoolMeshIdx = MeshIdx;
    Fx.PoolLightIdx = LightIdx;
    Fx.Mat = Slot.MatBlast;
    Fx.Pos = Pos;
    Fx.Vel = Vel;
    Fx.StartScale = StartScale;
    Fx.EndScale = EndScale;
    Fx.BaseIntensity = LightIntensity;
    Fx.Life = FMath::Max(0.15f, Life);
    Fx.Seed = Seed;
    Fx.ModeParam = SmokeLum;
    Fx.ExtraParam = HeatBoost;
    Fx.Kind = EFxKind::BlastCloud;
    Effects.Add(Fx);
}

void FReservoirArsenal::SpawnStarFx(FReservoirRun& Run, const FVector& Pos, const FRotator& Rot,
                                    const FVector& StartScale, const FVector& EndScale, const FVector& Vel,
                                    float Gravity, const FLinearColor& Color, float Life, float Mode,
                                    bool bBillboard, bool bAlignVel, float Sharpness,
                                    float LightIntensity, float LightRadius)
{
    if (!FxActor || !MeshPlane) return;
    int32 MeshIdx = -1;
    for (int32 I = 0; I < MeshPool.Num(); ++I)
    {
        if (!MeshPool[I].bInUse && IsValid(MeshPool[I].Mesh) && IsValid(MeshPool[I].MatStar))
        {
            MeshIdx = I;
            break;
        }
    }
    if (MeshIdx < 0) return;

    const float Phase = FMath::FRandRange(0.f, 2.f * PI);
    FRotator InitRot = Rot;
    if (bBillboard)
    {
        const FVector ToCam = (Run.Camera.GetComponentLocation() - Pos).GetSafeNormal();
        InitRot = FRotationMatrix::MakeFromZ(ToCam).Rotator();
    }
    else if (bAlignVel && !Vel.IsNearlyZero())
    {
        const FVector ToCam = (Run.Camera.GetComponentLocation() - Pos).GetSafeNormal();
        InitRot = FRotationMatrix::MakeFromXZ(Vel.GetSafeNormal(), ToCam).Rotator();
    }

    FPooledFxMesh& Slot = MeshPool[MeshIdx];
    Slot.bInUse = true;
    Slot.Mesh->SetStaticMesh(MeshPlane);
    Slot.Mesh->SetWorldLocationAndRotation(Pos, InitRot);
    Slot.Mesh->SetWorldScale3D(StartScale);
    Slot.MatStar->SetVectorParameterValue(TEXT("GlowColor"), Color);
    Slot.MatStar->SetVectorParameterValue(TEXT("StarParams"), FLinearColor(1.0f, Mode, Phase, Sharpness));
    Slot.Mesh->SetMaterial(0, Slot.MatStar);
    Slot.Mesh->SetVisibility(true);

    int32 LightIdx = -1;
    if (LightIntensity > 1.f)
    {
        for (int32 I = 0; I < LightPool.Num(); ++I)
        {
            if (!LightPool[I].bInUse && IsValid(LightPool[I].Light))
            {
                LightIdx = I;
                break;
            }
        }
        if (LightIdx >= 0)
        {
            FPooledLight& LSlot = LightPool[LightIdx];
            LSlot.bInUse = true;
            LSlot.Light->SetWorldLocation(Pos);
            LSlot.Light->SetLightColor(Color.GetClamped(0.f, 1.f));
            LSlot.Light->SetIntensity(LightIntensity * 28.f);
            LSlot.Light->SetAttenuationRadius(LightRadius * 1.4f);
            LSlot.Light->SetVisibility(true);
        }
    }

    FTransientFx Fx;
    Fx.PoolMeshIdx = MeshIdx;
    Fx.PoolLightIdx = LightIdx;
    Fx.Mat = Slot.MatStar;
    Fx.Pos = Pos;
    Fx.Vel = Vel;
    Fx.StartScale = StartScale;
    Fx.EndScale = EndScale;
    Fx.Color = Color;
    Fx.BaseIntensity = LightIntensity;
    Fx.Gravity = Gravity;
    Fx.Life = FMath::Max(0.03f, Life);
    Fx.Seed = Phase;
    Fx.ModeParam = Mode;
    Fx.ExtraParam = Sharpness;
    Fx.Kind = EFxKind::MuzzleStar;
    Fx.bBillboard = bBillboard;
    Fx.bAlignVel = bAlignVel;
    Effects.Add(Fx);
}

void FReservoirArsenal::SpawnSmokePuff(FReservoirRun& Run, const FVector& Pos, float StartSizeCm, float EndSizeCm,
                                       const FVector& Vel, float Drag, const FLinearColor& Albedo, float Alpha,
                                       float Life, float InnerGlow)
{
    if (!FxActor || !MeshPlane) return;
    int32 MeshIdx = -1;
    for (int32 I = 0; I < MeshPool.Num(); ++I)
    {
        if (!MeshPool[I].bInUse && IsValid(MeshPool[I].Mesh) && IsValid(MeshPool[I].MatSmoke))
        {
            MeshIdx = I;
            break;
        }
    }
    if (MeshIdx < 0) return;

    const float Seed = FMath::FRandRange(0.f, 16.f);
    const FVector ToCam = (Run.Camera.GetComponentLocation() - Pos).GetSafeNormal();
    const FRotator BillRot = FRotationMatrix::MakeFromZ(ToCam).Rotator();
    const FVector StartScale(StartSizeCm / 100.f);
    const FVector EndScale(EndSizeCm / 100.f);

    FPooledFxMesh& Slot = MeshPool[MeshIdx];
    Slot.bInUse = true;
    Slot.Mesh->SetStaticMesh(MeshPlane);
    Slot.Mesh->SetWorldLocationAndRotation(Pos, BillRot);
    Slot.Mesh->SetWorldScale3D(StartScale);
    const float SmokeLum = SmokeLumScale(Run);
    Slot.MatSmoke->SetVectorParameterValue(TEXT("SmokeTint"), FLinearColor(Albedo.R, Albedo.G, Albedo.B, SmokeLum));
    Slot.MatSmoke->SetVectorParameterValue(TEXT("SmokeParams"), FLinearColor(Alpha, 0.f, Seed, InnerGlow));
    Slot.Mesh->SetMaterial(0, Slot.MatSmoke);
    Slot.Mesh->SetVisibility(true);

    FTransientFx Fx;
    Fx.PoolMeshIdx = MeshIdx;
    Fx.Mat = Slot.MatSmoke;
    Fx.Pos = Pos;
    Fx.Vel = Vel;
    Fx.StartScale = StartScale;
    Fx.EndScale = EndScale;
    Fx.Color = FLinearColor(Albedo.R, Albedo.G, Albedo.B, Alpha);
    Fx.Drag = Drag;
    Fx.Life = FMath::Max(0.10f, Life);
    Fx.Seed = Seed;
    Fx.ModeParam = SmokeLum;
    Fx.ExtraParam = InnerGlow;
    Fx.Kind = EFxKind::SmokePlume;
    Fx.bBillboard = true;
    Effects.Add(Fx);
}

void FReservoirArsenal::SpawnFxMesh(FReservoirRun& Run, UStaticMesh* Mesh, const FVector& Pos, const FRotator& Rot,
                                    const FVector& StartScale, const FVector& EndScale, const FVector& Vel,
                                    float Gravity, const FLinearColor& Color, float Life, bool bAdditive,
                                    float LightIntensity, float LightRadius)
{
    if (!FxActor || !Mesh) return;
    int32 MeshIdx = -1;
    for (int32 I = 0; I < MeshPool.Num(); ++I)
    {
        if (!MeshPool[I].bInUse && IsValid(MeshPool[I].Mesh))
        {
            MeshIdx = I;
            break;
        }
    }
    if (MeshIdx < 0) return;

    FPooledFxMesh& Slot = MeshPool[MeshIdx];
    Slot.bInUse = true;
    Slot.Mesh->SetStaticMesh(Mesh);
    Slot.Mesh->SetWorldLocationAndRotation(Pos, Rot);
    Slot.Mesh->SetWorldScale3D(StartScale);
    UMaterialInstanceDynamic* Dyn = bAdditive ? Slot.MatAdd : Slot.MatOpaque;
    Dyn->SetVectorParameterValue(TEXT("GlowColor"), Color);
    Dyn->SetScalarParameterValue(TEXT("Alpha"), bAdditive ? 0.95f : 1.0f);
    Slot.Mesh->SetMaterial(0, Dyn);
    Slot.Mesh->SetVisibility(true);

    int32 LightIdx = -1;
    if (LightIntensity > 1.f)
    {
        for (int32 I = 0; I < LightPool.Num(); ++I)
        {
            if (!LightPool[I].bInUse && IsValid(LightPool[I].Light))
            {
                LightIdx = I;
                break;
            }
        }
        if (LightIdx >= 0)
        {
            FPooledLight& LSlot = LightPool[LightIdx];
            LSlot.bInUse = true;
            LSlot.Light->SetWorldLocation(Pos + FVector(0., 0., 80.));
            LSlot.Light->SetLightColor(Color.GetClamped(0.f, 1.f));
            LSlot.Light->SetIntensity(LightIntensity * 28.f);
            LSlot.Light->SetAttenuationRadius(LightRadius * 1.45f);
            LSlot.Light->SetVisibility(true);
        }
    }

    FTransientFx Fx;
    Fx.PoolMeshIdx = MeshIdx;
    Fx.PoolLightIdx = LightIdx;
    Fx.Mat = Dyn;
    Fx.Pos = Pos;
    Fx.Vel = Vel;
    Fx.StartScale = StartScale;
    Fx.EndScale = EndScale;
    Fx.Color = Color;
    Fx.BaseIntensity = LightIntensity;
    Fx.Gravity = Gravity;
    Fx.Life = FMath::Max(0.04f, Life);
    Fx.Kind = bAdditive ? EFxKind::GlowAdd : EFxKind::GlowOpaque;
    Effects.Add(Fx);
}

void FReservoirArsenal::SpawnLightningBolt(FReservoirRun& Run, const FVector& Start, const FVector& End,
                                           const FLinearColor& Color, float Thickness, float Life, int32 Segments)
{
    if (!MeshCylinder) return;
    const FVector Delta = End - Start;
    const float TotalLen = Delta.Size();
    if (TotalLen < 20.f) return;
    const FVector Dir = Delta / TotalLen;
    const FVector Side = FVector::CrossProduct(Dir, FMath::Abs(Dir.Z) > 0.9f ? FVector::ForwardVector : FVector::UpVector).GetSafeNormal();
    const FVector Up = FVector::CrossProduct(Side, Dir).GetSafeNormal();

    FVector Prev = Start;
    for (int32 I = 1; I <= Segments; ++I)
    {
        const float Frac = float(I) / float(Segments);
        FVector Next = FMath::Lerp(Start, End, Frac);
        if (I < Segments)
        {
            const float Jitter = FMath::Min(TotalLen * 0.065f, 160.f) * FMath::Sin(Frac * PI);
            Next += Side * FMath::FRandRange(-Jitter, Jitter) + Up * FMath::FRandRange(-Jitter, Jitter);
        }
        const FVector Seg = Next - Prev;
        const float SegLen = Seg.Size();
        const FVector Mid = (Prev + Next) * 0.5f;
        const FRotator Rot = FRotationMatrix::MakeFromZ(Seg).Rotator();
        const FVector CoreScale(Thickness, Thickness, SegLen / 100.f);
        const FVector HaloScale(Thickness * 3.0f, Thickness * 3.0f, SegLen / 100.f);
        SpawnFxMesh(Run, MeshCylinder, Mid, Rot, CoreScale, CoreScale * FVector(0.15f, 0.15f, 1.f),
                    FVector::ZeroVector, 0.f, FLinearColor(32.f, 68.f, 110.f, 1.f), Life, true);
        SpawnFxMesh(Run, MeshCylinder, Mid, Rot, HaloScale, HaloScale * FVector(0.2f, 0.2f, 1.f),
                    FVector::ZeroVector, 0.f, Color * 1.4f, Life * 1.25f, true);
        Prev = Next;
    }
}

void FReservoirArsenal::SpawnWaterGeyser(FReservoirRun& Run, const FVector& SurfacePos, float Scale)
{
    PlaySfx(Run, SfxWaterSplash, SurfacePos, FMath::Clamp(0.6f + 0.4f * Scale, 0.4f, 1.2f),
            FMath::FRandRange(0.88f, 1.12f));
    // Towering sunlit whitewater spray puffs + expanding surface shockwave ring + arcing water streaks!
    for (int32 K = 0; K < 5; ++K)
    {
        const float Frac = float(K) / 4.f;
        SpawnSmokePuff(Run, SurfacePos + FVector(FMath::FRandRange(-45.f, 45.f), FMath::FRandRange(-45.f, 45.f), (45.f + Frac * 260.f) * Scale),
                       (130.f + Frac * 110.f) * Scale, (340.f + Frac * 280.f) * Scale,
                       FVector(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 90.f), (520.f - Frac * 180.f) * Scale),
                       1.8f, FLinearColor(0.62f, 0.68f, 0.72f), 0.78f, 1.05f + Frac * 0.35f, 0.f);
    }
    SpawnStarFx(Run, SurfacePos + FVector(0., 0., 14.), FRotator::ZeroRotator,
                FVector(1.8f * Scale), FVector(11.5f * Scale), FVector::ZeroVector, 0.f,
                FLinearColor(6.5f, 8.5f, 10.5f, 1.f), 0.88f, 1.f, false, false);
    const int32 Drops = FMath::Clamp(int32(12 * Scale), 5, 16);
    for (int32 I = 0; I < Drops; ++I)
    {
        const float A = FMath::FRandRange(0.f, 2.f * PI);
        const float Spd = FMath::FRandRange(260.f, 720.f) * Scale;
        const FVector Vel(FMath::Cos(A) * Spd, FMath::Sin(A) * Spd, FMath::FRandRange(540.f, 1220.f) * Scale);
        SpawnStarFx(Run, SurfacePos + FVector(0., 0., 35.), FRotator::ZeroRotator,
                    FVector(0.95f * Scale, 0.35f * Scale, 1.f), FVector(0.45f * Scale, 0.18f * Scale, 1.f),
                    Vel, 1450.f, FLinearColor(7.5f, 9.5f, 11.5f, 1.f), 0.95f, 2.f, false, true);
    }
}

void FReservoirArsenal::SpawnShatterChunks(FReservoirRun& Run, const FVector& Center, const FVector& ImpulseDir,
                                           int32 Count, UMaterialInterface* Mat, float Scale)
{
    if (!FxActor || !MeshCube || Props.Num() > 230) return;
    UStaticMesh* ChunkMesh = (Run.RockMeshIds.Num() > 0) ? Reservoir::LoadMesh(Run.RockMeshIds.Last()) : MeshCube;
    if (!ChunkMesh) ChunkMesh = MeshCube;
    for (int32 I = 0; I < Count; ++I)
    {
        const FVector Offset(FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(10.f, 95.f));
        auto* Chunk = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
        Chunk->SetStaticMesh(ChunkMesh);
        if (ChunkMesh == MeshCube && Mat) Chunk->SetMaterial(0, Mat);
        Chunk->SetWorldLocationAndRotation(Center + Offset, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), 0.f));
        const float S = (ChunkMesh == MeshCube) ? FMath::FRandRange(0.18f, 0.42f) : FMath::FRandRange(0.22f, 0.48f);
        Chunk->SetWorldScale3D(FVector(S, S * 0.9f, S * 0.8f) * Scale);
        Chunk->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Chunk->SetCollisionObjectType(ECC_PhysicsBody);
        Chunk->SetCollisionResponseToAllChannels(ECR_Block);
        Chunk->SetSimulatePhysics(true);
        Chunk->SetMassOverrideInKg(NAME_None, 24.f, true);
        Chunk->SetCastShadow(true);
        Chunk->RegisterComponent();

        const FVector Vel = (ImpulseDir.GetSafeNormal() * 0.55f + FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(0.45f, 1.35f))).GetSafeNormal()
            * FMath::FRandRange(650.f, 1750.f);
        Chunk->SetPhysicsLinearVelocity(Vel);
        Chunk->SetPhysicsAngularVelocityInDegrees(FVector(FMath::FRandRange(-420.f, 420.f), FMath::FRandRange(-420.f, 420.f), FMath::FRandRange(-420.f, 420.f)));

        FDestructibleProp P;
        P.Mesh = Chunk;
        P.InitialPos = Center;
        P.bSimulating = true;
        P.Health = 9999.f;
        Props.Add(P);
    }
}

void FReservoirArsenal::DamageTreesAndProps(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                                            float Damage, bool bElectric)
{
    TArray<FVector> ChainExplosions;
    const float R2 = Radius * Radius;
    int32 Shattered = 0;

    for (FDestructibleProp& Prop : Props)
    {
        if (!IsValid(Prop.Mesh) || Prop.bStaticFort) continue;
        const FVector Pos = Prop.Mesh->GetComponentLocation();
        const float DistSq = FVector::DistSquared(Center, Pos);
        if (DistSq > R2) continue;
        const float Dist = FMath::Sqrt(DistSq);
        const float Falloff = 1.f - FMath::Clamp(Dist / Radius, 0.f, 1.f);
        const FVector Dir = ((Pos - Center).GetSafeNormal() + FVector(0., 0., 0.58)).GetSafeNormal();

        if (!Prop.bSimulating)
        {
            Prop.bSimulating = true;
            Prop.Mesh->SetSimulatePhysics(true);
        }
        Prop.Mesh->AddImpulse(Dir * Impulse * (0.48f + 0.75f * Falloff), NAME_None, true);
        Prop.Mesh->AddAngularImpulseInDegrees(
            FVector(FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f), FMath::FRandRange(-180.f, 180.f)) * (0.5f + Falloff),
            NAME_None, true);

        Prop.Health -= Damage * (0.35f + 0.65f * Falloff);
        if (Prop.bExplosive && !Prop.bDetonated && Prop.Health <= 0.f)
        {
            Prop.bDetonated = true;
            ChainExplosions.Add(Pos);
            Prop.Mesh->DestroyComponent();
            Prop.Mesh = nullptr;
        }
        else if (!Prop.bExplosive && Prop.Health <= 0.f && Shattered < 6)
        {
            ++Shattered;
            UMaterialInterface* Mat = Prop.Mesh->GetMaterial(0);
            Prop.Mesh->DestroyComponent();
            Prop.Mesh = nullptr;
            SpawnShatterChunks(Run, Pos, Dir, 4, Mat, 1.15f);
        }
    }
    if (Shattered > 0) PlaySfx(Run, SfxDebris, Center, 0.78f, FMath::FRandRange(0.85f, 1.15f));

    // Snap & topple real reservoir pine trees with Chaos rigid-body physics!
    int32 Felled = 0;
    for (FTreeTrack& Track : TreeTracks)
    {
        if (!Track.Group || !Track.Mesh) continue;
        bool bDirty = false;
        for (int32 I = 0; I < Track.OriginalTransforms.Num(); ++I)
        {
            if (Track.Destroyed[I]) continue;
            const FVector TreePos = Track.OriginalTransforms[I].GetLocation();
            const float DistSq = FVector::DistSquared(Center, TreePos);
            if (DistSq > R2) continue;

            Track.Destroyed[I] = true;
            FTransform Hidden = Track.OriginalTransforms[I];
            Hidden.SetScale3D(FVector::ZeroVector);
            Track.Group->UpdateInstanceTransform(I, Hidden, false, false, true);
            bDirty = true;

            if (FxActor && FallingTrees.Num() < 64)
            {
                auto* Fallen = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
                Fallen->SetStaticMesh(Track.Mesh);
                Fallen->SetWorldTransform(Track.OriginalTransforms[I]);
                Fallen->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
                Fallen->SetCollisionObjectType(ECC_PhysicsBody);
                Fallen->SetCollisionResponseToAllChannels(ECR_Block);
                Fallen->SetSimulatePhysics(true);
                Fallen->SetMassOverrideInKg(NAME_None, 420.f, true);
                Fallen->SetLinearDamping(0.25f);
                Fallen->SetAngularDamping(0.35f);
                Fallen->SetCastShadow(true);
                Fallen->RegisterComponent();

                const FVector Away = (TreePos - Center).GetSafeNormal2D();
                const FVector Launch = (Away + FVector(0., 0., 0.42)).GetSafeNormal() * FMath::Min(Impulse * 0.72f, 1450.f);
                Fallen->AddImpulse(Launch, NAME_None, true);
                const FVector ToppleAxis = FVector::CrossProduct(FVector::UpVector, Away).GetSafeNormal();
                Fallen->AddAngularImpulseInDegrees(ToppleAxis * FMath::FRandRange(95.f, 220.f), NAME_None, true);

                FFallingTree FT;
                FT.Mesh = Fallen;
                FallingTrees.Add(FT);

                if (bElectric)
                {
                    SpawnLightningBolt(Run, Center + FVector(0., 0., 120.), TreePos + FVector(0., 0., 320.),
                                       FLinearColor(6.f, 14.f, 38.f, 1.f), 0.14f, 0.32f, 7);
                }
                ++Felled;
            }
        }
        if (bDirty) Track.Group->MarkRenderStateDirty();
    }
    if (Felled > 0) PlaySfx(Run, SfxWoodSnap, Center, 0.85f, FMath::FRandRange(0.85f, 1.15f));

    // Secondary chain-detonation of struck fuel drums & propane tanks with true volumetric fire-and-smoke clouds!
    for (const FVector& Pos : ChainExplosions)
    {
        PlaySfx(Run, SfxExplosionSmall, Pos, 0.95f, FMath::FRandRange(0.9f, 1.12f));
        StampCraterDecal(Run, Pos, 185.f, 0.16f);
        SpawnStarFx(Run, Pos + FVector(0., 0., 65.), FRotator::ZeroRotator,
                    FVector(2.2f), FVector(5.4f), FVector::ZeroVector, 0.f,
                    FLinearColor(34.f, 14.f, 2.6f, 1.f), 0.13f, 0.f, true, false, 1.0f, 220000.f, 2400.f);
        SpawnBlastCloud(Run, Pos + FVector(0., 0., 85.), 135.f, 390.f, FVector(0., 0., 185.),
                        1.55f, 1.12f, FMath::FRandRange(0.f, 8.f));
        for (int32 S = 0; S < 8; ++S)
        {
            const float A = FMath::FRandRange(0.f, 2.f * PI);
            const float Spd = FMath::FRandRange(450.f, 1350.f);
            SpawnStarFx(Run, Pos + FVector(0., 0., 55.), FRotator::ZeroRotator,
                        FVector(1.15f, 0.28f, 1.f), FVector(0.35f, 0.12f, 1.f),
                        FVector(FMath::Cos(A) * Spd, FMath::Sin(A) * Spd, FMath::FRandRange(480.f, 1180.f)),
                        1480.f, FLinearColor(32.f, 12.f, 2.2f, 1.f), FMath::FRandRange(0.45f, 0.95f), 2.f, false, true);
        }
        DamageTreesAndProps(Run, Pos, 820.f, 1150.f, 110.f, false);
    }
}

void FReservoirArsenal::Detonate(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                                 float Damage, const FLinearColor& FlashColor, float Scale, bool bWater, bool bElectric)
{
    const float DistCam = FVector::Dist(Run.Camera.GetComponentLocation(), Center);
    CameraShake = FMath::Max(CameraShake, FMath::Clamp(Scale * (1.f - DistCam / 14000.f), 0.f, 1.4f));

    if (bWater || Center.Z <= Run.Map.water * 100.0 + 90.0)
    {
        SpawnWaterGeyser(Run, FVector(Center.X, Center.Y, Run.Map.water * 100.0), Scale * 1.15f);
    }
    else
    {
        StampCraterDecal(Run, Center, 235.f * Scale, bElectric ? 0.04f : 0.15f);
    }

    // 1. Classic Metal Max 1 blinding 8-point cruciform impact starburst + ground Mach shockwave ring!
    SpawnStarFx(Run, Center + FVector(0., 0., 70. * Scale), FRotator::ZeroRotator,
                FVector(2.8f * Scale), FVector(7.2f * Scale), FVector::ZeroVector, 0.f,
                FlashColor, 0.15f, 0.f, true, false, 0.95f, 340000.f * Scale, 3600.f * Scale);
    SpawnStarFx(Run, Center + FVector(0., 0., 24.), FRotator::ZeroRotator,
                FVector(1.6f * Scale), FVector(12.8f * Scale), FVector::ZeroVector, 0.f,
                FlashColor * 0.65f, 0.34f, 1.f, false, false);

    // 2. Multi-lobe 16-step 3D Raymarched Volumetric Blackbody Fireball -> Rising Charcoal Mushroom Cloud!
    if (!bElectric)
    {
        const float BaseSeed = FMath::FRandRange(0.f, 10.f);
        SpawnBlastCloud(Run, Center + FVector(0., 0., 110. * Scale),
                        165.f * Scale, 480.f * Scale, FVector(0., 0., 235. * Scale),
                        1.85f + 0.35f * Scale, 1.18f, BaseSeed, 280000.f * Scale, 3200.f * Scale);
        for (int32 Lobe = 0; Lobe < 2; ++Lobe)
        {
            const float Ang = BaseSeed * 2.1f + Lobe * PI + FMath::FRandRange(-0.4f, 0.4f);
            const FVector Off(FMath::Cos(Ang) * 95.f * Scale, FMath::Sin(Ang) * 95.f * Scale, 65.f * Scale);
            const FVector Drift(FMath::Cos(Ang) * 75.f * Scale, FMath::Sin(Ang) * 75.f * Scale, 155.f * Scale);
            SpawnBlastCloud(Run, Center + Off, 120.f * Scale, 360.f * Scale, Drift,
                            1.55f + 0.25f * Scale, 1.0f, BaseSeed + 1.7f + Lobe * 2.3f);
        }
        // Outward-rolling base dust collar hugging the crater rim.
        if (!bWater)
        {
            for (int32 D = 0; D < 4; ++D)
            {
                const float A = D * HALF_PI + BaseSeed;
                const FVector OutDir(FMath::Cos(A), FMath::Sin(A), 0.14f);
                SpawnSmokePuff(Run, Center + OutDir * (75.f * Scale) + FVector(0., 0., 35.),
                               140.f * Scale, 380.f * Scale, OutDir * (320.f * Scale), 2.4f,
                               FLinearColor(0.24f, 0.20f, 0.16f), 0.76f, 1.35f, 0.18f);
            }
        }
    }
    else
    {
        // Electric plasma ionization cloud + ozone smoke.
        SpawnSmokePuff(Run, Center + FVector(0., 0., 90.), 180.f * Scale, 460.f * Scale,
                       FVector(0., 0., 160.), 1.8f, FLinearColor(0.24f, 0.30f, 0.38f), 0.62f, 1.1f, 0.f);
    }

    // 3. Velocity-stretched incandescent metal cinder streaks arcing outward under gravity (NEVER round balls!).
    const int32 Sparks = FMath::Clamp(int32(18 * Scale), 10, 24);
    for (int32 I = 0; I < Sparks; ++I)
    {
        const float A = FMath::FRandRange(0.f, 2.f * PI);
        const float Spd = FMath::FRandRange(480.f, 1780.f) * Scale;
        const FVector Vel(FMath::Cos(A) * Spd, FMath::Sin(A) * Spd, FMath::FRandRange(520.f, 1480.f) * Scale);
        SpawnStarFx(Run, Center + FVector(0., 0., 55.), FRotator::ZeroRotator,
                    FVector(1.35f * Scale, 0.30f * Scale, 1.f), FVector(0.42f * Scale, 0.12f * Scale, 1.f),
                    Vel, 1520.f, FlashColor * 1.35f, FMath::FRandRange(0.55f, 1.18f), 2.f, false, true);
    }

    DamageTreesAndProps(Run, Center, Radius, Impulse, Damage, bElectric);
}

void FReservoirArsenal::FireGaia220(FReservoirRun& Run, const FVector& AimPoint)
{
    const FVector Muzzle = MuzzleWorld(Run, 0.f);
    const FVector Dir = (AimPoint - Muzzle).GetSafeNormal();
    Recoil = 44.f;
    CameraShake = FMath::Max(CameraShake, 0.78f);
    PlaySfx(Run, SfxCannon220, Muzzle, 1.0f, FMath::FRandRange(0.95f, 1.04f));

    // Eject gleaming spinning 220mm brass cartridge casing from turret right breech hatch!
    EjectBrassCase(Run, 0.86f, 1.0f);

    // Classic Metal Max 1 3D crossed artillery muzzle starburst + supersonic Mach shockwave ring (zero spheres!).
    SpawnStarFx(Run, Muzzle + Dir * 42.f, FRotator::ZeroRotator,
                FVector(2.3f), FVector(4.6f), Dir * 320.f, 0.f,
                FLinearColor(36.f, 16.f, 3.4f, 1.f), 0.12f, 0.f, true, false, 0.92f, 240000.f, 2800.f);
    const FVector UpAxis = FMath::Abs(Dir.Z) > 0.92f ? FVector::RightVector : FVector::UpVector;
    const FVector SideAxis = FVector::CrossProduct(UpAxis, Dir).GetSafeNormal();
    SpawnStarFx(Run, Muzzle + Dir * 95.f, FRotationMatrix::MakeFromXZ(Dir, UpAxis).Rotator(),
                FVector(2.6f, 1.6f, 1.f), FVector(4.4f, 2.5f, 1.f), Dir * 480.f, 0.f,
                FLinearColor(32.f, 14.f, 2.8f, 1.f), 0.11f, 0.f, false, false, 1.15f);
    SpawnStarFx(Run, Muzzle + Dir * 55.f, FRotationMatrix::MakeFromZ(Dir).Rotator(),
                FVector(1.1f), FVector(4.2f), Dir * 220.f, 0.f,
                FLinearColor(20.f, 11.f, 4.f, 1.f), 0.17f, 1.f, false, false);

    // Expanding propellant gun-smoke ring & forward smoke jet billowing from the 220mm muzzle brake!
    for (int32 K = 0; K < 4; ++K)
    {
        const float Ang = K * HALF_PI + 0.4f;
        const FVector Radial = SideAxis * FMath::Cos(Ang) + FVector::CrossProduct(Dir, SideAxis) * FMath::Sin(Ang);
        SpawnSmokePuff(Run, Muzzle + Dir * (55.f + K * 28.f) + Radial * 24.f,
                       115.f, 340.f, Dir * (380.f - K * 55.f) + Radial * 135.f + FVector(0., 0., 55.),
                       2.6f, FLinearColor(0.38f, 0.36f, 0.33f), 0.72f, 0.95f + K * 0.12f, K == 0 ? 0.35f : 0.f);
    }

    UStaticMesh* ProjMesh = MeshCannonShell ? MeshCannonShell : MeshSphere;
    if (!FxActor || !ProjMesh) return;
    auto* Shell = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Shell->SetStaticMesh(ProjMesh);
    Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Shell->SetCastShadow(true);
    Shell->SetWorldLocationAndRotation(Muzzle, Dir.Rotation());
    Shell->SetWorldScale3D(MeshCannonShell ? FVector(1.38f) : FVector(0.72f, 0.28f, 0.28f));
    if (!MeshCannonShell && MatGlowAdd)
    {
        auto* Dyn = UMaterialInstanceDynamic::Create(MatGlowAdd, Shell);
        Dyn->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(85.f, 34.f, 8.f, 1.f));
        Dyn->SetScalarParameterValue(TEXT("Alpha"), 1.0f);
        Shell->SetMaterial(0, Dyn);
    }
    Shell->RegisterComponent();

    auto* Light = Reservoir::Part<UPointLightComponent>(*FxActor, FxActor->GetRootComponent());
    Light->SetWorldLocation(Muzzle);
    Light->SetLightColor(FLinearColor(1.f, 0.62f, 0.18f));
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(2200000.f);
    Light->SetAttenuationRadius(2100.f);
    Light->SetCastShadows(false);
    Light->RegisterComponent();

    FProjectile P;
    P.Visual = Shell;
    P.Light = Light;
    P.Pos = Muzzle;
    P.Vel = Dir * 16200.f;
    P.Weapon = 0;
    P.Seed = FMath::FRandRange(0.f, 10.f);
    Projectiles.Add(P);
}

void FReservoirArsenal::FireVulcan30(FReservoirRun& Run, const FVector& AimPoint)
{
    VulcanSide = 1 - VulcanSide;
    const FVector Muzzle = MuzzleWorld(Run, VulcanSide == 0 ? -52.f : 52.f);
    const FVector BaseDir = (AimPoint - Muzzle).GetSafeNormal();
    const FVector Dir = (BaseDir + FVector(FMath::FRandRange(-0.010f, 0.010f), FMath::FRandRange(-0.010f, 0.010f), FMath::FRandRange(-0.008f, 0.008f))).GetSafeNormal();
    Recoil = FMath::Max(Recoil, 7.f);
    CameraShake = FMath::Max(CameraShake, 0.14f);
    PlaySfx(Run, SfxVulcan30, Muzzle, 0.65f, FMath::FRandRange(0.92f, 1.10f));

    EjectBrassCase(Run, 0.34f, 0.82f);
    SpawnStarFx(Run, Muzzle + Dir * 22.f, FRotator::ZeroRotator,
                FVector(0.92f), FVector(1.85f), Dir * 260.f, 0.f,
                FLinearColor(34.f, 20.f, 4.f, 1.f), 0.055f, 0.f, true, false, 1.25f, 54000.f, 1100.f);
    SpawnSmokePuff(Run, Muzzle + Dir * 32.f, 55.f, 145.f, Dir * 220.f + FVector(0., 0., 45.),
                   2.8f, FLinearColor(0.36f, 0.35f, 0.33f), 0.45f, 0.48f, 0.f);

    UStaticMesh* RoundMesh = MeshCannonShell ? MeshCannonShell : MeshCylinder;
    if (!FxActor || !RoundMesh) return;
    auto* Tracer = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Tracer->SetStaticMesh(RoundMesh);
    Tracer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Tracer->SetCastShadow(false);
    Tracer->SetWorldLocationAndRotation(Muzzle, MeshCannonShell ? Dir.Rotation() : FRotationMatrix::MakeFromZ(Dir).Rotator());
    Tracer->SetWorldScale3D(MeshCannonShell ? FVector(0.55f, 0.38f, 0.38f) : FVector(0.08f, 0.08f, 2.4f));
    if (!MeshCannonShell && MatGlowAdd)
    {
        auto* Dyn = UMaterialInstanceDynamic::Create(MatGlowAdd, Tracer);
        Dyn->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(72.f, 44.f, 10.f, 1.f));
        Dyn->SetScalarParameterValue(TEXT("Alpha"), 1.0f);
        Tracer->SetMaterial(0, Dyn);
    }
    Tracer->RegisterComponent();

    FProjectile P;
    P.Visual = Tracer;
    P.Pos = Muzzle;
    P.Vel = Dir * 25500.f;
    P.Weapon = 1;
    Projectiles.Add(P);
}

void FReservoirArsenal::FireThorPlasma(FReservoirRun& Run, const FVector& AimPoint, bool bWater)
{
    const FVector Muzzle = MuzzleWorld(Run, 0.f);
    Recoil = 24.f;
    CameraShake = FMath::Max(CameraShake, 0.85f);
    PlaySfx(Run, SfxThorZap, Muzzle, 1.0f, FMath::FRandRange(0.93f, 1.08f));

    SpawnStarFx(Run, Muzzle, FRotator::ZeroRotator,
                FVector(1.8f), FVector(3.8f), FVector::ZeroVector, 0.f,
                FLinearColor(12.f, 28.f, 58.f, 1.f), 0.16f, 0.f, true, false, 1.1f, 260000.f, 2800.f);

    // Crisp razor-sharp jagged high-voltage thunderbolts (no thick sausage tubes!) + branching ground forks.
    SpawnLightningBolt(Run, Muzzle, AimPoint, FLinearColor(8.f, 20.f, 52.f, 1.f), 0.048f, 0.34f, 22);
    SpawnLightningBolt(Run, Muzzle, AimPoint, FLinearColor(16.f, 10.f, 50.f, 1.f), 0.030f, 0.28f, 18);

    for (int32 I = 0; I < 6; ++I)
    {
        const float A = I * (PI / 3.f) + FMath::FRandRange(-0.35f, 0.35f);
        const FVector ForkEnd = AimPoint + FVector(FMath::Cos(A) * 720.f, FMath::Sin(A) * 720.f, FMath::FRandRange(-90.f, 380.f));
        SpawnLightningBolt(Run, AimPoint + FVector(0., 0., 70.), ForkEnd,
                           FLinearColor(6.f, 20.f, 54.f, 1.f), 0.028f, 0.32f, 9);
    }

    Detonate(Run, AimPoint, 1100.f, 1550.f, 145.f, FLinearColor(10.f, 24.f, 52.f, 1.f), 1.2f, bWater, true);
}

void FReservoirArsenal::UpdateNoahLaser(FReservoirRun& Run, float Dt, bool bActive)
{
    if (!LaserCore || !LaserHalo || !LaserHitOrb || !LaserLight) return;
    if (!bActive)
    {
        if (bLaserActive)
        {
            LaserCore->SetVisibility(false);
            LaserHalo->SetVisibility(false);
            LaserHitOrb->SetVisibility(false);
            LaserLight->SetVisibility(false);
            bLaserActive = false;
        }
        return;
    }

    FVector HitPt;
    bool bWater = false;
    TraceAim(Run, HitPt, bWater);
    const FVector Muzzle = MuzzleWorld(Run, 0.f);
    const FVector Delta = HitPt - Muzzle;
    const float Len = FMath::Max(Delta.Size(), 50.f);
    const FVector Mid = (Muzzle + HitPt) * 0.5f;
    const FRotator Rot = FRotationMatrix::MakeFromZ(Delta).Rotator();
    const float Pulse = 1.f + 0.18f * FMath::Sin(Run.Owner.GetWorld()->GetTimeSeconds() * 52.f);

    LaserCore->SetVisibility(true);
    LaserCore->SetWorldLocationAndRotation(Mid, Rot);
    LaserCore->SetWorldScale3D(FVector(0.22f * Pulse, 0.22f * Pulse, Len / 100.f));

    LaserHalo->SetVisibility(true);
    LaserHalo->SetWorldLocationAndRotation(Mid, Rot);
    LaserHalo->SetWorldScale3D(FVector(0.76f * Pulse, 0.76f * Pulse, Len / 100.f));

    const FVector ToCam = (Run.Camera.GetComponentLocation() - HitPt).GetSafeNormal();
    LaserHitOrb->SetVisibility(true);
    LaserHitOrb->SetWorldLocationAndRotation(HitPt + ToCam * 22.f, FRotationMatrix::MakeFromZ(ToCam).Rotator());
    LaserHitOrb->SetWorldScale3D(FVector(2.4f * Pulse));

    LaserLight->SetVisibility(true);
    LaserLight->SetWorldLocation(HitPt + FVector(0., 0., 90.));
    bLaserActive = true;
    CameraShake = FMath::Max(CameraShake, 0.16f);

    LaserSoundTimer -= Dt;
    if (LaserSoundTimer <= 0.f)
    {
        LaserSoundTimer = 0.18f;
        PlaySfx(Run, SfxNoahLaser, Muzzle, 0.72f, FMath::FRandRange(0.96f, 1.05f));
    }

    LaserTickTimer -= Dt;
    if (LaserTickTimer <= 0.f)
    {
        LaserTickTimer = 0.085f;
        if (bWater)
        {
            SpawnWaterGeyser(Run, FVector(HitPt.X, HitPt.Y, Run.Map.water * 100.0), 0.45f);
        }
        else
        {
            StampCraterDecal(Run, HitPt, 85.f, 0.08f);
            SpawnSmokePuff(Run, HitPt + FVector(0., 0., 35.), 75.f, 210.f,
                           FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-60.f, 60.f), 190.f),
                           1.8f, FLinearColor(0.22f, 0.20f, 0.19f), 0.55f, 0.72f, 0.35f);
            for (int32 I = 0; I < 5; ++I)
            {
                const FVector Vel(FMath::FRandRange(-560.f, 560.f), FMath::FRandRange(-560.f, 560.f), FMath::FRandRange(380.f, 960.f));
                SpawnStarFx(Run, HitPt + FVector(0., 0., 30.), FRotator::ZeroRotator,
                            FVector(0.95f, 0.24f, 1.f), FVector(0.32f, 0.10f, 1.f), Vel, 1350.f,
                            FLinearColor(56.f, 14.f, 3.5f, 1.f), 0.42f, 2.f, false, true);
            }
        }
        DamageTreesAndProps(Run, HitPt, 460.f, 680.f, 58.f, false);
    }
}

void FReservoirArsenal::LaunchSingleMissile(FReservoirRun& Run, int32 SlotIndex)
{
    UStaticMesh* MissileMesh = MeshAtmMissile ? MeshAtmMissile : MeshCylinder;
    if (!FxActor || !MissileMesh) return;
    const FVector LaunchPos = MuzzleWorld(Run, 85.f + (SlotIndex % 3) * 26.f) + FVector(0., 0., 55.f + (SlotIndex / 3) * 26.f);
    const FVector Spread(FMath::FRandRange(-620.f, 620.f), FMath::FRandRange(-620.f, 620.f), 0.f);
    FVector EndPos = SalvoTarget + Spread;
    const double GroundH = Run.Map.height({EndPos.Y * 0.01, -EndPos.X * 0.01});
    EndPos.Z = FMath::Max(GroundH, Run.Map.water) * 100.0;

    const float Dist = FVector::Dist(LaunchPos, EndPos);
    const FVector Mid = (LaunchPos + EndPos) * 0.5f + FVector(
        FMath::FRandRange(-420.f, 420.f),
        FMath::FRandRange(-420.f, 420.f),
        FMath::Clamp(Dist * 0.44f, 1350.f, 5600.f));

    PlaySfx(Run, SfxMissileLaunch, LaunchPos, 0.85f, FMath::FRandRange(0.92f, 1.12f));
    CameraShake = FMath::Max(CameraShake, 0.25f);

    // Classic Metal Max ATM tube backblast smoke puff & ignition star!
    SpawnStarFx(Run, LaunchPos, FRotator::ZeroRotator,
                FVector(1.35f), FVector(2.8f), FVector(0., 0., 160.), 0.f,
                FLinearColor(30.f, 12.f, 2.4f, 1.f), 0.11f, 0.f, true, false, 1.1f, 95000.f, 1500.f);
    SpawnSmokePuff(Run, LaunchPos, 95.f, 285.f, FVector(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 90.f), 145.f),
                   2.2f, FLinearColor(0.42f, 0.40f, 0.37f), 0.75f, 0.85f, 0.30f);

    auto* Rocket = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Rocket->SetStaticMesh(MissileMesh);
    Rocket->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Rocket->SetCastShadow(true);
    Rocket->SetWorldLocation(LaunchPos);
    Rocket->SetWorldScale3D(MeshAtmMissile ? FVector(1.28f) : FVector(0.18f, 0.18f, 1.35f));
    if (!MeshAtmMissile && MatGlowAdd)
    {
        auto* Dyn = UMaterialInstanceDynamic::Create(MatGlowAdd, Rocket);
        Dyn->SetVectorParameterValue(TEXT("GlowColor"), FLinearColor(68.f, 24.f, 5.f, 1.f));
        Dyn->SetScalarParameterValue(TEXT("Alpha"), 1.0f);
        Rocket->SetMaterial(0, Dyn);
    }
    Rocket->RegisterComponent();

    auto* Light = Reservoir::Part<UPointLightComponent>(*FxActor, FxActor->GetRootComponent());
    Light->SetWorldLocation(LaunchPos);
    Light->SetLightColor(FLinearColor(1.f, 0.52f, 0.15f));
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(1800000.f);
    Light->SetAttenuationRadius(1800.f);
    Light->SetCastShadows(false);
    Light->RegisterComponent();

    FProjectile P;
    P.Visual = Rocket;
    P.Light = Light;
    P.Pos = LaunchPos;
    P.StartPos = LaunchPos;
    P.ControlPos = Mid;
    P.TargetPos = EndPos;
    P.FlightTime = FMath::Clamp(Dist / 8200.f, 0.68f, 2.15f);
    P.Weapon = 4;
    P.Seed = FMath::FRandRange(0.f, 10.f);
    P.bHomingArc = true;
    Projectiles.Add(P);
}

void FReservoirArsenal::FireAtPoint(FReservoirRun& Run, int32 WeaponSlot, const FVector& AimPoint, bool bWater)
{
    WeaponIndex = FMath::Clamp(WeaponSlot, 0, 4);
    if (WeaponIndex == 0)
    {
        FireGaia220(Run, AimPoint);
    }
    else if (WeaponIndex == 1)
    {
        FireVulcan30(Run, AimPoint);
    }
    else if (WeaponIndex == 2)
    {
        FireThorPlasma(Run, AimPoint, bWater);
    }
    else if (WeaponIndex == 4)
    {
        SalvoTarget = AimPoint;
        SalvoRemaining = 6;
        SalvoTimer = 0.f;
    }
}

void FReservoirArsenal::Tick(FReservoirRun& Run, float Dt, bool bFireHeld, bool bFirePressed)
{
    Cooldown = FMath::Max(0.f, Cooldown - Dt);
    Recoil = FMath::Lerp(Recoil, 0.f, 1.f - FMath::Exp(-11.f * Dt));
    CameraShake = FMath::Max(0.f, CameraShake - Dt * 2.2f);

    const bool bCanFire = !Run.Motion.walking;
    UpdateNoahLaser(Run, Dt, bCanFire && WeaponIndex == 3 && bFireHeld);

    if (bCanFire && WeaponIndex != 3 && Cooldown <= 0.f)
    {
        const bool bTrigger = (WeaponIndex == 1) ? bFireHeld : bFirePressed;
        if (bTrigger)
        {
            FVector AimPoint;
            bool bWater = false;
            TraceAim(Run, AimPoint, bWater);
            if (WeaponIndex == 0)
            {
                FireGaia220(Run, AimPoint);
                Cooldown = 0.95f;
            }
            else if (WeaponIndex == 1)
            {
                FireVulcan30(Run, AimPoint);
                Cooldown = 0.072f;
            }
            else if (WeaponIndex == 2)
            {
                FireThorPlasma(Run, AimPoint, bWater);
                Cooldown = 0.90f;
            }
            else if (WeaponIndex == 4)
            {
                SalvoTarget = AimPoint;
                SalvoRemaining = 6;
                SalvoTimer = 0.f;
                Cooldown = 1.65f;
            }
        }
    }

    if (SalvoRemaining > 0)
    {
        SalvoTimer -= Dt;
        if (SalvoTimer <= 0.f)
        {
            LaunchSingleMissile(Run, 6 - SalvoRemaining);
            --SalvoRemaining;
            SalvoTimer = 0.085f;
        }
    }

    // Advance ejected tumbling brass shell casings with terrain bounce & metallic clink.
    const double WaterZ = Run.Map.water * 100.0;
    for (FSpentCase& C : SpentCases)
    {
        if (!C.bActive || !IsValid(C.Mesh)) continue;
        C.Age += Dt;
        if (C.Age >= C.Life)
        {
            C.bActive = false;
            C.Mesh->SetVisibility(false);
            continue;
        }
        if (C.Vel.SizeSquared() > 4.f || C.Age < 1.8f)
        {
            C.Vel.Z -= 980.f * Dt;
            C.Pos += C.Vel * Dt;
            C.Rot.Pitch += C.AngVelDeg.X * Dt;
            C.Rot.Yaw += C.AngVelDeg.Y * Dt;
            C.Rot.Roll += C.AngVelDeg.Z * Dt;

            const double GroundZ = Run.Map.height({C.Pos.Y * 0.01, -C.Pos.X * 0.01}) * 100.0 + 9.0;
            if (C.Pos.Z <= GroundZ)
            {
                C.Pos.Z = GroundZ;
                if (FMath::Abs(C.Vel.Z) > 95.f)
                {
                    C.Vel.Z = -C.Vel.Z * 0.42f;
                    C.Vel.X *= 0.62f;
                    C.Vel.Y *= 0.62f;
                    C.AngVelDeg *= 0.55f;
                    if (!C.bClinked)
                    {
                        C.bClinked = true;
                        PlaySfx(Run, SfxBrassClink, C.Pos, 0.48f, FMath::FRandRange(0.92f, 1.15f));
                    }
                }
                else
                {
                    C.Vel = FVector::ZeroVector;
                    C.AngVelDeg = FVector::ZeroVector;
                    C.Rot.Pitch = 0.f;
                    C.Rot.Roll = 0.f;
                }
            }
            C.Mesh->SetWorldLocationAndRotation(C.Pos, C.Rot);
        }
    }

    // Advance active projectiles (SM_CannonShell & SM_AtmMissile).
    for (int32 I = Projectiles.Num() - 1; I >= 0; --I)
    {
        FProjectile& P = Projectiles[I];
        P.Age += Dt;
        FVector NextPos = P.Pos;
        bool bImpact = false;
        bool bHitWater = false;

        if (P.bHomingArc)
        {
            const float U = FMath::Clamp(P.Age / P.FlightTime, 0.f, 1.f);
            const float Inv = 1.f - U;
            NextPos = Inv * Inv * P.StartPos + 2.f * Inv * U * P.ControlPos + U * U * P.TargetPos;
            const FVector Tan = (NextPos - P.Pos).GetSafeNormal();
            if (IsValid(P.Visual) && !Tan.IsNearlyZero())
            {
                FRotator MissileRot = MeshAtmMissile ? Tan.Rotation() : FRotationMatrix::MakeFromZ(Tan).Rotator();
                if (MeshAtmMissile) MissileRot.Roll = P.Age * 540.f;
                P.Visual->SetWorldLocationAndRotation(NextPos, MissileRot);
            }
            if (IsValid(P.Light)) P.Light->SetWorldLocation(NextPos);
            P.TrailTimer -= Dt;
            if (P.TrailTimer <= 0.f)
            {
                P.TrailTimer = 0.022f;
                const FVector TailPos = NextPos - Tan * 88.f;
                SpawnSmokePuff(Run, TailPos, 78.f, 265.f,
                               -Tan * 120.f + FVector(FMath::FRandRange(-25.f, 25.f), FMath::FRandRange(-25.f, 25.f), 55.f),
                               1.6f, FLinearColor(0.44f, 0.42f, 0.39f), 0.72f, 0.92f, 0.28f);
            }
            if (U >= 1.f)
            {
                bImpact = true;
                bHitWater = NextPos.Z <= WaterZ + 45.0;
            }
        }
        else
        {
            const float Grav = P.Weapon == 0 ? 980.f : 120.f;
            P.Vel.Z -= Grav * Dt;
            NextPos = P.Pos + P.Vel * Dt;
            FHitResult Hit;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(ReservoirProj), true, &Run.Owner);
            if (Run.Owner.GetWorld()->LineTraceSingleByChannel(Hit, P.Pos, NextPos, ECC_Visibility, Query))
            {
                NextPos = Hit.ImpactPoint;
                bImpact = true;
            }
            else if (P.Pos.Z > WaterZ && NextPos.Z <= WaterZ)
            {
                const float T = float((WaterZ - P.Pos.Z) / (NextPos.Z - P.Pos.Z));
                NextPos = FMath::Lerp(P.Pos, NextPos, T);
                bImpact = true;
                bHitWater = true;
            }
            else if (P.Age > 4.5f)
            {
                bImpact = true;
            }

            if (IsValid(P.Visual))
            {
                FRotator ShellRot = (P.Weapon == 1 && !MeshCannonShell)
                    ? FRotationMatrix::MakeFromZ(P.Vel).Rotator()
                    : P.Vel.Rotation();
                ShellRot.Roll = P.Age * 1440.f;
                P.Visual->SetWorldLocationAndRotation(NextPos, ShellRot);
            }
            if (IsValid(P.Light)) P.Light->SetWorldLocation(NextPos);
            if (P.Weapon == 0)
            {
                P.TrailTimer -= Dt;
                if (P.TrailTimer <= 0.f)
                {
                    P.TrailTimer = 0.016f;
                    const FVector Dir = P.Vel.GetSafeNormal();
                    SpawnSmokePuff(Run, NextPos - Dir * 55.f, 52.f, 165.f,
                                   FVector(0., 0., 35.), 1.5f,
                                   FLinearColor(0.38f, 0.36f, 0.33f), 0.44f, 0.46f, 0.22f);
                }
            }
            else if (P.Weapon == 1)
            {
                P.TrailTimer -= Dt;
                if (P.TrailTimer <= 0.f)
                {
                    P.TrailTimer = 0.014f;
                    SpawnStarFx(Run, NextPos, FRotator::ZeroRotator,
                                FVector(2.2f, 0.20f, 1.f), FVector(1.4f, 0.08f, 1.f),
                                P.Vel * 0.12f, 0.f, FLinearColor(36.f, 22.f, 5.f, 1.f), 0.045f, 2.f, false, true);
                }
            }
        }

        P.Pos = NextPos;
        if (bImpact)
        {
            if (IsValid(P.Visual)) P.Visual->DestroyComponent();
            if (IsValid(P.Light)) P.Light->DestroyComponent();
            if (P.Weapon == 0)
            {
                PlaySfx(Run, SfxExplosionBig, NextPos, 1.0f, FMath::FRandRange(0.92f, 1.06f));
                Detonate(Run, NextPos, 1180.f, 1750.f, 165.f, FLinearColor(42.f, 14.f, 2.2f, 1.f), 1.35f, bHitWater);
            }
            else if (P.Weapon == 1)
            {
                if (bHitWater) SpawnWaterGeyser(Run, FVector(NextPos.X, NextPos.Y, WaterZ), 0.35f);
                else
                {
                    StampCraterDecal(Run, NextPos, 56.f, 0.12f);
                    SpawnStarFx(Run, NextPos + FVector(0., 0., 18.), FRotator::ZeroRotator,
                                FVector(1.05f), FVector(2.2f), FVector::ZeroVector, 0.f,
                                FLinearColor(36.f, 18.f, 4.f, 1.f), 0.08f, 0.f, true, false, 1.2f, 42000.f, 900.f);
                    SpawnSmokePuff(Run, NextPos + FVector(0., 0., 24.), 62.f, 175.f,
                                   FVector(0., 0., 95.), 2.0f, FLinearColor(0.28f, 0.25f, 0.22f), 0.58f, 0.55f, 0.f);
                    for (int32 S = 0; S < 5; ++S)
                    {
                        const FVector Vel(FMath::FRandRange(-520.f, 520.f), FMath::FRandRange(-520.f, 520.f), FMath::FRandRange(320.f, 880.f));
                        SpawnStarFx(Run, NextPos + FVector(0., 0., 16.), FRotator::ZeroRotator,
                                    FVector(0.85f, 0.20f, 1.f), FVector(0.28f, 0.08f, 1.f),
                                    Vel, 1400.f, FLinearColor(34.f, 16.f, 3.f, 1.f), 0.36f, 2.f, false, true);
                    }
                    DamageTreesAndProps(Run, NextPos, 280.f, 520.f, 34.f, false);
                }
            }
            else if (P.Weapon == 4)
            {
                PlaySfx(Run, SfxExplosionBig, NextPos, 0.88f, FMath::FRandRange(0.88f, 1.16f));
                Detonate(Run, NextPos, 880.f, 1380.f, 130.f, FLinearColor(40.f, 11.f, 1.8f, 1.f), 1.08f, bHitWater);
            }
            Projectiles.RemoveAtSwap(I);
        }
    }

    // Check if any blasted physics debris or fallen pine tree splashed into the reservoir!
    for (FDestructibleProp& Prop : Props)
    {
        if (Prop.bSimulating && !Prop.bSplashed && IsValid(Prop.Mesh))
        {
            const FVector Pos = Prop.Mesh->GetComponentLocation();
            if (Pos.Z < WaterZ - 15.0)
            {
                Prop.bSplashed = true;
                SpawnWaterGeyser(Run, FVector(Pos.X, Pos.Y, WaterZ), 0.55f);
            }
        }
    }
    for (FFallingTree& FT : FallingTrees)
    {
        FT.Age += Dt;
        if (!FT.bSplashed && IsValid(FT.Mesh))
        {
            const FVector Pos = FT.Mesh->GetComponentLocation();
            if (Pos.Z < WaterZ + 30.0)
            {
                FT.bSplashed = true;
                SpawnWaterGeyser(Run, FVector(Pos.X, Pos.Y, WaterZ), 0.85f);
            }
        }
    }

    // Advance pooled transient VFX (zero runtime allocations/destructions!).
    const FVector CamLoc = Run.Camera.GetComponentLocation();
    const FVector Sun = CurrentSunDir(Run);
    const float CurSmokeLum = SmokeLumScale(Run);

    for (int32 I = Effects.Num() - 1; I >= 0; --I)
    {
        FTransientFx& Fx = Effects[I];
        Fx.Age += Dt;
        UStaticMeshComponent* MeshComp = (Fx.PoolMeshIdx >= 0 && Fx.PoolMeshIdx < MeshPool.Num())
            ? MeshPool[Fx.PoolMeshIdx].Mesh : nullptr;
        UPointLightComponent* LightComp = (Fx.PoolLightIdx >= 0 && Fx.PoolLightIdx < LightPool.Num())
            ? LightPool[Fx.PoolLightIdx].Light : nullptr;
        if (Fx.Age >= Fx.Life)
        {
            if (IsValid(MeshComp)) MeshComp->SetVisibility(false);
            if (Fx.PoolMeshIdx >= 0 && Fx.PoolMeshIdx < MeshPool.Num()) MeshPool[Fx.PoolMeshIdx].bInUse = false;
            if (IsValid(LightComp)) LightComp->SetVisibility(false);
            if (Fx.PoolLightIdx >= 0 && Fx.PoolLightIdx < LightPool.Num()) LightPool[Fx.PoolLightIdx].bInUse = false;
            Effects.RemoveAtSwap(I);
            continue;
        }

        const float T = FMath::Clamp(Fx.Age / Fx.Life, 0.f, 1.f);
        const float Fade = (1.f - T) * (1.f - T);
        Fx.Vel.Z -= Fx.Gravity * Dt;
        if (Fx.Drag > 0.01f)
        {
            Fx.Vel *= FMath::Exp(-Fx.Drag * Dt);
        }
        Fx.Pos += Fx.Vel * Dt;
        const FVector CurScale = FMath::Lerp(Fx.StartScale, Fx.EndScale, FMath::Pow(T, 0.45f));

        if (IsValid(MeshComp))
        {
            if (Fx.bBillboard)
            {
                const FVector ToCam = (CamLoc - Fx.Pos).GetSafeNormal();
                MeshComp->SetWorldLocationAndRotation(Fx.Pos, FRotationMatrix::MakeFromZ(ToCam).Rotator());
            }
            else if (Fx.bAlignVel && !Fx.Vel.IsNearlyZero())
            {
                const FVector ToCam = (CamLoc - Fx.Pos).GetSafeNormal();
                MeshComp->SetWorldLocationAndRotation(Fx.Pos, FRotationMatrix::MakeFromXZ(Fx.Vel.GetSafeNormal(), ToCam).Rotator());
            }
            else
            {
                MeshComp->SetWorldLocation(Fx.Pos);
            }
            MeshComp->SetWorldScale3D(CurScale);
        }

        if (IsValid(Fx.Mat))
        {
            if (Fx.Kind == EFxKind::BlastCloud)
            {
                const float CurRadiusCm = CurScale.X * 50.f;
                Fx.Mat->SetVectorParameterValue(TEXT("BlastCenter"), FLinearColor(Fx.Pos.X, Fx.Pos.Y, Fx.Pos.Z, CurRadiusCm));
                Fx.Mat->SetVectorParameterValue(TEXT("BlastParams"), FLinearColor(T, Fx.Seed, CurSmokeLum, Fx.ExtraParam));
                Fx.Mat->SetVectorParameterValue(TEXT("SunDirWS"), FLinearColor(Sun.X, Sun.Y, Sun.Z, 1.f));
            }
            else if (Fx.Kind == EFxKind::MuzzleStar)
            {
                Fx.Mat->SetVectorParameterValue(TEXT("StarParams"), FLinearColor(Fade, Fx.ModeParam, Fx.Seed, Fx.ExtraParam));
            }
            else if (Fx.Kind == EFxKind::SmokePlume)
            {
                const float SmokeAlpha = Fx.Color.A * FMath::SmoothStep(0.f, 0.12f, T) * (1.f - FMath::SmoothStep(0.28f, 1.f, T));
                const float GlowNow = Fx.ExtraParam * FMath::Max(0.f, 1.f - T * 3.5f);
                Fx.Mat->SetVectorParameterValue(TEXT("SmokeTint"), FLinearColor(Fx.Color.R, Fx.Color.G, Fx.Color.B, CurSmokeLum));
                Fx.Mat->SetVectorParameterValue(TEXT("SmokeParams"), FLinearColor(SmokeAlpha, T, Fx.Seed, GlowNow));
            }
            else
            {
                const bool bAdd = (Fx.Kind == EFxKind::GlowAdd);
                const float AlphaNow = bAdd ? Fade * 0.95f : (1.f - T);
                Fx.Mat->SetScalarParameterValue(TEXT("Alpha"), AlphaNow);
                Fx.Mat->SetVectorParameterValue(TEXT("GlowColor"), Fx.Color * (bAdd ? 1.f : (0.35f + 0.65f * Fade)));
            }
        }

        if (IsValid(LightComp))
        {
            const float LightCurve = (Fx.Kind == EFxKind::BlastCloud) ? FMath::Pow(1.f - FMath::Min(1.f, T * 1.85f), 2.2f) : Fade;
            LightComp->SetWorldLocation(Fx.Pos + FVector(0., 0., 90.));
            LightComp->SetIntensity(Fx.BaseIntensity * 28.f * LightCurve);
        }
    }
}
