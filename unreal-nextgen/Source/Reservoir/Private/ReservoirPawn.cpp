#include "ReservoirPawn.h"

#include <utility>
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Camera/CameraComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Console.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "ReservoirRun.h"
#include "ReservoirStudy.h"
#include "Slate/SceneViewport.h"
#include "Styling/CoreStyle.h"
#include "UnrealClient.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
TSharedRef<SWidget> PausePanel(FOnClicked Resume, FOnClicked ScreenshotMode)
{
    static const FSlateRoundedBoxBrush Back(FLinearColor(.011f,.016f,.019f,.96f), 12.f);
    static const FButtonStyle Gold = FButtonStyle()
        .SetNormal(FSlateRoundedBoxBrush(FLinearColor(.95f,.58f,.13f), 6.f))
        .SetHovered(FSlateRoundedBoxBrush(FLinearColor(1.f,.72f,.24f), 6.f))
        .SetPressed(FSlateRoundedBoxBrush(FLinearColor(.79f,.42f,.07f), 6.f));
    static const FButtonStyle Slate = FButtonStyle()
        .SetNormal(FSlateRoundedBoxBrush(FLinearColor(.052f,.065f,.075f), 6.f))
        .SetHovered(FSlateRoundedBoxBrush(FLinearColor(.095f,.114f,.13f), 6.f))
        .SetPressed(FSlateRoundedBoxBrush(FLinearColor(.028f,.038f,.048f), 6.f));
    auto Button = [](const TCHAR* Name, const TCHAR* Label, const TCHAR* Key, const FButtonStyle& Style,
                     FLinearColor Ink, FOnClicked Click)
    {
        return SNew(SButton).Tag(FName(Name)).ButtonStyle(&Style).IsFocusable(false)
            .ContentPadding(FMargin(16.f,12.f)).OnClicked(Click)
            [
                SNew(SHorizontalBox)
                + SHorizontalBox::Slot().VAlign(VAlign_Center)
                [
                    SNew(STextBlock).Text(FText::FromString(Label)).ColorAndOpacity(Ink)
                    .Font(FCoreStyle::GetDefaultFontStyle("Bold", 14))
                ]
                + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
                [
                    SNew(STextBlock).Text(FText::FromString(Key)).ColorAndOpacity(Ink.CopyWithNewOpacity(.78f))
                    .Font(FCoreStyle::GetDefaultFontStyle("Regular", 12))
                ]
            ];
    };
    return SNew(SBox).Tag(TEXT("ReservoirPause")).HAlign(HAlign_Center).VAlign(VAlign_Center)
        .Visibility(EVisibility::SelfHitTestInvisible)
    [
        SNew(SBorder).BorderImage(&Back).Padding(24.f)
        [
            SNew(SBox).WidthOverride(314.f)
            [
                SNew(SVerticalBox)
                + SVerticalBox::Slot().AutoHeight().Padding(0,0,0,19)
                [
                    SNew(STextBlock).Text(FText::FromString(TEXT("游戏已暂停")))
                    .Font(FCoreStyle::GetDefaultFontStyle("Bold", 20)).ColorAndOpacity(FLinearColor::White)
                ]
                + SVerticalBox::Slot().AutoHeight()
                [
                    Button(TEXT("ResumeGame"), TEXT("继续游戏"), TEXT("Esc"), Gold, FLinearColor(.012f,.014f,.016f), Resume)
                ]
                + SVerticalBox::Slot().AutoHeight().Padding(0,8,0,16)
                [
                    Button(TEXT("ScreenshotMode"), TEXT("截图模式"), TEXT("F1"), Slate, FLinearColor::White, ScreenshotMode)
                ]
                + SVerticalBox::Slot().AutoHeight()
                [
                    SNew(STextBlock).Text(FText::FromString(TEXT("隐藏界面后，按 Command + Shift + 4 框选截图")))
                    .Font(FCoreStyle::GetDefaultFontStyle("Regular", 11)).ColorAndOpacity(FLinearColor(.64f,.69f,.72f))
                    .WrapTextAt(314.f)
                ]
            ]
        ]
    ];
}
}

void UReservoirViewportClient::SetGameControls(APlayerController& PC, bool bPlaying)
{
    CancelClick();
    PC.FlushPressedKeys();
    if (auto* Pawn = PC.GetPawn<AReservoirPawn>()) Pawn->ResetLookInput();
    PC.SetShowMouseCursor(true);
    FInputModeGameAndUI Mode;
    Mode.SetLockMouseToViewportBehavior(bPlaying ? EMouseLockMode::LockOnCapture : EMouseLockMode::DoNotLock);
    Mode.SetHideCursorDuringCapture(bPlaying);
    PC.SetInputMode(Mode);
    if (!bPlaying)
    {
        SetMouseCaptureMode(EMouseCaptureMode::NoCapture);
        if (FSceneViewport* Scene = GetGameViewport()) Scene->SetPlayInEditorGetsMouseControl(false);
        if (Viewport && Viewport->HasMouseCapture())
            FSlateApplication::Get().ResetToDefaultPointerInputSettings();
    }
}

FReply UReservoirViewportClient::TogglePause()
{
    APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
    if (!PC || !PC->GetPawn<AReservoirPawn>() || !PC->SetPause(!PC->IsPaused())) return FReply::Handled();
    SetGameControls(*PC, !PC->IsPaused());
    if (PC->IsPaused())
    {
        PauseMenu = PausePanel(FOnClicked::CreateUObject(this, &UReservoirViewportClient::TogglePause),
                               FOnClicked::CreateUObject(this, &UReservoirViewportClient::ToggleInterface));
        AddViewportWidgetContent(PauseMenu.ToSharedRef(), 10);
    }
    else if (PauseMenu)
    {
        RemoveViewportWidgetContent(PauseMenu.ToSharedRef());
        PauseMenu.Reset();
    }
    return FReply::Handled();
}

FReply UReservoirViewportClient::ToggleInterface()
{
    CancelClick();
    if (PauseMenu)
    {
        // Keep the player's normal HUD preference separate from a clean paused frame.
        PauseMenu->SetVisibility(PauseMenu->GetVisibility().IsVisible()
            ? EVisibility::Collapsed : EVisibility::SelfHitTestInvisible);
    }
    else if (auto* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
    {
        if (AHUD* HUD = PC->GetHUD()) HUD->ShowHUD();
    }
    return FReply::Handled();
}

void UReservoirViewportClient::CancelClick()
{
    ClickStart = 0;
    bPendingClick = false;
    MouseTravel = FVector2D::ZeroVector;
}

bool UReservoirViewportClient::IsClickCandidate(uint64 Now) const
{
    return ClickStart && Now >= ClickStart && FPlatformTime::ToSeconds64(Now - ClickStart) <= .25;
}

bool UReservoirViewportClient::TakeFireClick()
{
    return std::exchange(bPendingClick, false);
}

void UReservoirViewportClient::CheckDrag(FViewport* InViewport)
{
    if (!ClickStart || !InViewport) return;
    FIntPoint Cursor;
    InViewport->GetUnboundedMousePos(Cursor);
    // Latch on the first excursion. Returning to the original point is still a drag.
    if ((FVector2D(Cursor) - FVector2D(ClickOrigin)).SizeSquared() >= FSlateApplication::Get().GetDragTriggerDistanceSquared())
        ClickStart = 0;
}

void UReservoirViewportClient::MouseMove(FViewport* InViewport, int32 X, int32 Y)
{
    CheckDrag(InViewport);
    Super::MouseMove(InViewport, X, Y);
}

void UReservoirViewportClient::CapturedMouseMove(FViewport* InViewport, int32 X, int32 Y)
{
    CheckDrag(InViewport);
    Super::CapturedMouseMove(InViewport, X, Y);
}

bool UReservoirViewportClient::InputAxis(const FInputKeyEventArgs& Args)
{
    // During high precision capture macOS may keep the pointer at its original
    // position. UE dispatches the accumulated relative axes even after button-up.
    if ((ClickStart || bPendingClick) && (Args.Key == EKeys::MouseX || Args.Key == EKeys::MouseY))
    {
        (Args.Key == EKeys::MouseX ? MouseTravel.X : MouseTravel.Y) += Args.AmountDepressed;
        if (MouseTravel.SizeSquared() >= FSlateApplication::Get().GetDragTriggerDistanceSquared())
            CancelClick();
    }
    return Super::InputAxis(Args);
}

void UReservoirViewportClient::LostFocus(FViewport* InViewport)
{
    CancelClick();
    Super::LostFocus(InViewport);
    if (auto* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
        if (auto* Pawn = PC->GetPawn<AReservoirPawn>()) Pawn->ResetLookInput();
}

void UReservoirViewportClient::Deactivated(FViewport* InViewport, const FWindowActivateEvent& Event)
{
    CancelClick();
    Super::Deactivated(InViewport, Event);
    // Reactivation must never re-capture a drag that began before app switching.
    if (FSceneViewport* Scene = GetGameViewport()) Scene->SetPlayInEditorGetsMouseControl(false);
}

bool UReservoirViewportClient::InputKey(const FInputKeyEventArgs& Args)
{
    if (!IgnoreInput() && (!ViewportConsole || !ViewportConsole->ConsoleActive()))
    {
        if (Args.Key == EKeys::Escape || Args.Key == EKeys::F1)
        {
            if (Args.Event == IE_Pressed)
                return (Args.Key == EKeys::Escape ? TogglePause() : ToggleInterface()).IsEventHandled();
            return true;
        }
        if (PauseMenu) return true;
        if (Args.Key == EKeys::LeftMouseButton && Args.Viewport)
        {
            const uint64 Now = Args.EventTimestamp ? Args.EventTimestamp : FPlatformTime::Cycles64();
            if (Args.Event == IE_Pressed || Args.Event == IE_DoubleClick)
            {
                ClickStart = Now;
                MouseTravel = FVector2D::ZeroVector;
                Args.Viewport->GetUnboundedMousePos(ClickOrigin);
            }
            else if (Args.Event == IE_Released)
            {
                CheckDrag(Args.Viewport);
                // Use input timestamps: a quick click can start and finish in one slow frame.
                if (IsClickCandidate(Now)) bPendingClick = true;
                ClickStart = 0;
            }
        }
    }
    else CancelClick();
    return Super::InputKey(Args);
}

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

void AReservoirPawn::PawnClientRestart()
{
    Super::PawnClientRestart();
    APlayerController* PC = Cast<APlayerController>(GetController());
    if (!PC || !PC->IsLocalController()) return;

    if (auto* Client = Cast<UReservoirViewportClient>(GetWorld()->GetGameViewport()))
        Client->SetGameControls(*PC, !PC->IsPaused());
}

void AReservoirPawn::ResetLookInput()
{
    if (Run) Run->ResetLookInput();
}

void FReservoirRun::ResetLookInput()
{
    LastPointer.Reset();
    TurnX = TurnY = IdleLook = 0.;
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
    auto* Client = Cast<UReservoirViewportClient>(Owner.GetWorld()->GetGameViewport());
    if (!Client) return;
    const FViewport* Viewport = Client->Viewport;
    const bool bActive = Viewport && FSlateApplication::IsInitialized() &&
        FSlateApplication::Get().IsActive() && Viewport->HasFocus();
    // macOS maps Command to Control in Slate. Leave system shortcuts, including screenshots, alone.
    const FModifierKeysState Keys = bActive ? FSlateApplication::Get().GetModifierKeys() : FModifierKeysState();
    const bool bPlay = bActive && !Keys.IsControlDown() && !Keys.IsCommandDown();
    if (!bPlay)
    {
        Client->CancelClick();
        if (Viewport && Viewport->HasMouseCapture() && FSlateApplication::IsInitialized())
        {
            FSlateApplication::Get().ResetToDefaultPointerInputSettings();
            PC.FlushPressedKeys();
        }
        ResetLookInput();
    }
    auto Down = [&PC,bPlay](const FKey& Key) { return bPlay && PC.IsInputKeyDown(Key); };
    auto Press = [&PC,bPlay](const FKey& Key) { return bPlay && PC.WasInputKeyJustPressed(Key); };
    if (Press(EKeys::R)) { Client->CancelClick(); Reset(); return; }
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
            Client->CancelClick();
            Arsenal.WeaponIndex = WIdx;
            HintTime = 2.4;
            Hint = FString::Printf(TEXT("切换武装 [%d]：%s  (%s)"), WIdx + 1, *Arsenal.WeaponName(), *Arsenal.WeaponTag());
        }
    }
    if (Press(EKeys::F))
    {
        Client->CancelClick();
        if (Motion.changeSeat(Map))
        {
            bCut = true;
            Zoom = HintTime = 0.;
            ResetLookInput();
        }
        else
        {
            HintTime = 2.;
            Hint = Motion.walking ? TEXT("靠近战车后再上车") :
                (FMath::Abs(Motion.speed) > .8 ? TEXT("先停车，再下车") : TEXT("车旁没有合适的落脚点"));
        }
    }
    if (Press(EKeys::Q) && Motion.walking) ShoulderTarget *= -1.;
    const bool bCaptured = bPlay && Viewport->HasMouseCapture();
    FVector2D Cursor = FVector2D::ZeroVector;
    const FIntPoint Size = Viewport ? Viewport->GetSizeXY() : FIntPoint::ZeroValue;
    const bool bInside = bPlay && PC.GetMousePosition(Cursor.X, Cursor.Y) &&
        Cursor.X >= 0 && Cursor.Y >= 0 && Cursor.X < Size.X && Cursor.Y < Size.Y;
    const double Scroll = bInside ? double(Press(EKeys::MouseScrollDown))-double(Press(EKeys::MouseScrollUp)) : 0.;
    if (Motion.walking) FootBoom = FMath::Clamp(FootBoom+.5*Scroll,2.2,7.2);
    else TankBoom = FMath::Clamp(TankBoom+Scroll,5.5,16.);

    const bool bGlance = !Motion.walking && Down(EKeys::X);
    bRearGlance = bGlance;
    const bool bCenterView = !Motion.walking && Down(EKeys::C);
    const bool Orbit = !Motion.walking && (bGlance || Down(EKeys::LeftAlt) || Down(EKeys::RightAlt) || Down(EKeys::Z));
    const bool bPointer = bCaptured || bInside;
    const bool Focus = bPointer && Down(EKeys::RightMouseButton) && !Orbit;
    if (Orbit || Motion.walking) Client->CancelClick();
    const bool bFire = bPlay && Client->TakeFireClick();
    Zoom += (double(Focus)-Zoom)*(1.-FMath::Exp(-14.*Dt));
    const double Base = Motion.walking ? FovFoot : FovTank;
    const double Narrow = Motion.walking ? .776*Base : 32.;
    constexpr double MouseGain = 0.52;
    const double Sensitivity = MouseGain * .00235 * FMath::Tan(FMath::DegreesToRadians(FMath::Lerp(Base,Narrow,Zoom))*.5)
        / FMath::Tan(FMath::DegreesToRadians(Base)*.5);
    // Slate batches captured deltas at frame end. A short swipe can already
    // have released capture by then, but its final motion still belongs to us.
    const bool bReleased = bPlay && !bFire && PC.WasInputKeyJustReleased(EKeys::LeftMouseButton);
    const bool bOtherLook = Focus || Orbit || Down(EKeys::MiddleMouseButton) || Down(EKeys::E);
    const bool bDrag = !bGlance && (bReleased || (bPointer && (Down(EKeys::LeftMouseButton) || bOtherLook)));
    FVector2D Delta = FVector2D::ZeroVector;
    if (bDrag && (bCaptured || bReleased))
    {
        PC.GetInputMouseDelta(Delta.X, Delta.Y);
        LastPointer.Reset();
    }
    else if (bDrag)
    {
        if (LastPointer.IsSet()) Delta = FVector2D(Cursor.X-LastPointer->X, LastPointer->Y-Cursor.Y);
        LastPointer = Cursor;
    }
    else LastPointer.Reset();
    // Hand tremor within a click must not move the point of aim before firing.
    if (bDrag && !bOtherLook && Client->IsClickCandidate(FPlatformTime::Cycles64()))
        Delta = FVector2D::ZeroVector;
    const double X = FMath::Clamp(Delta.X, -500., 500.);
    const double Y = FMath::Clamp(Delta.Y, -500., 500.);
    const double KeyYaw = (double(Down(EKeys::Left)) - double(Down(EKeys::Right))) * 1.45 * Dt;
    const double KeyPitch = (double(Down(EKeys::Up)) - double(Down(EKeys::Down))) * 1.05 * Dt;
    if (bDrag || KeyYaw != 0. || KeyPitch != 0. || Orbit || bFire) IdleLook = 0.;
    else { TurnX = TurnY = 0.; IdleLook += Dt; }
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
    const bool bAutoFollow = !Motion.walking && !Orbit && !Focus && !bDrag && !bCenterView &&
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

    AdvanceVehicle(Controls, Dt, bFire);
    HintTime = FMath::Max(0.,HintTime-Dt);
    Chase(Dt);
    if (Motion.walking && Boom < .57)
    {
        // At a wall the camera may be inside the head or collar.
        if (Hunter.Body->IsVisible()) Hunter.Body->SetVisibility(false, true);
    }
    else Hunter.Pose(Motion, Map, Dt);
}

// Interactive controls and the driving recording use the same vehicle update.
void FReservoirRun::AdvanceVehicle(const ridge::Controls& Controls, double Dt, bool bFire)
{
    const bool WasMoving = Motion.speed != 0. || Motion.steer != 0.;
    const double OldTurret = Motion.turret, OldGun = PitchGun;
    Motion.advance(Map, Controls, Dt);
    Arsenal.Tick(*this, float(Dt), bFire);
    if (!Motion.walking)
    {
        PitchGun += (FMath::Clamp(Motion.pitch,-.17,.355)-PitchGun)*(1.-FMath::Exp(-9.*Dt));
        if (WasMoving || Motion.speed != 0. || Motion.steer != 0. || OldTurret != Motion.turret ||
            FMath::Abs(OldGun-PitchGun) > .00001 || Arsenal.Recoil > .01f || bCut) PlaceTank();
    }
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
    if (Study) Study->Tick(*this);
    else
    {
        if (Dt > .0001) SmoothFps = FMath::Lerp(SmoothFps, 1. / Dt, 1. - FMath::Exp(-5. * Dt));
        if (auto* Player = Owner.GetWorld()->GetFirstPlayerController()) Input(*Player, FMath::Clamp(Dt,.0001,.1));
    }
    PrepareDischarge(Dt);
}

void AReservoirHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Player = GetOwningPlayerController();
    const auto* Pawn = Player ? Cast<AReservoirPawn>(Player->GetPawn()) : nullptr;
    const FReservoirRun* State = Pawn ? Pawn->GetRun() : nullptr;
    if (!Canvas || !State || !State->bReady || State->Study || Player->IsPaused()) return;

    const auto& M = State->Motion;
    const float W = Canvas->SizeX, H = Canvas->SizeY;
    const float S = FMath::Clamp(FMath::Min(W/1536.f, H/864.f),.58f,2.2f);
    const FLinearColor Coal(.012f,.016f,.019f,.77f), Sand(.98f,.717f,.235f,1.f);
    const float Left = W*.039f, Top = H-94.f*S;
    const FString Status = FString::Printf(
        TEXT("融合版   UE 5.9  |  %d FPS  |  [T] %s  |  [H] %s  |  [V] %s"),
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
    else if (M.walking) Info = Nearby ? TEXT("F  上车") : TEXT("左键拖动转镜  |  Shift 奔跑  |  Q 换肩  |  Esc 暂停");
    else if (FMath::Abs(M.speed)<.8) Info = TEXT("左键拖动转镜，单击开火  |  右键瞄准  |  W 起步  |  F 下车  |  Esc 暂停");
    else Info = TEXT("左键拖动转镜，单击开火  |  1–5 切武器  |  Shift 加速  |  空格 刹车");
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
