#include "ReservoirStudy.h"

#include <cstdio>
#include "Camera/CameraComponent.h"
#include "Components/HeterogeneousVolumeComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "DeviceProfiles/DeviceProfile.h"
#include "DeviceProfiles/DeviceProfileManager.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ReservoirRun.h"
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

FDestructibleProp* FindBody(FReservoirRun& Run, UStaticMesh* Model)
{
    return Run.Arsenal.Props.FindByPredicate([&](const FDestructibleProp& P) {
        return IsValid(P.Mesh) && P.Mesh->GetStaticMesh() == Model;
    });
}

void Drop(FDestructibleProp& P, const FVector& Surface, double Lateral)
{
    P.Mesh->SetWorldLocationAndRotation(Surface + FVector(0., Lateral, 162.),
        FRotator(0., -17., 3.), false, nullptr, ETeleportType::TeleportPhysics);
    P.Mesh->SetSimulatePhysics(true);
    P.Mesh->SetPhysicsLinearVelocity(FVector(62., 5., 0.));
    P.bSimulating = true;
}

void Still(const FString& Folder, const FString& Name)
{
    FScreenshotRequest::RequestScreenshot(Folder / (Name + TEXT(".png")), false, false, false);
}
}

bool FReservoirStudy::Start(FReservoirRun& Run)
{
    const bool bVerify = Mode == TEXT("verify_shots");
    if (!bVerify && !IsReference() && Mode != TEXT("play") && Mode != TEXT("film")) return false;
    if (!bVerify && !FParse::Value(FCommandLine::Get(), TEXT("RWStudyDir="), Directory)) return false;
    if (Directory.IsEmpty() || FPaths::IsRelative(Directory) || !GDynamicRHI ||
        !FString(GDynamicRHI->GetName()).Contains(TEXT("Metal"))) return false;
    IFileManager::Get().MakeDirectory(*Directory, true);
    if (!SetProfileValue(TEXT("r.VSync"), 0) || !SetProfileValue(TEXT("t.MaxFPS"), 0) ||
        !SetProfileValue(TEXT("t.IdleWhenNotForeground"), 0) ||
        !SetProfileValue(TEXT("r.DynamicRes.OperationMode"), 0)) return false;

    if (IsReference())
    {
        const bool bLumen = Mode == TEXT("lumen");
        if (!SetProfileValue(TEXT("r.ScreenPercentage"), 100) ||
            !SetProfileValue(TEXT("r.DynamicGlobalIlluminationMethod"), bLumen ? 1 : 2) ||
            !SetProfileValue(TEXT("r.ReflectionMethod"), bLumen ? 1 : 2)) return false;
        if (bLumen && (!SetProfileValue(TEXT("r.Lumen.DiffuseIndirect.Allow"), 1) ||
                       !SetProfileValue(TEXT("r.Lumen.Reflections.Allow"), 1))) return false;
    }
    Run.bHideHUD = true;
    if (Mode == TEXT("film"))
    {
        Frame = -45;
        Center = Run.Camera.GetComponentRotation();
        return true;
    }
    if (bVerify)
    {
        Frame = -90;
        // Verify the actual cooked collision and the transient height field binding.
        UTexture* Field = nullptr;
        UMaterialInterface* Soil = Run.Terrain ? Run.Terrain->GetMaterial(0) : nullptr;
        const bool bWet = Soil && Soil->GetTextureParameterValue(
            FMaterialParameterInfo(TEXT("SurfaceField")), Field) && Field && Field == Run.SurfaceField;
        double MinCm = 0., MaxCm = 0.;
        for (int32 I = 0; I < 96; ++I)
        {
            const ridge::Point Site{Run.Scout.start.x + I*.037, Run.Scout.start.z + .12};
            const double Relief = (Run.GroundContact(Site) - Run.Map.height(Site))*100.;
            MinCm = FMath::Min(MinCm, Relief);
            MaxCm = FMath::Max(MaxCm, Relief);
        }
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SURFACE soil=%d materials=%d min_cm=%.4f max_cm=%.4f"),
            bWet, Run.ShoreMaterials.Num(), MinCm, MaxCm);
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_VERIFY_START dir=%s rhi=%s"), *Directory, GDynamicRHI->GetName());
        return true;
    }

    Times.Reserve(150);
    const auto* Scale = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
    if (!Scale) return false;
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_PROFILE %s rhi=%s scale=%d vsync=0"),
        *Mode, GDynamicRHI->GetName(), Scale->GetInt());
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
    // Read the actual viewport. A second scene capture has separate exposure,
    // reflections and history, so it cannot verify a turn in the player's view.
    auto Shot = [&](const TCHAR* Name) {
        Shots.Emplace(Name);
        Still(Directory, Name);
    };
    if (Frame == -10) Shot(TEXT("opening"));

    // Advance combat VFX & projectiles smoothly every frame.
    const bool bHoldLaser = (Frame >= 245 && Frame <= 282);
    if (bHoldLaser) Run.Arsenal.WeaponIndex = 3;
    Run.Arsenal.Tick(Run, FixedDt, bHoldLaser, false);
    Run.PlaceTank();

    // 1. Frame 0..45: Sunset shoreline (01_water_sunset.png).
    if (Frame == 0)
    {
        Run.ApplyWeather(0);
        SetCamLookAt(Reservoir::At({-126.0, -24.0}, Run.Map.water + 3.6),
                     Reservoir::At({-62.0, -118.0}, Run.Map.water + 2.2), 50.0);
    }
    if (Frame == 45) Shot(TEXT("01_water_sunset"));

    // 2. Midday shoreline and submerged rocks.
    if (Frame == 46)
    {
        Run.ApplyWeather(1);
        SetCamLookAt(Reservoir::At({-134.0, -19.0}, Run.Map.water + 3.4),
                     Reservoir::At({-84.0, -82.0}, Run.Map.water + 0.5), 50.0);
    }
    if (Frame == 85) Shot(TEXT("02_water_noon"));

    // Record a shell in flight before turning to follow the impact.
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
    if (Frame == 103)
    {
        const FVector Zone1Target = GroundWorld(-132.0, 1.4, 0.9);
        Run.Arsenal.FireAtPoint(Run, 0, Zone1Target, false);
    }
    if (Frame == 106) Shot(TEXT("03_cannon_flight"));

    // Observe ignition and expansion from the same camera.
    if (Frame == 112)
    {
        const FVector Zone1Target = GroundWorld(-132.0, 1.4, 1.8);
        SetCamLookAt(GroundWorld(-143.5, 11.0, 4.0), Zone1Target, 48.0);
    }
    if (Frame == 115 || Frame == 126 || Frame == 158)
    {
        int32 Count = 0, Sources = 0;
        double Intensity = 0.;
        for (const auto& Cloud : Run.Arsenal.Clouds)
        {
            if (Cloud.Gas.empty() || !Cloud.Volume->IsVisible()) continue;
            ++Count;
            if (Cloud.Heat->IsVisible())
            {
                ++Sources;
                Intensity += Cloud.Heat->Intensity;
            }
        }
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_PLUME frame=%d volumes=%d hot=%d cd=%.2f"),
            Frame, Count, Sources, Intensity);
    }
    if (Frame == 115) Shot(TEXT("ignition"));
    if (Frame == 126) Shot(TEXT("04_cannon_explosion"));
    // Look past the blast wall to follow the advected smoke.
    if (Frame == 129)
        SetCamLookAt(GroundWorld(-123., 12., 3.4), GroundWorld(-132., 1.4, 2.25), 48.);
    if (Frame == 158) Shot(TEXT("05_cannon_smoke_cloud"));

    // Missile salvo and exhaust.
    if (Frame == 160)
    {
        const FVector Zone4Target = GroundWorld(-104.5, -13.5, 0.6);
        SetCamLookAt(GroundWorld(-142.0, 9.5, 5.2), Zone4Target + FVector(0., 0., 520.), 54.0);
        Run.Arsenal.FireAtPoint(Run, 4, Zone4Target, false);
    }
    if (Frame == 212) Shot(TEXT("06_missile_salvo"));

    // Sustained beam and arc against the lakeside fort.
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
    if (Frame == 272)
    {
        const FVector Zone3Target = GroundWorld(-122.5, -15.0, 0.8);
        Run.Arsenal.FireAtPoint(Run, 2, Zone3Target, false);
        Run.Arsenal.WeaponIndex = 3;
    }
    if (Frame == 275 || Frame == 284)
    {
        const bool bLit = Run.Arsenal.Beam && Run.Arsenal.LaserCore && Run.Arsenal.LaserCore->IsVisible();
        if (bLit != bHoldLaser) { Run.Fail(TEXT("Air scattering did not track trigger")); return; }
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_BEAM frame=%d active=%d"), Frame, int32(bLit));
        if (bLit) Shot(TEXT("07_laser_thunder"));
    }

    // 7. Frame 284..315: Plan 3 High-Poly Photoscanned Cliffs, Fort Bunker, Compressor, Barriers & Fallen Trunks (08_plan3_ridge_assets.png).
    if (Frame == 284)
    {
        Run.ApplyWeather(0);
        const FVector Zone2Center = GroundWorld(-114.5, -6.5, 1.4);
        SetCamLookAt(GroundWorld(-126.5, 4.2, 3.3), Zone2Center, 48.0);
    }
    if (Frame == 315) Shot(TEXT("08_plan3_ridge_assets"));

    if (Frame == 320)
    {
        Run.Reset();
        Center = Run.Camera.GetComponentRotation();
        Center.Pitch -= 7.;
    }
    if (Frame >= 320 && Frame <= 390)
    {
        FRotator Turn = Center;
        Turn.Yaw += 112. * FMath::Clamp((390. - Frame) / 16., 0., 1.);
        Run.Camera.SetWorldRotation(Turn);
    }
    if (Frame == 390) Shot(TEXT("turn_entry"));
    if (Frame == 426) Shot(TEXT("turn_settled"));
    if (Frame == 432)
    {
        Run.ApplyWeather(1);
        SetCamLookAt(Reservoir::At({-121., -27.}, Run.Map.water + 2.75),
                     Reservoir::At({-117., -33.}, Run.Map.water - 0.3), 51.);
    }
    if (Frame == 468) Shot(TEXT("wind"));
    if (Frame == 497) Shot(TEXT("shallows"));

    const FVector Surface = Reservoir::At({-112., -55.}, Run.Map.water);
    if (Frame == 500)
        SetCamLookAt(Reservoir::At({-118., -45.}, Run.Map.water + 5.2), Surface, 48.);
    if (Frame == 545) Shot(TEXT("basin"));
    if (Frame == 547) Run.Arsenal.FireAtPoint(Run, 2, Surface, true);
    if (Frame == 561) Shot(TEXT("spray"));
    if (Frame == 590) Shot(TEXT("impact"));
    if (Frame == 655)
    {
        Run.Reset();
        Run.ApplyWeather(2);
    }
    if (Frame == 730) Shot(TEXT("mist"));
    if (Frame == 734) Run.ApplyWeather(1);
    if (Frame == 810) Shot(TEXT("ridge_noon"));
    if (Frame == 815)
        SetCamLookAt(GroundWorld(-124., 18., 1.3), GroundWorld(-127., 9., .5), 50.);
    if (Frame == 880) Shot(TEXT("verge"));
    if (Frame == 885)
    {
        Run.Reset();
        Run.ApplyWeather(0);
        Run.ApplyRayTracing(false);
    }
    if (Frame == 975) Shot(TEXT("software_return"));
    if (Frame == 980) Run.ApplyRayTracing(true);
    if (Frame == 1070) Shot(TEXT("hardware_request"));
    if (Frame == 1080)
    {
        Run.Reset();
        Run.ApplyWeather(1);
        SetCamLookAt(Reservoir::At({-114.8, -49.}, Run.Map.water + 2.4), Surface, 43.);
    }
    if (Frame >= 1140 && !bFloatingShot)
    {
        auto* Crate = FindBody(Run, Run.Arsenal.MeshCrateScan);
        auto* Concrete = FindBody(Run, Run.Arsenal.MeshBarrierScan);
        if (!Crate || !Concrete) { Run.Fail(TEXT("No bodies for water test")); return; }
        const double Now = Run.Owner.GetWorld()->GetTimeSeconds();
        if (Frame == 1140)
        {
            DropTime = Now;
            Drop(*Crate, Surface, -125.);
            Drop(*Concrete, Surface, 135.);
            BoxStart = Crate->Mesh->GetCenterOfMass();
            Shot(TEXT("release"));
        }
        const double Age = Now - DropTime;
        const FVector Box = Crate->Mesh->GetCenterOfMass();
        const double Depth = Surface.Z - Concrete->Mesh->GetCenterOfMass().Z;
        if (!bEntryShot && Age >= .79)
        {
            Shot(TEXT("entry"));
            bEntryShot = true;
        }
        if (Age > 3.)
        {
            Low = FMath::Min(Low, Box.Z);
            High = FMath::Max(High, Box.Z);
        }
        if (Age > 5.)
        {
            const double Drift = FVector::Dist2D(BoxStart, Box);
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_BUOYANCY seconds=%.3f box=%.3f concrete=%.3f ")
                TEXT("box_z_cm=%.2f sunk_cm=%.2f drift_cm=%.2f heave_cm=%.2f"),
                Age, Crate->Immersion, Concrete->Immersion, Box.Z-Surface.Z, Depth, Drift, High-Low);
            if (!Crate->Mesh->IsSimulatingPhysics() || !Concrete->Mesh->IsSimulatingPhysics() ||
                !(Crate->Immersion > .06 && Crate->Immersion < .94 && Concrete->Immersion > .96 &&
                  FMath::Abs(Box.Z-Surface.Z)<36. && Depth>110. && Depth<420. && Drift>10. && High-Low>.08))
            {
                Run.Fail(TEXT("Expected wood to float and concrete to sink in the lake"));
                return;
            }
            Shot(TEXT("floating"));
            bFloatingShot = true;
            Frame = 1600;
        }
    }
    // Close views of the same landscape, including the backlit canopy
    // and the junction of the falling sheet with the simulated surface.
    if (Frame == 1610)
        SetCamLookAt(GroundWorld(-141.6, 11.8, 2.15), GroundWorld(-148.,12.,4.3), 48.);
    if (Frame == 1670) Shot(TEXT("canopy"));
    if (Frame == 1672)
        SetCamLookAt(GroundWorld(-121.8, 21., .72), GroundWorld(-119.1,18.4,.25), 45.);
    if (Frame == 1732) Shot(TEXT("meadow"));
    if (Frame == 1734)
        SetCamLookAt(Reservoir::At({-106.,-110.},Run.Map.water+2.1),
                     Reservoir::At({-99.81,-119.2},Run.Map.water+1.4), 42.);
    if (Frame == 1794)
    {
        auto Bound = [](UMaterialInterface* Material, FName Name, UTexture2D* Texture)
        {
            UTexture* Actual = nullptr;
            return Material && Texture && Texture->GetResource() &&
                Material->GetTextureParameterValue(FMaterialParameterInfo(Name), Actual) && Texture == Actual;
        };
        const auto* Lod = UDeviceProfileManager::Get().GetActiveProfile()->GetTextureLODSettings();
        const bool bAnisotropic = Lod->GetSamplerFilter(Run.Chop) == ETextureSamplerFilter::AnisotropicLinear &&
            Lod->GetSamplerFilter(Run.Ripples) == ETextureSamplerFilter::AnisotropicLinear;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_WAVE_FILTER aniso_linear=%d"), bAnisotropic);
        const bool bWaves = Bound(Run.LakeMaterial, TEXT("Chop"), Run.Chop) &&
            Bound(Run.LakeMaterial, TEXT("PreviousChop"), Run.PreviousChop) &&
            Run.Chop != Run.PreviousChop && Bound(Run.LakeMaterial, TEXT("RippleField"), Run.Ripples);
        const bool bFlow = Bound(Run.GateMaterial, TEXT("SurfaceField"), Run.Outflow) &&
            Bound(Run.GateMaterial, TEXT("PreviousHeight"), Run.PreviousOutflow) &&
            Run.Outflow != Run.PreviousOutflow;
        if (Run.Water.spillway.field().empty())
        {
            Run.Fail(TEXT("Missing spillway field"));
            return;
        }
        const auto Jet = Run.Water.spillway.impact(ridge::Spillway::lanes/2);
        ridge::Lake::Sample Mix;
        const bool bWet = Run.Water.sample(Jet.x-.45, Jet.y, Mix);
        UE_LOG(LogTemp, Display,
            TEXT("RESERVOIR_WAVES fields=%d mips=%d,%d gate=%d wet=%d flow=%.4f current=%.4f foam=%.4f spray=%d"),
            bWaves, Run.Chop->GetNumMips(), Run.Ripples->GetNumMips(), bFlow, bWet,
            Run.Water.spillway.discharge(), Mix.currentX, Mix.foam, Run.Arsenal.Spray.Num());
        Shot(TEXT("spillway"));
    }
    if (bFloatingShot && Frame >= 1805)
    {
        Run.Reset();
        if (!Run.Arsenal.Clouds.IsEmpty() || !Run.Arsenal.Spray.IsEmpty())
        {
            Run.Fail(TEXT("Spray or plume volumes survived reset"));
            return;
        }
        if (Run.Arsenal.Props.ContainsByPredicate([](const FDestructibleProp& P) { return P.Immersion != 0.; }))
        {
            Run.Fail(TEXT("Immersion survived reset"));
            return;
        }
        for (const FString& Name : Shots)
        {
            if (!HasImage(Directory, Name))
            {
                Run.Fail(*FString::Printf(TEXT("Missing viewport capture %s"), *Name));
                return;
            }
        }
        Run.bReady = false;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_VERIFY_COMPLETE shots=%d 1600x900"), Shots.Num());
        FPlatformMisc::RequestExitWithStatus(false, 0, TEXT("Reservoir verify shots complete"));
        return;
    }

    ++Frame;
}

// Record the same viewport as play. Let exposure and temporal history settle
// after each camera cut, without moving the simulation back in time.
void FReservoirStudy::TickFilm(FReservoirRun& Run)
{
    if (View == 5)
    {
        if (!HasImage(Directory, TEXT("film_0599")))
        {
            if (++Frame >= 0) Run.Fail(TEXT("Missing final film frame"));
            return;
        }
        Run.bReady = false;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_COMPLETE film frames=600"));
        FPlatformMisc::RequestExitWithStatus(false, 0, TEXT("Reservoir film complete"));
        return;
    }
    constexpr int32 Duration = 120;
    const double T = FMath::SmoothStep(0., double(Duration - 1), double(Frame));
    auto Lake = [&](double X, double Z, double Height) {
        return Reservoir::At({X, Z}, Run.Map.water + Height);
    };
    auto Look = [&](const FVector& Eye, const FVector& Target, double Fov) {
        Run.Camera.SetWorldLocationAndRotation(Eye, (Target - Eye).Rotation());
        Reservoir::Lens(Run.Camera, Fov);
    };
    Run.Arsenal.Tick(Run, 1.f/30.f, false, false);
    Run.PlaceTank();
    switch (View)
    {
    case 0:
        Run.Camera.SetWorldRotation(Center + FRotator(1.3*T, 11.*T - 4., 0.));
        break;
    case 1:
        Look(Lake(-126. + 3.*T, -24. - 2.*T, 3.6 - 1.4*T), Lake(-62., -118., 2.2), 50.);
        break;
    case 2:
        if (Frame == -45) Run.ApplyWeather(1);
        Look(Lake(-121. + .35*T, -27. - .6*T, 2.75 - .95*T), Lake(-117., -33., -.3), 51.);
        break;
    case 3:
    {
        const FVector Surface = Lake(-112., -55., 0.);
        Look(Lake(-114.8, -49., 2.4), Surface, 43.);
        if (Frame == 12)
        {
            auto* Crate = FindBody(Run, Run.Arsenal.MeshCrateScan);
            auto* Concrete = FindBody(Run, Run.Arsenal.MeshBarrierScan);
            if (!Crate || !Concrete) { Run.Fail(TEXT("Missing water test bodies")); return; }
            Drop(*Crate, Surface, -125.);
            Drop(*Concrete, Surface, 135.);
        }
        break;
    }
    case 4:
        Look(Lake(-106. + .85*T, -110., 2.1), Lake(-99.81, -119.2, 1.4), 42.);
        break;
    }
    if (Frame >= 0)
        Still(Directory, FString::Printf(TEXT("film_%04d"), View*Duration + Frame));
    if (++Frame == Duration)
    {
        Frame = -45;
        ++View;
    }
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

    if (Mode == TEXT("film"))
    {
        TickFilm(Run);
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
        if (Frame == 65) Still(Directory, TEXT("hunter"));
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
            Still(Directory, Name);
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
