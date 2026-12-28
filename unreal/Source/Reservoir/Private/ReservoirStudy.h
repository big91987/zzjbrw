#pragma once

#include "CoreMinimal.h"
#include "Engine/TextureRenderTarget2D.h"
#include "UObject/StrongObjectPtr.h"

class USceneCaptureComponent2D;
struct FReservoirRun;

// Constructed by -RWBenchmark or -RWVerifyShots. Directly operates the same pawn and
// components as play, without injecting input, creating foreground windows or moving the pointer.
struct FReservoirStudy
{
    FString Mode, Directory;
    int32 View = 0, Frame = 0;
    FRotator Center = FRotator::ZeroRotator;
    double Last = 0.;
    TArray<double> Times;
    FString CSV = TEXT("series,frame,ms\n");
    USceneCaptureComponent2D* VerifyCapture = nullptr;
    TStrongObjectPtr<UTextureRenderTarget2D> VerifyRT;

    bool Start(FReservoirRun& Run);
    void Tick(FReservoirRun& Run);
    void TickVerifyShots(FReservoirRun& Run);
    bool CaptureVerifyPng(FReservoirRun& Run, const FString& BaseName);
};
