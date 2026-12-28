#include "ReservoirPawn.h"

#include "Camera/CameraComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/PlatformMisc.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "ReservoirRun.h"
#include "ReservoirStudy.h"
#include "Widgets/SViewport.h"

AReservoirGameMode::AReservoirGameMode()
{
    DefaultPawnClass = AReservoirPawn::StaticClass();
    HUDClass = AReservoirHUD::StaticClass();
}

void AReservoirGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
    Super::InitGame(MapName, Options, ErrorMessage);
    GetWorld()->SpawnActor<APlayerStart>();
}

AReservoirPawn::AReservoirPawn()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("SurveyOrigin")));
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Chase"));
    Camera->SetupAttachment(GetRootComponent());
    Camera->bUsePawnControlRotation = false;
    Camera->bConstrainAspectRatio = false;
    Camera->SetAspectRatioAxisConstraint(AspectRatio_MaintainXFOV);
    bUseControllerRotationYaw = false;
}

void AReservoirPawn::BeginPlay()
{
    Super::BeginPlay();
    Run = MakeShared<FReservoirRun>(*this, *Camera);
    FString Mode;
    FString VerifyDir;
    if (FParse::Value(FCommandLine::Get(), TEXT("RWBenchmark="), Mode))
    {
        Run->Study = MakeShared<FReservoirStudy>();
        Run->Study->Mode = Mode;
    }
    else if (FParse::Value(FCommandLine::Get(), TEXT("RWVerifyShots="), VerifyDir))
    {
        Run->Study = MakeShared<FReservoirStudy>();
        Run->Study->Mode = TEXT("verify_shots");
        Run->Study->Directory = VerifyDir;
    }
    if (!Run->Build())
    {
        Run->Fail(TEXT("Cannot load reservoir assets. See Saved/Logs and rebuild with Tools/reservoir.py."));
        return;
    }
    if (Run->Study && !Run->Study->Start(*Run))
    {
        Run->Fail(TEXT("Invalid benchmark settings or non-Metal renderer."));
        return;
    }
    Run->bReady = true;
}

void AReservoirPawn::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Run && Run->bReady) Run->Step(DeltaSeconds);
}

void AReservoirPawn::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Run && Reason == EEndPlayReason::Destroyed)
    {
        if (IsValid(Run->Arsenal.FxActor)) Run->Arsenal.FxActor->Destroy();
        if (IsValid(Run->Environment)) Run->Environment->Destroy();
    }
    Run.Reset();
    Super::EndPlay(Reason);
}

void FReservoirRun::Fail(const TCHAR* Message)
{
    bReady = false;
    UE_LOG(LogTemp, Error, TEXT("RESERVOIR_FAILED %s"), Message);
    if (Study) FPlatformMisc::RequestExitWithStatus(false, 2, TEXT("Reservoir study failed"));
    else if (GEngine) GEngine->AddOnScreenDebugMessage(-1, 120.f, FColor::Orange, Message);
}

void FReservoirRun::Input(APlayerController& PC, double Dt)
{
    auto Down = [&PC](const FKey& Key) { return PC.IsInputKeyDown(Key); };
    auto Press = [&PC](const FKey& Key) { return PC.WasInputKeyJustPressed(Key); };
    if (Press(EKeys::Escape))
    {
        UKismetSystemLibrary::QuitGame(&Owner, &PC, EQuitPreference::Quit, false);
        return;
    }
    if (Press(EKeys::R)) { Reset(); return; }
    if (Press(EKeys::F1)) bHideHUD = !bHideHUD;
    if (Press(EKeys::T))
    {
        ApplyWeather(WeatherIndex + 1);
        HintTime = 2.6;
        Hint = FString::Printf(TEXT("天气切换：%s"), *WeatherLabel());
    }
    if (Press(EKeys::H))
    {
        ApplyRayTracing(!bHardwareRayTracing);
        HintTime = 2.6;
        Hint = bHardwareRayTracing ? TEXT("硬件光追 Lumen")
                                   : TEXT("软件 Lumen");
    }
    if (Press(EKeys::V))
    {
        bViewDrive = !bViewDrive;
        Motion.hasDriveHeading = false;
        Motion.steer = 0.;
        HintTime = 2.8;
        Hint = bViewDrive ? TEXT("驾驶模式：W 跟随视线（与 Godot 默认一致）")
                          : TEXT("驾驶模式：WASD 独立车体（鼠标只转炮塔）");
    }
    const FKey WeaponKeys[5] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five};
    for (int32 WIdx = 0; WIdx < 5; ++WIdx)
    {
        if (Press(WeaponKeys[WIdx]))
        {
            Arsenal.WeaponIndex = WIdx;
            HintTime = 2.4;
            Hint = FString::Printf(TEXT("切换武装 [%d]：%s  (%s)"), WIdx + 1, *Arsenal.WeaponName(), *Arsenal.WeaponTag());
        }
    }
    if (Press(EKeys::F))
    {
        if (Motion.changeSeat(Map))
        {
            bCut = true;
            Zoom = TurnX = TurnY = HintTime = 0.;
        }
        else
        {
            HintTime = 2.;
            Hint = Motion.walking ? TEXT("靠近战车后再上车") :
                (FMath::Abs(Motion.speed) > .8 ? TEXT("先停车，再下车") : TEXT("车旁没有合适的落脚点"));
        }
    }
    if (Press(EKeys::Q) && Motion.walking) ShoulderTarget *= -1.;
    const double Scroll = double(Press(EKeys::MouseScrollDown))-double(Press(EKeys::MouseScrollUp));
    if (Motion.walking) FootBoom = FMath::Clamp(FootBoom+.5*Scroll,2.2,7.2);
    else TankBoom = FMath::Clamp(TankBoom+Scroll,5.5,16.);

    static const bool bOffscreen = FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen"));
    bool bViewportCaptured = false;
    if (!bOffscreen && !Study)
    {
        UGameViewportClient* VP = Owner.GetWorld()->GetGameViewport();
        TSharedPtr<SViewport> ViewportWidget = VP ? VP->GetGameViewportWidget() : nullptr;
        bViewportCaptured = ViewportWidget.IsValid() && ViewportWidget->HasMouseCapture();
        const bool bAppActive = FSlateApplication::IsInitialized() && FSlateApplication::Get().IsActive();
        if (bAppActive && (!bMouseCaptured || !bViewportCaptured))
        {
            PC.SetShowMouseCursor(false);
            if (VP)
            {
                VP->SetMouseLockMode(EMouseLockMode::LockAlways);
                VP->SetMouseCaptureMode(EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown);
                VP->SetHideCursorDuringCapture(true);
                VP->SetIgnoreInput(false);
            }
            FInputModeGameOnly GameMode;
            GameMode.SetConsumeCaptureMouseDown(false);
            PC.SetInputMode(GameMode);
            FSlateApplication::Get().SetAllUserFocusToGameViewport();
            if (!bMouseCaptured)
            {
                bMouseCaptured = true;
                MouseWarmupFrames = 3;
            }
        }
        else if (!bAppActive)
        {
            bHasLastMouse = false;
        }
    }

    const bool bGlance = !Motion.walking && Down(EKeys::X);
    bRearGlance = bGlance;
    const bool bCenterView = !Motion.walking && Down(EKeys::C);
    const bool Orbit = !Motion.walking && (bGlance || Down(EKeys::LeftAlt) || Down(EKeys::RightAlt) || Down(EKeys::Z));
    const bool Focus = Down(EKeys::RightMouseButton) && !Orbit;
    const bool bFireHeld = Down(EKeys::LeftMouseButton) && !Orbit;
    const bool bFirePressed = Press(EKeys::LeftMouseButton) && !Orbit;
    Zoom += (double(Focus)-Zoom)*(1.-FMath::Exp(-14.*Dt));
    const double Base = Motion.walking ? FovFoot : FovTank;
    const double Narrow = Motion.walking ? .776*Base : 32.;
    // Balanced 1:1 horizontal & vertical mouse look sensitivity (fixes double 0.40x vertical crush
    // and supports both captured raw deltas and uncaptured remote-desktop pointer coordinates).
    constexpr double MouseGain = 0.52;
    const double Sensitivity = MouseGain * .00235 * FMath::Tan(FMath::DegreesToRadians(FMath::Lerp(Base,Narrow,Zoom))*.5)
        / FMath::Tan(FMath::DegreesToRadians(Base)*.5);
    float X = 0.f, Y = 0.f;
    PC.GetInputMouseDelta(X,Y);
    float CurMx = 0.f, CurMy = 0.f;
    if (!bOffscreen && !Study && PC.GetMousePosition(CurMx, CurMy))
    {
        if (bHasLastMouse && !bViewportCaptured && FMath::IsNearlyZero(X) && FMath::IsNearlyZero(Y))
        {
            X = CurMx - LastMouseX;
            Y = LastMouseY - CurMy;
        }
        LastMouseX = CurMx;
        LastMouseY = CurMy;
        bHasLastMouse = true;
    }
    if (MouseWarmupFrames > 0 || bGlance)
    {
        if (MouseWarmupFrames > 0) --MouseWarmupFrames;
        X = 0.f;
        Y = 0.f;
    }
    X = FMath::Clamp(X, -500.f, 500.f);
    Y = FMath::Clamp(Y, -500.f, 500.f);
    const double KeyYaw = (double(Down(EKeys::Left)) - double(Down(EKeys::Right))) * 1.45 * Dt;
    const double KeyPitch = (double(Down(EKeys::Up)) - double(Down(EKeys::Down))) * 1.05 * Dt;
    if (X != 0.f || Y != 0.f || KeyYaw != 0. || KeyPitch != 0. || Orbit || Focus || bFireHeld) IdleLook = 0.;
    else IdleLook += Dt;
    TurnX += -X*Sensitivity + KeyYaw;
    TurnY += Y*Sensitivity*0.96 + KeyPitch;
    const double Ease = FMath::Exp(-74.*Dt);
    const double RestX = FMath::Clamp(TurnX*Ease,-.0253,.0253);
    const double RestY = FMath::Clamp(TurnY*Ease,-.0253,.0253);
    Motion.look(TurnX-RestX,TurnY-RestY,Orbit);
    TurnX = RestX;
    TurnY = RestY;
    if (bCenterView && !Orbit)
    {
        IdleLook = 0.;
        const double Diff = std::remainder(Motion.yaw - Motion.view, 2. * UE_DOUBLE_PI);
        Motion.view = std::remainder(Motion.view + Diff * (1. - FMath::Exp(-12. * Dt)), 2. * UE_DOUBLE_PI);
        Motion.pitch += (-.105 - Motion.pitch) * (1. - FMath::Exp(-9. * Dt));
    }
    // Match Godot player_camera.gd follow_vehicle: smoothly align camera behind hull while cruising.
    const bool bAutoFollow = !Motion.walking && !Orbit && !Focus && !bFireHeld && !bCenterView &&
        IdleLook > 1.6 && Motion.speed > 1.5;
    if (bAutoFollow)
    {
        const double Ramp = FMath::SmoothStep(0., .41, Motion.followTime + Dt * .5);
        Motion.followTime = FMath::Min(Motion.followTime + Dt, .41);
        const double Elapsed = Dt * Ramp;
        const double Course = Motion.hasDriveHeading ? Motion.driveHeading : Motion.yaw;
        const double Gap = std::remainder(Course - Motion.view, 2. * UE_DOUBLE_PI);
        const double MaxStep = FMath::DegreesToRadians(154.) * Elapsed;
        const double Step = FMath::Clamp(Gap * (1. - FMath::Exp(-4. * Elapsed)), -MaxStep, MaxStep);
        Motion.view = std::remainder(Motion.view + Step, 2. * UE_DOUBLE_PI);
        Motion.pitch += (-.117 - Motion.pitch) * (1. - FMath::Exp(-1.5 * Elapsed));
    }
    else
    {
        Motion.followTime = 0.;
    }
    ridge::Controls Controls;
    Controls.throttle = double(Down(EKeys::W))-double(Down(EKeys::S));
    Controls.lateral = double(Down(EKeys::D))-double(Down(EKeys::A));
    Controls.orbit = Orbit;
    Controls.boost = Down(EKeys::LeftShift) || Down(EKeys::RightShift);
    Controls.brake = Down(EKeys::SpaceBar);
    Controls.viewDrive = bViewDrive;
    Controls.aiming = Focus;
    Controls.centerView = bCenterView;

    const bool WasMoving = Motion.speed != 0. || Motion.steer != 0.;
    const double OldTurret = Motion.turret, OldGun = PitchGun;
    Motion.advance(Map, Controls, Dt);
    Arsenal.Tick(*this, float(Dt), bFireHeld, bFirePressed);
    if (!Motion.walking)
    {
        PitchGun += (FMath::Clamp(Motion.pitch,-.17,.355)-PitchGun)*(1.-FMath::Exp(-9.*Dt));
        if (WasMoving || Motion.speed != 0. || Motion.steer != 0. || OldTurret != Motion.turret ||
            FMath::Abs(OldGun-PitchGun) > .00001 || Arsenal.Recoil > .01f || bCut) PlaceTank();
    }
    HintTime = FMath::Max(0.,HintTime-Dt);
    Chase(Dt);
    if (Motion.walking && Boom < .57)
    {
        // At a wall the camera may be inside the head or collar.
        if (Hunter.Body->IsVisible()) Hunter.Body->SetVisibility(false, true);
    }
    else Hunter.Pose(Motion, Map, Dt);
}

void FReservoirRun::Chase(double Dt)
{
    using namespace Reservoir;
    const double Angle = bRearGlance ? std::remainder(Motion.yaw + UE_DOUBLE_PI, 2. * UE_DOUBLE_PI) : Motion.cameraYaw();
    const FRotator Aim = View(Angle, bRearGlance ? -.226 : Motion.cameraPitch());
    const auto Side = ridge::right(Angle);
    Shoulder += (ShoulderTarget-Shoulder)*(1.-FMath::Exp(-11.*Dt));
    const auto Subject = Motion.walking ? Motion.walker + Side*(.423*Shoulder)
                                       : Motion.hull + ridge::forward(Angle)*(Zoom*1.95);
    const double Eye = Motion.walking ? Map.height(Motion.walker)+1.674 : Motion.floor+3.04;
    const FVector Target = At(Subject,Eye);
    Pivot = bCut ? Target : FMath::Lerp(Pivot, Target, 1.-FMath::Exp(-22.*Dt));
    const double Normal = Motion.walking ? FootBoom : TankBoom+FMath::Abs(Motion.speed)*.034;
    const double Desired = FMath::Lerp(Normal,Motion.walking ? 1.87 : 1.3,Zoom);
    const double Safe = Motion.boomLimit(Map,{Pivot.Y*.01,-Pivot.X*.01},Pivot.Z*.01,Desired);
    Boom = bCut || Safe < Boom ? Safe : FMath::Lerp(Boom,Safe,1.-FMath::Exp(-9.5*Dt));
    FVector ShakeOff = FVector::ZeroVector;
    if (Arsenal.CameraShake > 0.01f)
    {
        const float Amp = Arsenal.CameraShake * 28.f;
        ShakeOff = FVector(FMath::FRandRange(-Amp, Amp), FMath::FRandRange(-Amp, Amp), FMath::FRandRange(-Amp, Amp));
    }
    Camera.SetWorldLocationAndRotation(Pivot - Aim.Vector()*(100.*Boom) + ShakeOff, Aim);
    const double Wide = Motion.walking ? FovFoot+Motion.stepSpeed*.39+
        7.*FMath::SmoothStep(2.,7.,Motion.stepSpeed) : FovTank+FMath::Abs(Motion.speed)*.22;
    Lens(Camera,FMath::Lerp(Wide,Motion.walking ? .776*FovFoot : 32.,Zoom));
    bCut = false;
}

void FReservoirRun::Step(double Dt)
{
    StepWater(Dt);
    if (Study) { Study->Tick(*this); return; }
    if (Dt > .0001) SmoothFps = FMath::Lerp(SmoothFps, 1. / Dt, 1. - FMath::Exp(-5. * Dt));
    if (auto* Player = Owner.GetWorld()->GetFirstPlayerController()) Input(*Player, FMath::Clamp(Dt,.0001,.1));
}

void AReservoirHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Player = GetOwningPlayerController();
    const auto* Pawn = Player ? Cast<AReservoirPawn>(Player->GetPawn()) : nullptr;
    const FReservoirRun* State = Pawn ? Pawn->GetRun() : nullptr;
    if (!Canvas || !State || !State->bReady || State->Study || State->bHideHUD) return;

    const auto& M = State->Motion;
    const float W = Canvas->SizeX, H = Canvas->SizeY;
    const float S = FMath::Clamp(FMath::Min(W/1536.f, H/864.f),.58f,2.2f);
    const FLinearColor Coal(.012f,.016f,.019f,.77f), Sand(.98f,.717f,.235f,1.f);
    const float Left = W*.039f, Top = H-94.f*S;
    const FString Status = FString::Printf(
        TEXT("自然版   UE 5.9  |  %d FPS  |  [T] %s  |  [H] %s  |  [V] %s"),
        int32(FMath::RoundToInt(State->SmoothFps)),
        *State->WeatherLabel(),
        State->bHardwareRayTracing ? TEXT("硬件光追 Lumen") : TEXT("软件 Lumen"),
        State->bViewDrive ? TEXT("W跟视线") : TEXT("WASD独立"));
    float StatusW = 0.f, StatusH = 0.f;
    GetTextSize(Status, StatusW, StatusH, GEngine->GetSmallFont(), S);
    DrawRect(Coal, Left, 24.f*S, StatusW + 28.f*S, StatusH + 16.f*S);
    DrawRect(Sand, Left, 24.f*S, 3.f*S, StatusH + 16.f*S);
    DrawText(Status, FLinearColor::White, Left + 14.f*S, 32.f*S, GEngine->GetSmallFont(), S);

    DrawRect(Coal,Left,Top,225.f*S,57.f*S);
    DrawRect(Sand,Left,Top,3.f*S,57.f*S);
    const int32 Speed = FMath::RoundToInt((M.walking ? M.stepSpeed : FMath::Abs(M.speed))*3.6);
    const FString Label = M.walking ? TEXT("徒步") : (M.speed < -.01 ? TEXT("倒车") : TEXT("轻型战车"));
    DrawText(Label,Sand,Left+16*S,Top+18*S,GEngine->GetMediumFont(),S);
    DrawText(FString::Printf(TEXT("%02d"),Speed),FLinearColor::White,Left+120*S,Top+7*S,
             GEngine->GetLargeFont(),1.83f*S);
    DrawText(TEXT("km/h"),FLinearColor::White,Left+173*S,Top+23*S,GEngine->GetSmallFont(),.98f*S);
    const bool Nearby = (M.walker-M.hull).length() <= 4.8;
    FString Info;
    if (State->HintTime > 0.) Info = State->Hint;
    else if (M.stopped) Info = M.walking ? TEXT("前方无法通行") : TEXT("前方受阻    S 倒车");
    else if (M.walking) Info = Nearby ? TEXT("F  上车") : TEXT("Shift  奔跑       Q  换肩");
    else if (FMath::Abs(M.speed)<.8) Info = TEXT("左键开火  |  1-5 切重装武器  |  T 切天气  |  W 起步  |  F 下车");
    else Info = TEXT("左键开火  |  1-5 切武器  |  Shift 加速  |  空格 刹车");
    float Width = 0.f, Height = 0.f;
    GetTextSize(Info,Width,Height,GEngine->GetMediumFont(),S);
    DrawRect(Coal,(W-Width)*.5f-18*S,Top+8*S,Width+36*S,Height+20*S);
    DrawText(Info,FLinearColor::White,(W-Width)*.5f,Top+18*S,GEngine->GetMediumFont(),S);

    // Metal Max 1 classic 5-slot weapon selector panel on bottom-right.
    if (!M.walking)
    {
        const TCHAR* Slots[5] = {
            TEXT("1  220mm 盖亚炮"),
            TEXT("2  45mm 速射机关炮"),
            TEXT("3  S-E 雷神电击炮"),
            TEXT("4  S-E 诺亚激光"),
            TEXT("5  S-E ATM六联导弹")
        };
        const float PanelW = 198.f * S, RowH = 26.f * S;
        const float PanelX = W - Left - PanelW;
        const float PanelY = Top + 57.f * S - RowH * 5.f - 10.f * S;
        DrawRect(Coal, PanelX, PanelY, PanelW, RowH * 5.f + 10.f * S);
        for (int32 I = 0; I < 5; ++I)
        {
            const bool bActive = State->Arsenal.WeaponIndex == I;
            const float Y = PanelY + 5.f * S + I * RowH;
            if (bActive)
            {
                DrawRect(FLinearColor(State->Arsenal.WeaponColor().R, State->Arsenal.WeaponColor().G, State->Arsenal.WeaponColor().B, 0.24f),
                         PanelX + 3.f * S, Y, PanelW - 6.f * S, RowH - 2.f * S);
                DrawRect(State->Arsenal.WeaponColor(), PanelX, Y, 3.f * S, RowH - 2.f * S);
            }
            DrawText(Slots[I], bActive ? State->Arsenal.WeaponColor() : FLinearColor(0.75f, 0.78f, 0.80f, 1.f),
                     PanelX + 12.f * S, Y + 4.f * S, GEngine->GetSmallFont(), S);
        }

        // Dynamic tactical crosshair reticle at screen center.
        const float X = W*.5f, Y = H*.5f;
        const FLinearColor Ret = State->Arsenal.WeaponColor();
        const float Gap = (State->Zoom > .51 ? 5.f : 9.f) * S + State->Arsenal.Recoil * 0.45f * S;
        const float Arm = (State->Zoom > .51 ? 14.f : 11.f) * S;
        for (float D : {-1.f, 1.f})
        {
            DrawLine(X + Gap * D, Y, X + (Gap + Arm) * D, Y, Ret, 1.8f * S);
            DrawLine(X, Y + Gap * D, X, Y + (Gap + Arm) * D, Ret, 1.8f * S);
        }
        DrawRect(Ret, X - 1.5f * S, Y - 1.5f * S, 3.f * S, 3.f * S);
    }
}
