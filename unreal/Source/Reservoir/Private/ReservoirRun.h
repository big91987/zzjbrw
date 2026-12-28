#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"
#include "ReservoirArsenal.h"
#include "ReservoirScene.h"
#include "RidgeMotion.h"

class UCameraComponent;
class UDecalComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UPlanarReflectionComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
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
    UPlanarReflectionComponent* WaterReflection = nullptr;
    TArray<UPrimitiveComponent*> ReflectionHidden;
    TArray<FVector> BuildingBases;
    TArray<FString> RockMeshIds;
    TArray<FString> PineMeshIds;
    FVector OriginalSunDir = FVector(-0.235, 0.738, 0.633);
    UInstancedStaticMeshComponent* Treads = nullptr;
    UInstancedStaticMeshComponent* Wheels = nullptr;
    TArray<FTransform> Links, Hubs;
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
    bool bCut = true, bReady = false, bHideHUD = false;
    bool bHardwareRayTracing = false;
    bool bViewDrive = true;
    bool bRearGlance = false;
    bool bMouseCaptured = false;
    bool bHasLastMouse = false;
    float LastMouseX = 0.f, LastMouseY = 0.f;
    int32 MouseWarmupFrames = 4;
    int32 WeatherIndex = 0;
    double SmoothFps = 60.;
    FString Hint;
    double HintTime = 0.;

    bool Build();
    bool Populate(USceneComponent* WorldRoot);
    void DressWorld(USceneComponent* WorldRoot);
    void Light(USceneComponent* WorldRoot);
    void ApplyWeather(int32 Index);
    void ApplyRayTracing(bool bEnableHWRT);
    FString WeatherLabel() const;
    void Reset();
    void PlaceTank();
    void Input(APlayerController& PC, double Dt);
    void Chase(double Dt);
    void Step(double Dt);
    void Fail(const TCHAR* Message);
};
