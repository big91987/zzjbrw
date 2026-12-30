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

struct FRawVert
{
    FVector3f Pos;
    FVector3f Norm;
    FVector2f UV0;
    FVector2f UV1;
    FVector4f Col;
};

struct FRawSection
{
    FString MaterialId;
    TArray<FRawVert> Verts;
    TArray<uint32> Tris;
};

using FSurfaces = TMap<FString, UMaterialInterface*>;
bool DetailPowerStation(const FString& Name, const FDocument& Catalog, TArray<FRawSection>& Sections);
bool SaveArt(UObject* Asset);
bool CreateSurfaces(const FDocument& Catalog, FSurfaces& Materials);
}
