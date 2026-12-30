#pragma once

#include "CoreMinimal.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "ReservoirPawn.generated.h"

class UCameraComponent;
struct FReservoirRun;

UCLASS()
class UReservoirViewportClient final : public UGameViewportClient
{
    GENERATED_BODY()

public:
    void SetGameControls(APlayerController& PC, bool bPlaying);
    void CancelClick();
    bool IsClickCandidate(uint64 Now) const;
    bool TakeFireClick();
    virtual void LostFocus(FViewport* InViewport) override;
    virtual void Deactivated(FViewport* InViewport, const FWindowActivateEvent& Event) override;
    virtual bool InputKey(const FInputKeyEventArgs& Args) override;
    virtual bool InputAxis(const FInputKeyEventArgs& Args) override;
    virtual void MouseMove(FViewport* InViewport, int32 X, int32 Y) override;
    virtual void CapturedMouseMove(FViewport* InViewport, int32 X, int32 Y) override;

private:
    void CheckDrag(FViewport* InViewport);
    uint64 ClickStart = 0;
    FIntPoint ClickOrigin = FIntPoint::ZeroValue;
    FVector2D MouseTravel = FVector2D::ZeroVector;
    bool bPendingClick = false;
    TSharedPtr<SWidget> PauseMenu;
    FReply TogglePause();
    FReply ToggleInterface();
};

UCLASS()
class AReservoirGameMode final : public AGameModeBase
{
    GENERATED_BODY()

public:
    AReservoirGameMode();
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
};

UCLASS()
class AReservoirPawn final : public APawn
{
    GENERATED_BODY()

public:
    AReservoirPawn();
    virtual void PawnClientRestart() override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    void ResetLookInput();
    const FReservoirRun* GetRun() const { return Run.Get(); }

private:
    UPROPERTY()
    TObjectPtr<UCameraComponent> Camera;
    TSharedPtr<FReservoirRun> Run;
};

UCLASS()
class AReservoirHUD final : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};
