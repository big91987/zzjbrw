#pragma once

#include "CoreMinimal.h"
#include "Misc/ConfigCacheIni.h"

namespace Reservoir
{
// Physical spacing in centimetres away from the impact. Unlisted meshes remain intact.
inline float FractureSpacingCm(const FString& Name)
{
    float Pitch = 0.f;
    if (!GConfig->GetFloat(TEXT("Reservoir.Fracture"), *Name, Pitch, GGameIni)) return 0.f;
    if (Pitch >= 5.f && Pitch <= 100.f) return Pitch;
    UE_LOG(LogTemp, Error, TEXT("Invalid fracture spacing for %s"), *Name);
    return 0.f;
}
}
