#pragma once

#include "ReservoirScene.h"
#include "UObject/Package.h"

class UMaterialInterface;

namespace Reservoir
{
template<class T>
T* NewArt(const FString& Path)
{
    UPackage* Package = CreatePackage(*Path);
    Package->FullyLoad();
    return NewObject<T>(Package, FName(*FPaths::GetCleanFilename(Path)), RF_Public | RF_Standalone);
}

using FSurfaces = TMap<FString, UMaterialInterface*>;
bool SaveArt(UObject* Asset);
bool CreateSurfaces(const FDocument& Catalog, FSurfaces& Materials);
}
