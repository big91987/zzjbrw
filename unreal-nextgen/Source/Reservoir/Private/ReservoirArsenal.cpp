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
#include "ReservoirFracture.h"
#include "ReservoirShard.h"
#include "PhysicsEngine/ConvexElem.h"
#include "ReservoirStudy.h"
#include "Sound/SoundWaveProcedural.h"

namespace
{
constexpr int32 kSampleRate = 44100;
constexpr int32 kGateDropLimit = 2304;
constexpr int32 kDropsPerSplash = 210;
// A full waterfall must still leave room for the largest single impact
// (a main gun round requests 1.35 * 1.15 splash units).
constexpr int32 kSprayLimit = kGateDropLimit + 2 * kDropsPerSplash;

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

    for (auto* Model : {MeshFortWall, MeshBarrierScan, MeshCrateScan})
    {
        if (!Model) continue;
        const FString Id = Model->GetName().RightChop(3); // SM_
        const float Pitch = Reservoir::FractureSpacingCm(Id);
        if (Pitch <= 0.f || !Model->bAllowCPUAccess)
        {
            UE_LOG(LogTemp, Error, TEXT("Missing runtime fracture source for %s"), *Id);
            continue;
        }
        FractureSpacing.Add(Model,Pitch);
    }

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
    FTransform Pose(Rot,Pos,Scale);
    if (Mesh==MeshCrateScan || Mesh==MeshBarrierScan || Mesh==MeshBarrelScan || Mesh==MeshPropaneScan)
    {
        // Use the footprint to fit a slope, not a single triangle normal.
        // The newly released pieces must already be on the air side of
        // the one-sided landscape before their first Chaos substep.
        const FBox Box=Mesh->GetBoundingBox();
        const FVector Half=Box.GetExtent()*Scale;
        const auto FloorCm=[&](FVector P) { return Run.GroundContact({P.Y*.01,-P.X*.01})*100.; };
        const auto Gradient=[&](FVector Axis,double Extent) {
            const double Radius=FMath::Max(30.,Extent);
            const FVector Offset=Axis*Radius;
            return Axis*((FloorCm(Pos+Offset)-FloorCm(Pos-Offset))/(2.*Radius));
        };
        const FVector Up=(FVector::UpVector-Gradient(Rot.Vector(),Half.X)-
                          Gradient(Rot.RotateVector(FVector::RightVector),Half.Y)).GetSafeNormal();
        Pose.SetRotation(FQuat::FindBetweenNormals(FVector::UpVector,Up)*Rot.Quaternion());
        double Raise=-DBL_MAX;
        for (int X=0; X<=4; ++X)
        for (int Y=0; Y<=2; ++Y)
        {
            const FVector Foot=Pose.TransformPosition({FMath::Lerp(Box.Min.X,Box.Max.X,X*.25),
                FMath::Lerp(Box.Min.Y,Box.Max.Y,Y*.5),Box.Min.Z});
            Raise=FMath::Max(Raise, FloorCm(Foot)-Foot.Z);
        }
        Pose.AddToTranslation(FVector(0.,0.,Raise+.35));
    }
    Comp->SetWorldTransform(Pose);
    // Share only the intact scaled triangles. Each impact still creates new
    // fracture planes, surfaces and rigid bodies at the point of contact.
    if (FractureSpacing.Contains(Mesh))
    {
        auto& Scan = FractureScans.FindOrAdd(TPair<UStaticMesh*,FVector>(Mesh,Comp->GetComponentScale()));
        if (!Scan) Scan = UReservoirShard::ReadScan(*Comp);
    }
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

    {
        FDestructibleProp P;
        P.Mesh = Comp;
        P.RestCenter = Comp->Bounds.Origin;
        P.MassKg = MassKg;
        P.bExplosive = bExplosive;
        P.Health = Health;
        Props.Add(P);
    }
}

void FReservoirArsenal::RebuildDestructibles(FReservoirRun& Run)
{
    if (IsValid(FxActor)) FxActor->Destroy();
    for (const FCutRock& Rock : CutRocks)
    {
        if (auto* Group=Cast<UInstancedStaticMeshComponent>(Rock.Original))
            Group->AddInstance(Rock.Placement,true);
        else
        {
            Rock.Original->SetVisibility(true);
            Rock.Original->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
    }
    if (CutRocks.Num()) UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_RESET restored=%d"),CutRocks.Num());
    CutRocks.Reset();
    Props.Reset();
    BrokenWalls.Reset();
    AddedWallPieces = WallImpacts = 0;
    LostSupport = FragmentEntries = Pushed = 0;
    FallingTrees.Reset();
    Spray.Reset();
    SprayVolume = 0.;
    JetRandom.Reset();
    SprayMesh = nullptr;
    Projectiles.Reset();
    PendingWallCut.Reset();
    PendingRockCut.Reset();
    Clouds.Reset();
    Emitters.Reset();
    SpentCases.Reset();
    NextCaseIdx = 0;
    LaserCore = nullptr;
    Beam = nullptr;
    LaserPulseRemaining = 0.f;
    SalvoRemaining = 0;

    FxActor = Run.Owner.GetWorld()->SpawnActor<AActor>();
    if (!FxActor) return;
    auto* Root = Reservoir::Part<USceneComponent>(*FxActor, nullptr);
    Root->RegisterComponent();

    if (auto* Transmission = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Glass.M_Glass")))
    {
        SprayMesh = Reservoir::Part<UInstancedStaticMeshComponent>(*FxActor, Root);
        SprayMesh->SetStaticMesh(MeshSphere);
        SprayMesh->SetHasPerInstancePrevTransforms(true);
        SprayMesh->SetCanEverAffectNavigation(false);
        SprayMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        SprayMesh->SetCastShadow(false);
        SprayMesh->bAffectDistanceFieldLighting = false;
        SprayMesh->SetGenerateOverlapEvents(false);
        SprayMesh->SetCullDistances(16000,22000);
        auto* Foam = UMaterialInstanceDynamic::Create(Transmission, SprayMesh);
        // Thin aerated water. A 1.333 index gives ~2% normal reflectance.
        Foam->SetVectorParameterValue(TEXT("BaseTint"), FLinearColor(.991f, .997f, .998f));
        Foam->SetVectorParameterValue(TEXT("Coat"), FLinearColor(.44f, .21f, .255f));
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

    // The barrier line sits behind the wall, clear of the downhill bend.
    // Each prop keeps its scan and original material until first fracture.
    // Zone 1 (Left-front Outpost, ~23m ahead): Scanned Fort Wall + 60k-tri Jersey Concrete Barriers + Generator + Fuel Drums.
    {
        const double Bx = -132.5, Bz = -0.5;
        if (MeshFortWall)
        {
            AddBlock(Run, MeshFortWall, nullptr, GroundPt(Bx - 0.8, Bz - 1.2, -12.),
                     FRotator(0., 16., 0.), FVector(0.46f), false, 30.f, 55600.f, true);
        }
        for (int32 Col = -1; Col <= 1; ++Col)
        {
            AddBlock(Run, BarrierM, nullptr, GroundPt(Bx - 1.2 + Col * 2.35, Bz - 2.4, BarrierZ),
                     FRotator(0., 14. + Col * 5., 0.), BarrierS, false, 70.f, 1150.f);
        }
        for (int32 K = 0; K < 3; ++K)
        {
            AddBlock(Run, CrateM, nullptr, GroundPt(Bx - 1.2 + K * 1.35, Bz + 6.8, CrateZ),
                     FRotator(0., 24. * K, 0.), CrateS, false, 32.f, 95.f);
        }
        if (MeshGeneratorScan)
        {
            AddBlock(Run, MeshGeneratorScan, nullptr, GroundPt(Bx - 4.2, Bz + 3.3, 0.),
                     FRotator(0., 42., 0.), FVector(1.35f), true, 35.f, 180.f);
        }
        else if (MeshSpool)
        {
            AddBlock(Run, MeshSpool, nullptr, GroundPt(Bx - 4.2, Bz + 3.3, 0.),
                     FRotator(0., 35., 0.), FVector(1.0f), false, 55.f, 220.f);
        }
        for (int32 I = 0; I < 4; ++I)
        {
            const double Ang = I * 1.57;
            AddBlock(Run, BarrelM, nullptr,
                     GroundPt(Bx + 2.2 + 0.86 * FMath::Cos(Ang), Bz + 2.6 + 0.86 * FMath::Sin(Ang), BarrelZ),
                     FRotator(0., I * 47., 0.), BarrelS, true, 18.f, 85.f);
        }
        for (int32 I = 0; I < 2; ++I)
        {
            AddBlock(Run, PropaneM, nullptr, GroundPt(Bx + 1.5, Bz + 4.15 + I * 0.68, PropaneZ),
                     FRotator(0., I * 75., 0.), PropaneS, true, 15.f, 70.f);
        }
    }

    // Zone 2 (Right-front Checkpoint, ~31m ahead): Round Fort Bunker + 79k-tri Military Compressor + Covered Car + Crates & Drums.
    {
        const double Tx = -114.5, Tz = -6.5;
        if (MeshFortTower)
        {
            AddBlock(Run, MeshFortTower, nullptr, GroundPt(Tx + 0.6, Tz - 3.6, -85.),
                     FRotator(0., -30., 0.), FVector(0.40f), false, 9999.f, 3000.f, true);
        }
        if (MeshCompressorScan)
        {
            const FRotator Rot(0., 28., 0.);
            const FBox Box=MeshCompressorScan->GetBoundingBox();
            const FVector Foot(Box.GetCenter().X,Box.GetCenter().Y,Box.Min.Z);
            const FVector Pos=GroundPt(Tx - 2.85, Tz + .55)-Rot.RotateVector(Foot*1.15);
            AddBlock(Run, MeshCompressorScan, nullptr, Pos, Rot, FVector(1.15f), true, 48.f, 320.f);
        }
        if (MeshCarScan)
        {
            AddBlock(Run, MeshCarScan, nullptr, GroundPt(Tx + 5.5, Tz + 0.1, 0.),
                     FRotator(0., -52., 0.), FVector(1.05f), false, 85.f, 620.f);
        }
        for (int32 I = 0; I < 2; ++I)
        {
            AddBlock(Run, BarrierM, nullptr, GroundPt(Tx - 1.1 + I * 2.5, Tz + 2.4, BarrierZ),
                     FRotator(0., -12. + I * 18., 0.), BarrierS, false, 68.f, 1150.f);
        }
        for (int32 I = 0; I < 3; ++I)
        {
            AddBlock(Run, CrateM, nullptr, GroundPt(Tx - 0.7 + I * 1.42, Tz + 0.9, CrateZ),
                     FRotator(0., 20.f * I, 0.), CrateS, false, 28.f, 95.f);
            AddBlock(Run, BarrelM, nullptr, GroundPt(Tx + 0.7 + I * 0.92, Tz + 3.6, BarrelZ),
                     FRotator(0., I * 63.f, 0.), BarrelS, true, 18.f, 85.f);
        }
    }

    // Zone 3 (Lakeshore Fortress, ~38m ahead on dry shoreline bank so blasted barriers & barrels splash into the lake!).
    {
        const double Fx = -123.0, Fz = -15.5;
        if (MeshFortWall)
        {
            AddBlock(Run, MeshFortWall, nullptr, GroundPt(Fx + 3.5, Fz - 2.2, -15.),
                     FRotator(0., 90., 0.), FVector(0.48f), false, 30.f, 63200.f, true);
        }
        for (int32 Col = -2; Col <= 1; ++Col)
        {
            AddBlock(Run, BarrierM, nullptr, GroundPt(Fx + (Col + 0.5) * 2.35, Fz + 1.1, BarrierZ),
                     FRotator(0., Col * 4.f, 0.), BarrierS, false, 72.f, 1150.f);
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
            AddBlock(Run, MeshFortTower, nullptr, GroundPt(Dx, Dz - 3.2, -95.),
                     FRotator(0., 12., 0.), FVector(0.42f), false, 9999.f, 3000.f, true);
        }
        for (int32 I = 0; I < 4; ++I)
        {
            AddBlock(Run, BarrierM, nullptr, GroundPt(Dx + (I - 1.5) * 2.5, Dz + 1.2, BarrierZ),
                     FRotator(0., (I - 1.5f) * 8.f, 0.), BarrierS, false, 65.f, 1150.f);
            AddBlock(Run, CrateM, nullptr, GroundPt(Dx + (I - 1.5) * 1.5, Dz + 2.4, CrateZ),
                     FRotator(0., I * 33.f, 0.), CrateS, false, 30.f, 95.f);
        }
        for (int32 I = 0; I < 5; ++I)
        {
            const bool bGas = (I % 2 == 1);
            AddBlock(Run, bGas ? PropaneM : BarrelM, nullptr,
                     GroundPt(Dx + (I - 2) * 1.55, Dz + 3.58, bGas ? PropaneZ : BarrelZ),
                     FRotator(0., I * 42.f, 0.), bGas ? PropaneS : BarrelS, true, 18.f, 80.f);
        }
    }

    // Two short Jersey barriers and their packed supplies at the unloading
    // beach. Use the real ground plane, including the pitch toward the water.
    auto BeachProp = [&](UStaticMesh* Mesh, const FVector& Scale, double X, double Z, float Yaw,
                         float Strength, float Mass)
    {
        if (!Mesh) return;
        const FVector Pos=Reservoir::At({X,Z},Run.GroundContact({X,Z}));
        AddBlock(Run,Mesh,nullptr,Pos,FRotator(0.,Yaw,0.),Scale,false,Strength,Mass);
    };
    BeachProp(MeshBarrierScan,BarrierS,-131.6,-28.7,18.f,72.f,1150.f);
    BeachProp(MeshBarrierScan,BarrierS,-129.7,-28.2, 9.f,72.f,1150.f);
    BeachProp(MeshCrateScan,CrateS,-130.9,-29.6,27.f,32.f,82.f);
    BeachProp(MeshCrateScan,CrateS,-129.6,-29.2, 7.f,32.f,75.f);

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
        case 3: return TEXT("特殊兵器 · 高能激光脉冲");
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
        Gas.advance(Run.Map, {float(Air.X),float(Air.Y),float(Air.Z)}, Dt, &Run.Water);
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
    auto Submerge = [&](UMeshComponent* Body, float& Immersion, bool bTree, UStaticMesh* FragmentOf)
    {
        if (!IsValid(Body)) return;
        // The box sampled for buoyancy encloses the convex. A rotated box
        // can extend past the visual bounds, so use its vertical projection.
        const UBodySetup* Setup = Body->GetBodySetup();
        if (!Setup) return;
        if (FragmentOf)
        {
            if (Setup->AggGeom.ConvexElems.IsEmpty()) return;
            const auto& Hull = Setup->AggGeom.ConvexElems[0];
            if (Hull.ElemBox.TransformBy(Body->GetComponentTransform()).Min.Z >
                100. * (Run.Map.water + ridge::Lake::maxHeight))
            {
                Immersion = 0.f;
                return;
            }
        }
        if (!Body->IsSimulatingPhysics()) return;
        FKBoxElem Box;
        if (!Setup->AggGeom.BoxElems.IsEmpty()) Box = Setup->AggGeom.BoxElems[0];
        else if (FragmentOf && !Setup->AggGeom.ConvexElems.IsEmpty())
        {
            const FBox& Bounds = Setup->AggGeom.ConvexElems[0].ElemBox;
            Box.Center = Bounds.GetCenter();
            const FVector Dims = Bounds.GetSize();
            Box.X = Dims.X; Box.Y = Dims.Y; Box.Z = Dims.Z;
        }
        else return;
        const FTransform& Pose = Body->GetComponentTransform();
        const FVector Size = FVector(Box.X, Box.Y, Box.Z) * Pose.GetScale3D().GetAbs();
        const double Mass = Body->GetMass();
        UStaticMesh* Model = FragmentOf ? nullptr : CastChecked<UStaticMeshComponent>(Body)->GetStaticMesh();
        const bool bLog = bTree || (Model && Model == MeshTimber);
        const bool bDrum = Model && (Model == MeshBarrelScan || Model == MeshPropaneScan);
        const double BoxM3 = Size.X * Size.Y * Size.Z * 1.e-6;
        // Logs, sealed drums and crates displace their outer envelope. Open
        // machinery, shattered stone and concrete displace only the solid.
        const bool bWood = FragmentOf && FragmentOf==MeshCrateScan;
        auto* Stone = FragmentOf && !bWood ? CastChecked<UReservoirShard>(Body) : nullptr;
        const bool bConcrete = Model==MeshBarrierScan || (FragmentOf && FragmentOf==MeshBarrierScan);
        const double Density = bWood ? 610. : (bConcrete ? 2000. : 2350.);
        const double Volume = Stone ? FMath::Min(Stone->VolumeCm3*1.e-6, Mass/Density) :
            (bLog || bDrum ? BoxM3 * .785398 :
            (Model && Model == MeshCrateScan ? BoxM3 : FMath::Min(BoxM3, Mass / Density)));
        const int32 Nx = Stone ? 1 : 2, Ny = Stone ? 1 : (Model==MeshTimber ? 8 : 2);
        const int32 Nz = Stone ? 1 : (bTree ? 10 : 2);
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
            FVector Point = Stone ? Body->GetCenterOfMass() : Pose.TransformPosition(Box.Center + Cell *
                FVector(X+.5-.5*Nx, Y+.5-.5*Ny, Z+.5-.5*Nz));
            ridge::Lake::Sample Water;
            if (!Run.Water.sample(Point.X*.01, Point.Y*.01, Water)) continue;
            const double Surface = 100. * (Run.Map.water + Water.elevation);
            const double Wet = Stone ? Stone->SubmergedFraction(Surface,Point) :
                FMath::Clamp(.5 + (Surface - Point.Z)/Span, 0., 1.);
            if (Wet == 0.) continue;
            Fraction += Weight * Wet;
            // A weak surface current follows the wind and falls off underwater.
            const double Drift = FMath::Exp(-.012 * FMath::Max(0., Surface-Point.Z));
            const FVector Flow = (WindDir * (2.*Water.wind) + FVector(Water.currentX, Water.currentY, Water.verticalSpeed)*100.) * Drift;
            const FVector Relative = (Stone ? Body->GetPhysicsLinearVelocity() :
                Body->GetPhysicsLinearVelocityAtPoint(Point)) - Flow;
            const double Speed = Relative.Size();
            const FVector Lift(0., 0., 1000. * Volume * Gravity);
            if (Stone)
            {
                // Pressure acts through the displaced volume. Integrate
                // quadratic drag for the wet cross section over this step,
                // so a thin, spinning tip cannot lift the whole stone.
                const double Area=std::pow(Volume*Wet,2./3.);
                const double Rate=.5*1000.*.9*Area*(.01*Speed)/FMath::Max(.001,Mass);
                Body->AddForceAtLocation(Lift*Wet,Point);
                Body->AddForce(-Relative*(Mass*Rate/(1.+Rate*Step)));
            }
            else
            {
                const double Damping = (1. - FMath::Exp(-(3.6 + .012*Speed)*Step)) / Step;
                Body->AddForceAtLocation((Lift - Relative * (Damping * Mass)) * (Weight * Wet), Point);
            }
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
            if (FragmentOf) ++FragmentEntries;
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
        if (Prop.bSimulating) Submerge(Prop.Mesh, Prop.Immersion, false, Prop.FragmentOf);
    for (FFallingTree& Tree : FallingTrees)
        Submerge(Tree.Mesh, Tree.Immersion, true, nullptr);

    if (!SprayMesh) return;
    const auto& Gate = Run.Water.spillway;
    const int32 Existing=Spray.Num();
    if (!Gate.field().empty())
    {
        // Resolve a small recirculating fraction of the discharge. Debit
        // both the torn ligaments in flight and the plunging jet's spray.
        using FParcel=ridge::PlungePool::Particle;
        TArray<const FParcel*,TInlineAllocator<512>> Erupting;
        struct FMist {
            FVector Site=FVector::ZeroVector,Velocity=FVector::ZeroVector;
            double Volume=0.;
        };
        FMist Mist[12];
        for (const auto& Q : Gate.receiver().water())
        {
            // Only water breaking through the free surface with enough
            // upward energy to rise half a marker spacing can shed spray.
            if (Q.p.z>0.f && Q.v.z>0.f && Q.p.z+Q.v.z*Q.v.z/(2.f*9.81f)>.5f*ridge::PlungePool::dx)
                Erupting.Add(&Q);
        }
        SprayVolume += Gate.discharge() * Step * .014;
        while (SprayVolume > 0. && Spray.Num() < kGateDropLimit)
        {
            const int32 Lane=JetRandom.RandRange(0,ridge::Spillway::lanes-1);
            const int32 Age=JetRandom.RandRange(Gate.landingRow()/3,Gate.landingRow()-1);
            const auto& Parcel=Gate.field()[Age*ridge::Spillway::lanes+Lane];
            const double Radius = JetRandom.FRandRange(.31f,1.67f);
            const double Volume = (4.*UE_DOUBLE_PI/3.) * Radius*Radius*Radius * 1.e-6;
            SprayVolume -= Volume;
            // Water separating at a free edge retains its incident velocity.
            // Eject preferentially from stretched lanes and the two outer rims.
            const bool bEdge=Lane<3 || Lane>=ridge::Spillway::lanes-3;
            if (bEdge || Parcel.film<0.f)
            {
                const auto Jet=Gate.jet(Lane,Age);
                const FVector Origin(Jet.x*100.,Jet.y*100.,(Run.Map.water+Jet.height)*100.);
                const FVector Scatter(JetRandom.FRandRange(-1.25f,.26f),
                    JetRandom.FRandRange(-.86f,.86f),JetRandom.FRandRange(-.35f,.8f));
                const FVector Launch=FVector(Jet.vx,Jet.vy,Jet.vz)+Scatter*Parcel.air;
                Spray.Add({Origin,Launch*100.,float(Radius)});
                continue;
            }
            // At first contact use the incident speed. Markers that have
            // already entered the pressure solve have lost that impulse.
            const bool bPlunging=Erupting.IsEmpty() || JetRandom.FRand()<.72f;
            const FParcel* Crest=bPlunging ? nullptr : Erupting[JetRandom.RandRange(0,Erupting.Num()-1)];
            auto Impact=Gate.impact(Lane);
            double X=Crest ? Gate.landingX()+Crest->p.x : Impact.x;
            double Y=Crest ? Gate.landingY()+Crest->p.y : Impact.y;
            ridge::Lake::Sample Surface;
            if (!Run.Water.sample(X,Y,Surface)) continue;
            float Level=Surface.surfaceHeight();
            if (Crest) Level=FMath::Max(Level,Crest->p.z+Gate.froth(X,Y));
            else
            {
                Impact=Gate.impact(Lane,Level);
                X=Impact.x; Y=Impact.y;
            }
            const FVector Origin(X*100.,Y*100.,(Run.Map.water+Level)*100.);
            FVector Velocity=Crest ? Reservoir::Vector(Crest->v) : FVector::ZeroVector;
            // The grid cannot resolve droplet breakup on impact. Transfer
            // a fraction of the measured normal kinetic energy to spray,
            // accounting for the surface energy of each new drop.
            double FineFraction=0.;
            if (bPlunging)
            {
                const auto Incident=Gate.jet(Lane,Gate.landingRow());
                const double Normal=FMath::Max(0.f,Surface.verticalSpeed+Impact.speed);
                const double Energy=.5*Normal*Normal;
                const double SurfaceCost=3.*.072/(1000.*.01*Radius);
                const double Splash=Energy*Impact.air*JetRandom.FRandRange(.035f,.24f)-SurfaceCost;
                if (Splash<=0.) continue;
                const double Z=FMath::Sqrt(JetRandom.FRand());
                const double H=FMath::Sqrt(1.-Z*Z), Angle=JetRandom.FRand()*UE_TWO_PI;
                const FVector Direction(H*FMath::Cos(Angle),H*FMath::Sin(Angle),Z);
                Velocity=FVector(Incident.vx*.32,Incident.vy*.32,0.)+FMath::Sqrt(2.*Splash)*Direction;
                // Bin only the much smaller airborne fraction. One volume
                // parcel per cross-stream bin preserves mass and momentum.
                constexpr double FineCost=6.*.072/(1000.*ridge::Plume::mistDiameter);
                FineFraction=FMath::Min(.02,.002*Impact.air*Energy/FineCost);
                const double Fine=Volume*FineFraction;
                const int32 Bins=UE_ARRAY_COUNT(Mist);
                auto& Bin=Mist[Lane*Bins/ridge::Spillway::lanes];
                Bin.Site+=Origin*Fine;
                Bin.Velocity+=(Velocity*72.+FVector(Surface.currentX,Surface.currentY,0.)*100.)*Fine;
                Bin.Volume+=Fine;
            }
            // Split an ejected ligament into nearby droplets. The volume
            // stays fixed. Pay for the new interfaces and lateral spread
            // from its translational energy (radius in centimetres).
            const double Residue=1.-FineFraction;
            const double Speed2=Velocity.SizeSquared();
            const double AreaRatio=1.+.5*Speed2*Radius/(3.*.072*.1);
            const int32 MaxCount=FMath::FloorToInt32(FMath::Min(8.,AreaRatio*AreaRatio*AreaRatio));
            const double Ratio=Radius/.78;
            const int32 Count=FMath::Clamp(FMath::RoundToInt32(Residue*Ratio*Ratio*Ratio),
                1,FMath::Min(kGateDropLimit-Spray.Num(),MaxCount));
            const float Size=float(Radius*std::cbrt(Residue/Count));
            FVector Lateral=FVector::ZeroVector;
            if (Count>1)
            {
                const double Cost=6.*.072*.1*(1./Size-1./Radius);
                const double Remaining=FMath::Max(0.,Speed2-Cost);
                Lateral=JetRandom.VRand()*FMath::Min(.24*FMath::Sqrt(Remaining),.62);
                const double Variance=(1.-1./(Count*Count))/3.;
                Velocity*=FMath::Sqrt((Remaining-Variance*Lateral.SizeSquared())/Speed2);
            }
            for (int32 J=0;J<Count;++J)
            {
                const double F=(J+.5)*2./Count-1.;
                Spray.Add({Origin+F*Size*Lateral,(Velocity+F*Lateral)*100.,Size});
            }
        }
        for (const auto& Bin : Mist)
        {
            if (Bin.Volume<=0.) continue;
            const FVector Site=Bin.Site/Bin.Volume;
            if (auto* Cloud=CloudAt(Site))
                Cloud->Gas.mist(Metres(Site),Metres(Bin.Velocity/Bin.Volume),float(Bin.Volume));
        }
        if (Spray.Num() >= kGateDropLimit) SprayVolume = 0.;
    }
    if (Spray.IsEmpty() && !SprayMesh->GetInstanceCount()) return;
    TArray<FTransform> Drops, LastDrops;
    Drops.Reserve(Spray.Num());
    LastDrops.Reserve(Spray.Num());
    for (int32 I = Spray.Num()-1; I >= 0; --I)
    {
        FWaterDrop& D = Spray[I];
        const FVector LastPos=D.Pos;
        // New droplets are born throughout the frame, not in one pulse.
        const double DropStep=I>=Existing ? Step*JetRandom.FRand() : Step;
        const FVector Initial = D.Velocity;
        const FVector Relative = Initial - Run.WindVelocity*100.;
        // Quadratic aerodynamic drag for a water parcel (Cd = 0.47).
        const double Drag = .375 * .47 * .0012 * Relative.Size() / D.RadiusCm;
        D.Velocity -= Relative * (1. - FMath::Exp(-Drag*DropStep));
        D.Velocity.Z -= Gravity*DropStep;
        D.Pos += (Initial+D.Velocity)*(.5*DropStep);
        ridge::Lake::Sample Water;
        const bool bOverLake = Run.Water.sample(.01*D.Pos.X, .01*D.Pos.Y, Water);
        const double Z = 100.*(bOverLake ? Run.Map.water+Water.surfaceHeight() :
                              Run.Map.height({.01*D.Pos.Y, -.01*D.Pos.X}));
        if (D.Pos.Z <= Z && D.Velocity.Z < 0.)
        {
            if (bOverLake && D.RadiusCm > 1.35f)
                Run.Water.disturb(.01*D.Pos.X, .01*D.Pos.Y, .16f, -.000012f*D.Velocity.Z*D.RadiusCm);
            Spray.RemoveAtSwap(I, EAllowShrinking::No);
            continue;
        }
        const double R = D.RadiusCm / 50.;
        const double Stretch = FMath::Clamp(D.Velocity.Size()/245., 1., 3.5);
        Drops.Emplace(FRotationMatrix::MakeFromZ(D.Velocity).ToQuat(), D.Pos,
                      FVector(R/FMath::Sqrt(Stretch), R/FMath::Sqrt(Stretch), R*Stretch));
        LastDrops.Add(Drops.Last());
        LastDrops.Last().SetLocation(LastPos);
    }
    // Preserve the shared part of the instance buffer as the count changes.
    const int32 Previous=SprayMesh->GetInstanceCount();
    const int32 Common=FMath::Min(Previous,Drops.Num());
    if (Previous>Common)
    {
        TArray<int32> Gone;
        for (int32 I=Previous-1; I>=Common; --I) Gone.Add(I);
        SprayMesh->RemoveInstances(Gone,true);
    }
    if (Drops.Num()>Common)
        SprayMesh->AddInstances(TArray<FTransform>(Drops.GetData()+Common,Drops.Num()-Common),false,true,false);
    // Compaction changes the instance order every frame. Give temporal
    // reconstruction the actual trajectory of each surviving drop.
    if (!Drops.IsEmpty())
        SprayMesh->BatchUpdateInstancesTransforms(0,Drops,LastDrops,true,true,true);
}

void FReservoirArsenal::SpawnWaterGeyser(FReservoirRun& Run, const FVector& SurfacePos, float Scale)
{
    Run.Ripple(SurfacePos, Scale);
    PlaySfx(Run, SfxWaterSplash, SurfacePos, FMath::Clamp(0.6f + 0.4f * Scale, 0.4f, 1.2f),
            FMath::FRandRange(0.88f, 1.12f));
    if (!SprayMesh) return;
    const int32 Available = FMath::Max(0, kSprayLimit - Spray.Num());
    const int32 Count = FMath::Min(Available, FMath::RoundToInt(kDropsPerSplash * Scale));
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

bool FReservoirArsenal::Contact(FReservoirRun& Run, const FVector& Center, const FQuat& Rotation)
{
    const FVector Half((Run.Scout.length*.5+Run.Scout.radius)*100.,(Run.Scout.gauge+.23)*100.,76.);
    const FCollisionShape Shape=FCollisionShape::MakeBox(Half);
    bool bBlocked=false;
    const int32 Count=Props.Num();
    for (int32 I=0; I<Count; ++I)
    {
        auto& P=Props[I];
        if (P.bSimulating || !IsValid(P.Mesh)) continue;
        const auto& Bounds=P.Mesh->Bounds;
        if (FVector::DistSquared(Center,Bounds.Origin)>FMath::Square(Half.Size()+Bounds.SphereRadius) ||
            !P.Mesh->OverlapComponent(Center,Rotation,Shape)) continue;
        UStaticMesh* Model=P.IntactMesh();
        if (Model==MeshFortTower || Model==MeshFortWall || P.FragmentOf==MeshFortWall)
        {
            bBlocked=true;
            continue;
        }
        ++Pushed;
        // Rupture follows the energy of a direct ram. A slow nudge simply
        // wakes the object and lets the moving collision hull push it.
        const double Energy=.5*P.MassKg*FMath::Square(Run.Motion.speed);
        if (FractureSpacing.Contains(Model) && Energy > (Model==MeshCrateScan ? 820. : 45000.))
        {
            const FVector Site=Bounds.Origin;
            if (!BreakApart(Run,P,Bounds.GetBox().GetClosestPointTo(Center))) continue;
            PlaySfx(Run, Model==MeshCrateScan ? SfxWoodSnap : SfxDebris,Site,.78f,1.f);
            continue;
        }
        P.bSimulating=true;
        P.Mesh->SetSimulatePhysics(true);
    }
    return bBlocked;
}

void FReservoirArsenal::DamageTreesAndProps(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                                            float Damage, bool bElectric)
{
    TArray<FVector> ChainExplosions;
    const float R2 = Radius * Radius;
    int32 Shattered = 0;
    // Only pieces present before this blast can be struck again. Newly
    // generated surfaces receive pressure once without recursively splitting.
    const int32 BeforeBlast = Props.Num();
    for (int32 Index=0; Index<Props.Num(); ++Index)
    {
        FDestructibleProp& Prop = Props[Index];
        if (!IsValid(Prop.Mesh)) continue;
        UStaticMesh* Model = Prop.IntactMesh();
        if (Model==MeshFortTower || Prop.bFooting) continue;
        const FTransform Pose = Prop.Mesh->GetComponentTransform();
        const FVector Pos = Prop.Mesh->Bounds.Origin;
        if (Prop.Mesh->Bounds.GetBox().ComputeSquaredDistanceToPoint(Center) >= R2) continue;
        FVector Closest = Prop.Mesh->Bounds.GetBox().GetClosestPointTo(Center);
        if (Model)
            Closest = Pose.TransformPosition(Model->GetBoundingBox().GetClosestPointTo(Pose.InverseTransformPosition(Center)));
        else
        {
            FVector Point;
            const float Distance = Prop.Mesh->GetClosestPointOnCollision(Center,Point);
            if (Distance >= 0.f) Closest = Distance > 0.f ? Point : Center;
        }
        const bool bStone = Model==MeshFortWall || Prop.FragmentOf==MeshFortWall;
        const bool bRock=Prop.FragmentOf && !FractureSpacing.Contains(Prop.FragmentOf);
        // Integrate over the body rather than treating a corner grazing the
        // wave as a direct hit on the entire stone.
        const double Dist = FMath::Lerp(FVector::Dist(Closest,Center), FVector::Dist(Pos,Center),
                                         Prop.FragmentOf ? .32 : 0.);
        if (Dist >= Radius) continue;
        const float Falloff = FMath::Square(1.f-Dist/Radius);
        // Dense, unjointed stone crushes only in the near field. The
        // remaining chips still receive the full distributed blast impulse.
        const float Range = (bRock ? .035f : bStone ? .185f : .24f)*Radius;
        const float Coupling = bStone ? FMath::Min(Damage/150.f,1.f) : 1.f;
        // Compression reaching a free surface reflects as tension. Weight
        // that release by the scanned exterior actually exposed on the far
        // side, and by incidence. Interior seams do not count as free faces.
        const bool bSpall = bStone && !Prop.bSimulating;
        float BackFace = 0.f;
        if (bSpall && Prop.FragmentOf)
        {
            const auto* Stone = CastChecked<UReservoirShard>(Prop.Mesh);
            const double Coverage = FMath::Clamp(Stone->SkinAreaY/FMath::Pow(Stone->VolumeCm3,2./3.),-1.,1.);
            const double Incidence = (Pos-Center).GetSafeNormal() | Pose.GetUnitAxis(EAxis::Y);
            BackFace = FMath::Square(FMath::Max(0., Coverage*Incidence));
        }
        const float Stress = Coupling * Damage * Falloff * (1.f + .85f*BackFace) /
                             (1.f + FMath::Square(Dist/Range));
        Prop.Health -= Stress;
        if (Prop.bExplosive && !Prop.bDetonated && Prop.Health <= 0.f)
        {
            Prop.bDetonated = true;
            ChainExplosions.Add(Pos);
            Prop.Mesh->DestroyComponent();
            Prop.Mesh = nullptr;
            continue;
        }
        if (!Prop.FragmentOf && Prop.Health<=0.f && FractureSpacing.Contains(Model))
        {
            if (BreakApart(Run, Prop, Closest)) ++Shattered;
            continue;
        }
        if (Index<BeforeBlast && Prop.FragmentOf && Stress>95.f &&
            CastChecked<UReservoirShard>(Prop.Mesh)->bCanSplit && BreakApart(Run,Prop,Closest)) continue;
        if (Model==MeshFortWall || (Prop.FragmentOf==MeshFortWall && Prop.Health>0.f && !Prop.bSimulating)) continue;
        if (Stress<1.f && !Prop.bSimulating) continue;
        if (!Prop.bSimulating)
        {
            Prop.Mesh->SetSimulatePhysics(true);
            Prop.bSimulating = true;
        }
        // Impulse is a pressure integral (N s / m²). Estimate exposed area
        // from volume so a plane cut does not multiply the parent's kick.
        // Apply it off-centre in Chaos units (kg cm/s).
        FVector Dir = (Pos-Center).GetSafeNormal();
        if (bSpall)
        {
            // Approximate release of compressive stress at both free faces.
            // The opposite normal kicks open a seam instead of jamming the
            // facing against the core. Only the initial fracture spalls.
            Dir = (Dir + Pose.GetUnitAxis(EAxis::Y)*(1.55*Prop.SpallSide*Coupling)).GetSafeNormal();
        }
        const bool bConcrete = Model==MeshBarrierScan || Prop.FragmentOf==MeshBarrierScan;
        const double Density = bStone ? 1420. : bConcrete ? 2000. : bRock ? 2350. : 610.;
        const double Area = FMath::Pow(Prop.MassKg/Density, 2./3.);
        const double Pressure = Impulse * Falloff * (1.+.35*BackFace) /
                                (1. + FMath::Square(Dist/((bStone ? .18 : .37)*Radius)));
        const FVector Contact = FMath::Lerp(Pos, Closest, .48);
        Prop.Mesh->AddImpulseAtLocation(Dir * (100. * Pressure * Area), Contact);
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

            if (Damage*FMath::Square(1.f-FMath::Sqrt(DistSq)/Radius) < 16.f) continue;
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
        DamageTreesAndProps(Run, Pos, 530.f, 460.f, 58.f, false);
    }
}

// Both the look-ahead and the live projectile must see the same cover,
// water entry and shallow-water reach. Only the live trace commits damage.
static bool TraceProjectile(const FReservoirRun& Run, const FProjectile& P, FVector& End,
                            FHitResult& Hit, bool& bWater)
{
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ReservoirProj),true,&Run.Owner);
    UWorld* World=Run.Owner.GetWorld();
    const bool bSolid=World->LineTraceSingleByChannel(Hit,P.Pos,End,ECC_Visibility,Query);
    if (bSolid) End=Hit.ImpactPoint;
    FVector Entry;
    bWater=Run.WaterIntersection(P.Pos,End,Entry);
    if (!bWater) return bSolid;
    if (P.Weapon==0 || P.Weapon==4)
        World->LineTraceSingleByChannel(Hit,Entry,Entry+(End-P.Pos).GetSafeNormal()*120.,ECC_Visibility,Query);
    End=Entry;
    return true;
}

// Classify the struck surface separately from the load-bearing rock.
// Even a chip with no bed behind it still vents mineral dust.
bool FReservoirArsenal::ResolveMineralHit(const FReservoirRun& Run, const FVector& Center,
                                          const FHitResult& Hit, FHitResult& Bed) const
{
    const auto* Body=Hit.GetComponent();
    if (!Body) return false;
    if (Body->ComponentHasTag(TEXT("LakeBed")))
    {
        Bed=Hit;
        return true;
    }
    const auto* Struck=Props.FindByPredicate([Body](const FDestructibleProp& P){return P.Mesh==Body;});
    if (!Struck) return false;
    auto IsChip=[this](const FDestructibleProp& P) {
        return P.FragmentOf && !FractureSpacing.Contains(P.FragmentOf);
    };
    if (!IsChip(*Struck))
    {
        const auto* Source=Struck->FragmentOf ? Struck->FragmentOf : Struck->IntactMesh();
        return Source && (Source==MeshFortWall || Source==MeshBarrierScan);
    }

    // Pressure reaches the face immediately behind loose rock. Intervening
    // walls, terrain and other solid cover still stop it.
    FCollisionQueryParams Solid(SCENE_QUERY_STAT(ReservoirBacking),true,&Run.Owner);
    for (const auto& P : Props)
        if (IsChip(P) && IsValid(P.Mesh)) Solid.AddIgnoredComponent(P.Mesh);
    const FVector Dir=(Hit.TraceEnd-Hit.TraceStart).GetSafeNormal();
    FHitResult Backing;
    if (Run.Owner.GetWorld()->LineTraceSingleByChannel(Backing,Center-Dir*2.,Center+Dir*175.,
            ECC_Visibility,Solid) && Backing.GetComponent() && Backing.GetComponent()->ComponentHasTag(TEXT("LakeBed")))
        Bed=Backing;
    return true;
}

static double TransmittedImpulse(double Impulse, const FVector& Center, const FHitResult& Bed, bool bWater)
{
    const double Separation=FVector::Dist(Center,Bed.ImpactPoint);
    return Impulse/(1.+FMath::Square(Separation/(bWater ? 65. : 100.)));
}

void FReservoirArsenal::Detonate(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                                 float Damage, float Scale, bool bWater, bool bElectric, const FHitResult* Impact)
{
    const float DistCam = FVector::Dist(Run.Camera.GetComponentLocation(), Center);
    CameraShake = FMath::Max(CameraShake, FMath::Clamp(Scale * (1.f - DistCam / 14000.f), 0.f, 1.4f));

    FHitResult Bed;
    const bool bMineral=Impact && ResolveMineralHit(Run,Center,*Impact,Bed);
    auto LoadRock=[&]()
    {
        if (Bed.IsValidBlockingHit()) BreakRock(Run,Bed,TransmittedImpulse(Impulse,Center,Bed,bWater));
    };
    if (bWater)
    {
        SpawnWaterGeyser(Run, Center, Scale * 1.15f);
        DamageTreesAndProps(Run, Center, Radius, Impulse, Damage, bElectric);
        LoadRock();
        return;
    }
    const FVector Out = bMineral ? FVector(Impact->ImpactNormal) : FVector::UpVector;
    // Stone does not keep feeding a fuel fire. Vent the initial gas away
    // from the struck face. Later mineral dust comes from real contacts.
    if (bMineral)
        Ignite(Center+Out*(34.*Scale), Out*(245.*Scale)+FVector(0.,0.,85.), .69f*Scale, 1.55f);
    else if (!bElectric)
        Ignite(Center+FVector(0.,0.,74.*Scale), FVector(0.,0.,100.*Scale), 1.08f*Scale, 5.7f);
    const double Soil = Run.GroundContact({Center.Y*.01,-Center.X*.01})*100.;
    int32 Vents = 0;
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
            // Only an unobstructed pressure wave can entrain loose soil.
            // The source distance attenuates both the entrained mass and launch speed.
            if (bMineral && Run.Owner.GetWorld()->LineTraceTestByChannel(Center+Out*2.,Site,ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(DustExposure),true,&Run.Owner))) continue;
            const float Load = bMineral ? 1.f/(1.f+FVector::DistSquared(Center,Site)/FMath::Square(100.*Scale)) : 1.f;
            const FVector Vel = (Dir*FMath::FRandRange(260.f,690.f)*Scale + FVector(0.,0.,FMath::FRandRange(70.f,210.f))) * FMath::Sqrt(Load);
            SpawnSmokePuff(Site, 125.f*Scale, 375.f*Scale, Vel, 2.55f,
                           FLinearColor(.39f,.32f,.23f), 1.f-FMath::Pow(.22f,Load), FMath::FRandRange(1.1f,2.2f));
            ++Vents;
        }
    }

    if (bMineral)
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_MINERAL_HIT soil_sources=%d height_cm=%.2f"),Vents,Center.Z-Soil);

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
    LoadRock();
}

void FReservoirArsenal::PrepareImpact(FReservoirRun& Run, FProjectile& Shell, float Dt)
{
    PendingWallCut.Reset();
    PendingRockCut.Reset();
    // A short look-ahead can prepare the CPU mesh while the shell is in
    // flight. Only the real projectile trace may damage a wall or rock.
    FProjectile Path=Shell;
    for (int32 Step=0; Step<24 && Step*Dt<.6f; ++Step)
    {
        FVector End=Path.BallisticStep(Dt);
        FHitResult Hit;
        bool bWater;
        if (TraceProjectile(Run,Path,End,Hit,bWater))
        {
            if (Step==0) return;
            auto* Wall = Cast<UStaticMeshComponent>(Hit.GetComponent());
            if (!bWater && Wall && Wall->GetStaticMesh()==MeshFortWall)
            {
                const FTransform& Pose = Wall->GetComponentTransform();
                const auto Scan = FractureScans.FindRef({MeshFortWall,Pose.GetScale3D()});
                if (!Scan) return;
                const FVector Local = MeshFortWall->GetBoundingBox().GetClosestPointTo(
                    Pose.InverseTransformPosition(Hit.ImpactPoint));
                PendingWallCut = UReservoirShard::PrepareWall(Scan, Local*Pose.GetScale3D(),
                    FractureSpacing.FindChecked(MeshFortWall));
            }
            else
            {
                FHitResult Bed;
                ResolveMineralHit(Run,End,Hit,Bed);
                if (!Bed.IsValidBlockingHit()) return;
                // A moving chip or wave changes the pressure at the fixed
                // face. Take one fresh reading a step before arrival, rather
                // than splitting a mesh for every intermediate position.
                if (Step>1 && (bWater || Hit.GetComponent()!=Bed.GetComponent()))
                {
                    Shell.RecheckInSteps=Step-1;
                    return;
                }
                auto* Rock=Cast<UMeshComponent>(Bed.GetComponent());
                if (!Rock) return;
                auto Pose=Rock->GetComponentTransform();
                auto* Group=Cast<UInstancedStaticMeshComponent>(Rock);
                if (Group && !Group->GetInstanceTransform(Bed.Item,Pose,true)) return;
                const double Radius=RockRadiusCm(TransmittedImpulse(CannonImpulse,End,Bed,bWater));
                PendingRockCut=UReservoirShard::PrepareRock(*Rock,Pose,Bed.ImpactPoint,Bed.ImpactNormal,Radius);
            }
            return;
        }
        Path.Pos = End;
    }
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

void FReservoirArsenal::UpdateNoahLaser(FReservoirRun& Run, float Dt, bool bFire)
{
    if (!LaserCore || !Beam) return;
    if (!bFire)
    {
        // Keep the pulse visible for a fixed interval without applying another hit.
        LaserPulseRemaining = FMath::Max(0.f, LaserPulseRemaining - Dt);
        if (LaserCore->IsVisible() && (LaserPulseRemaining <= 0.f || Run.Motion.walking || WeaponIndex != 3))
            LaserCore->SetVisibility(false);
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

    LaserPulseRemaining = .085f;
    PlaySfx(Run, SfxNoahLaser, Muzzle, 0.72f, FMath::FRandRange(0.96f, 1.05f));

    if (!bContact) return;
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

void FReservoirArsenal::Tick(FReservoirRun& Run, float Dt, bool bFire)
{
    StepBreakage(Run,Dt);
    Cooldown = FMath::Max(0.f, Cooldown - Dt);
    Recoil = FMath::Lerp(Recoil, 0.f, 1.f - FMath::Exp(-11.f * Dt));
    CameraShake = FMath::Max(0.f, CameraShake - Dt * 2.2f);

    const bool bCanFire = bFire && !Run.Motion.walking;
    UpdateNoahLaser(Run, Dt, bCanFire && WeaponIndex == 3);

    if (bCanFire && WeaponIndex != 3 && Cooldown <= 0.f)
    {
        FVector AimPoint;
        bool bWater = false;
        TraceAim(Run, AimPoint, bWater);
        FireAtPoint(Run, WeaponIndex, AimPoint, bWater);
        constexpr float ReloadSeconds[] = {.95f, .072f, .90f, 0.f, 1.65f};
        Cooldown = ReloadSeconds[WeaponIndex];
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
        if (P.Weapon==0 && (P.Age==0.f || (P.RecheckInSteps>0 && --P.RecheckInSteps==0)))
            PrepareImpact(Run,P,Dt);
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
            NextPos = P.BallisticStep(Dt);
            bImpact = P.Age > 4.5f;

            if (IsValid(P.Visual))
            {
                FRotator ShellRot = P.Vel.Rotation();
                ShellRot.Roll = P.Age * 1440.f;
                P.Visual->SetWorldLocationAndRotation(NextPos, ShellRot);
            }

        }

        FHitResult Hit;
        if (TraceProjectile(Run,P,NextPos,Hit,bHitWater)) bImpact=true;
        P.Pos = NextPos;
        if (bImpact)
        {
            if (IsValid(P.Visual)) P.Visual->DestroyComponent();

            if (P.Weapon == 0)
            {
                PlaySfx(Run, SfxExplosionBig, NextPos, 1.0f, FMath::FRandRange(0.92f, 1.06f));
                Detonate(Run, NextPos, 1180.f, CannonImpulse, 165.f, 1.35f, bHitWater, false, &Hit);
                PendingWallCut.Reset();
                PendingRockCut.Reset();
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
                Detonate(Run, NextPos, 880.f, 1380.f, 130.f, 1.08f, bHitWater, false, &Hit);
            }
            Projectiles.RemoveAtSwap(I);
        }
    }

    if (!CutRocks.IsEmpty())
        for (const auto& P : Props)
            if (P.FragmentOf && !FractureSpacing.Contains(P.FragmentOf) && IsValid(P.Mesh))
                CastChecked<UReservoirShard>(P.Mesh)->SampleApproach();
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
