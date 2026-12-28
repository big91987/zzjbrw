#pragma once

#include "CoreMinimal.h"

struct FReservoirRun;

// Constructed by -RWBenchmark or -RWVerifyShots. Directly operates the same pawn and
// components as play, without injecting input, creating foreground windows or moving the pointer.
struct FReservoirStudy
{
    FString Mode, Directory;
    int32 View = 0, Frame = 0;
    FRotator Center = FRotator::ZeroRotator;
    double Last = 0.;
    double DropTime = 0., Low = 1.e9, High = -1.e9;
    FVector BoxStart = FVector::ZeroVector;
    bool bEntryShot = false, bFloatingShot = false;
    TArray<double> Times;
    FString CSV = TEXT("series,frame,ms\n");
    TArray<FString> Shots;

    bool IsReference() const { return Mode == TEXT("lumen") || Mode == TEXT("screen"); }
    bool Start(FReservoirRun& Run);
    void Tick(FReservoirRun& Run);
    void TickVerifyShots(FReservoirRun& Run);
    void TickFilm(FReservoirRun& Run);
};
