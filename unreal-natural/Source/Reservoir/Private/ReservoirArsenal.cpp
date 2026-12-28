#include "ReservoirArsenal.h"

#include <cmath>
#include "Camera/CameraComponent.h"
#include "Components/HeterogeneousVolumeComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/VolumeTexture.h"
#include "RHICommandList.h"
#include "TextureResource.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/BoxElem.h"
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
    return Run.Study.IsValid() && Run.Study->IsReference();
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

void FReservoirArsenal::Init(FReservoirRun& Run)
{
    SynthesizeAudio();
    auto Keep = [this](auto* Object) {
        if (Object) Assets.Emplace(Object);
        return Object;
    };
    MeshCube = Keep(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
    MeshSphere = Keep(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
    MeshCylinder = Keep(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
    MeshSpool = Keep(Reservoir::LoadMesh(TEXT("Spool_01")));

    // Hold prototypes between shots, even when no projectile is in the scene.
    MeshCannonShell = Keep(Reservoir::LoadMesh(TEXT("CannonShell")));
    MeshAtmMissile = Keep(Reservoir::LoadMesh(TEXT("AtmMissile")));
    MeshBrassCase = Keep(Reservoir::LoadMesh(TEXT("BrassCase")));

    MeshBarrelScan = Keep(Reservoir::LoadMesh(TEXT("RefBarrel_01")));
    MeshPropaneScan = Keep(Reservoir::LoadMesh(TEXT("RefPropane_01")));
    MeshBarrierScan = Keep(Reservoir::LoadMesh(TEXT("RefBarrier_01")));
    MeshCrateScan = Keep(Reservoir::LoadMesh(TEXT("RefCrate_01")));
    MeshTimber = Keep(Reservoir::LoadMesh(TEXT("RefTrunk_01")));
    MeshFortWall = Keep(Reservoir::LoadMesh(TEXT("RefFortWall_01")));
    MeshFortTower = Keep(Reservoir::LoadMesh(TEXT("RefFortTower_01")));
    MeshGeneratorScan = Keep(Reservoir::LoadMesh(TEXT("RefGenerator_01")));
    MeshCompressorScan = Keep(Reservoir::LoadMesh(TEXT("RefCompressor_01")));
    MeshCarScan = Keep(Reservoir::LoadMesh(TEXT("RefCar_01")));
    MeshPipeScan = Keep(Reservoir::LoadMesh(TEXT("RefPipe_01")));

    MatBeam = Keep(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Beam.M_Beam")));
    MatGlowAdd = Keep(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_GlowAdd.M_GlowAdd")));
    MatSmokePlume = Keep(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_SmokePlume.M_SmokePlume")));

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
        Comp->SetUseCCD(true);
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
    Spray.Reset();
    SprayVolume = 0.;
    JetRandom.Reset();
    SprayMesh = nullptr;
    Projectiles.Reset();
    Clouds.Reset();
    Emitters.Reset();
    SpentCases.Reset();
    NextCaseIdx = 0;
    LaserCore = nullptr;
    Beam = nullptr;
    LaserTickTimer = LaserSoundTimer = 0.f;
    SalvoRemaining = 0;

    FxActor = Run.Owner.GetWorld()->SpawnActor<AActor>();
    if (!FxActor) return;
    auto* Root = Reservoir::Part<USceneComponent>(*FxActor, nullptr);
    Root->RegisterComponent();

    if (auto* Transmission = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Glass.M_Glass")))
    {
        SprayMesh = Reservoir::Part<UInstancedStaticMeshComponent>(*FxActor, Root);
        SprayMesh->SetStaticMesh(MeshSphere);
        SprayMesh->SetCanEverAffectNavigation(false);
        SprayMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        SprayMesh->SetCastShadow(false);
        SprayMesh->bAffectDistanceFieldLighting = false;
        auto* Foam = UMaterialInstanceDynamic::Create(Transmission, SprayMesh);
        // Thin aerated water. A 1.333 index gives ~2% normal reflectance.
        Foam->SetVectorParameterValue(TEXT("BaseTint"), FLinearColor(.991f, .997f, .998f));
        Foam->SetVectorParameterValue(TEXT("Coat"), FLinearColor(.12f, .09f, .255f));
        SprayMesh->SetMaterial(0, Foam);
        SprayMesh->RegisterComponent();
    }

    // The component owns its only material. Inactive slots remain valid
    // through garbage collection without retaining unused variants.
    if (MeshCylinder && MatGlowAdd)
    {
        Emitters.Reserve(150);
        for (int32 I = 0; I < 150; ++I)
        {
            auto& E = Emitters.AddDefaulted_GetRef();
            E.Mesh = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
            E.Mesh->SetStaticMesh(MeshCylinder);
            E.Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            E.Mesh->SetCastShadow(false);
            E.Mesh->SetVisibleInRayTracing(false);
            E.Mesh->SetVisibility(false);
            E.Material = UMaterialInstanceDynamic::Create(MatGlowAdd, E.Mesh);
            E.Mesh->SetMaterial(0, E.Material);
            E.Mesh->RegisterComponent();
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

    if (MeshCylinder && MatBeam)
    {
        LaserCore = Reservoir::Part<UStaticMeshComponent>(*FxActor, Root);
        LaserCore->SetStaticMesh(MeshCylinder);
        LaserCore->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        LaserCore->SetCastShadow(false);
        Beam = UMaterialInstanceDynamic::Create(MatBeam, LaserCore);
        LaserCore->SetMaterial(0, Beam);
        LaserCore->SetVisibility(false);
        LaserCore->RegisterComponent();
    }

    auto GroundPt = [&](double Gx, double Gz, double OffsetZCm = 0.0) {
        double X = Gx, Z = Gz;
        double H = Run.GroundContact({X, Z});
        // Guarantee target fortifications & drums sit on dry shoreline ground, never submerged out in the lake!
        for (int32 Step = 0; Step < 12 && H < Run.Map.water + 0.55; ++Step)
        {
            X = FMath::Lerp(X, -130.0, 0.14);
            Z = FMath::Lerp(Z, 4.0, 0.18);
            H = Run.GroundContact({X, Z});
        }
        return Reservoir::At({X, Z}, FMath::Max(H, Run.Map.water + 0.35)) + FVector(0., 0., OffsetZCm);
    };

    UStaticMesh* BarrelM = MeshBarrelScan ? MeshBarrelScan : MeshCylinder;
    const double BarrelZ = MeshBarrelScan ? 0.0 : 62.0;
    const FVector BarrelS = MeshBarrelScan ? FVector(1.18f) : FVector(0.68f, 0.68f, 1.18f);

    UStaticMesh* PropaneM = MeshPropaneScan ? MeshPropaneScan : BarrelM;
    const double PropaneZ = MeshPropaneScan ? 0.0 : BarrelZ;
    const FVector PropaneS = MeshPropaneScan ? FVector(1.30f) : BarrelS;

    UStaticMesh* BarrierM = MeshBarrierScan ? MeshBarrierScan : MeshCube;
    const double BarrierZ = MeshBarrierScan ? 0.0 : 55.0;
    const FVector BarrierS = MeshBarrierScan ? FVector(1.15f) : FVector(1.8f, 0.65f, 1.0f);

    UStaticMesh* CrateM = MeshCrateScan ? MeshCrateScan : MeshCube;
    const double CrateZ = MeshCrateScan ? 0.0 : 48.0;
    const FVector CrateS = MeshCrateScan ? FVector(1.35f) : FVector(0.95f, 0.95f, 0.85f);

    // Static structures and movable props use their own scanned materials.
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
            AddBlock(Run, BarrierM, nullptr, GroundPt(Bx + Col * 2.35, Bz + 1.15, BarrierZ),
                     FRotator(0., 14. + Col * 5., 0.), BarrierS, false, 70.f, 360.f);
        }
        for (int32 K = 0; K < 3; ++K)
        {
            AddBlock(Run, CrateM, nullptr, GroundPt(Bx - 1.6 + K * 1.15, Bz + 0.1, CrateZ + (K == 1 ? 62. : 0.)),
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
            AddBlock(Run, BarrelM, nullptr,
                     GroundPt(Bx + 1.7 + 0.92 * FMath::Cos(Ang), Bz + 2.35 + 0.92 * FMath::Sin(Ang), BarrelZ),
                     FRotator(0., I * 47., 0.), BarrelS, true, 18.f, 85.f);
        }
        for (int32 I = 0; I < 2; ++I)
        {
            AddBlock(Run, PropaneM, nullptr, GroundPt(Bx + 0.2 + I * 0.95, Bz + 2.6, PropaneZ),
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
            AddBlock(Run, BarrierM, nullptr, GroundPt(Tx - 1.1 + I * 2.5, Tz + 2.4, BarrierZ),
                     FRotator(0., -12. + I * 18., 0.), BarrierS, false, 68.f, 350.f);
        }
        for (int32 I = 0; I < 3; ++I)
        {
            AddBlock(Run, CrateM, nullptr, GroundPt(Tx - 0.5 + I * 1.1, Tz + 0.9, CrateZ),
                     FRotator(0., 20.f * I, 0.), CrateS, false, 28.f, 95.f);
            AddBlock(Run, BarrelM, nullptr, GroundPt(Tx + 1.4 + I * 0.88, Tz + 2.6, BarrelZ),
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
            AddBlock(Run, BarrierM, nullptr, GroundPt(Fx + (Col + 0.5) * 2.35, Fz + 1.1, BarrierZ),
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
            AddBlock(Run, bUsePropane ? PropaneM : BarrelM, nullptr,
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
            AddBlock(Run, BarrierM, nullptr, GroundPt(Dx + (I - 1.5) * 2.5, Dz + 1.2, BarrierZ),
                     FRotator(0., (I - 1.5f) * 8.f, 0.), BarrierS, false, 65.f, 360.f);
            AddBlock(Run, CrateM, nullptr, GroundPt(Dx + (I - 1.5) * 1.5, Dz + 2.1, CrateZ),
                     FRotator(0., I * 33.f, 0.), CrateS, false, 30.f, 95.f);
        }
        for (int32 I = 0; I < 5; ++I)
        {
            const bool bGas = (I % 2 == 1);
            AddBlock(Run, bGas ? PropaneM : BarrelM, nullptr,
                     GroundPt(Dx + (I - 2) * 1.55, Dz + 2.95, bGas ? PropaneZ : BarrelZ),
                     FRotator(0., I * 42.f, 0.), bGas ? PropaneS : BarrelS, true, 18.f, 80.f);
        }
    }

    if (MeshTimber)
    {
        // A drift log at the near reed bed, free to move and beach itself.
        const FVector Pos = Reservoir::At({-114.6, -34.9}, Run.Map.water - .12);
        AddBlock(Run, MeshTimber, nullptr, Pos, FRotator(0., -23., 0.), FVector::OneVector,
                 false, 100.f, 83.f);
        FDestructibleProp& Log = Props.Last();
        Log.Mesh->SetSimulatePhysics(true);
        Log.bSimulating = true;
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
    const FVector Best = bSolid ? Hit.ImpactPoint : End;
    OutWater = Run.WaterIntersection(CamPos, Best, OutHit);
    if (!OutWater) OutHit = Best;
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

FSmokeCloud* FReservoirArsenal::CloudAt(const FVector& Pos)
{
    if (!FxActor || !MatSmokePlume) return nullptr;
    FSmokeCloud* Available = nullptr;
    FSmokeCloud* Closest = nullptr;
    double Best = TNumericLimits<double>::Max();
    for (auto& Cloud : Clouds)
    {
        if (Cloud.Gas.empty()) { Available = &Cloud; continue; }
        const double D = FVector::DistSquared(Cloud.Center, Pos);
        if (D < Best) { Best = D; Closest = &Cloud; }
    }
    // Local releases, including secondary impacts, share their scattering
    // volume. A moving rocket can leave a succession of smaller wake volumes.
    if (Closest && Best < 1050.*1050.) return Closest;
    if (!Available)
    {
        if (Clouds.Num() >= 6) return Closest;
        constexpr int32 N = ridge::Plume::size;
        auto* Density = UVolumeTexture::CreateTransient(N, N, N, PF_FloatRGBA);
        if (!Density) return nullptr;
        Density->NeverStream = true;
        Density->SRGB = false;
        Density->AddressMode = TA_Clamp;
        Density->Filter = TF_Bilinear;
        Density->UpdateResource();
        auto* Volume = Reservoir::Part<UHeterogeneousVolumeComponent>(*FxActor, FxActor->GetRootComponent());
        auto* Material = UMaterialInstanceDynamic::Create(MatSmokePlume, Volume);
        Material->SetTextureParameterValue(TEXT("Aerosol"), Density);
        Volume->SetMaterial(0, Material);
        Volume->SetVolumeResolution(FIntVector(N));
        Volume->bPivotAtCentroid = true;
        Volume->StepFactor = .8f;
        Volume->SetCastShadow(true);
        Volume->SetVisibility(false);
        Volume->RegisterComponent();

        auto* Heat = Reservoir::Part<UPointLightComponent>(*FxActor, FxActor->GetRootComponent());
        Heat->SetIntensityUnits(ELightUnits::Candelas);
        Heat->SetCastShadows(true);
        Heat->SetVisibility(false);
        Heat->RegisterComponent();
        auto& Cloud = Clouds.AddDefaulted_GetRef();
        Cloud.Volume = Volume;
        Cloud.Material = Material;
        Cloud.Density = Density;
        Cloud.Heat = Heat;
        Available = &Cloud;
    }
    Available->Center = Pos;
    return Available;
}

static ridge::Plume::Vec Metres(const FVector& V)
{
    return {float(V.X*.01), float(V.Y*.01), float(V.Z*.01)};
}

void FReservoirArsenal::Ignite(const FVector& Pos, const FVector& Velocity, float RadiusM, float Lifetime)
{
    if (auto* Cloud = CloudAt(Pos))
        Cloud->Gas.burn(Metres(Pos), Metres(Velocity), RadiusM, Lifetime, FMath::Rand());
}

void FReservoirArsenal::SpawnSmokePuff(const FVector& Pos, float StartSizeCm, float EndSizeCm,
                                       const FVector& Vel, float Drag, const FLinearColor& Albedo, float Alpha,
                                       float Life)
{
    if (auto* Cloud = CloudAt(Pos))
        Cloud->Gas.puff(Metres(Pos), Metres(Vel), StartSizeCm*.005f, EndSizeCm*.005f,
                        Drag, Albedo.R, Albedo.B, Alpha, Life, FMath::Rand());
}

void FReservoirArsenal::UpdateSmoke(FReservoirRun& Run, float Dt)
{
    for (auto& Cloud : Clouds)
    {
        auto& Gas = Cloud.Gas;
        if (Gas.empty()) continue;
        const auto& Air = Run.WindVelocity;
        Gas.advance(Run.Map, {float(Air.X),float(Air.Y),float(Air.Z)}, Dt);
        if (Gas.empty())
        {
            Cloud.Volume->SetVisibility(false);
            Cloud.Heat->SetVisibility(false);
            continue;
        }
        FTextureResource* Resource = Cloud.Density->GetResource();
        if (!Resource || Gas.extent <= 0.f) continue;
        Gas.rasterize(GasField);
        auto Buffer = MakeShared<TArray<FFloat16Color>>();
        Buffer->SetNumUninitialized(GasField.size());
        auto* Out = Buffer->GetData();
        for (const auto& V : GasField)
        {
            *Out++ = FFloat16Color(FLinearColor(V.extinction, V.scatterRed, V.scatterBlue, FMath::Min(65000.f, V.emission)));
        }
        // The render command keeps the snapshot alive. Texture resource releases
        // on a restart are queued after the update on the same render thread.
        ENQUEUE_RENDER_COMMAND(UploadSmokeField)(
            [Resource, Buffer](FRHICommandListImmediate& RHICmdList)
            {
                constexpr uint32 N = ridge::Plume::size;
                constexpr uint32 Pitch = N*sizeof(FFloat16Color);
                if (Resource->TextureRHI.IsValid())
                    RHICmdList.UpdateTexture3D(Resource->TextureRHI, 0,
                        FUpdateTextureRegion3D(0,0,0,0,0,0,N,N,N), Pitch, Pitch*N,
                        reinterpret_cast<const uint8*>(Buffer->GetData()));
            });
        Cloud.Center = FVector(Gas.center.x, Gas.center.y, Gas.center.z)*100.;
        const float Size = Gas.extent*100.f;
        Cloud.Volume->SetWorldLocation(Cloud.Center);
        Cloud.Volume->SetWorldScale3D(FVector(Size / ridge::Plume::size));
        Cloud.Material->SetVectorParameterValue(TEXT("CenterCm"),
            FLinearColor(Cloud.Center.X,Cloud.Center.Y,Cloud.Center.Z));
        Cloud.Material->SetScalarParameterValue(TEXT("InvExtentCm"), 1.f/Size);
        Cloud.Volume->SetVisibility(true);

        // Heterogeneous media currently do not contribute to Lumen GI.
        // Approximate the escaping flux with one shadowed finite source.
        const bool bHot = Gas.candelas > 1.f;
        Cloud.Heat->SetVisibility(bHot);
        if (bHot)
        {
            FLinearColor Flame = FLinearColor::MakeFromColorTemperature(Gas.kelvin);
            Flame /= FMath::Max(.001f, Flame.GetLuminance());
            Cloud.Material->SetVectorParameterValue(TEXT("FlameRGB"), Flame);
            Cloud.Heat->SetWorldLocation(FVector(Gas.lightCenter.x,Gas.lightCenter.y,Gas.lightCenter.z)*100.);
            Cloud.Heat->SetLightColor(Flame / Flame.GetMax(), false);
            Cloud.Heat->SetSourceRadius(Gas.sourceRadius*100.f);
            Cloud.Heat->SetIntensity(Gas.candelas);
            Cloud.Heat->SetAttenuationRadius(FMath::Clamp(FMath::Sqrt(Gas.candelas/50.f)*100.f, 150.f, 3200.f));
        }
    }
}

// Compact hot fragments share the soot emission model. The lifetime
// specifies when Newton cooling takes the fragment below visible red heat.
static FLinearColor FragmentLight(float Fraction)
{
    constexpr float Air = 293.f, Initial = 2180.f, Dark = 900.f;
    const float Temp = Air + (Initial-Air)*FMath::Pow((Dark-Air)/(Initial-Air), Fraction);
    const FLinearColor Tint = FLinearColor::MakeFromColorTemperature(Temp);
    return Tint * (.0008f*ridge::luminance(Temp)/FMath::Max(Tint.GetLuminance(), .001f));
}

void FReservoirArsenal::Emit(const FVector& Pos, const FRotator& Rot, const FVector& Scale,
                              const FLinearColor& Glow, float Lifetime, const FVector& Velocity)
{
    for (auto& E : Emitters)
    {
        if (E.Age < E.Lifetime) continue;
        E.Age = 0.f;
        E.Lifetime = Lifetime;
        E.Velocity = Velocity;
        E.Mesh->SetStaticMesh(Velocity.IsNearlyZero() ? MeshCylinder : MeshSphere);
        E.Mesh->SetWorldLocationAndRotation(Pos, Rot);
        E.Mesh->SetWorldScale3D(Scale);
        E.Material->SetVectorParameterValue(TEXT("GlowColor"), Glow);
        E.Material->SetScalarParameterValue(TEXT("Alpha"), 1.f);
        E.Mesh->SetVisibility(true);
        return;
    }
}

void FReservoirArsenal::Spark(const FVector& Pos, const FVector& Velocity, float Lifetime)
{
    const double Diameter = FMath::Clamp(.009*Lifetime, .002, .009);
    Emit(Pos, FRotator::ZeroRotator, FVector(Diameter), FragmentLight(0.f), Lifetime, Velocity);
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
        Emit(Mid, Rot, CoreScale, Color, Life);
        Prev = Next;
    }
}

void FReservoirArsenal::ApplyWaterForces(FReservoirRun& Run, double Dt)
{
    if (Dt <= 0.) return;
    const double Gravity = -Run.Owner.GetWorld()->GetGravityZ(); // cm/s²
    const double Step = FMath::Min(Dt, .1);
    const FVector WindDir = Run.WindVelocity.GetSafeNormal2D();
    auto Submerge = [&](UStaticMeshComponent* Body, float& Immersion, bool bTree)
    {
        if (!IsValid(Body) || !Body->IsSimulatingPhysics()) return;
        const UBodySetup* Setup = Body->GetBodySetup();
        if (!Setup || Setup->AggGeom.BoxElems.IsEmpty()) return;
        const FKBoxElem& Box = Setup->AggGeom.BoxElems[0];
        const FTransform& Pose = Body->GetComponentTransform();
        const FVector Size = FVector(Box.X, Box.Y, Box.Z) * Pose.GetScale3D().GetAbs();
        const double Mass = Body->GetMass();
        UStaticMesh* Model = Body->GetStaticMesh();
        const bool bLog = bTree || Model == MeshTimber;
        const bool bDrum = Model == MeshBarrelScan || Model == MeshPropaneScan;
        const double BoxM3 = Size.X * Size.Y * Size.Z * 1.e-6;
        // Logs, sealed drums and crates displace their outer envelope. Open
        // machinery, shattered stone and concrete displace only the solid.
        const double Volume = bLog || bDrum ? BoxM3 * .785398 :
            (Model == MeshCrateScan ? BoxM3 : FMath::Min(BoxM3, Mass / 2350.));
        const int32 Nx = 2, Ny = Model == MeshTimber ? 8 : 2, Nz = bTree ? 10 : 2;
        const double Weight = 1. / (Nx * Ny * Nz);
        const FVector Cell(Box.X/Nx, Box.Y/Ny, Box.Z/Nz);
        const double Span = FMath::Max(1., FMath::Abs(Pose.GetScaledAxis(EAxis::X).Z) * Cell.X
                                        + FMath::Abs(Pose.GetScaledAxis(EAxis::Y).Z) * Cell.Y
                                        + FMath::Abs(Pose.GetScaledAxis(EAxis::Z).Z) * Cell.Z);
        double Fraction = 0., Plunge = 0., MaxSpeed = 0.;
        FVector Entry = FVector::ZeroVector;
        for (int32 Z=0; Z<Nz; ++Z)
        for (int32 Y=0; Y<Ny; ++Y)
        for (int32 X=0; X<Nx; ++X)
        {
            const FVector Point = Pose.TransformPosition(Box.Center + Cell *
                FVector(X+.5-.5*Nx, Y+.5-.5*Ny, Z+.5-.5*Nz));
            ridge::Lake::Sample Water;
            if (!Run.Water.sample(Point.X*.01, Point.Y*.01, Water)) continue;
            const double Surface = 100. * (Run.Map.water + Water.elevation);
            const double Wet = FMath::Clamp(.5 + (Surface - Point.Z)/Span, 0., 1.);
            if (Wet == 0.) continue;
            Fraction += Weight * Wet;
            // A weak surface current follows the wind and falls off underwater.
            const double Drift = FMath::Exp(-.012 * FMath::Max(0., Surface-Point.Z));
            const FVector Flow = (WindDir * (2.*Water.wind) + FVector(Water.currentX, Water.currentY, Water.verticalSpeed)*100.) * Drift;
            const FVector Relative = Body->GetPhysicsLinearVelocityAtPoint(Point) - Flow;
            const double Speed = Relative.Size();
            const double Damping = (1. - FMath::Exp(-(3.6 + .012*Speed)*Step)) / Step;
            const FVector Lift(0., 0., 1000. * Volume * Gravity);
            Body->AddForceAtLocation((Lift - Relative * (Damping * Mass)) * (Weight * Wet), Point);
            // Put the splash at first contact, which may be metres from a trunk's origin.
            if (-Relative.Z > Plunge || MaxSpeed == 0.)
            {
                Plunge = FMath::Max(0., -Relative.Z);
                Entry = FVector(Point.X, Point.Y, Surface);
            }
            MaxSpeed = FMath::Max(MaxSpeed, Speed);
        }
        if (Fraction > 0. && Immersion == 0.) Run.BindWater(*Body);
        const double Change = Fraction - Immersion;
        if (Fraction > 0. && Immersion < .005 && Plunge > 85.)
        {
            const double EntryScale = FMath::Sqrt(Volume) * Plunge * .0025;
            SpawnWaterGeyser(Run, Entry, FMath::Clamp(EntryScale, .08, .95));
        }
        else if (Fraction > 0. && Fraction < .999 && MaxSpeed > 4.)
        {
            // A moving or rolling body returns some of its displacement to
            // the solver. Impulse scales with time instead of frame count.
            const double Push = FMath::Clamp((Change*3. + Step*.002*MaxSpeed)*FMath::Sqrt(Volume), -.25, .25);
            Run.Water.disturb(Entry.X*.01, Entry.Y*.01, .48f, Push);
        }
        Immersion = Fraction;
    };
    for (FDestructibleProp& Prop : Props)
        if (Prop.bSimulating) Submerge(Prop.Mesh, Prop.Immersion, false);
    for (FFallingTree& Tree : FallingTrees)
        Submerge(Tree.Mesh, Tree.Immersion, true);

    if (!SprayMesh) return;
    const auto& Gate = Run.Water.spillway;
    if (!Gate.field().empty())
    {
        // Estimate a small recirculating fraction of the discharge as
        // airborne water. Debit the actual volume of each ejected parcel.
        SprayVolume += Gate.discharge() * Step * .00032;
        while (SprayVolume > 0. && Spray.Num() < 420)
        {
            const auto Jet = Gate.impact(JetRandom.RandRange(0, ridge::Spillway::lanes-1));
            const double Radius = JetRandom.FRandRange(.35f, .96f);
            const double Volume = (4.*UE_DOUBLE_PI/3.) * Radius*Radius*Radius * 1.e-6;
            SprayVolume -= Volume;
            ridge::Lake::Sample Surface;
            if (!Run.Water.sample(Jet.x, Jet.y, Surface)) continue;
            const FVector Origin(Jet.x*100., Jet.y*100., 100.*(Run.Map.water + Surface.elevation) + Radius);
            const FVector Kick(JetRandom.FRandRange(-.35f,.09f), JetRandom.FRandRange(-.20f,.20f),
                               JetRandom.FRandRange(.09f,.51f));
            // Partition the ejected volume between resolved drops and
            // atomized spray. Use the same impact and impulse for both.
            const FVector Velocity = Kick*(100.*Jet.speed);
            auto* Cloud = CloudAt(Origin);
            const float FineFraction = Cloud ? .04f : 0.f;
            if (Cloud) Cloud->Gas.mist(Metres(Origin), Metres(Velocity), float(Volume*FineFraction));
            Spray.Add({Origin, Velocity, float(Radius*std::cbrt(1.-FineFraction))});
        }
        if (Spray.Num() >= 420) SprayVolume = 0.;
    }
    if (Spray.IsEmpty() && !SprayMesh->GetInstanceCount()) return;
    TArray<FTransform> Drops;
    Drops.Reserve(Spray.Num());
    for (int32 I = Spray.Num()-1; I >= 0; --I)
    {
        FWaterDrop& D = Spray[I];
        const FVector Relative = D.Velocity - Run.WindVelocity*100.;
        // Quadratic aerodynamic drag for a water parcel (Cd = 0.47).
        const double Drag = .375 * .47 * .0012 * Relative.Size() / D.RadiusCm;
        D.Velocity -= Relative * (1. - FMath::Exp(-Drag*Step));
        D.Velocity.Z -= Gravity*Step;
        D.Pos += D.Velocity*Step;
        ridge::Lake::Sample Water;
        const bool bOverLake = Run.Water.sample(.01*D.Pos.X, .01*D.Pos.Y, Water);
        const double Z = 100.*(bOverLake ? Run.Map.water+Water.elevation :
                              Run.Map.height({.01*D.Pos.Y, -.01*D.Pos.X}));
        if (D.Pos.Z <= Z && D.Velocity.Z < 0.)
        {
            if (bOverLake && D.RadiusCm > 1.2f)
                Run.Water.disturb(.01*D.Pos.X, .01*D.Pos.Y, .16f, -.000012f*D.Velocity.Z*D.RadiusCm);
            Spray.RemoveAtSwap(I, EAllowShrinking::No);
            continue;
        }
        const double R = D.RadiusCm / 50.;
        const double Stretch = FMath::Clamp(D.Velocity.Size()/245., 1., 3.5);
        Drops.Emplace(FRotationMatrix::MakeFromZ(D.Velocity).ToQuat(), D.Pos,
                      FVector(R/FMath::Sqrt(Stretch), R/FMath::Sqrt(Stretch), R*Stretch));
    }
    if (SprayMesh->GetInstanceCount() == Drops.Num())
        SprayMesh->BatchUpdateInstancesTransforms(0, Drops, true, true, true);
    else
    {
        SprayMesh->ClearInstances();
        if (!Drops.IsEmpty()) SprayMesh->AddInstances(Drops, false, true, false);
    }

}

void FReservoirArsenal::SpawnWaterGeyser(FReservoirRun& Run, const FVector& SurfacePos, float Scale)
{
    Run.Ripple(SurfacePos, Scale);
    PlaySfx(Run, SfxWaterSplash, SurfacePos, FMath::Clamp(0.6f + 0.4f * Scale, 0.4f, 1.2f),
            FMath::FRandRange(0.88f, 1.12f));
    if (!SprayMesh) return;
    const int32 Count = FMath::Min(768 - Spray.Num(), FMath::RoundToInt(210.f * Scale));
    for (int32 I=0; I<Count; ++I)
    {
        const float Angle = FMath::FRandRange(0.f, 2.f*PI);
        const FVector Axis(FMath::Cos(Angle), FMath::Sin(Angle), 0.);
        const float R = FMath::Sqrt(FMath::FRand());
        const float Speed = FMath::FRandRange(320.f, 785.f) * FMath::Sqrt(Scale);
        // Outer parcels spread low, the high-pressure core breaks upward.
        const FVector Direction = Axis * R + FVector(0., 0., 1.38 - R*R);
        Spray.Add({SurfacePos + Axis*(R*36.*Scale) + FVector(0.,0.,4.),
                   Direction.GetSafeNormal()*Speed,
                   FMath::FRandRange(.46f, 2.85f)*FMath::Sqrt(Scale)});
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
        const FVector Size = ChunkMesh->GetBoundingBox().GetSize();
        const double S = FMath::FRandRange(11.f, 29.f) * Scale / FMath::Max(1., Size.GetMax());
        const FVector ChunkScale(S, S*.90, S*.80);
        Chunk->SetWorldScale3D(ChunkScale);
        const FVector Extent = Size * ChunkScale;
        const double VolumeM3 = Extent.X * Extent.Y * Extent.Z * .52e-6;
        Chunk->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Chunk->SetCollisionObjectType(ECC_PhysicsBody);
        Chunk->SetCollisionResponseToAllChannels(ECR_Block);
        Chunk->SetUseCCD(true);
        Chunk->SetMassOverrideInKg(NAME_None, FMath::Max(.1, VolumeM3*2350.), true);
        Chunk->SetCastShadow(true);
        Chunk->RegisterComponent();
        Chunk->SetSimulatePhysics(true);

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

    // SpawnShatterChunks appends to Props and may move its storage. Only
    // objects present before this blast should receive its impulse.
    const int32 InitialCount = Props.Num();
    for (int32 Index = 0; Index < InitialCount; ++Index)
    {
        FDestructibleProp& Prop = Props[Index];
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
                Fallen->SetUseCCD(true);
                const FKBoxElem& Stem = Track.Mesh->GetBodySetup()->AggGeom.BoxElems[0];
                const FVector StemSize = FVector(Stem.X, Stem.Y, Stem.Z) * Fallen->GetComponentScale().GetAbs();
                const double Mass = .785398 * StemSize.X * StemSize.Y * StemSize.Z * 580.e-6;
                Fallen->SetMassOverrideInKg(NAME_None, Mass, true);
                Fallen->SetLinearDamping(0.25f);
                Fallen->SetAngularDamping(0.35f);
                Fallen->SetCastShadow(true);
                Fallen->RegisterComponent();
                Fallen->SetSimulatePhysics(true);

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

    // Fuel ignites at the struck container and joins nearby combustion products.
    for (const FVector& Pos : ChainExplosions)
    {
        PlaySfx(Run, SfxExplosionSmall, Pos, .95f, FMath::FRandRange(.9f,1.12f));
        Ignite(Pos+FVector(0.,0.,55.), FVector(0.,0.,140.), .86f, 4.5f);
        for (int32 I=0; I<8; ++I)
        {
            const FVector V = FMath::VRand()*FMath::FRandRange(400.f,930.f) + FVector(0.,0.,320.);
            Spark(Pos+FVector(0.,0.,45.), V, FMath::FRandRange(.32f,.62f));
        }
        DamageTreesAndProps(Run, Pos, 820.f, 1150.f, 110.f, false);
    }
}

void FReservoirArsenal::Detonate(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                                 float Damage, float Scale, bool bWater, bool bElectric)
{
    const float DistCam = FVector::Dist(Run.Camera.GetComponentLocation(), Center);
    CameraShake = FMath::Max(CameraShake, FMath::Clamp(Scale * (1.f - DistCam / 14000.f), 0.f, 1.4f));

    if (bWater)
    {
        SpawnWaterGeyser(Run, Center, Scale * 1.15f);
        DamageTreesAndProps(Run, Center, Radius, Impulse, Damage, bElectric);
        return;
    }
    if (!bElectric)
        Ignite(Center+FVector(0.,0.,74.*Scale), FVector(0.,0.,100.*Scale), 1.08f*Scale, 5.7f);
    const double Soil = Run.GroundContact({Center.Y*.01,-Center.X*.01})*100.;
    if (Center.Z-Soil < 190.*Scale)
    {
        // Eject dust only from actual terrain. A wall hit high above it
        // should not draw a mark or emit a second cloud beneath the wall.
        for (int32 I=0; I<9; ++I)
        {
            const double Angle = FMath::FRand()*UE_TWO_PI;
            const FVector Dir(FMath::Cos(Angle), FMath::Sin(Angle), 0.);
            FVector Site = Center+Dir*FMath::FRandRange(18.f,100.f)*Scale;
            Site.Z = Run.GroundContact({Site.Y*.01,-Site.X*.01})*100. + 12.;
            if (Site.Z <= Run.Map.water*100.) continue;
            const FVector Vel = Dir*FMath::FRandRange(260.f,690.f)*Scale + FVector(0.,0.,FMath::FRandRange(70.f,210.f));
            SpawnSmokePuff(Site, 125.f*Scale, 375.f*Scale, Vel, 2.55f,
                           FLinearColor(.39f,.32f,.23f), .78f, FMath::FRandRange(1.1f,2.2f));
        }
    }

    // Incandescent debris follows the initial impulse and falls under gravity.
    const int32 Sparks = FMath::Clamp(int32(18 * Scale), 10, 24);
    for (int32 I = 0; I < Sparks; ++I)
    {
        const float A = FMath::FRandRange(0.f, 2.f * PI);
        const float Spd = FMath::FRandRange(480.f, 1780.f) * Scale;
        const FVector Vel(FMath::Cos(A) * Spd, FMath::Sin(A) * Spd, FMath::FRandRange(520.f, 1480.f) * Scale);
        Spark(Center + FVector(0.,0.,55.), Vel, FMath::FRandRange(.42f,.94f));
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

    Ignite(Muzzle + Dir*34., Dir*740., .37f, .55f);
    const FVector UpAxis = FMath::Abs(Dir.Z) > 0.92f ? FVector::RightVector : FVector::UpVector;
    const FVector SideAxis = FVector::CrossProduct(UpAxis, Dir).GetSafeNormal();

    for (int32 K = 0; K < 4; ++K)
    {
        const float Ang = K * HALF_PI + 0.4f;
        const FVector Radial = SideAxis * FMath::Cos(Ang) + FVector::CrossProduct(Dir, SideAxis) * FMath::Sin(Ang);
        SpawnSmokePuff(Muzzle + Dir * (55.f + K * 28.f) + Radial * 24.f,
                       115.f, 340.f, Dir * (380.f - K * 55.f) + Radial * 135.f + FVector(0., 0., 55.),
                       2.6f, FLinearColor(0.38f, 0.36f, 0.33f), 0.72f, 0.95f + K * 0.12f);
    }

    if (!FxActor || !MeshCannonShell) return;
    auto* Shell = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Shell->SetStaticMesh(MeshCannonShell);
    Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Shell->SetCastShadow(true);
    Shell->SetWorldLocationAndRotation(Muzzle, Dir.Rotation());
    Shell->SetWorldScale3D(FVector(1.38f));
    Shell->RegisterComponent();

    FProjectile P;
    P.Visual = Shell;

    P.Pos = Muzzle;
    P.Vel = Dir * 16200.f;
    P.Weapon = 0;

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
    Ignite(Muzzle + Dir*18., Dir*445., .14f, .17f);
    SpawnSmokePuff(Muzzle + Dir * 32.f, 55.f, 145.f, Dir * 220.f + FVector(0., 0., 45.),
                   2.8f, FLinearColor(0.36f, 0.35f, 0.33f), 0.45f, 0.48f);

    if (!FxActor || !MeshCannonShell) return;
    auto* Tracer = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Tracer->SetStaticMesh(MeshCannonShell);
    Tracer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Tracer->SetCastShadow(false);
    Tracer->SetWorldLocationAndRotation(Muzzle, Dir.Rotation());
    Tracer->SetWorldScale3D(FVector(0.55f, 0.38f, 0.38f));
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

    SpawnLightningBolt(Run, Muzzle, AimPoint, FLinearColor(8.f, 20.f, 52.f, 1.f), 0.048f, 0.34f, 22);
    SpawnLightningBolt(Run, Muzzle, AimPoint, FLinearColor(16.f, 10.f, 50.f, 1.f), 0.030f, 0.28f, 18);

    for (int32 I = 0; I < 6; ++I)
    {
        const float A = I * (PI / 3.f) + FMath::FRandRange(-0.35f, 0.35f);
        const FVector ForkEnd = AimPoint + FVector(FMath::Cos(A) * 720.f, FMath::Sin(A) * 720.f, FMath::FRandRange(-90.f, 380.f));
        SpawnLightningBolt(Run, AimPoint + FVector(0., 0., 70.), ForkEnd,
                           FLinearColor(6.f, 20.f, 54.f, 1.f), 0.028f, 0.32f, 9);
    }

    Detonate(Run, AimPoint, 1100.f, 1550.f, 145.f, 1.2f, bWater, true);
}

void FReservoirArsenal::UpdateNoahLaser(FReservoirRun& Run, float Dt, bool bActive)
{
    if (!LaserCore || !Beam) return;
    if (!bActive)
    {
        if (LaserCore->IsVisible())
        {
            LaserCore->SetVisibility(false);
            LaserTickTimer = LaserSoundTimer = 0.f;
        }
        return;
    }

    const FVector Muzzle = MuzzleWorld(Run, 0.f);
    FVector HitPt;
    bool bWater = false;
    bool bContact = TraceAim(Run, HitPt, bWater);
    // The third-person camera can see over a wall that blocks the barrel.
    FHitResult Block;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ReservoirBeam), true, &Run.Owner);
    if (Run.Owner.GetWorld()->LineTraceSingleByChannel(Block, Muzzle, HitPt, ECC_Visibility, Query))
    {
        HitPt = Block.ImpactPoint;
        bContact = true;
        bWater = false;
    }
    FVector Entry;
    if (Run.WaterIntersection(Muzzle, HitPt, Entry))
    {
        HitPt = Entry;
        bContact = bWater = true;
    }
    const FVector Delta = HitPt - Muzzle;
    const double Len = Delta.Size();
    if (Len < 1.) { LaserCore->SetVisibility(false); return; }

    // Assumed source flux and radius. The extinction and phase function come
    // from the same exponential layer used by UE's volumetric fog shader.
    constexpr float RadiusM = .035f, FluxLm = 1.8e7f;
    const auto& Air = *Run.HeightFog;
    const float Sigma = Air.FogDensity * .05f * Air.VolumetricFogExtinctionScale;
    Beam->SetVectorParameterValue(TEXT("StartCm"), FLinearColor(Muzzle.X,Muzzle.Y,Muzzle.Z,RadiusM));
    Beam->SetVectorParameterValue(TEXT("EndCm"), FLinearColor(HitPt.X,HitPt.Y,HitPt.Z,FluxLm));
    Beam->SetVectorParameterValue(TEXT("Fog"), FLinearColor(Sigma, Air.FogHeightFalloff*.1f,
        Air.GetComponentLocation().Z*.01f, Air.VolumetricFogScatteringDistribution));
    LaserCore->SetVisibility(true);
    LaserCore->SetWorldLocationAndRotation((Muzzle + HitPt) * .5, FRotationMatrix::MakeFromZ(Delta).Rotator());
    LaserCore->SetWorldScale3D(FVector(2.f*RadiusM, 2.f*RadiusM, Len*.01));

    LaserSoundTimer -= Dt;
    if (LaserSoundTimer <= 0.f)
    {
        LaserSoundTimer += .18f;
        PlaySfx(Run, SfxNoahLaser, Muzzle, 0.72f, FMath::FRandRange(0.96f, 1.05f));
    }

    if (!bContact) return;
    LaserTickTimer -= Dt;
    if (LaserTickTimer <= 0.f)
    {
        LaserTickTimer += .085f;
        if (bWater)
        {
            Run.Ripple(HitPt, .085f);
            SpawnSmokePuff(HitPt + FVector(0.,0.,9.), 14.f, 85.f, FVector(0.,0.,110.),
                           1.4f, FLinearColor(.96f,.97f,.98f), .37f, .8f);
        }
        else
        {
            const FVector Site = HitPt - Delta.GetSafeNormal()*3.;
            Ignite(Site, FVector(0.,0.,65.), .065f, .28f);
            SpawnSmokePuff(Site, 20.f, 92.f,
                           FVector(FMath::FRandRange(-60.f, 60.f), FMath::FRandRange(-60.f, 60.f), 190.f),
                           1.8f, FLinearColor(0.22f, 0.20f, 0.19f), 0.55f, 0.72f);
            for (int32 I = 0; I < 5; ++I)
            {
                const FVector Vel(FMath::FRandRange(-560.f, 560.f), FMath::FRandRange(-560.f, 560.f), FMath::FRandRange(380.f, 960.f));
                Spark(HitPt+FVector(0.,0.,5.),Vel, .42f);
            }
        }
        DamageTreesAndProps(Run, HitPt, 460.f, 680.f, 58.f, false);
    }
}

void FReservoirArsenal::LaunchSingleMissile(FReservoirRun& Run, int32 SlotIndex)
{
    if (!FxActor || !MeshAtmMissile) return;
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

    Ignite(LaunchPos, FVector(0.,0.,160.), .21f, .43f);
    SpawnSmokePuff(LaunchPos, 95.f, 285.f, FVector(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 90.f), 145.f),
                   2.2f, FLinearColor(0.42f, 0.40f, 0.37f), 0.75f, 0.85f);

    auto* Rocket = Reservoir::Part<UStaticMeshComponent>(*FxActor, FxActor->GetRootComponent());
    Rocket->SetStaticMesh(MeshAtmMissile);
    Rocket->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Rocket->SetCastShadow(true);
    Rocket->SetWorldLocation(LaunchPos);
    Rocket->SetWorldScale3D(FVector(1.28f));
    Rocket->RegisterComponent();

    FProjectile P;
    P.Visual = Rocket;

    P.Pos = LaunchPos;
    P.StartPos = LaunchPos;
    P.ControlPos = Mid;
    P.TargetPos = EndPos;
    P.FlightTime = FMath::Clamp(Dist / 8200.f, 0.68f, 2.15f);
    P.Weapon = 4;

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

            const double GroundZ = Run.GroundContact({C.Pos.Y * 0.01, -C.Pos.X * 0.01}) * 100.0 + 9.0;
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
                FRotator MissileRot = Tan.Rotation();
                MissileRot.Roll = P.Age * 540.f;
                P.Visual->SetWorldLocationAndRotation(NextPos, MissileRot);
            }

            P.TrailTimer -= Dt;
            if (P.TrailTimer <= 0.f)
            {
                P.TrailTimer = 0.022f;
                const FVector TailPos = NextPos - Tan * 88.f;
                SpawnSmokePuff(TailPos, 78.f, 265.f,
                               -Tan * 120.f + FVector(FMath::FRandRange(-25.f, 25.f), FMath::FRandRange(-25.f, 25.f), 55.f),
                               1.6f, FLinearColor(0.44f, 0.42f, 0.39f), 0.72f, 0.92f);
            }
            bImpact = U >= 1.f;
        }
        else
        {
            const float Grav = P.Weapon == 0 ? 980.f : 120.f;
            P.Vel.Z -= Grav * Dt;
            NextPos = P.Pos + P.Vel * Dt;
            bImpact = P.Age > 4.5f;

            if (IsValid(P.Visual))
            {
                FRotator ShellRot = P.Vel.Rotation();
                ShellRot.Roll = P.Age * 1440.f;
                P.Visual->SetWorldLocationAndRotation(NextPos, ShellRot);
            }

        }

        FHitResult Hit;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(ReservoirProj), true, &Run.Owner);
        if (Run.Owner.GetWorld()->LineTraceSingleByChannel(Hit, P.Pos, NextPos, ECC_Visibility, Query))
        {
            NextPos = Hit.ImpactPoint;
            bImpact = true;
        }
        FVector WaterPoint;
        if (Run.WaterIntersection(P.Pos, NextPos, WaterPoint))
        {
            NextPos = WaterPoint;
            bHitWater = bImpact = true;
        }
        P.Pos = NextPos;
        if (bImpact)
        {
            if (IsValid(P.Visual)) P.Visual->DestroyComponent();

            if (P.Weapon == 0)
            {
                PlaySfx(Run, SfxExplosionBig, NextPos, 1.0f, FMath::FRandRange(0.92f, 1.06f));
                Detonate(Run, NextPos, 1180.f, 1750.f, 165.f, 1.35f, bHitWater);
            }
            else if (P.Weapon == 1)
            {
                if (bHitWater) SpawnWaterGeyser(Run, NextPos, 0.35f);
                else
                {
                    SpawnSmokePuff(NextPos + FVector(0., 0., 24.), 62.f, 175.f,
                                   FVector(0., 0., 95.), 2.0f, FLinearColor(0.28f, 0.25f, 0.22f), 0.58f, 0.55f);
                    for (int32 S = 0; S < 5; ++S)
                    {
                        const FVector Vel(FMath::FRandRange(-520.f, 520.f), FMath::FRandRange(-520.f, 520.f), FMath::FRandRange(320.f, 880.f));
                        Spark(NextPos+FVector(0.,0.,10.),Vel, .36f);
                    }
                    DamageTreesAndProps(Run, NextPos, 280.f, 520.f, 34.f, false);
                }
            }
            else if (P.Weapon == 4)
            {
                PlaySfx(Run, SfxExplosionBig, NextPos, 0.88f, FMath::FRandRange(0.88f, 1.16f));
                Detonate(Run, NextPos, 880.f, 1380.f, 130.f, 1.08f, bHitWater);
            }
            Projectiles.RemoveAtSwap(I);
        }
    }

    UpdateSmoke(Run, Dt);
    for (auto& E : Emitters)
    {
        if (E.Age >= E.Lifetime) continue;
        E.Age += Dt;
        if (!E.Velocity.IsNearlyZero())
        {
            const FVector Start = E.Mesh->GetComponentLocation();
            E.Velocity.Z += Run.Owner.GetWorld()->GetGravityZ()*Dt;
            const FVector End = Start + E.Velocity*Dt;
            const double Floor = Run.GroundContact({End.Y*.01,-End.X*.01})*100.;
            FVector Surface;
            if (End.Z<Floor || Run.WaterIntersection(Start, End, Surface)) E.Age = E.Lifetime;
            else
            {
                E.Mesh->SetWorldLocation(End);
                E.Material->SetVectorParameterValue(TEXT("GlowColor"), FragmentLight(E.Age/E.Lifetime));
            }
        }
        if (E.Age >= E.Lifetime) E.Mesh->SetVisibility(false);
        else if (E.Velocity.IsNearlyZero())
            E.Material->SetScalarParameterValue(TEXT("Alpha"), FMath::Square(1.f-E.Age/E.Lifetime));
    }
}
