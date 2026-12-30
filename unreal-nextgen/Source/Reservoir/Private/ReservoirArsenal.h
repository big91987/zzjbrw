#pragma once

#include "CoreMinimal.h"
#include "RidgeMotion.h"
#include "RidgePlume.h"
#include "UObject/StrongObjectPtr.h"

class AActor;
class UHeterogeneousVolumeComponent;
class UVolumeTexture;
class UHierarchicalInstancedStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMeshComponent;
class UPointLightComponent;
class UReservoirShard;
class USceneComponent;
class USoundWaveProcedural;
class UStaticMesh;
class UStaticMeshComponent;
struct FReservoirRun;
struct FHitResult;
struct FReservoirFractureScan;
struct FReservoirWallCut;
struct FReservoirRockCut;

struct FTreeTrack
{
    UHierarchicalInstancedStaticMeshComponent* Group = nullptr;
    UStaticMesh* Mesh = nullptr;
    TArray<FTransform> OriginalTransforms;
    TArray<bool> Destroyed;
};

struct FDestructibleProp
{
    UMeshComponent* Mesh = nullptr;
    UStaticMesh* IntactMesh() const;
    UStaticMesh* FragmentOf = nullptr;
    FVector RestCenter = FVector::ZeroVector;
    float MassKg = 0.f;
    bool bExplosive = false;
    bool bDetonated = false;
    bool bSimulating = false;
    bool bFooting = false;
    float SpallSide = 0.f;
    float Immersion = 0.f;
    float Health = 100.f;
};

struct FFallingTree
{
    UStaticMeshComponent* Mesh = nullptr;
    float Immersion = 0.f;
};

struct FWaterDrop
{
    FVector Pos, Velocity;
    float RadiusCm;
};

struct FSpentCase
{
    UStaticMeshComponent* Mesh = nullptr;
    FVector Pos = FVector::ZeroVector;
    FVector Vel = FVector::ZeroVector;
    FVector AngVelDeg = FVector::ZeroVector;
    FRotator Rot = FRotator::ZeroRotator;
    float Age = 0.f;
    float Life = 0.f;
    bool bActive = false;
    bool bClinked = false;
};

struct FProjectile
{
    UStaticMeshComponent* Visual = nullptr;
    FVector Pos = FVector::ZeroVector;
    FVector Vel = FVector::ZeroVector;
    FVector StartPos = FVector::ZeroVector;
    FVector TargetPos = FVector::ZeroVector;
    FVector ControlPos = FVector::ZeroVector;
    int32 Weapon = 0;
    int32 RecheckInSteps = 0;
    float Age = 0.f;
    float FlightTime = 1.f;
    float TrailTimer = 0.f;
    bool bHomingArc = false;

    FVector BallisticStep(float Dt)
    {
        Vel.Z -= (Weapon == 0 ? 980.f : 120.f) * Dt;
        return Pos + Vel * Dt;
    }
};

struct FSmokeCloud
{
    ridge::Plume Gas;
    FVector Center = FVector::ZeroVector;
    UHeterogeneousVolumeComponent* Volume = nullptr;
    UMaterialInstanceDynamic* Material = nullptr;
    UVolumeTexture* Density = nullptr;
    UPointLightComponent* Heat = nullptr;
};

struct FEmittingMesh
{
    UStaticMeshComponent* Mesh = nullptr;
    UMaterialInstanceDynamic* Material = nullptr;
    FVector Velocity = FVector::ZeroVector;
    float Lifetime = 0.f, Age = 0.f;
};

struct FReservoirArsenal
{
    int32 WeaponIndex = 0; // 0:220mm Gaia, 1:45mm Autocannon, 2:Thor SE, 3:Noah Laser, 4:6x ATM Missile
    float Cooldown = 0.f;
    float Recoil = 0.f;
    float CameraShake = 0.f;
    float LaserPulseRemaining = 0.f;
    int32 VulcanSide = 0;
    int32 SalvoRemaining = 0;
    float SalvoTimer = 0.f;
    FVector SalvoTarget = FVector::ZeroVector;
    int32 NextCaseIdx = 0;

    AActor* FxActor = nullptr;
    UStaticMesh* MeshCube = nullptr;
    UStaticMesh* MeshSphere = nullptr;
    UStaticMesh* MeshCylinder = nullptr;
    UStaticMesh* MeshSpool = nullptr;
    UStaticMesh* MeshCannonShell = nullptr;
    UStaticMesh* MeshAtmMissile = nullptr;
    UStaticMesh* MeshBrassCase = nullptr;

    // Plan 3 High-Poly Photoscanned PolyHaven / Megascans Destructible & Fortification Meshes.
    UStaticMesh* MeshBarrelScan = nullptr;
    UStaticMesh* MeshPropaneScan = nullptr;
    UStaticMesh* MeshBarrierScan = nullptr;
    UStaticMesh* MeshCrateScan = nullptr;
    UStaticMesh* MeshTimber = nullptr;
    UStaticMesh* MeshFortWall = nullptr;
    UStaticMesh* MeshFortTower = nullptr;
    UStaticMesh* MeshGeneratorScan = nullptr;
    UStaticMesh* MeshCompressorScan = nullptr;
    UStaticMesh* MeshCarScan = nullptr;
    UStaticMesh* MeshPipeScan = nullptr;

    UMaterialInterface* MatGlowAdd = nullptr;
    UMaterialInterface* MatBeam = nullptr;
    UMaterialInterface* MatSmokePlume = nullptr;
    TArray<TStrongObjectPtr<UObject>> Assets;

    UStaticMeshComponent* LaserCore = nullptr;
    UMaterialInstanceDynamic* Beam = nullptr; // held by LaserCore

    TArray<FTreeTrack> TreeTracks;
    struct FCutRock
    {
        UStaticMeshComponent* Original;
        FTransform Placement;
        UReservoirShard* Remaining;
    };
    TArray<FCutRock> CutRocks;
    TArray<FDestructibleProp> Props;
    TMap<UStaticMesh*, float> FractureSpacing;
    TMap<TPair<UStaticMesh*,FVector>, TSharedPtr<const FReservoirFractureScan>> FractureScans;
    TSharedPtr<FReservoirWallCut> PendingWallCut;
    TSharedPtr<FReservoirRockCut> PendingRockCut;
    struct FBrokenWall { int32 First, Count; };
    TArray<FBrokenWall> BrokenWalls;
    int32 AddedWallPieces = 0, WallImpacts = 0;
    int32 LostSupport = 0, FragmentEntries = 0, Pushed = 0;
    bool Contact(FReservoirRun& Run, const FVector& Center, const FQuat& Rotation);
    TArray<FFallingTree> FallingTrees;
    UInstancedStaticMeshComponent* SprayMesh = nullptr;
    TArray<FWaterDrop> Spray;
    FRandomStream JetRandom{41313};
    double SprayVolume = 0.;
    TArray<FProjectile> Projectiles;
    TArray<FEmittingMesh> Emitters;
    TArray<FSmokeCloud> Clouds;
    std::vector<ridge::Plume::Voxel> GasField;
    TArray<FSpentCase> SpentCases;

    // Procedurally synthesized 44.1 kHz 16-bit mono PCM audio clips.
    TArray<TArray<int16>> AudioClips;
    TArray<TStrongObjectPtr<USoundWaveProcedural>> PlayingSounds;

    void Init(FReservoirRun& Run);
    void RebuildDestructibles(FReservoirRun& Run);
    void ResetAll(FReservoirRun& Run);
    void ApplyWaterForces(FReservoirRun& Run, double Dt);
    void Tick(FReservoirRun& Run, float Dt, bool bFire);

    // Shared by the player's reticle and scripted targets in the viewport review.
    void FireAtPoint(FReservoirRun& Run, int32 WeaponSlot, const FVector& AimPoint, bool bWater = false);
    bool BreakApart(FReservoirRun& Run, FDestructibleProp& Prop, FVector Contact, double ImpactSpeed=0.,
                    double RockImpulse=0.);
    bool BreakRock(FReservoirRun& Run, const FHitResult& Hit, double Impulse);

    FString WeaponName() const;
    FString WeaponTag() const;
    FLinearColor WeaponColor() const;

private:
    enum ESoundId
    {
        SfxCannon220 = 0,
        SfxVulcan30,
        SfxThorZap,
        SfxNoahLaser,
        SfxMissileLaunch,
        SfxExplosionBig,
        SfxExplosionSmall,
        SfxWoodSnap,
        SfxDebris,
        SfxWaterSplash,
        SfxBrassClink,
        SfxCount
    };

    void SynthesizeAudio();
    void PlaySfx(FReservoirRun& Run, ESoundId Id, FVector WorldPos, float Volume = 1.f, float Pitch = 1.f);

    FVector MuzzleWorld(const FReservoirRun& Run, float SideOffset = 0.f) const;
    bool TraceAim(const FReservoirRun& Run, FVector& OutHit, bool& OutWater) const;

    void FireGaia220(FReservoirRun& Run, const FVector& AimPoint);
    static constexpr float CannonImpulse = 1750.f;
    static double RockRadiusCm(double Impulse) { return 94.*FMath::Sqrt(Impulse/CannonImpulse); }
    bool ResolveMineralHit(const FReservoirRun& Run, const FVector& Center, const FHitResult& Hit,
                           FHitResult& Bed) const;
    void PrepareImpact(FReservoirRun& Run, FProjectile& Shell, float Dt);
    void FireVulcan30(FReservoirRun& Run, const FVector& AimPoint);
    void FireThorPlasma(FReservoirRun& Run, const FVector& AimPoint, bool bWater);
    void UpdateNoahLaser(FReservoirRun& Run, float Dt, bool bFire);
    void LaunchSingleMissile(FReservoirRun& Run, int32 SlotIndex);

    void EjectBrassCase(FReservoirRun& Run, float Scale, float SpeedScale);
    FSmokeCloud* CloudAt(const FVector& Pos);
    void UpdateSmoke(FReservoirRun& Run, float Dt);
    void Ignite(const FVector& Pos, const FVector& Velocity, float RadiusM, float Lifetime);
    void Spark(const FVector& Pos, const FVector& Velocity, float Lifetime);
    void SpawnSmokePuff(const FVector& Pos, float StartSizeCm, float EndSizeCm,
                        const FVector& Vel, float Drag, const FLinearColor& Albedo, float Alpha,
                        float Life);

    void Detonate(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                  float Damage, float Scale, bool bWater, bool bElectric, const FHitResult* Impact = nullptr);
    void SpawnWaterGeyser(FReservoirRun& Run, const FVector& SurfacePos, float Scale);
    void SpawnLightningBolt(FReservoirRun& Run, const FVector& Start, const FVector& End,
                            const FLinearColor& Color, float Thickness, float Life, int32 Segments);
    void Emit(const FVector& Pos, const FRotator& Rot, const FVector& Scale,
              const FLinearColor& Glow, float Lifetime, const FVector& Velocity = FVector::ZeroVector);
    void StepBreakage(FReservoirRun& Run, float Dt);
    void DamageTreesAndProps(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                             float Damage, bool bElectric);
    void AddBlock(FReservoirRun& Run, UStaticMesh* Mesh, UMaterialInterface* Mat,
                  const FVector& Pos, const FRotator& Rot, const FVector& Scale,
                  bool bExplosive, float Health, float MassKg, bool bStaticFort = false);
};
