#pragma once

#include "CoreMinimal.h"
#include "ProceduralMeshComponent.h"
#include "ReservoirShard.generated.h"

struct FReservoirFractureScan;
struct FReservoirWallCut;
struct FReservoirRockCut;
enum class EReservoirBreakMaterial : uint8 { Masonry, Concrete, Wood, Rock };

// One shared fracture face. DownArea is its projection on the ground, positive
// on the piece bearing down on its neighbour. Other is local to the wall.
struct FStoneContact
{
    int32 Other;
    float Area;
    float DownArea;
};

UCLASS()
class UReservoirShard final : public UProceduralMeshComponent
{
    GENERATED_BODY()

public:
    virtual void GetMeshId(FString& OutMeshId) override;
    static TSharedPtr<const FReservoirFractureScan> ReadScan(UMeshComponent& Body);
    static TSharedPtr<FReservoirRockCut> PrepareRock(UMeshComponent& Body, const FTransform& Pose,
                                                   const FVector& Contact, const FVector& Normal, double Radius);
    static bool Excavate(UMeshComponent& Body, const FTransform& Pose, const FVector& Contact,
                         const FVector& Normal, double Radius, TArray<FProcMeshSection>& Remaining,
                         TArray<FProcMeshSection>& Removed, FReservoirRockCut* Prediction=nullptr);
    static TSharedPtr<FReservoirWallCut> PrepareWall(TSharedPtr<const FReservoirFractureScan> Scan,
                                                    const FVector& LocalHit, float PitchCm);
    // Build the entire replacement before retiring a body that still carries load.
    static bool Cut(UMeshComponent& Body, const FReservoirFractureScan* Prepared,
                    const FVector& Hit, float PitchCm, EReservoirBreakMaterial Material,
                    TArray<UReservoirShard*>& Pieces, FReservoirWallCut* Prediction);
    TArray<FStoneContact> Contacts;
    double VolumeCm3 = 0.;
    double SkinAreaY = 0.;
    float UnsupportedSeconds = 0.f;
    double SubmergedFraction(double SurfaceZ, FVector& Center);

    void ListenForImpacts();
    void SampleApproach();
    bool bCanSplit = false;
    bool bHitRubble = false;
    double ImpactSpeed = 0.;
    FVector ImpactNormal = FVector::ZeroVector;
    FVector ImpactSite = FVector::ZeroVector;

private:
    struct FMotion
    {
        FVector Center, Velocity, Spin;
        FVector At(FVector P) const { return Velocity+(Spin^(P-Center)); }
    };
    TOptional<FMotion> Approach;

    UFUNCTION()
    void RecordImpact(UPrimitiveComponent* HitComponent, AActor* OtherActor,
                      UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
};
