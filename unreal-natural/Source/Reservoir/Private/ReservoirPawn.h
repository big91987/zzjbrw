#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "ReservoirPawn.generated.h"

class UCameraComponent;
struct FReservoirRun;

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
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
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
