#pragma once

#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "ReservoirBakeCommandlet.generated.h"

UCLASS()
class RESERVOIREDITOR_API UReservoirBakeCommandlet final : public UCommandlet
{
    GENERATED_BODY()

public:
    UReservoirBakeCommandlet();
    virtual int32 Main(const FString& Params) override;
};
