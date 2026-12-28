#pragma once

#include "CoreMinimal.h"
#include "RidgeMotion.h"
#include "UObject/StrongObjectPtr.h"

class AActor;
class UDecalComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class USceneComponent;
class USoundWaveProcedural;
class UStaticMesh;
class UStaticMeshComponent;
struct FReservoirRun;

enum class EFxKind : uint8
{
    GlowOpaque = 0,
    GlowAdd,
    BlastCloud,
    MuzzleStar,
    SmokePlume
};

struct FTreeTrack
{
    UHierarchicalInstancedStaticMeshComponent* Group = nullptr;
    UStaticMesh* Mesh = nullptr;
    TArray<FTransform> OriginalTransforms;
    TArray<bool> Destroyed;
};

struct FDestructibleProp
{
    UStaticMeshComponent* Mesh = nullptr;
    FVector InitialPos = FVector::ZeroVector;
    bool bExplosive = false;
    bool bDetonated = false;
    bool bSimulating = false;
    bool bSplashed = false;
    bool bStaticFort = false;
    float Health = 100.f;
};

struct FFallingTree
{
    UStaticMeshComponent* Mesh = nullptr;
    float Age = 0.f;
    bool bSplashed = false;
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

struct FCraterSlot
{
    UDecalComponent* Decal = nullptr;
    UMaterialInstanceDynamic* Mat = nullptr;
};

struct FProjectile
{
    UStaticMeshComponent* Visual = nullptr;
    UPointLightComponent* Light = nullptr;
    FVector Pos = FVector::ZeroVector;
    FVector Vel = FVector::ZeroVector;
    FVector StartPos = FVector::ZeroVector;
    FVector TargetPos = FVector::ZeroVector;
    FVector ControlPos = FVector::ZeroVector;
    int32 Weapon = 0;
    float Age = 0.f;
    float FlightTime = 1.f;
    float TrailTimer = 0.f;
    float Seed = 0.f;
    bool bHomingArc = false;
};

struct FPooledFxMesh
{
    UStaticMeshComponent* Mesh = nullptr;
    UMaterialInstanceDynamic* MatOpaque = nullptr;
    UMaterialInstanceDynamic* MatAdd = nullptr;
    UMaterialInstanceDynamic* MatBlast = nullptr;
    UMaterialInstanceDynamic* MatStar = nullptr;
    UMaterialInstanceDynamic* MatSmoke = nullptr;
    bool bInUse = false;
};

struct FPooledLight
{
    UPointLightComponent* Light = nullptr;
    bool bInUse = false;
};

struct FTransientFx
{
    int32 PoolMeshIdx = -1;
    int32 PoolLightIdx = -1;
    UMaterialInstanceDynamic* Mat = nullptr;
    FVector Pos = FVector::ZeroVector;
    FVector Vel = FVector::ZeroVector;
    FVector StartScale = FVector::OneVector;
    FVector EndScale = FVector::OneVector;
    FLinearColor Color = FLinearColor::White;
    float BaseIntensity = 0.f;
    float Gravity = 0.f;
    float Drag = 0.f;
    float Age = 0.f;
    float Life = 0.5f;
    float Seed = 0.f;
    float ModeParam = 0.f;
    float ExtraParam = 1.f;
    EFxKind Kind = EFxKind::GlowOpaque;
    bool bBillboard = false;
    bool bAlignVel = false;
};

struct FReservoirArsenal
{
    int32 WeaponIndex = 0; // 0:220mm Gaia, 1:45mm Autocannon, 2:Thor SE, 3:Noah Laser, 4:6x ATM Missile
    float Cooldown = 0.f;
    float Recoil = 0.f;
    float CameraShake = 0.f;
    float LaserTickTimer = 0.f;
    float LaserSoundTimer = 0.f;
    int32 VulcanSide = 0;
    int32 SalvoRemaining = 0;
    float SalvoTimer = 0.f;
    FVector SalvoTarget = FVector::ZeroVector;
    bool bLaserActive = false;
    int32 NextCaseIdx = 0;
    int32 NextCraterIdx = 0;

    AActor* FxActor = nullptr;
    UStaticMesh* MeshCube = nullptr;
    UStaticMesh* MeshSphere = nullptr;
    UStaticMesh* MeshCylinder = nullptr;
    UStaticMesh* MeshCone = nullptr;
    UStaticMesh* MeshPlane = nullptr;
    UStaticMesh* MeshSpool = nullptr;
    UStaticMesh* MeshCannonShell = nullptr;
    UStaticMesh* MeshAtmMissile = nullptr;
    UStaticMesh* MeshBrassCase = nullptr;

    // Plan 3 High-Poly Photoscanned PolyHaven / Megascans Destructible & Fortification Meshes.
    UStaticMesh* MeshBarrelScan = nullptr;
    UStaticMesh* MeshPropaneScan = nullptr;
    UStaticMesh* MeshBarrierScan = nullptr;
    UStaticMesh* MeshCrateScan = nullptr;
    UStaticMesh* MeshFortWall = nullptr;
    UStaticMesh* MeshFortTower = nullptr;
    UStaticMesh* MeshGeneratorScan = nullptr;
    UStaticMesh* MeshCompressorScan = nullptr;
    UStaticMesh* MeshCarScan = nullptr;
    UStaticMesh* MeshPipeScan = nullptr;

    UMaterialInterface* MatGlow = nullptr;
    UMaterialInterface* MatGlowAdd = nullptr;
    UMaterialInterface* MatBlastCloud = nullptr;
    UMaterialInterface* MatMuzzleStar = nullptr;
    UMaterialInterface* MatSmokePlume = nullptr;
    UMaterialInterface* MatCraterDecal = nullptr;
    UMaterialInterface* MatTriplanarBase = nullptr;
    UMaterialInterface* MatConcrete = nullptr;
    UMaterialInterface* MatSteel = nullptr;
    UMaterialInterface* MatBarrel = nullptr;
    UMaterialInterface* MatWood = nullptr;

    UStaticMeshComponent* LaserCore = nullptr;
    UStaticMeshComponent* LaserHalo = nullptr;
    UStaticMeshComponent* LaserHitOrb = nullptr;
    UPointLightComponent* LaserLight = nullptr;

    TArray<FTreeTrack> TreeTracks;
    TArray<FDestructibleProp> Props;
    TArray<FFallingTree> FallingTrees;
    TArray<FProjectile> Projectiles;
    TArray<FPooledFxMesh> MeshPool;
    TArray<FPooledLight> LightPool;
    TArray<FTransientFx> Effects;
    TArray<FSpentCase> SpentCases;
    TArray<FCraterSlot> CraterPool;

    // Procedurally synthesized 44.1 kHz 16-bit mono PCM audio clips.
    TArray<TArray<int16>> AudioClips;
    TArray<TStrongObjectPtr<USoundWaveProcedural>> PlayingSounds;

    void Init(FReservoirRun& Run);
    void RebuildDestructibles(FReservoirRun& Run);
    void ResetAll(FReservoirRun& Run);
    void Tick(FReservoirRun& Run, float Dt, bool bFireHeld, bool bFirePressed);

    // Direct programmatic trigger hooks for offscreen visual QA verification (-RWVerifyShots).
    void FireAtPoint(FReservoirRun& Run, int32 WeaponSlot, const FVector& AimPoint, bool bWater = false);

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
    float SmokeLumScale(const FReservoirRun& Run) const;
    FVector CurrentSunDir(const FReservoirRun& Run) const;

    FVector MuzzleWorld(const FReservoirRun& Run, float SideOffset = 0.f) const;
    bool TraceAim(const FReservoirRun& Run, FVector& OutHit, bool& OutWater) const;

    void FireGaia220(FReservoirRun& Run, const FVector& AimPoint);
    void FireVulcan30(FReservoirRun& Run, const FVector& AimPoint);
    void FireThorPlasma(FReservoirRun& Run, const FVector& AimPoint, bool bWater);
    void UpdateNoahLaser(FReservoirRun& Run, float Dt, bool bActive);
    void LaunchSingleMissile(FReservoirRun& Run, int32 SlotIndex);

    void EjectBrassCase(FReservoirRun& Run, float Scale, float SpeedScale);
    void StampCraterDecal(FReservoirRun& Run, const FVector& WorldPos, float RadiusCm, float RimDust = 0.14f);
    void SpawnBlastCloud(FReservoirRun& Run, const FVector& Pos, float StartRadiusCm, float EndRadiusCm,
                         const FVector& Vel, float Life, float HeatBoost, float Seed,
                         float LightIntensity = 0.f, float LightRadius = 2400.f);
    void SpawnStarFx(FReservoirRun& Run, const FVector& Pos, const FRotator& Rot,
                     const FVector& StartScale, const FVector& EndScale, const FVector& Vel,
                     float Gravity, const FLinearColor& Color, float Life, float Mode,
                     bool bBillboard, bool bAlignVel, float Sharpness = 1.f,
                     float LightIntensity = 0.f, float LightRadius = 1800.f);
    void SpawnSmokePuff(FReservoirRun& Run, const FVector& Pos, float StartSizeCm, float EndSizeCm,
                        const FVector& Vel, float Drag, const FLinearColor& Albedo, float Alpha,
                        float Life, float InnerGlow = 0.f);

    void Detonate(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                  float Damage, const FLinearColor& FlashColor, float Scale, bool bWater, bool bElectric = false);
    void SpawnWaterGeyser(FReservoirRun& Run, const FVector& SurfacePos, float Scale);
    void SpawnLightningBolt(FReservoirRun& Run, const FVector& Start, const FVector& End,
                            const FLinearColor& Color, float Thickness, float Life, int32 Segments);
    void SpawnFxMesh(FReservoirRun& Run, UStaticMesh* Mesh, const FVector& Pos, const FRotator& Rot,
                     const FVector& StartScale, const FVector& EndScale, const FVector& Vel,
                     float Gravity, const FLinearColor& Color, float Life, bool bAdditive,
                     float LightIntensity = 0.f, float LightRadius = 1200.f);
    void SpawnShatterChunks(FReservoirRun& Run, const FVector& Center, const FVector& ImpulseDir,
                            int32 Count, UMaterialInterface* Mat, float Scale);
    void DamageTreesAndProps(FReservoirRun& Run, const FVector& Center, float Radius, float Impulse,
                             float Damage, bool bElectric);
    void AddBlock(FReservoirRun& Run, UStaticMesh* Mesh, UMaterialInterface* Mat,
                  const FVector& Pos, const FRotator& Rot, const FVector& Scale,
                  bool bExplosive, float Health, float MassKg, bool bStaticFort = false);
};
