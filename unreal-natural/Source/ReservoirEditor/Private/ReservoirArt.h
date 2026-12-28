#pragma once

#include "ReservoirScene.h"
#include "UObject/Package.h"

class UMaterialInterface;
struct FNaniteAssemblyData;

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

// The source survey defines branch axes. The native build grows the shoots.
inline constexpr int32 ShootVariants = 3;
FRawSection GrowShoot(const FString& MaterialId, int32 Variant);
bool AttachShoots(FRawSection& Guides, int32 Slot, FNaniteAssemblyData& Assembly);
bool PlaceRayTracingShoots(const FNaniteAssemblyData& Assembly, TArray<FRawSection>& Slots);
void GrowMeadow(FRawSection& Clump);
using FSurfaces = TMap<FString, UMaterialInterface*>;
bool SaveArt(UObject* Asset);
bool CreateSurfaces(const FDocument& Catalog, FSurfaces& Materials);
}
