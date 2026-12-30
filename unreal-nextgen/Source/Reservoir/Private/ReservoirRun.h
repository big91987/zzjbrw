#pragma once

#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"
#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"
#include "ReservoirArsenal.h"
#include "ReservoirScene.h"
#include "RidgeMotion.h"
#include "RidgeLake.h"
#include "RidgeLiquidSurface.h"
#include "Tasks/Task.h"

class UCameraComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UTexture2D;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UWindDirectionalSourceComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UMeshComponent;
class UStaticMeshComponent;
class UProceduralMeshComponent;
class UStaticMesh;
class UVolumetricCloudComponent;
class APlayerController;
struct FReservoirStudy;

namespace Reservoir
{
template<class T>
T* Part(AActor& Owner, USceneComponent* Parent, EComponentMobility::Type Mobility = EComponentMobility::Movable)
{
    auto* NewPart = NewObject<T>(&Owner, NAME_None, RF_Transient);
    Owner.AddInstanceComponent(NewPart);
    NewPart->SetMobility(Mobility);
    if (Parent) NewPart->SetupAttachment(Parent);
    else Owner.SetRootComponent(NewPart);
    return NewPart;
}

inline FVector At(ridge::Point P, double Height) { return FVector(-P.z, P.x, Height) * 100.; }
inline FRotator View(double Yaw, double Pitch)
{
    return FRotator(FMath::RadiansToDegrees(Pitch), -FMath::RadiansToDegrees(Yaw), 0.);
}
UStaticMesh* LoadMesh(const FString& Id);
void Lens(UCameraComponent& Camera, double VerticalDegrees);
}

struct FReservoirHunter
{
    TArray<uint8> Stream;
    TArray<ridge::Skin> Sections;
    TArray<ridge::Matrix> Palette;
    TMap<int32, UStaticMeshComponent*> Equipment;
    UProceduralMeshComponent* Body = nullptr;
    ridge::Clip Rest, Walk, Jog, Run;
    TArray<FVector> Positions, Normals;
    double Age = 0., Gait = 0.;
    bool bInitialized = false;
    bool Load(AActor& Owner, const Reservoir::FDocument& Hero);
    void Pose(const ridge::Motion& Motion, const ridge::Ground& Map, double Dt);
};

struct FReservoirRun
{
    FReservoirRun(AActor& InOwner, UCameraComponent& InCamera) : Owner(InOwner), Camera(InCamera) {}

    AActor& Owner;
    UCameraComponent& Camera;
    AActor* Environment = nullptr;
    USceneComponent* Hull = nullptr;
    USceneComponent* Turret = nullptr;
    USceneComponent* Gun = nullptr;
    UStaticMeshComponent* SkyDome = nullptr;
    UDirectionalLightComponent* SunLight = nullptr;
    UExponentialHeightFogComponent* HeightFog = nullptr;
    USkyLightComponent* SkyLight = nullptr;
    USkyAtmosphereComponent* SkyAtmo = nullptr;
    UVolumetricCloudComponent* Clouds = nullptr;
    UWindDirectionalSourceComponent* Wind = nullptr;
    TArray<UStaticMeshComponent*> WindAffected;
    FVector WindVelocity = FVector::ZeroVector; // m/s
    UStaticMeshComponent* Terrain = nullptr;
    ridge::Lake Water;
    FLinearColor SurfaceUV;
    TMap<UMaterialInterface*, TStrongObjectPtr<UMaterialInstanceDynamic>> ShoreMaterials;
    UTexture2D* SurfaceField = nullptr; // retained by the lake material instance
    UTexture2D* PreviousHeight = nullptr;
    UTexture2D* Chop = nullptr;
    UTexture2D* PreviousChop = nullptr;
    UTexture2D* Ripples = nullptr;
    UTexture2D* Outflow = nullptr;
    UTexture2D* PreviousOutflow = nullptr;
    ridge::LiquidSurface Liquid;
    TSharedPtr<struct FNextDischarge> NextDischarge;
    UE::Tasks::FTask SolveDischarge;
    float LiquidSpacing = 0;
    UProceduralMeshComponent* Stream = nullptr;
    UMaterialInstanceDynamic* GateMaterial = nullptr;
    UMaterialInstanceDynamic* LakeMaterial = nullptr; // owned by the lake component
    TArray<FVector> BuildingBases;
    TArray<FString> RockMeshIds;
    TArray<FString> PineMeshIds;
    FVector OriginalSunDir = FVector(-0.235, 0.738, 0.633);
    UInstancedStaticMeshComponent* Treads = nullptr;
    UInstancedStaticMeshComponent* Wheels = nullptr;
    TArray<FTransform> Links, Hubs, PreviousLinks, PreviousHubs;
    ridge::Ground Map;
    ridge::Motion Motion;
    ridge::Scout Scout;
    FReservoirHunter Hunter;
    FReservoirArsenal Arsenal;
    FVector GunRestPos = FVector::ZeroVector;
    Reservoir::FDocument Scene;
    TSharedPtr<FReservoirStudy> Study;
    double TankBoom = 9.55, FootBoom = 3.35, Boom = 0., Zoom = 0., PitchGun = 0.;
    double FovTank = 57., FovFoot = 59., IdleLook = 0., Shoulder = 1., ShoulderTarget = 1.;
    double InitialTurret = 0., InitialGun = 0., TurnX = 0., TurnY = 0.;
    FVector Pivot = FVector::ZeroVector;
    bool bCut = true, bReady = false;
    bool bHardwareRayTracing = false;
    bool bViewDrive = true;
    bool bRearGlance = false;
    TOptional<FVector2D> LastPointer;
    int32 WeatherIndex = 0;
    double SmoothFps = 60.;
    FString Hint;
    double HintTime = 0.;

    bool Build();
    bool Populate(USceneComponent* WorldRoot);
    double GroundContact(ridge::Point Site, FVector* Normal = nullptr) const;
    void SeatShoreRock(const UStaticMesh& Mesh, FTransform& Pose);
    bool IsGravel(const UStaticMesh& Mesh, const FTransform& Pose) const;
    FBox Waterline{ForceInit};
    int32 BankStones = 0, SeatedStones = 0;
    double MaxRockGapCm = 0.;
    void DressWorld(USceneComponent* WorldRoot);
    void Light(USceneComponent* WorldRoot);
    void ApplyWeather(int32 Index);
    bool InitWater(UStaticMeshComponent& Sheet);
    void BindWater(UMeshComponent& Mesh);
    void StepWater(double Dt);
    float DischargeSpacing() const;
    void PrepareDischarge(double Dt);
    void DrawDischarge(double Dt, int Steps);
    bool WaterIntersection(const FVector& Start, const FVector& End, FVector& OutHit) const;
    void Ripple(const FVector& Surface, float Strength);
    void ApplyRayTracing(bool bEnableHWRT);
    FString WeatherLabel() const;
    void Reset();
    void PlaceTank();
    void ResetLookInput();
    void Input(APlayerController& PC, double Dt);
    void AdvanceVehicle(const ridge::Controls& Controls, double Dt, bool bFire);
    void Chase(double Dt);
    void Step(double Dt);
    void Fail(const TCHAR* Message);
};
