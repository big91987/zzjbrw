#include "ReservoirStudy.h"

#include <algorithm>
#include <cstdio>
#include "Chaos/Convex.h"
#include "Chaos/TriangleMeshImplicitObject.h"
#include "CollisionQueryParams.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/HeterogeneousVolumeComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/ConvexElem.h"
#include "PhysicsEngine/PhysicsSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "DeviceProfiles/DeviceProfile.h"
#include "DeviceProfiles/DeviceProfileManager.h"
#include "DynamicRHI.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/HUD.h"
#include "GameFramework/InputSettings.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Layout/Children.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ReservoirPawn.h"
#include "ReservoirRun.h"
#include "ReservoirShard.h"
#include "ProceduralMeshComponent.h"
#include "Slate/SceneViewport.h"
#include "UnrealClient.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SWindow.h"

namespace
{
// Mid-channel between the two surveyed outcrops, in source metres.
constexpr ridge::Point Basin{-117., -55.};
FVector BasinView(double Level)
{
    return Reservoir::At({Basin.x - 2.8, Basin.z + 6.}, Level + 2.4);
}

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
        return IsValid(P.Mesh) && P.IntactMesh() == Model;
    });
}

// Follow physical contacts back to the terrain or a rooted outcrop. A pile
// can contain both concrete and wood, so only filter by material when
// reporting the results. This query never moves the bodies being tested.
void CheckShoreSupport(FReservoirRun& Run, bool bRock=false)
{
    constexpr double ProbeCm=1.5;
    TArray<UMeshComponent*> Fragments;
    TSet<UMeshComponent*> Supported;
    TArray<const FDestructibleProp*> Targets;
    auto Touches=[&](UMeshComponent* Stone, UPrimitiveComponent* Base) {
        const auto& Hull=Stone->GetBodySetup()->AggGeom.ConvexElems[0];
        const FVector Start=Stone->GetComponentLocation();
        FHitResult Hit;
        return Base->SweepComponent(Hit,Start,Start-FVector(0.,0.,ProbeCm),Stone->GetComponentQuat(),
            *Hull.GetChaosConvexMesh(),ECC_PhysicsBody,
            FCollisionQueryParams(SCENE_QUERY_STAT(ShoreSupport),Base==Run.Terrain || Base->ComponentHasTag(TEXT("LakeBed"))),
            FCollisionResponseParams::DefaultResponseParam,FCollisionObjectQueryParams::DefaultObjectQueryParam);
    };
    int32 Direct=0;
    for (const auto& P : Run.Arsenal.Props)
    {
        if (!P.FragmentOf || !IsValid(P.Mesh)) continue;
        Fragments.Add(P.Mesh);
        if (Touches(P.Mesh,Run.Terrain) || Run.Arsenal.CutRocks.ContainsByPredicate([&](const auto& Rock) {
            return Rock.Remaining && Touches(P.Mesh,Rock.Remaining);
        })) Supported.Add(P.Mesh);
        else
        {
            // Ignore loose debris on the effects actor. The remaining
            // cut surfaces on that actor were checked explicitly above.
            FComponentQueryParams Query(SCENE_QUERY_STAT(OutcropSupport),Run.Arsenal.FxActor);
            Query.bTraceComplex=true;
            const FVector Start=P.Mesh->GetComponentLocation();
            TArray<FHitResult> Hits;
            Run.Owner.GetWorld()->ComponentSweepMulti(Hits,P.Mesh,Start,Start-FVector(0.,0.,ProbeCm),
                                                      P.Mesh->GetComponentQuat(),Query);
            if (Hits.ContainsByPredicate([](const auto& Hit) {
                return Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("LakeBed"));
            })) Supported.Add(P.Mesh);
        }
        if (bRock ? !Run.Arsenal.FractureSpacing.Contains(P.FragmentOf) : P.FragmentOf==Run.Arsenal.MeshBarrierScan)
        {
            Targets.Add(&P);
            Direct+=Supported.Contains(P.Mesh);
        }
    }

    // A disconnected group cannot pass by supporting itself.
    int32 Previous;
    do
    {
        Previous=Supported.Num();
        for (auto* Stone : Fragments)
        {
            if (Supported.Contains(Stone)) continue;
            const FBox Region=Stone->Bounds.GetBox().ExpandBy(ProbeCm);
            if (Fragments.ContainsByPredicate([&](UMeshComponent* Base) {
                return Supported.Contains(Base) && Region.Intersect(Base->Bounds.GetBox()) && Touches(Stone,Base);
            })) Supported.Add(Stone);
        }
    } while (Supported.Num()!=Previous);
    int32 Exposed=0, Resting=0, Sunk=0, Grounded=0;
    double Mass=0.;
    for (const auto* Target : Targets)
    {
        const auto& P=*Target;
        Grounded+=Supported.Contains(P.Mesh);
        Mass+=P.MassKg;
        if (P.Immersion>.98f) { ++Sunk; continue; }
        if (P.Immersion<=.05f) continue;
        ++Exposed;
        if (Supported.Contains(P.Mesh)) ++Resting;
        else
        {
            const FVector C=P.Mesh->GetCenterOfMass();
            UE_LOG(LogTemp,Display,TEXT("RESERVOIR_NO_SUPPORT body=%s at=%s speed_cm_s=%.3f kg=%.4f velocity=%s immersion=%.4f floor=%.3f"),
                *P.Mesh->GetName(),*C.ToString(),P.Mesh->GetPhysicsLinearVelocity().Size(),P.MassKg,
                *P.Mesh->GetPhysicsLinearVelocity().ToString(),P.Immersion,Run.GroundContact({C.Y*.01,-C.X*.01})*100.);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_%s_SUPPORT partial=%d supported=%d direct=%d linked=%d probe_cm=%.2f ")
           TEXT("submerged=%d pieces=%d mass_kg=%.3f"),bRock ? TEXT("FRAGMENT") : TEXT("SHORE"),
           Exposed,Resting,Direct,Grounded-Direct,ProbeCm,Sunk,Targets.Num(),Mass);
}

// Collect the shots before breaking anything, so fragments from the
// previous sample cannot shield the next rock.
bool CheckShoreRocks(FReservoirRun& Run)
{
    TSet<UStaticMesh*> Tested;
    TArray<FHitResult> Hits;
    TInlineComponentArray<UStaticMeshComponent*> Components(Run.Environment);
    // Include wet ground under a small stone and the wet cells touching
    // the edge of an outcrop that displaces water from its own footprint.
    auto Wet=[&](const FBox& Box)
    {
        const auto& Water=Run.Water;
        constexpr double Step=ridge::Lake::spacing;
        const int32 Left=FMath::Max(0,FMath::FloorToInt((.01*Box.Min.X-Water.x0)/Step)-1);
        const int32 Right=FMath::Min(Water.width-1,FMath::CeilToInt((.01*Box.Max.X-Water.x0)/Step)+1);
        const int32 Low=FMath::Max(0,FMath::FloorToInt((.01*Box.Min.Y-Water.y0)/Step)-1);
        const int32 High=FMath::Min(Water.height-1,FMath::CeilToInt((.01*Box.Max.Y-Water.y0)/Step)+1);
        ridge::Lake::Sample Sample;
        for (int32 J=Low; J<=High; ++J) for (int32 I=Left; I<=Right; ++I)
            if (Water.sample(Water.x0+I*Step,Water.y0+J*Step,Sample)) return true;
        return false;
    };
    int32 Whole=0, Partial=0, NearWater=0;
    for (auto* Body : Components)
    {
        const bool bGravel=Body->ComponentHasTag(TEXT("Gravel"));
        if (!bGravel && !Body->ComponentHasTag(TEXT("LakeBed"))) continue;
        UStaticMesh* Model=Body->GetStaticMesh();
        auto* Group=Cast<UInstancedStaticMeshComponent>(Body);
        const int32 Count=Group ? Group->GetInstanceCount() : 1;
        for (int32 I=0; I<Count; ++I)
        {
            FTransform Pose=Body->GetComponentTransform();
            if (Group && !Group->GetInstanceTransform(I,Pose,true)) return false;
            const FBox Bounds=Model->GetBoundingBox().TransformBy(Pose);
            if (!Run.Waterline.Intersect(Bounds) || Bounds.GetSize().GetMax()<16. || !Wet(Bounds)) continue;
            if (bGravel || !Body->IsQueryCollisionEnabled() || Body->GetCollisionResponseToChannel(ECC_Visibility)!=ECR_Block)
                return false;
            ++NearWater;
            if (Tested.Contains(Model)) continue;
            const FVector Extent=Bounds.GetExtent()+FVector(12.);
            const FVector Center=Bounds.GetCenter();
            FVector WaterTarget=Center;
            const double WaterZ=Run.Map.water*100.;
            WaterTarget.Z=FMath::Clamp(WaterZ+10.,Bounds.Min.Z,Bounds.Max.Z);
            FHitResult Hit;
            auto Trace=[&](FVector Target,FVector Offset)
            {
                return Run.Owner.GetWorld()->LineTraceSingleByChannel(Hit,Target+Offset,Target-Offset,
                        ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(ReservoirStoneTest),true,&Run.Owner)) &&
                       Hit.GetComponent()==Body && (!Group || Hit.Item==I) && FMath::Abs(Hit.ImpactPoint.Z-WaterZ)<120.;
            };
            if (!Trace(Center,{0.,0.,Extent.Z}) && !Trace(WaterTarget,{-Extent.X,0.,0.}) &&
                !Trace(WaterTarget,{Extent.X,0.,0.}) && !Trace(WaterTarget,{0.,-Extent.Y,0.}) &&
                !Trace(WaterTarget,{0.,Extent.Y,0.})) continue;
            Tested.Add(Model);
            Hits.Add(Hit);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_PROBES_BEGIN"));
    auto& A=Run.Arsenal;
    int32 Pieces=0;
    for (const auto& Hit : Hits)
    {
        auto* Body=CastChecked<UStaticMeshComponent>(Hit.GetComponent());
        const int32 First=A.Props.Num();
        if (!A.BreakRock(Run,Hit,1750.) || A.Props.Num()<First+2)
        {
            UE_LOG(LogTemp,Error,TEXT("RESERVOIR_ROCK_PROBE_FAILED mesh=%s instance=%d"),
                   *Body->GetStaticMesh()->GetName(),Hit.Item);
            return false;
        }
        for (int32 I=First; I<A.Props.Num(); ++I)
        {
            const auto& P=A.Props[I];
            if (P.FragmentOf!=Body->GetStaticMesh() || !P.Mesh->IsSimulatingPhysics() || !(P.MassKg>0.f)) return false;
            ++Pieces;
        }
        if (A.CutRocks.Last().Remaining) ++Partial;
        else ++Whole;
    }
    if (A.CutRocks.Num()!=Hits.Num()) return false;
    const auto Cut=A.CutRocks;
    Run.Reset();
    if (!A.CutRocks.IsEmpty()) return false;
    for (const auto& Rock : Cut)
    {
        if (!Rock.Original->IsVisible() || !Rock.Original->IsCollisionEnabled()) return false;
        if (auto* Group=Cast<UInstancedStaticMeshComponent>(Rock.Original))
        {
            FTransform Pose;
            if (!Group->GetInstanceTransform(Group->GetInstanceCount()-1,Pose,true) ||
                !Pose.Equals(Rock.Placement,.01)) return false;
        }
    }
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_PROBES models=%d whole=%d partial=%d collidable=%d dynamic=%d"),
           Tested.Num(),Whole,Partial,NearWater,Pieces);
    return Partial>0 && Whole>0;
}

void Drop(FDestructibleProp& P, const FVector& Surface, double Lateral)
{
    P.Mesh->SetWorldLocationAndRotation(Surface + FVector(0., Lateral, 162.),
        FRotator(0., -17., 3.), false, nullptr, ETeleportType::TeleportPhysics);
    P.Mesh->SetSimulatePhysics(true);
    P.Mesh->SetPhysicsLinearVelocity(FVector(62., 5., 0.));
    P.bSimulating = true;
}

// A single run from the ridge through the gap between the two outposts.
// Steer via the same W-follow view heading as play. Position, turn rate,
// both track speeds and wheel travel remain outputs of the vehicle model.
ridge::Controls DriveInput(ridge::Motion& Motion, double Time)
{
    const auto Ease = [Time](double Start, double End) {
        const double u = std::clamp((Time - Start) / (End - Start), 0., 1.);
        return u*u*(3. - 2.*u);
    };
    const double Initial = Motion.spec.viewYaw;
    const double Yaw = Initial - .052*Ease(.70, 1.90) + (.493 - Initial + .052)*Ease(3.55, 4.84)
        - .643*Ease(6.14, 7.50) - 1.32*Ease(7.66, 9.76);
    Motion.look(Yaw - Motion.view, 0., false);
    ridge::Controls Input;
    // Slow into the bend and stay clear of the boulders on the beach.
    Input.throttle = .78 - .56*Ease(8.06, 10.16);
    return Input;
}

void Still(const FString& Folder, const FString& Name)
{
    FScreenshotRequest::RequestScreenshot(Folder / (Name + TEXT(".png")), false, false, false);
}

TSharedPtr<SWidget> FindWidget(const TSharedRef<SWidget>& Widget, FName Name)
{
    if (Widget->GetTag() == Name) return Widget;
    FChildren* Children = Widget->GetChildren();
    for (int32 Index = 0; Children && Index < Children->Num(); ++Index)
        if (auto Found = FindWidget(Children->GetChildAt(Index), Name)) return Found;
    return {};
}

void TapViewport(UGameViewportClient& Client, FKey Key)
{
    const auto Device = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
    for (auto Event : {IE_Pressed, IE_Released})
        Client.InputKey(FInputKeyEventArgs(Client.Viewport, Device, Key, Event, FPlatformTime::Cycles64()));
}

// A paused pawn stops ticking. Use engine frames to check that both the menu
// and clean screenshot can be captured without advancing the world.
void CheckPausedFrames(APlayerController& Player, const FString& Directory)
{
    if (!FSlateApplication::Get().IsRenderingOffScreen()) return;
    FTSTicker::GetCoreTicker().AddTicker(TEXT("ReservoirPausedFrames"), 0.f,
        [Weak = TWeakObjectPtr<APlayerController>(&Player), Directory, Step = 0, Time = 0.](float) mutable {
            APlayerController* PC = Weak.Get();
            if (!PC || !PC->GetWorld()) return false;
            UGameViewportClient* Client = PC->GetWorld()->GetGameViewport();
            if (!Client || !Client->Viewport) return false;
            switch (++Step)
            {
            case 1:
                TapViewport(*Client, EKeys::Escape);
                Time = PC->GetWorld()->GetTimeSeconds();
                break;
            case 3:
                FScreenshotRequest::RequestScreenshot(Directory / TEXT("pause_menu.png"), true, false, false);
                break;
            case 4:
                TapViewport(*Client, EKeys::F1);
                break;
            case 6:
                FScreenshotRequest::RequestScreenshot(Directory / TEXT("pause_clean.png"), true, false, false);
                break;
            case 7:
                const bool bFrozen = PC->IsPaused() && PC->GetWorld()->GetTimeSeconds() == Time;
                if (PC->IsPaused()) TapViewport(*Client, EKeys::Escape);
                UE_LOG(LogTemp, Display, TEXT("RESERVOIR_PAUSE frozen=%d resumed=%d"),
                    int32(bFrozen), int32(!PC->IsPaused()));
                return false;
            }
            return true;
        });
}

// Inspect replies from the real game viewport without sending any event to the desktop.
void CheckPointer(UReservoirViewportClient& Client, APlayerController& PC)
{
    FSceneViewport* Scene = Client.GetGameViewport();
    const auto Window = Client.GetWindow();
    if (!Scene || !Window || !PC.GetHUD() || !FSlateApplication::Get().IsRenderingOffScreen()) return;
    const auto Free = [&] {
        return PC.ShouldShowMouseCursor() && !Scene->HasMouseCapture() &&
            !Client.CaptureMouseOnLaunch() && !Client.ShouldAlwaysLockMouse() && !Client.IsInPermanentCapture();
    };
    const auto HeldOnly = [&] {
        return Client.GetMouseCaptureMode() == EMouseCaptureMode::CaptureDuringMouseDown &&
            Client.GetMouseLockMode() == EMouseLockMode::LockOnCapture && Client.HideCursorDuringCapture();
    };
    const bool bIdle = Free() && HeldOnly() && GetDefault<UInputSettings>()->bShouldFlushPressedKeysOnViewportFocusLost;
    const FGeometry Geometry = FGeometry::MakeRoot(FVector2f(1600,900), FSlateLayoutTransform());
    const FVector2f At(420,310);
    TSet<FKey> Held;
    auto Button = [&](FKey Key, bool bDown) {
        if (bDown) Held.Add(Key);
        else Held.Remove(Key);
        const FPointerEvent Pointer(0u, At, At, Held, Key, 0.f, FModifierKeysState());
        return bDown ? Scene->OnMouseButtonDown(Geometry, Pointer) : Scene->OnMouseButtonUp(Geometry, Pointer);
    };
    const auto Released = [](const FReply& Reply) {
        return Reply.ShouldReleaseMouse() && Reply.ShouldReleaseMouseLock();
    };
    int32 Releases = 0;
    for (const FKey First : {EKeys::LeftMouseButton, EKeys::RightMouseButton})
    {
        const FKey Other = First == EKeys::LeftMouseButton ? EKeys::RightMouseButton : EKeys::LeftMouseButton;
        Button(First, true);
        const bool bPressed = Scene->KeyState(First);
        if (Released(Button(First, false)) && bPressed && !Scene->KeyState(First)) ++Releases;
        Button(First, true);
        Button(Other, true);
        const FReply Partial = Button(First, false);
        const bool bKept = !Partial.ShouldReleaseMouse() && !Partial.ShouldReleaseMouseLock() && Scene->KeyState(Other);
        if (Released(Button(Other, false)) && bKept) ++Releases;
    }
    const auto Tap = [&](FKey Key) {
        const FKeyEvent Event(Key, FModifierKeysState(), 0u, false, 0u, 0u);
        Scene->OnKeyDown(Geometry, Event);
        Scene->OnKeyUp(Geometry, Event);
    };
    Client.CancelClick();
    const FKey Left = EKeys::LeftMouseButton;
    Button(Left, true);
    const bool bSilent = !Client.TakeFireClick();
    Button(Left, false);
    const bool bTap = bSilent && Client.TakeFireClick() && !Client.TakeFireClick();
    // Keep small movement within a click. Aiming with the right button must
    // still allow one left click, with the right button held after release.
    Button(EKeys::RightMouseButton, true);
    Button(Left, true);
    Scene->OnMouseMove(Geometry, FPointerEvent(0u, At + FVector2f(1, 1), At, Held, EKeys::Invalid, 0.f, FModifierKeysState()));
    Button(Left, false);
    const bool bAim = Client.TakeFireClick() && Scene->KeyState(EKeys::RightMouseButton);
    Button(EKeys::RightMouseButton, false);
    Button(Left, true);
    const FVector2f To = At + FVector2f(54, -18);
    Scene->OnMouseMove(Geometry, FPointerEvent(0u, To, At, Held, EKeys::Invalid, 0.f, FModifierKeysState()));
    Scene->OnMouseMove(Geometry, FPointerEvent(0u, At, To, Held, EKeys::Invalid, 0.f, FModifierKeysState()));
    Button(Left, false);
    const bool bDrag = !Client.TakeFireClick();

    // High precision mouse movement can be reported at frame end, even after release.
    const FInputDeviceId Device = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
    Button(Left, true);
    Client.InputAxis(FInputKeyEventArgs(Scene, Device, EKeys::MouseY, 32.f, 1.f/60.f, 1, 0u));
    Button(Left, false);
    const bool bDraggedY = !Client.TakeFireClick();
    Button(Left, true);
    Button(Left, false);
    Client.InputAxis(FInputKeyEventArgs(Scene, Device, EKeys::MouseX, -40.f, 1.f/60.f, 1, 0u));
    const bool bRaw = bDraggedY && !Client.TakeFireClick();
    const uint64 Now = FPlatformTime::Cycles64();
    Client.InputKey(FInputKeyEventArgs(Scene, Device, Left, IE_Pressed, Now));
    const uint64 Later = Now + uint64(.6 / FPlatformTime::GetSecondsPerCycle64());
    Client.InputKey(FInputKeyEventArgs(Scene, Device, Left, IE_Released, Later));
    const bool bHold = !Client.TakeFireClick();

    const bool bShown = PC.GetHUD()->bShowHUD;
    Tap(EKeys::F1);
    const bool bHidden = PC.GetHUD()->bShowHUD != bShown;
    Tap(EKeys::F1);
    Button(Left, true);
    Tap(EKeys::Escape);
    Button(Left, false);
    const FReply Selection = Button(Left, true);
    Button(Left, false);
    const bool bPaused = PC.IsPaused() && Free() && Client.GetMouseCaptureMode() == EMouseCaptureMode::NoCapture &&
        !Selection.GetMouseCaptor() && !Selection.GetMouseLockWidget() && !Selection.ShouldUseHighPrecisionMouse();
    const auto Menu = FindWidget(Window.ToSharedRef(), TEXT("ReservoirPause"));
    const auto ClickButton = [&](FName Name) {
#if !UE_BUILD_SHIPPING
        auto Widget = FindWidget(Window.ToSharedRef(), Name);
        if (Widget && Widget->GetType() == TEXT("SButton"))
            StaticCastSharedPtr<SButton>(Widget)->SimulateClick();
#endif
    };
    const bool bVisible = Menu && Menu->GetVisibility().IsVisible();
    ClickButton(TEXT("ScreenshotMode"));
    const bool bClean = bVisible && !Menu->GetVisibility().IsVisible() && PC.IsPaused() && Free();
    Tap(EKeys::F1);
    const bool bRestored = bClean && Menu->GetVisibility().IsVisible() && PC.IsPaused();
    Tap(EKeys::F1);
    Tap(EKeys::Escape);
    const bool bResumed = !PC.IsPaused() && Free() && HeldOnly() && !Client.TakeFireClick();
    Tap(EKeys::Escape);
    ClickButton(TEXT("ResumeGame"));
    const bool bMenu = bRestored && !PC.IsPaused() && Free() && HeldOnly() &&
        !FindWidget(Window.ToSharedRef(), TEXT("ReservoirPause")) && !Client.TakeFireClick();
    if (PC.IsPaused()) Tap(EKeys::Escape);
    const bool bHUD = bHidden && PC.GetHUD()->bShowHUD == bShown;

    // Seed the same pending request that Slate saves when switching apps mid-drag.
    Button(Left, true);
    Scene->SetPlayInEditorGetsMouseControl(true);
    Scene->OnViewportDeactivated(FWindowActivateEvent(FWindowActivateEvent::EA_Deactivate, Window.ToSharedRef()));
    const FReply Return = Scene->OnViewportActivated(FWindowActivateEvent(FWindowActivateEvent::EA_Activate, Window.ToSharedRef()));
    Button(Left, false);
    const bool bFreeOnReturn = Free() && !Return.GetMouseCaptor() && !Return.GetMouseLockWidget() &&
        !Return.ShouldUseHighPrecisionMouse() && !Client.TakeFireClick();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_MOUSE idle=%d releases=%d pause=%d hud=%d resume=%d refocus=%d"),
        int32(bIdle), Releases, int32(bPaused), int32(bHUD), int32(bResumed), int32(bFreeOnReturn));
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_CLICK tap=%d aim=%d drag=%d raw=%d hold=%d menu=%d"),
        int32(bTap), int32(bAim), int32(bDrag), int32(bRaw), int32(bHold), int32(bMenu));
}
}

bool FReservoirStudy::CheckCutSurface(UReservoirShard& Part) const
{
    // A stale triangle cook can support debris in mid-air and intercept
    // the next shell. Check the vertices Chaos actually registered, after
    // both the first and subsequent hits, including partial rock probes.
    TSet<FVector3f> Surface;
    for (int I=0; I<Part.GetNumSections(); ++I)
    {
        const auto* Section=Part.GetProcMeshSection(I);
        for (uint32 Id:Section->ProcIndexBuffer)
            Surface.Add(FVector3f(Section->ProcVertexBuffer[Id].Position));
    }
    int32 Matches=0, OffSurface=0;
    for (const auto& Mesh:Part.GetBodySetup()->TriMeshGeometries)
    {
        const auto& P=Mesh->Particles();
        for (int I=0; I<int(P.Size()); ++I)
        {
            if (Surface.Contains(FVector3f(P.GetX(I)))) ++Matches;
            else ++OffSurface;
        }
    }
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_CUT_SURFACE vertices=%d matched=%d outside=%d"),
           Surface.Num(),Matches,OffSurface);
    return OffSurface==0 && Matches>0 && Matches>=.95*Surface.Num();
}

bool FReservoirStudy::Start(FReservoirRun& Run)
{
    const bool bVerify = Mode == TEXT("verify_shots");
    const bool bShore = Mode == TEXT("shore");
    const bool bWall = Mode == TEXT("wall");
    if (!bVerify && !bShore && !bWall && !IsReference() && Mode != TEXT("play") &&
        Mode != TEXT("film") && Mode != TEXT("action")) return false;
    if (!bVerify && !FParse::Value(FCommandLine::Get(), TEXT("RWStudyDir="), Directory)) return false;
    if (Mode == TEXT("film") || Mode == TEXT("action"))
    {
        if (!FParse::Value(FCommandLine::Get(), TEXT("ResX="), CaptureSize.X) ||
            !FParse::Value(FCommandLine::Get(), TEXT("ResY="), CaptureSize.Y) ||
            CaptureSize.X <= 0 || CaptureSize.Y <= 0 || int64(CaptureSize.X)*9 != int64(CaptureSize.Y)*16)
            return false;
    }
    if (Directory.IsEmpty() || FPaths::IsRelative(Directory) || !GDynamicRHI ||
        !FString(GDynamicRHI->GetName()).Contains(TEXT("Metal"))) return false;
    IFileManager::Get().MakeDirectory(*Directory, true);
    if (!SetProfileValue(TEXT("r.VSync"), 0) || !SetProfileValue(TEXT("t.MaxFPS"), 0) ||
        !SetProfileValue(TEXT("t.IdleWhenNotForeground"), 0) ||
        !SetProfileValue(TEXT("r.DynamicRes.OperationMode"), 0)) return false;

    if (bShore || bWall)
    {
        Frame=bShore ? 2461 : 1970;
        return true;
    }

    if (IsReference())
    {
        const bool bLumen = Mode == TEXT("lumen");
        if (!SetProfileValue(TEXT("r.ScreenPercentage"), 100) ||
            !SetProfileValue(TEXT("r.DynamicGlobalIlluminationMethod"), bLumen ? 1 : 2) ||
            !SetProfileValue(TEXT("r.ReflectionMethod"), bLumen ? 1 : 2)) return false;
        if (bLumen && (!SetProfileValue(TEXT("r.Lumen.DiffuseIndirect.Allow"), 1) ||
                       !SetProfileValue(TEXT("r.Lumen.Reflections.Allow"), 1))) return false;
    }
    if (bVerify)
    {
        // Test releases need clear water across both objects' footprints.
        // Check the heights actually used for buoyancy, after rock placement.
        const FVector CenterCm = Reservoir::At(Basin, Run.Map.water);
        ridge::Lake::Sample Surface;
        for (int X=-4; X<=6; ++X)
        for (int Y=-7; Y<=7; ++Y)
        {
            const double East = .01 * CenterCm.Y + Y * ridge::Lake::spacing;
            const double North = .01 * CenterCm.X + X * ridge::Lake::spacing;
            if (!Run.Water.sample(North, East, Surface))
            {
                UE_LOG(LogTemp, Error, TEXT("Obstructed drop site at %.2f,%.2f"), North, East);
                return false;
            }
        }
    }
    if (Mode == TEXT("action"))
    {
        Frame = -45;
        const auto* Physics=UPhysicsSettings::Get();
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_PHYSICS substeps=%d max_dt=%.7f count=%d ccd=%d"),
            int32(Physics->bSubstepping),Physics->MaxSubstepDeltaTime,Physics->MaxSubsteps,int32(!Physics->bDisableCCD));
        CSV = TEXT("frame,take,x_m,z_m,speed_m_s,shot,wall_loose,wall_held,support_lost,wood,concrete,")
              TEXT("moved,pushed,entries,wood_wet,concrete_wet,wall_kg,travel_cm,wall_travel_cm,prop_travel_cm,below_bed_cm,wall_moved,")
              TEXT("wall_added,wall_impacts,wall_small_moved,wall_large_moved\n");
        return true;
    }
    if (Mode == TEXT("film"))
    {
        Frame = -45;
        CSV = TEXT("frame,weather,x_m,z_m,height_m,yaw_rad,speed_m_s,left_x_cm,left_z_cm,right_x_cm,right_z_cm,")
              TEXT("cam_x_cm,cam_y_cm,cam_z_cm,cam_pitch,cam_yaw,cam_roll,fov_deg\n");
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
    if (Frame == -10)
    {
        auto* Client = Cast<UReservoirViewportClient>(Run.Owner.GetWorld()->GetGameViewport());
        APlayerController* PC = Run.Owner.GetWorld()->GetFirstPlayerController();
        if (Client && PC) CheckPointer(*Client, *PC);
        Shot(TEXT("opening"));
    }

    // Advance combat VFX & projectiles smoothly every frame.
    // Send a single laser click through the game viewport after the arc shot.
    bool bFire = false;
    if (Frame == 273)
    {
        auto* Client = CastChecked<UReservoirViewportClient>(Run.Owner.GetWorld()->GetGameViewport());
        TapViewport(*Client, EKeys::LeftMouseButton);
        bFire = Client->TakeFireClick();
    }
    Run.Arsenal.Tick(Run, FixedDt, bFire);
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
        const FVector Impact = GroundWorld(-132.0, 1.4, 0.9);
        for (const auto& Cloud : Run.Arsenal.Clouds)
        {
            if (Cloud.Gas.empty() || !Cloud.Volume->IsVisible()) continue;
            if (FVector::DistSquared(Cloud.Center,Impact)>FMath::Square(1500.)) continue;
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

    // A single laser pulse and arc against the lakeside fort.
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
        if (bLit != (Frame == 275)) { Run.Fail(TEXT("Laser pulse did not light or expire")); return; }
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
    if (Frame == 315)
    {
        Shot(TEXT("08_plan3_ridge_assets"));
        int32 Loose=0, Held=0, Moved=0;
        for (const auto& P : Run.Arsenal.Props)
        {
            if (!P.FragmentOf || !IsValid(P.Mesh)) continue;
            if (P.FragmentOf==Run.Arsenal.MeshFortWall)
            {
                if (P.Mesh->IsSimulatingPhysics()) ++Loose;
                else ++Held;
            }
            if (P.Mesh->IsSimulatingPhysics() && FVector::Dist(P.RestCenter,P.Mesh->Bounds.Origin)>15.) ++Moved;
        }
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_DAMAGE loose=%d held=%d lost_support=%d moved=%d"),
            Loose,Held,Run.Arsenal.LostSupport,Moved);
    }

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

    const FVector Surface = Reservoir::At(Basin, Run.Map.water);
    if (Frame == 500)
        SetCamLookAt(Reservoir::At({Basin.x - 2., Basin.z + 10.}, Run.Map.water + 5.2), Surface, 48.);
    if (Frame == 545) Shot(TEXT("basin"));
    if (Frame == 547)
    {
        const int32 Before = Run.Arsenal.Spray.Num();
        Run.Arsenal.FireAtPoint(Run, 2, Surface, true);
        const int32 Added = Run.Arsenal.Spray.Num() - Before;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SPLASH existing=%d impact=%d"), Before, Added);
        if (!Before || Added <= 0)
        {
            Run.Fail(TEXT("Missing water impact spray alongside the waterfall"));
            return;
        }
    }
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
        SetCamLookAt(BasinView(Run.Map.water), Surface, 43.);
    }
    if (Frame >= 1140 && Frame < 1600 && !bFloatingShot)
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
            // The intact control has a different shape and buoyancy path.
            // Release a second real barrier in fragments over open water.
            auto& A=Run.Arsenal;
            auto* Test=A.Props.FindByPredicate([&](const FDestructibleProp& P) {
                return &P!=Concrete && IsValid(P.Mesh) && P.IntactMesh()==A.MeshBarrierScan;
            });
            if (!Test) { Run.Fail(TEXT("Missing concrete fragment test")); return; }
            Drop(*Test,Surface+FVector(220.,0.,0.),0.);
            if (!A.BreakApart(Run,*Test,Test->Mesh->Bounds.Origin))
            {
                Run.Fail(TEXT("Concrete did not fracture over the lake"));
                return;
            }
            // BreakApart appends to Props and may move both controls.
            Crate=FindBody(Run,A.MeshCrateScan);
            Concrete=FindBody(Run,A.MeshBarrierScan);
            if (!Crate || !Concrete) { Run.Fail(TEXT("Lost drop controls")); return; }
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
            int32 Pieces=0, Sunk=0;
            double MeanDepth=0., Kg=0.;
            for (const auto& P : Run.Arsenal.Props)
            {
                if (P.FragmentOf!=Run.Arsenal.MeshBarrierScan || !IsValid(P.Mesh)) continue;
                const double Below=Surface.Z-P.Mesh->GetCenterOfMass().Z;
                ++Pieces;
                Sunk+=Below>20. && P.Immersion>.98f;
                MeanDepth+=P.MassKg*Below;
                Kg+=P.MassKg;
            }
            MeanDepth/=FMath::Max(1.,Kg);
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SINK pieces=%d sunk=%d mass_kg=%.3f depth_cm=%.2f"),
                Pieces,Sunk,Kg,MeanDepth);
            if (Pieces<2 || Sunk!=Pieces || MeanDepth<110.)
            {
                Run.Fail(TEXT("Detached concrete remained at the surface"));
                return;
            }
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
        const auto* JetMesh=Run.Stream ? Run.Stream->GetProcMeshSection(0) : nullptr;
        FLinearColor FlightTime;
        const bool bFlow = JetMesh && JetMesh->bSectionVisible && Run.Stream->IsVisible() &&
            Run.Stream->GetMaterial(0)==Run.GateMaterial &&
            JetMesh->ProcVertexBuffer.Num()==int32(Run.Liquid.vertices.size()) &&
            JetMesh->ProcIndexBuffer.Num()==int32(Run.Liquid.triangles.size()) &&
            Bound(Run.GateMaterial, TEXT("RippleField"), Run.Ripples) &&
            Run.GateMaterial->GetVectorParameterValue(FMaterialParameterInfo(TEXT("FlightTime")), FlightTime) &&
            FMath::IsNearlyEqual(FlightTime.R, float(Run.Water.secondsSinceStep()), 1.e-5f) &&
            FlightTime.R > FlightTime.G &&
            Bound(Run.LakeMaterial, TEXT("PoolField"), Run.Outflow) &&
            Bound(Run.LakeMaterial, TEXT("PreviousPool"), Run.PreviousOutflow) &&
            Run.Outflow != Run.PreviousOutflow;
        if (Run.Water.spillway.field().empty())
        {
            Run.Fail(TEXT("Missing spillway field"));
            return;
        }
        const auto Jet = Run.Water.spillway.impact(ridge::Spillway::lanes/2);
        const auto& Gate=Run.Water.spillway;
        const auto& Pool=Gate.receiver();
        int32 Rising=0,Down=0;
        for (const auto& Q:Pool.water())
        {
            Rising+=Q.p.z>0 && Q.v.z>1.2f;
            Down+=Q.p.z<-.1f && Q.v.z<-1.5f;
        }
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_FLIP particles=%d rising=%d down=%d before=%.4f after=%.4f ")
            TEXT("vertices=%d triangles=%d passed_m3=%.5f"),
            int32(Pool.water().size()),Rising,Down,Pool.divergenceBefore,Pool.divergenceAfter,
            int32(Run.Liquid.vertices.size()),int32(Run.Liquid.triangles.size()/3),Pool.exchanged());
        int32 Gaps=0, Falling=0;
        for (int I=0; I<ridge::Spillway::lanes; ++I)
            Gaps+=Gate.field()[(Gate.landingRow()-2)*ridge::Spillway::lanes+I].film<0;
        for (const auto& Drop : Run.Arsenal.Spray)
            Falling+=Drop.Pos.Z>100.*(Run.Map.water+.65) && Drop.Velocity.Z<-300.;
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_PLUNGE step_cm=%.3f openings=%d falling=%d peak_cm=%.2f"),
            ridge::Spillway::cell*100., Gaps, Falling, *std::max_element(Gate.pool().begin(),Gate.pool().end())*100.);
        ridge::Lake::Sample Mix;
        const bool bWet = Run.Water.sample(Jet.x-.45, Jet.y, Mix);
        UE_LOG(LogTemp, Display,
            TEXT("RESERVOIR_WAVES fields=%d mips=%d,%d gate=%d wet=%d flow=%.4f current=%.4f foam=%.4f spray=%d froth_m=%.4f"),
            bWaves, Run.Chop->GetNumMips(), Run.Ripples->GetNumMips(), bFlow, bWet,
            Run.Water.spillway.discharge(), Mix.currentX, Mix.foam, Run.Arsenal.Spray.Num(), Mix.froth);
        Shot(TEXT("spillway"));
    }
    // Inspect reflected light on the same worn paint under two solar angles.
    if (Frame == 1805)
    {
        Run.Reset();
        Run.ApplyWeather(0);
        const auto& HullPose = Run.Hull->GetComponentTransform();
        const FVector Target = HullPose.GetLocation() + FVector(0.,0.,125.);
        SetCamLookAt(Target + HullPose.TransformVectorNoScale(FVector(-415.,-625.,140.)), Target, 37.);
    }
    if (Frame == 1880) Shot(TEXT("tank_sunset"));
    if (Frame == 1882) Run.ApplyWeather(1);
    if (Frame == 1957) Shot(TEXT("tank_noon"));
    // Two shells against the same masonry without a reset between them.
    // Pick the second aim point from what is still bearing load after impact.
    if (Frame == 1970)
    {
        Run.Reset();
        Run.ApplyWeather(1);
        SetCamLookAt(GroundWorld(-124.8,-3.2,3.62), GroundWorld(-132.44,1.96,1.25), 35.);
    }
    if (Frame == 2000) Run.Arsenal.FireAtPoint(Run, 0, GroundWorld(-132.6,1.92,1.36), false);
    if (Frame == 2220 || Frame == 2450)
    {
        auto& A=Run.Arsenal;
        const FDestructibleProp* Target=nullptr;
        double HeldKg=0.;
        int32 Loose=0, Sleeping=0, MovedAgain=0;
        for (const auto& P : A.Props)
        {
            if (!IsValid(P.Mesh) || P.FragmentOf!=A.MeshFortWall || P.bFooting) continue;
            if (P.Mesh->IsSimulatingPhysics())
            {
                ++Loose;
                const bool bSleeping=!P.Mesh->RigidBodyIsAwake();
                Sleeping+=bSleeping;
                // Track the same surviving bodies. A new chip replacing an
                // older stone is not evidence that a sleeping stone woke up.
                const TWeakObjectPtr<UMeshComponent> Key(P.Mesh);
                if (Frame==2220 && bSleeping) SleepingStones.Add(Key,P.Mesh->GetComponentLocation());
                if (const FVector* Rest=SleepingStones.Find(Key))
                    MovedAgain+=FVector::DistSquared(*Rest,P.Mesh->GetComponentLocation())>1.;
                continue;
            }
            HeldKg+=P.MassKg;
            if (!Target || P.MassKg>Target->MassKg) Target=&P;
        }
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_SETTLING shot=%d loose=%d sleeping=%d moved_again=%d"),
            Frame==2220 ? 1 : 2,Loose,Sleeping,MovedAgain);
        if (Frame==2220)
        {
            if (!Target) { Run.Fail(TEXT("No remaining wall for a second shell")); return; }
            Shot(TEXT("wall_once"));
            StandingKg=HeldKg;
            Run.Arsenal.FireAtPoint(Run,0,Target->Mesh->Bounds.Origin,false);
        }
        else
        {
            Shot(TEXT("wall_twice"));
            UE_LOG(LogTemp,Display,TEXT("RESERVOIR_REHIT before_kg=%.2f after_kg=%.2f walls=%d"),
                StandingKg,HeldKg,A.BrokenWalls.Num());
            if (HeldKg>=StandingKg || A.BrokenWalls.Num()!=1)
            { Run.Fail(TEXT("Second shell did not break the remaining wall")); return; }
        }
    }
    if (Frame == 2460)
    {
        if (Mode==TEXT("verify_shots") && !bFloatingShot) { Run.Fail(TEXT("Missing buoyancy check")); return; }
        Run.Reset();
        if (!Run.Arsenal.Clouds.IsEmpty() || !Run.Arsenal.Spray.IsEmpty())
        {
            Run.Fail(TEXT("Spray or plume volumes survived reset"));
            return;
        }
        if (Run.Arsenal.PendingWallCut || Run.Arsenal.PendingRockCut || !Run.Arsenal.BrokenWalls.IsEmpty() ||
            Run.Arsenal.AddedWallPieces || Run.Arsenal.WallImpacts ||
            Run.Arsenal.FragmentEntries || Run.Arsenal.LostSupport ||
            Run.Arsenal.Props.ContainsByPredicate([](const FDestructibleProp& P) {
                return P.Immersion != 0. || P.FragmentOf || !IsValid(P.Mesh);
            }))
        {
            Run.Fail(TEXT("Damage or immersion survived reset"));
            return;
        }
    }

    // The final views can be repeated independently during look development.
    // Keep the steel span in frame and the camera fixed for both exposures.
    auto Lake=[&](double X,double Z,double H) {return Reservoir::At({X,Z},Run.Map.water+H);};
    if (Frame==2461)
    {
        Run.ApplyWeather(0);
        SetCamLookAt(Lake(-84.,-43.,3.35),Lake(-63.5,-68.,1.30),33.);
    }
    if (Frame==2530 || Frame==2567)
    {
        int32 Count=0;
        double Square=0.,Slope=0.,Speed=0.;
        for (int32 J=0; J<100; ++J)
        for (int32 I=0; I<100; ++I)
        {
            ridge::Lake::Sample P,Q;
            const double X=54.+I*.1,Y=-77.+J*.1;
            if (!Run.Water.sample(X,Y,P) || !Run.Water.sample(X+.1,Y,Q)) continue;
            Square+=P.elevation*P.elevation;
            Slope+=FMath::Square((Q.elevation-P.elevation)/.1);
            Speed+=P.verticalSpeed*P.verticalSpeed;
            ++Count;
        }
        if (!Count) { Run.Fail(TEXT("Missing water in front of the aqueduct")); return; }
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_BRIDGE count=%d height_mm=%.4f slope=%.6f velocity_mm_s=%.4f"),
            Count,1000.*FMath::Sqrt(Square/Count),FMath::Sqrt(Slope/Count),1000.*FMath::Sqrt(Speed/Count));
        Shot(Frame==2530 ? TEXT("bridge") : TEXT("bridge_later"));
    }
    if (Frame==2568) SetCamLookAt(Lake(-126.,-24.,3.6),Lake(-62.,-118.,2.2),50.);
    if (Frame==2613) Shot(TEXT("shoreline"));
    if (Frame==2614) SetCamLookAt(Lake(-126.8,-31.6,2.25),Lake(-133.6,-41.9,2.),42.);
    if (Frame==2660) Shot(TEXT("outcrop"));
    if (Frame==2661)
    {
        Run.ApplyWeather(1);
        SetCamLookAt(Lake(-106.,-91.,4.6),Lake(-85.,-179.,30.6),48.);
    }
    if (Frame==2707) Shot(TEXT("power_station"));
    if (Frame==2708)
    {
        Run.ApplyWeather(1);
        SetCamLookAt(Lake(-96.95,-114.8,1.68),Lake(-99.6,-119.6,1.38),46.);
    }
    if (Frame==2767) Shot(TEXT("gate_side"));
    if (Frame==2768)
    {
        Run.ApplyWeather(0);
        SetCamLookAt(Lake(-146.,-51.,4.1),Lake(-172.,-80.75,3.6),40.);
    }
    if (Frame==2814) Shot(TEXT("causeway"));
    if (Frame==2851) Shot(TEXT("causeway_later"));
    if (Frame==2852)
        if (auto* PC = Run.Owner.GetWorld()->GetFirstPlayerController()) CheckPausedFrames(*PC, Directory);
    if (Frame==2854 || (Frame==2460 && Mode==TEXT("wall")))
    {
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
    constexpr int32 Duration = 14 * 30, Takes = 3;
    constexpr double Dt = 1./30.;
    if (View == Takes)
    {
        if (!HasImage(Directory, FString::Printf(TEXT("film_%04d"), Takes*Duration - 1)))
        {
            if (++Frame >= 0) Run.Fail(TEXT("Missing final driving frame"));
            return;
        }
        const auto Utf8 = StringCast<UTF8CHAR>(*CSV);
        if (!WritePosixFile(Directory / TEXT("drive.csv"), Utf8.Get(), size_t(Utf8.Length())))
        {
            Run.Fail(TEXT("Could not save the drive recording"));
            return;
        }
        Run.bReady = false;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_COMPLETE film frames=%d"), Takes*Duration);
        FPlatformMisc::RequestExitWithStatus(false, 0, TEXT("Reservoir film complete"));
        return;
    }

    // Warm up lighting after the cut and start rolling before the first
    // recorded frame. Once moving there are no cuts or pose resets in a take.
    if (Frame == -45)
    {
        Run.Reset();
        // Rear at sunset, then the same side camera at midday and sunset.
        Run.ApplyWeather(View == 1 ? 1 : 0);
    }
    auto& M = Run.Motion;
    const double Time = Frame * Dt;
    const auto Controls = Frame < -11 ? ridge::Controls{} : DriveInput(M, Time);
    const FTransform LastLink = Run.Links[0], LastHub = Run.Hubs[0];
    Run.AdvanceVehicle(Controls, Dt, false);
    if (!Run.bReady) return;

    // Stabilise the camera with the horizon, leaving the suspension, pitch
    // and track movement visible. The second camera passes over the water.
    const auto Ease = [Time](double Begin, double End) {
        return FMath::SmoothStep(Begin, End, Time);
    };
    const double Approach = Ease(.65, 4.92);
    const double Bend = Ease(5.65, 10.57);
    const double Bank = Ease(10.47, 13.95);
    const double Rise = Ease(2.54, 6.6) - Ease(8.78, 11.8);
    const bool bSide = View != 0;
    const double Angle = !bSide ?
        -.76 + 1.15*Approach - 1.47*Bend + .18*Bank :
        -1.36 + 1.77*Approach - 3.18*Bend - .56*Bank;
    const double Radius = bSide ? 7.7 + 1.28*Rise : 8.6 - .86*Bank;
    const double Height = bSide ? 2.12 + 3.65*Rise : 3.64 + 1.34*Rise - .17*Bank;
    // Leave room for the barrel as the camera drops alongside the hull.
    const double Lead = bSide ? .63 + .40*Bank : .63;
    const double VerticalFov = bSide ?
        40.3 + 5.8*(Ease(5.6, 8.3) - Ease(10., 12.)) + 6.*Bank : 39. + 2.5*Rise;
    const auto Offset = ridge::Point{std::sin(Angle), std::cos(Angle)} * Radius;
    const auto Aim = M.hull + ridge::forward(M.yaw) * Lead;
    const FVector Eye = Reservoir::At(M.hull + Offset, M.floor + Height);
    const FVector Target = Reservoir::At(Aim, M.floor + 1.28 - (bSide ? .10*Rise : 0.));
    Run.Camera.SetWorldLocationAndRotation(Eye, (Target - Eye).Rotation());
    Reservoir::Lens(Run.Camera, VerticalFov);

    if (Frame >= 0)
    {
        FTransform Link, Hub;
        if (!Run.Treads->GetInstancePrevTransform(0, Link) || !Link.Equals(LastLink, 1.e-4) ||
            !Run.Wheels->GetInstancePrevTransform(0, Hub) || !Hub.Equals(LastHub, 1.e-4))
        {
            Run.Fail(TEXT("Missing or stale track and wheel motion history"));
            return;
        }
        if (M.stopped || M.speed < 1. || !Run.Map.clear(M.hull, M.yaw, true))
        {
            Run.Fail(TEXT("Driving take stopped or left the road"));
            return;
        }
        const int32 Index = View*Duration + Frame;
        const FVector Hull = Run.Hull->GetComponentLocation();
        const FVector Left = Run.Links[0].GetLocation();
        const FVector Right = Run.Links[Run.Scout.shoes].GetLocation();
        const FVector Camera = Run.Camera.GetComponentLocation();
        const FRotator Rotation = Run.Camera.GetComponentRotation();
        CSV += FString::Printf(
            TEXT("%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f,%.4f,%.4f,%.4f,")
            TEXT("%.4f,%.4f,%.4f,%.5f,%.5f,%.5f,%.5f\n"),
            Index, Run.WeatherIndex, Hull.Y*.01, -Hull.X*.01, Hull.Z*.01, M.yaw, M.speed,
            Left.X, Left.Z, Right.X, Right.Z, Camera.X, Camera.Y, Camera.Z,
            Rotation.Pitch, Rotation.Yaw, Rotation.Roll, double(Run.Camera.FieldOfView));
        Still(Directory, FString::Printf(TEXT("film_%04d"), Index));
    }
    if (++Frame == Duration)
    {
        Frame = -45;
        ++View;
    }
}

// Exercise the player's vehicle, gun and Chaos scene. The only directed
// transforms are the cameras. Each take starts from the normal reset.
void FReservoirStudy::TickAction(FReservoirRun& Run)
{
    constexpr int32 Duration[] = {210,180,210,150,300,300,120,120,105,105};
    constexpr int32 PreRoll[] = {45,45,211,45,45,286,45,45,45,45};
    static_assert(UE_ARRAY_COUNT(Duration)==UE_ARRAY_COUNT(PreRoll));
    constexpr double Dt=1./30.;
    // Allow an editor iteration to start on the relevant take. Production
    // validation still requires every frame, in order, beginning at zero.
#if WITH_EDITOR
    if (View==0 && Frame==-PreRoll[0])
    {
        int32 Start=0;
        if (FParse::Value(FCommandLine::Get(),TEXT("RWActionStart="),Start) &&
            Start>0 && Start<UE_ARRAY_COUNT(Duration))
        {
            for (int32 I=0; I<Start; ++I) Captured+=Duration[I];
            View=Start;
            Frame=-PreRoll[View];
        }
    }
#endif
    if (View==UE_ARRAY_COUNT(Duration))
    {
        if (!HasImage(Directory,FString::Printf(TEXT("film_%04d"),Captured-1)))
        {
            if (++Frame>45) Run.Fail(TEXT("Missing action frame"));
            return;
        }
        Run.Reset();
        if (!CheckShoreRocks(Run))
        {
            Run.Fail(TEXT("Shoreline rock collision or fracture failed"));
            return;
        }
        const auto Utf8=StringCast<UTF8CHAR>(*CSV);
        if (!WritePosixFile(Directory/TEXT("action.csv"),Utf8.Get(),size_t(Utf8.Length())))
        {
            Run.Fail(TEXT("Could not save action measurements"));
            return;
        }
        Run.bReady=false;
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_COMPLETE action frames=%d"),Captured);
        FPlatformMisc::RequestExitWithStatus(false,0,TEXT("Action capture complete"));
        return;
    }
    auto& A=Run.Arsenal;
    auto& M=Run.Motion;
    if (Frame==-PreRoll[View])
    {
        TArray<FReservoirArsenal::FCutRock> Cut=Run.Arsenal.CutRocks;
        Run.Reset();
        for (const auto& Original : Cut)
        {
            bool bRestored=Original.Original->IsVisible() && Original.Original->IsCollisionEnabled();
            if (auto* ISM=Cast<UInstancedStaticMeshComponent>(Original.Original))
            {
                FTransform Restored;
                bool bFound=false;
                for (int32 N=0;N<ISM->GetInstanceCount();++N)
                    if (ISM->GetInstanceTransform(N,Restored,true) && Restored.Equals(Original.Placement,.01))
                        { bFound=true; break; }
                bRestored &= bFound;
            }
            if (!bRestored || !Run.Arsenal.CutRocks.IsEmpty())
            {
                Run.Fail(TEXT("Rock collision or placement not restored"));
                return;
            }
        }
        Run.ApplyWeather(View==0 || View==6 || View==7 || View==9 ? 0 : 1);
        if (A.Pushed || A.LostSupport || A.FragmentEntries || A.AddedWallPieces || A.WallImpacts || !A.BrokenWalls.IsEmpty())
        {
            Run.Fail(TEXT("Damage survived action reset"));
            return;
        }
    }
    const double T=FMath::Max(0.,Frame*Dt);
    const double Phase=FMath::Clamp(double(Frame)/Duration[View],0.,1.);
    auto Site=[&](double X,double Z,double Lift) {
        return Reservoir::At({X,Z},Run.GroundContact({X,Z})+Lift);
    };
    auto Lake=[&](double X,double Z,double Height) {
        return Reservoir::At({X,Z},Run.Map.water+Height);
    };
    auto Camera=[&](FVector Eye,FVector Target,double Fov) {
        Run.Camera.SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());
        Reservoir::Lens(Run.Camera,Fov);
    };
    auto Aim=[&](const FVector& Target) {
        const FVector Dir=Target-Run.Gun->GetComponentLocation();
        const FVector Local=Run.Hull->GetComponentTransform().InverseTransformVectorNoScale(Dir);
        M.look(-std::atan2(Dir.Y,Dir.X)-M.view,std::atan2(Local.Z,Local.Size2D())-M.pitch,false);
    };
    ridge::Controls Input;
    FVector Target=FVector::ZeroVector;
    bool Fire=false;
    if (View==0)
    {
        // Stay on the road while tracking the exposed end of the wall.
        Target=Site(-132.6,1.92,1.36);
        Aim(Target);
        Input.viewDrive=false;
        if (Frame>=-13 && T<3.24) Input.throttle=.56;
        if (T>=3.24) Input.brake=true;
        Fire=Frame==76;
    }
    if (View==1)
    {
        M.look(.246-M.view,0.,false);
        if (Frame>=-13 && T<4.7) Input.throttle=.86;
    }
    if (View==2 || View==5)
    {
        // Start the approach at the ridge, then turn towards the lake.
        const double Route=(Frame+PreRoll[View]-45)*Dt;
        Target=View==2 ? Site(-131.6,-28.7,.48) : Lake(-124.12,-42.2,.56);
        if (Route>=-11.*Dt && Route<7.1) Input=DriveInput(M,Route);
        if (Route>=7.1)
        {
            Aim(Target);
            Input.viewDrive=false;
            if (Route<8.31) Input.throttle=.54;
        }
        Fire=View==2 ? Frame==72 : Frame==28 || Frame==104;
    }
    Run.AdvanceVehicle(Input,Dt,false);
    if (!Run.bReady) return;
    if (Fire) A.FireAtPoint(Run,0,Target);
    const auto Tank=[&](double X,double Z,double H) {
        return Reservoir::At({M.hull.x+X,M.hull.z+Z},M.floor+H);
    };
    if (View==0)
    {
        if (Frame<=77)
            Camera(Tank(-4.3+1.48*T,8.2,3.05+.48*T),FMath::Lerp(Tank(0.,-.8,1.46),Target,.15),42.);
        else
            Camera(Site(-122.3-.36*T,-1.52-.25*T,3.62),Site(-132.44,1.96,1.25),35.);
    }
    else if (View==1)
    {
        Camera(Tank(7.6+.23*T,-4.15+1.07*T,2.0+.26*T),Tank(-.45,-.6-.19*T,1.14),44.);
    }
    else if (View==2)
    {
        if (Frame<48)
            Camera(Tank(-4.8+1.19*T,7.85,3.25+.65*T),FMath::Lerp(Tank(0.,-.8,1.47),Target,.15),42.);
        else
            Camera(Lake(-137.1+.23*T,-34.1-.26*T,2.25),Lake(-130.4,-29.95,.61),40.);
    }
    else if (View==3)
    {
        Camera(Lake(-122.25+4.2*Phase,-26.98-1.42*Phase,2.26-1.13*Phase),
               Lake(-117.35-5.9*Phase,-31.8-9.7*Phase,-.32+2.15*Phase),46.);
    }
    else if (View==4)
    {
        if (Frame==120 || Frame==290)
        {
            int32 Rising=0;
            for (const auto& D : A.Spray) Rising+=D.Velocity.Z>50.;
            double Extinction=0.;
            for (const auto& V : A.GasField) Extinction+=V.extinction;
            int32 Visible=0, Hot=0;
            for (const auto& C : A.Clouds)
            {
                Visible+=C.Volume->IsVisible();
                Hot+=C.Heat->IsVisible();
            }
            UE_LOG(LogTemp,Display,TEXT("RESERVOIR_SPRAY drops=%d rising=%d volumes=%d hot=%d extinction=%.4f"),
                A.Spray.Num(),Rising,Visible,Hot,Extinction);
        }
        if (Frame<150)
            Camera(Lake(-105.6+8.68*Phase,-110.2-6.8*Phase,1.5+2.76*Phase),
                   Lake(-99.81,-119.2,1.48-1.12*Phase),38.);
        else
        {
            const auto& Gate=Run.Water.spillway;
            const double S=2.*Phase-1., X=Gate.landingY(), Z=-Gate.landingX();
            Camera(Lake(X+3.25-1.18*S,Z+4.46-1.24*S,1.14+1.66*S),
                   Lake(X+.31,Z-.69+.41*S,1.25-.48*S),48.);
        }
    }
    else if (View==5)
    {
        if (Frame<30)
            Camera(Tank(-3.4+.95*T,5.25,3.55),FMath::Lerp(Tank(0.,-.8,1.75),Target,.28),43.);
        else
            Camera(Lake(-120.55-2.78*Phase,-32.7-2.57*Phase,2.15-1.12*Phase),Target,42.);
    }
    else if (View==6 || View==7)
    {
        // Hold still long enough to isolate the moving reflection, then
        // cross the light so its position changes relative to the piers.
        const double S=FMath::SmoothStep(1.5,4.,T);
        if (View==6)
            Camera(Lake(-146.-4.2*S,-51.-1.65*S,4.1-1.15*S),Lake(-172.,-80.75,3.6-.9*S),40.);
        else
            Camera(Lake(-84.+2.4*S,-43.-1.64*S,3.35-1.17*S),Lake(-63.5,-68.,1.30-.4*S),33.);
    }
    else if (View==8)
    {
        Camera(Lake(-109.+6.*Phase,-91.-3.*Phase,4.6+3.2*Phase),
               Lake(-85.,-179.,30.6+3.*Phase),48.);
    }
    else
    {
        Camera(Lake(-125.6-1.7*Phase,-24.-1.45*Phase,2.94+1.74*Phase),
               Lake(-62.,-118.,2.2+3.2*Phase),50.);
    }
    if (Frame>=0)
    {
        int32 Loose=0,Held=0,Wood=0,Stone=0,Moved=0,WetWood=0,WetStone=0;
        int32 Sunk=0;
        double SunkMass=0., Deepest=0.;
        const bool bLastShore=View==2 && Frame+1==Duration[View];
        double Travel=0.,Mass=0.,WallTravel=0.,PropTravel=0.,BelowBed=0.;
        int32 WallMoved=0,SmallMoved=0,LargeMoved=0;
        for (const auto& P : A.Props)
        {
            if (!IsValid(P.Mesh)) continue;
            const double D=FVector::Dist(P.RestCenter,P.Mesh->Bounds.Origin);
            const bool Active=P.Mesh->IsSimulatingPhysics();
            if (Active)
            {
                const FVector C=P.Mesh->GetCenterOfMass();
                const double Depth=Run.GroundContact({C.Y*.01,-C.X*.01})*100.-C.Z;
                if (Depth>20. && Depth>BelowBed)
                    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_PENETRATION frame=%d body=%s cm=%.2f at=%s"),
                        Captured,*P.Mesh->GetName(),Depth,*C.ToString());
                BelowBed=FMath::Max(BelowBed,Depth);
            }
            if (!P.FragmentOf)
            {
                if (P.IntactMesh()!=A.MeshTimber && Active)
                    PropTravel=FMath::Max(PropTravel,D);
                continue;
            }
            if (Active && D>15.) ++Moved;
            Travel=FMath::Max(Travel,D);
            if (P.FragmentOf==A.MeshFortWall)
            {
                if (Active)
                {
                    ++Loose;
                    if (D>15.)
                    {
                        ++WallMoved;
                        SmallMoved+=P.MassKg<15.f;
                        LargeMoved+=P.MassKg>45.f;
                    }
                }
                else ++Held;
                // Anchored bodies are kinematic. Read their configured mass
                // through the physics body, which supports both states.
                if (const FBodyInstance* Body=P.Mesh->GetBodyInstance()) Mass+=Body->GetBodyMass();
                WallTravel=FMath::Max(WallTravel,D);
            }
            if (P.FragmentOf==A.MeshCrateScan) { ++Wood; WetWood+=P.Immersion>.05f; }
            if (P.FragmentOf==A.MeshBarrierScan)
            {
                ++Stone;
                WetStone+=P.Immersion>.05f;
                if (bLastShore && Active && P.Immersion>.98f)
                {
                    const FVector C=P.Mesh->GetCenterOfMass();
                    ridge::Lake::Sample Water;
                    if (!Run.Water.sample(C.X*.01,C.Y*.01,Water)) continue;
                    const double Depth=(Run.Map.water+Water.elevation)*100.-C.Z;
                    if (Depth<=0.) continue;
                    ++Sunk;
                    SunkMass+=P.MassKg;
                    Deepest=FMath::Max(Depth,Deepest);
                }
            }
        }
        if (bLastShore)
        {
            CheckShoreSupport(Run);
            UE_LOG(LogTemp,Display,TEXT("RESERVOIR_SHORE_SINK wet=%d submerged=%d mass_kg=%.3f max_depth_cm=%.3f"),
                WetStone,Sunk,SunkMass,Deepest);
        }
        if (View==5 && Frame+1==Duration[View]) CheckShoreSupport(Run,true);
        CSV += FString::Printf(
            TEXT("%d,%d,%.5f,%.5f,%.4f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%.2f,%.3f,%.3f,%.3f,%.3f,%d,%d,%d,%d,%d\n"),
            Captured,View,M.hull.x,M.hull.z,M.speed,int32(Fire),Loose,Held,A.LostSupport,
            Wood,Stone,Moved,A.Pushed,A.FragmentEntries,WetWood,WetStone,Mass,Travel,WallTravel,PropTravel,BelowBed,WallMoved,
            A.AddedWallPieces,A.WallImpacts,SmallMoved,LargeMoved);
        Still(Directory,FString::Printf(TEXT("film_%04d"),Captured++));
    }
    if (++Frame==Duration[View])
    {
        ++View;
        Frame=View==UE_ARRAY_COUNT(Duration) ? 0 : -PreRoll[View];
    }
}

void FReservoirStudy::Tick(FReservoirRun& Run)
{
    const auto* Client = Run.Owner.GetWorld()->GetGameViewport();
    if (!Client || !Client->Viewport || Client->Viewport->GetSizeXY() != CaptureSize)
    {
        Run.Fail(TEXT("Viewport dimensions differ from the requested capture size."));
        return;
    }
    if (Mode == TEXT("verify_shots") || Mode == TEXT("shore") || Mode == TEXT("wall"))
    {
        TickVerifyShots(Run);
        return;
    }

    const double Now = FPlatformTime::Seconds();
    if (Mode == TEXT("action"))
    {
        TickAction(Run);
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
