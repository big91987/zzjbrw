#pragma once

#include "CoreMinimal.h"

struct FReservoirRun;
class UMeshComponent;
class UReservoirShard;

// Constructed by -RWBenchmark or -RWVerifyShots. Directly operates the same pawn and
// components as play, without injecting input, creating foreground windows or moving the pointer.
struct FReservoirStudy
{
    FString Mode, Directory;
    FIntPoint CaptureSize{1600, 900};
    int32 View = 0, Frame = 0;
    FRotator Center = FRotator::ZeroRotator;
    double Last = 0.;
    double DropTime = 0., Low = 1.e9, High = -1.e9;
    FVector BoxStart = FVector::ZeroVector;
    double StandingKg = 0.;
    TMap<TWeakObjectPtr<UMeshComponent>,FVector> SleepingStones;
    bool bEntryShot = false, bFloatingShot = false;
    TArray<double> Times;
    FString CSV = TEXT("series,frame,ms\n");
    TArray<FString> Shots;
    bool CheckCutSurface(UReservoirShard& Part) const;

    bool IsReference() const { return Mode == TEXT("lumen") || Mode == TEXT("screen"); }
    bool Start(FReservoirRun& Run);
    void Tick(FReservoirRun& Run);
    void TickVerifyShots(FReservoirRun& Run);
    int32 Captured = 0;
    void TickFilm(FReservoirRun& Run);
    void TickAction(FReservoirRun& Run);
};
