#include "ReservoirStudy.h"

#include <cstdio>
#include "Camera/CameraComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "ImageUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "RenderingThread.h"
#include "ReservoirRun.h"
#include "TextureResource.h"
#include "UnrealClient.h"

namespace
{
bool SetProfileValue(const TCHAR* Name, int32 Value)
{
    auto* Setting = IConsoleManager::Get().FindConsoleVariable(Name);
    if (!Setting) return false;
    Setting->Set(Value, ECVF_SetByCode);
    return Setting->GetInt() == Value;
}

bool HasImage(const FString& Folder, const FString& Name)
{
    const FString Path = Folder / (Name + TEXT(".png"));
    FILE* Fp = std::fopen(TCHAR_TO_UTF8(*Path), "rb");
    if (!Fp) return false;
    std::fseek(Fp, 0, SEEK_END);
    const long Sz = std::ftell(Fp);
    std::fclose(Fp);
    return Sz > 8192;
}

bool WritePosixFile(const FString& Path, const void* Bytes, size_t Size)
{
    FILE* Fp = std::fopen(TCHAR_TO_UTF8(*Path), "wb");
    if (!Fp) return false;
    const size_t Written = Size > 0 ? std::fwrite(Bytes, 1, Size, Fp) : 0;
    const int Closed = std::fclose(Fp);
    return Written == Size && Closed == 0;
}

void Still(const FString& Folder, const FString& Name)
{
    FScreenshotRequest::RequestScreenshot(Folder / (Name + TEXT(".png")), false, false, false);
}
}

bool FReservoirStudy::Start(FReservoirRun& Run)
{
    auto InitOffscreenCapture = [&]()
    {
        UTextureRenderTarget2D* RT = NewObject<UTextureRenderTarget2D>(GetTransientPackage());
        RT->ClearColor = FLinearColor(0.f, 0.f, 0.f, 1.f);
        RT->bAutoGenerateMips = false;
        RT->InitCustomFormat(1600, 900, PF_B8G8R8A8, true);
        RT->UpdateResourceImmediate(true);
        VerifyRT.Reset(RT);

        VerifyCapture = Reservoir::Part<USceneCaptureComponent2D>(Run.Owner, Run.Owner.GetRootComponent());
        VerifyCapture->TextureTarget = RT;
        VerifyCapture->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
        VerifyCapture->bCaptureEveryFrame = false;
        VerifyCapture->bCaptureOnMovement = false;
        VerifyCapture->bAlwaysPersistRenderingState = true;
        VerifyCapture->PostProcessBlendWeight = 1.0f;
        VerifyCapture->bHiddenInGame = false;
        VerifyCapture->SetVisibility(true);
        VerifyCapture->RegisterComponent();

        // Must configure ShowFlags AFTER RegisterComponent() because OnRegister() calls UpdateShowFlags()!
        VerifyCapture->ShowFlags.SetAtmosphere(true);
        VerifyCapture->ShowFlags.SetCloud(true);
        VerifyCapture->ShowFlags.SetVolumetricFog(true);
        VerifyCapture->ShowFlags.SetFog(true);
        VerifyCapture->ShowFlags.SetBloom(true);
        VerifyCapture->ShowFlags.SetEyeAdaptation(true);
        VerifyCapture->ShowFlags.SetToneCurve(true);
        VerifyCapture->ShowFlags.SetTonemapper(true);
        VerifyCapture->ShowFlags.SetGlobalIllumination(true);
        VerifyCapture->ShowFlags.SetLumenGlobalIllumination(true);
        VerifyCapture->ShowFlags.SetLumenReflections(true);
        VerifyCapture->ShowFlags.SetDynamicShadows(true);
        VerifyCapture->ShowFlags.SetNaniteMeshes(true);
        VerifyCapture->ShowFlags.SetTranslucency(true);
        VerifyCapture->ShowFlags.SetSeparateTranslucency(true);
        VerifyCapture->ShowFlags.SetDecals(true);
    };

    if (Mode == TEXT("verify_shots"))
    {
        if (Directory.IsEmpty() || FPaths::IsRelative(Directory) || !GDynamicRHI ||
            !FString(GDynamicRHI->GetName()).Contains(TEXT("Metal"))) return false;
        IFileManager::Get().MakeDirectory(*Directory, true);
        SetProfileValue(TEXT("r.VSync"), 0);
        SetProfileValue(TEXT("t.MaxFPS"), 0);
        SetProfileValue(TEXT("t.IdleWhenNotForeground"), 0);
        SetProfileValue(TEXT("r.DynamicRes.OperationMode"), 0);
        SetProfileValue(TEXT("r.ScreenPercentage"), 100);
        Run.bHideHUD = true;
        InitOffscreenCapture();

        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_VERIFY_START dir=%s rhi=%s"), *Directory, GDynamicRHI->GetName());
        return true;
    }

    const bool bLumen = Mode == TEXT("lumen");
    if ((!bLumen && Mode != TEXT("screen")) ||
        !FParse::Value(FCommandLine::Get(), TEXT("RWStudyDir="), Directory) ||
        Directory.IsEmpty() || FPaths::IsRelative(Directory) || !GDynamicRHI ||
        !FString(GDynamicRHI->GetName()).Contains(TEXT("Metal"))) return false;
    if (!SetProfileValue(TEXT("r.VSync"),0) || !SetProfileValue(TEXT("t.MaxFPS"),0) ||
        !SetProfileValue(TEXT("t.IdleWhenNotForeground"),0) ||
        !SetProfileValue(TEXT("r.DynamicRes.OperationMode"),0) || !SetProfileValue(TEXT("r.ScreenPercentage"),100) ||
        !SetProfileValue(TEXT("r.DynamicGlobalIlluminationMethod"),bLumen ? 1 : 2) ||
        !SetProfileValue(TEXT("r.ReflectionMethod"),bLumen ? 1 : 2)) return false;
    if (bLumen && (!SetProfileValue(TEXT("r.Lumen.DiffuseIndirect.Allow"),1) ||
                   !SetProfileValue(TEXT("r.Lumen.Reflections.Allow"),1))) return false;
    Run.bHideHUD = true;
    Times.Reserve(150);
    InitOffscreenCapture();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_PROFILE %s rhi=%s scale=100 vsync=0"),
        *Mode, GDynamicRHI->GetName());
    return true;
}

bool FReservoirStudy::CaptureVerifyPng(FReservoirRun& Run, const FString& BaseName)
{
    if (!VerifyCapture || !VerifyRT.IsValid())
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CAP_DIAG %s missing capture component or RT"), *BaseName);
        return false;
    }
    VerifyCapture->SetWorldLocationAndRotation(Run.Camera.GetComponentLocation(), Run.Camera.GetComponentRotation());
    VerifyCapture->FOVAngle = Run.Camera.FieldOfView;
    VerifyCapture->PostProcessSettings = Run.Camera.PostProcessSettings;
    VerifyCapture->CaptureScene();
    FlushRenderingCommands();

    FTextureRenderTargetResource* Res = VerifyRT->GameThread_GetRenderTargetResource();
    if (!Res)
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CAP_DIAG %s null RT resource"), *BaseName);
        return false;
    }
    TArray<FColor> Pixels;
    FReadSurfaceDataFlags Flags(RCM_UNorm);
    Flags.SetLinearToGamma(false);
    if (!Res->ReadPixels(Pixels, Flags) || Pixels.Num() != 1600 * 900)
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CAP_DIAG %s ReadPixels failed n=%d"), *BaseName, Pixels.Num());
        return false;
    }
    int64 LumaSum = 0;
    for (FColor& C : Pixels)
    {
        C.A = 255;
        LumaSum += int64(C.R) + int64(C.G) + int64(C.B);
    }

    TArray64<uint8> PngData;
    FImageUtils::PNGCompressImageArray(1600, 900, TArrayView64<const FColor>(Pixels.GetData(), Pixels.Num()), PngData);
    if (PngData.Num() < 8192)
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CAP_DIAG %s small PNG bytes=%lld lumaSum=%lld"),
            *BaseName, static_cast<long long>(PngData.Num()), static_cast<long long>(LumaSum));
        return false;
    }

    const FString OutFile = Directory / (BaseName + TEXT(".png"));
    if (!WritePosixFile(OutFile, PngData.GetData(), size_t(PngData.Num())))
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CAP_DIAG %s WritePosixFile failed %s"), *BaseName, *OutFile);
        return false;
    }
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SHOT %s bytes=%lld"), *OutFile, static_cast<long long>(PngData.Num()));
    return true;
}

void FReservoirStudy::TickVerifyShots(FReservoirRun& Run)
{
    constexpr float FixedDt = 1.f / 60.f;
    auto GroundWorld = [&](double Gx, double Gz, double LiftM = 0.0) {
        return Reservoir::At({Gx, Gz}, Run.Map.height({Gx, Gz}) + LiftM);
    };
    auto SetCamLookAt = [&](const FVector& Eye, const FVector& Target, double VertFovDeg = 52.0) {
        Run.Camera.SetWorldLocationAndRotation(Eye, (Target - Eye).Rotation());
        Reservoir::Lens(Run.Camera, VertFovDeg);
    };
    auto WarmCapture = [&]() {
        if (VerifyCapture)
        {
            VerifyCapture->SetWorldLocationAndRotation(Run.Camera.GetComponentLocation(), Run.Camera.GetComponentRotation());
            VerifyCapture->FOVAngle = Run.Camera.FieldOfView;
            VerifyCapture->PostProcessSettings = Run.Camera.PostProcessSettings;
            VerifyCapture->CaptureScene();
        }
    };

    // Advance combat VFX & projectiles smoothly every frame.
    const bool bHoldLaser = (Frame >= 245 && Frame <= 282);
    if (bHoldLaser) Run.Arsenal.WeaponIndex = 3;
    Run.Arsenal.Tick(Run, FixedDt, bHoldLaser, false);
    Run.PlaceTank();

    // 1. Frame 0..45: Golden Hour Sunset Water Optics & Planar Reflection Vista (01_water_sunset.png).
    if (Frame == 0)
    {
        Run.ApplyWeather(0);
        SetCamLookAt(Reservoir::At({-126.0, -24.0}, Run.Map.water + 3.6),
                     Reservoir::At({-62.0, -118.0}, Run.Map.water + 2.2), 50.0);
    }
    if (Frame >= 30 && Frame <= 45) WarmCapture();
    if (Frame == 45 && !CaptureVerifyPng(Run, TEXT("01_water_sunset")))
    {
        Run.Fail(TEXT("Failed capture 01_water_sunset"));
        return;
    }

    // 2. Frame 46..85: Sunny Afternoon Clear Alpine Water Shallows, Caustics & Shoreline Cliffs (02_water_noon.png).
    if (Frame == 46)
    {
        Run.ApplyWeather(1);
        SetCamLookAt(Reservoir::At({-134.0, -19.0}, Run.Map.water + 3.4),
                     Reservoir::At({-84.0, -82.0}, Run.Map.water + 0.5), 50.0);
    }
    if (Frame >= 70 && Frame <= 85) WarmCapture();
    if (Frame == 85 && !CaptureVerifyPng(Run, TEXT("02_water_noon")))
    {
        Run.Fail(TEXT("Failed capture 02_water_noon"));
        return;
    }

    // 3. Frame 86..106: Metal Max 1 220mm Gaia Cannon Muzzle Starburst, Brass Case & 3D Shell in Flight (03_cannon_flight.png).
    if (Frame == 86)
    {
        const FVector Zone1Target = GroundWorld(-132.2, 0.8, 1.1);
        const FVector TankPos = Reservoir::At(Run.Motion.hull, Run.Motion.floor + 2.2);
        const FVector AimDir = (Zone1Target - TankPos).GetSafeNormal();
        Run.Motion.turret = std::atan2(AimDir.Y, -AimDir.X);
        Run.PitchGun = 0.015;
        Run.PlaceTank();
        // Side-quarter tactical camera framing gun muzzle, turret breech brass ejection & downrange Zone 1!
        const FVector Muzzle = TankPos + AimDir * 280.f;
        const FVector CamEye = TankPos - AimDir * 520.f + FVector::CrossProduct(FVector::UpVector, AimDir).GetSafeNormal() * 360.f + FVector(0., 0., 165.);
        SetCamLookAt(CamEye, Muzzle + AimDir * 550.f, 48.0);
    }
    if (Frame >= 92 && Frame <= 106) WarmCapture();
    if (Frame == 103)
    {
        const FVector Zone1Target = GroundWorld(-132.0, 1.4, 0.9);
        Run.Arsenal.FireAtPoint(Run, 0, Zone1Target, false);
    }
    if (Frame == 106 && !CaptureVerifyPng(Run, TEXT("03_cannon_flight")))
    {
        Run.Fail(TEXT("Failed capture 03_cannon_flight"));
        return;
    }

    // 4. Frame 107..128: Volumetric Raymarched Fireball + Ember Streaks on Zone 1 Impact (04_cannon_explosion.png)
    //    and Frame 158: Rising Charcoal Dieselpunk Mushroom Smoke Cloud & Charred Crater (05_cannon_smoke_cloud.png).
    if (Frame == 112)
    {
        const FVector Zone1Target = GroundWorld(-132.0, 1.4, 1.8);
        SetCamLookAt(GroundWorld(-143.5, 11.0, 4.0), Zone1Target, 48.0);
    }
    if (Frame >= 115 && Frame <= 126) WarmCapture();
    if (Frame == 126 && !CaptureVerifyPng(Run, TEXT("04_cannon_explosion")))
    {
        Run.Fail(TEXT("Failed capture 04_cannon_explosion"));
        return;
    }
    if (Frame >= 148 && Frame <= 158) WarmCapture();
    if (Frame == 158 && !CaptureVerifyPng(Run, TEXT("05_cannon_smoke_cloud")))
    {
        Run.Fail(TEXT("Failed capture 05_cannon_smoke_cloud"));
        return;
    }

    // 5. Frame 160..226: Classic Metal Max S-E ATM 6-Tube Parabolic Missile Salvo & Smoke Contrails (06_missile_salvo.png).
    if (Frame == 160)
    {
        const FVector Zone4Target = GroundWorld(-104.5, -13.5, 0.6);
        SetCamLookAt(GroundWorld(-142.0, 9.5, 5.2), Zone4Target + FVector(0., 0., 520.), 54.0);
        Run.Arsenal.FireAtPoint(Run, 4, Zone4Target, false);
    }
    if (Frame >= 198 && Frame <= 212) WarmCapture();
    if (Frame == 212 && !CaptureVerifyPng(Run, TEXT("06_missile_salvo")))
    {
        Run.Fail(TEXT("Failed capture 06_missile_salvo"));
        return;
    }

    // 6. Frame 244..276: S-E Thor Thunder Lightning + S-E Noah High-Energy Laser on Lakeshore Fortress (07_laser_thunder.png).
    if (Frame == 244)
    {
        const FVector Zone3Target = GroundWorld(-123.0, -14.5, 0.9);
        const FVector TankPos = Reservoir::At(Run.Motion.hull, Run.Motion.floor + 2.4);
        const FVector AimDir = (Zone3Target - TankPos).GetSafeNormal();
        Run.Motion.turret = std::atan2(AimDir.Y, -AimDir.X);
        Run.PitchGun = std::asin(FMath::Clamp(AimDir.Z, -0.35, 0.35));
        Run.PlaceTank();
        SetCamLookAt(TankPos - AimDir * 680.f + FVector(280., 220., 260.), (TankPos + Zone3Target) * 0.5f, 52.0);
    }
    if (Frame >= 262 && Frame <= 276) WarmCapture();
    if (Frame == 272)
    {
        const FVector Zone3Target = GroundWorld(-122.5, -15.0, 0.8);
        Run.Arsenal.FireAtPoint(Run, 2, Zone3Target, false);
        Run.Arsenal.WeaponIndex = 3;
    }
    if (Frame == 275 && !CaptureVerifyPng(Run, TEXT("07_laser_thunder")))
    {
        Run.Fail(TEXT("Failed capture 07_laser_thunder"));
        return;
    }

    // 7. Frame 284..315: Plan 3 High-Poly Photoscanned Cliffs, Fort Bunker, Compressor, Barriers & Fallen Trunks (08_plan3_ridge_assets.png).
    if (Frame == 284)
    {
        Run.ApplyWeather(0);
        const FVector Zone2Center = GroundWorld(-114.5, -6.5, 1.4);
        SetCamLookAt(GroundWorld(-126.5, 4.2, 3.3), Zone2Center, 48.0);
    }
    if (Frame >= 302 && Frame <= 315) WarmCapture();
    if (Frame == 315)
    {
        if (!CaptureVerifyPng(Run, TEXT("08_plan3_ridge_assets")))
        {
            Run.Fail(TEXT("Failed capture 08_plan3_ridge_assets"));
            return;
        }
        Run.bReady = false;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_VERIFY_COMPLETE shots=8 1600x900"));
        FPlatformMisc::RequestExitWithStatus(false, 0, TEXT("Reservoir verify shots complete"));
        return;
    }

    ++Frame;
}

void FReservoirStudy::Tick(FReservoirRun& Run)
{
    if (Mode == TEXT("verify_shots"))
    {
        TickVerifyShots(Run);
        return;
    }

    const double Now = FPlatformTime::Seconds();
    const auto* Client = Run.Owner.GetWorld()->GetGameViewport();
    if (!Client || !Client->Viewport || Client->Viewport->GetSizeXY() != FIntPoint(1600,900))
    {
        Run.Fail(TEXT("Requested benchmark viewport is not 1600x900."));
        return;
    }

    if (View == 2)
    {
        if (Frame == 0)
        {
            if (!Run.Motion.changeSeat(Run.Map)) { Run.Fail(TEXT("Cannot dismount.")); return; }
            Run.Motion.facing = -1.88;
            const auto Here = Run.Motion.walker;
            const auto Forward = ridge::forward(Run.Motion.facing);
            const auto Side = ridge::right(Run.Motion.facing);
            const double Ground = Run.Map.height(Here);
            const FVector Eye = Reservoir::At(Here+Forward*1.72+Side*.50, Ground+1.64);
            const FVector Focus = Reservoir::At(Here+Forward*.095, Ground+1.49);
            Run.Camera.SetWorldLocationAndRotation(Eye,(Focus-Eye).Rotation());
            Reservoir::Lens(Run.Camera, 34.);
        }
        Run.Hunter.Pose(Run.Motion, Run.Map, 1./60.);
        if (Frame >= 55 && Frame <= 65 && VerifyCapture)
        {
            VerifyCapture->SetWorldLocationAndRotation(Run.Camera.GetComponentLocation(), Run.Camera.GetComponentRotation());
            VerifyCapture->FOVAngle = Run.Camera.FieldOfView;
            VerifyCapture->PostProcessSettings = Run.Camera.PostProcessSettings;
            VerifyCapture->CaptureScene();
        }
        if (Frame == 65 && !CaptureVerifyPng(Run, TEXT("hunter"))) Still(Directory,TEXT("hunter"));
        if (Frame == 98)
        {
            if (!HasImage(Directory,TEXT("hunter")) || !Run.Motion.changeSeat(Run.Map))
            {
                Run.Fail(TEXT("Failed hunter capture or reboarding."));
                return;
            }
            for (int32 I = 0; I < 240; ++I) Run.Motion.advance(Run.Map, {1.,0.}, 1./60.);
            Run.PlaceTank();
            const auto CsvUtf8 = StringCast<UTF8CHAR>(*CSV);
            if (FMath::Abs(Run.Motion.speed-Run.Scout.cruise) > .02 ||
                !WritePosixFile(Directory / TEXT("frames.csv"), CsvUtf8.Get(), size_t(CsvUtf8.Length())))
            {
                Run.Fail(TEXT("Failed cruise check or CSV write."));
                return;
            }
            Run.bReady = false;
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_COMPLETE %s frames=600 1600x900"), *Mode);
            FPlatformMisc::RequestExitWithStatus(false, 0, TEXT("Reservoir study complete"));
        }
        ++Frame;
        return;
    }

    constexpr int32 Warm = 90, Samples = 150, Pause = 24;
    constexpr int32 BeginPan = Warm + Samples + Pause;
    if (Frame == 0)
    {
        const auto& Position = Run.Scene->GetObjectField(View == 0 ? TEXT("scout") : TEXT("shore"));
        Run.Camera.SetWorldTransform(Reservoir::Transform(Reservoir::ReadMatrix(Position,TEXT("camera"))));
        Reservoir::Lens(Run.Camera,Position->GetNumberField(TEXT("fov")));
        Center = Run.Camera.GetComponentRotation();
        const FVector Eye = Run.Camera.GetComponentLocation();
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_VIEW %s %.4f %.4f %.4f %.5f %.5f %.5f"),
            View == 0 ? TEXT("ridge") : TEXT("shore"), Eye.X, Eye.Y, Eye.Z, Center.Yaw, Center.Pitch,
            double(Run.Camera.FieldOfView));
    }

    if (Frame == Warm || Frame == BeginPan)
    {
        Last = Now;
        Times.Reset();
    }
    const bool bSweep = Frame >= BeginPan;
    const int32 Sample = Frame - (bSweep ? BeginPan : Warm);
    if (Sample > 0 && Sample <= Samples)
    {
        Times.Add((Now-Last)*1000.);
        Last = Now;
    }
    if (bSweep && Sample < Samples)
    {
        const double Phase = 2.*UE_DOUBLE_PI*double(Sample+1)/Samples;
        FRotator Pan = Center;
        Pan.Yaw -= FMath::RadiansToDegrees(.215*FMath::Sin(Phase));
        Pan.Pitch -= FMath::RadiansToDegrees(.029*FMath::Sin(2.*Phase));
        Run.Camera.SetWorldRotation(Pan);
    }
    if (Sample == Samples)
    {
        const FString Name = View == 0 ? TEXT("ridge") : TEXT("shore");
        const FString Series = Name + (bSweep ? TEXT("_pan") : TEXT("_still"));
        if (Times.Num() != Samples) { Run.Fail(TEXT("Incomplete frame series.")); return; }
        for (int32 I=0; I<Samples; ++I)
            CSV += FString::Printf(TEXT("%s,%d,%.6f\n"), *Series, I+1, Times[I]);
        if (!bSweep)
        {
            if (VerifyCapture)
            {
                for (int32 W = 0; W < 4; ++W)
                {
                    VerifyCapture->SetWorldLocationAndRotation(Run.Camera.GetComponentLocation(), Run.Camera.GetComponentRotation());
                    VerifyCapture->FOVAngle = Run.Camera.FieldOfView;
                    VerifyCapture->PostProcessSettings = Run.Camera.PostProcessSettings;
                    VerifyCapture->CaptureScene();
                }
            }
            if (!CaptureVerifyPng(Run, Name)) Still(Directory,Name);
        }
        else
        {
            if (!HasImage(Directory,Name)) { Run.Fail(TEXT("Camera capture missing.")); return; }
            ++View;
            Frame = 0;
            return;
        }
    }
    ++Frame;
}
