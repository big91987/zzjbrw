#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "ReservoirStreams.h"

namespace Reservoir
{
using FDocument = TSharedPtr<FJsonObject>;
inline FString DataDir() { return FPaths::ProjectContentDir() / TEXT("ReservoirData"); }

inline FDocument ReadJson(const FString& File)
{
    FString Json;
    FDocument Result;
    if (!FFileHelper::LoadFileToString(Json, *File) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Result))
    {
        UE_LOG(LogTemp, Error, TEXT("Reservoir: cannot read %s"), *File);
        return {};
    }
    return Result;
}

inline FString MeshPath(const FString& Id) { return TEXT("/Game/Reservoir/Meshes/SM_") + Id; }
inline FString GearName(int32 Channel) { return FString::Printf(TEXT("Gear_%02d"), Channel); }
inline FString SurfacePath(const FString& Id) { return TEXT("/Game/Reservoir/Materials/MI_") + Id; }
inline FString ObjectPath(const FString& Path) { return Path + TEXT(".") + FPaths::GetCleanFilename(Path); }

inline ridge::Blob Bytes(const TArray<uint8>& Data) { return {Data.GetData(), size_t(Data.Num())}; }
inline ridge::Surface Section(ridge::Blob Data, const FDocument& Part)
{
    return {Data, size_t(Part->GetIntegerField(TEXT("offset"))),
            size_t(Part->GetIntegerField(TEXT("vertices"))), size_t(Part->GetIntegerField(TEXT("indices")))};
}

inline ridge::Matrix ReadMatrix(const FDocument& Json, const TCHAR* Key)
{
    const auto& A = Json->GetArrayField(Key);
    if (A.Num() != 12) return {};
    auto Vector = [&A](int32 I) -> ridge::Vec3f
    {
        return {float(A[I]->AsNumber()), float(A[I+1]->AsNumber()), float(A[I+2]->AsNumber())};
    };
    return {Vector(0), Vector(3), Vector(6), Vector(9)};
}

inline FVector Vector(ridge::Vec3f P) { return FVector(P.x, P.y, P.z); }
inline FTransform Transform(const ridge::Matrix& M)
{
    // Conjugate the basis as well as converting the translation. Unreal is
    // X-forward, Y-right, Z-up. Godot's forward axis is minus Z.
    const auto U = M.unreal();
    return FTransform(FMatrix(FPlane(Vector(U.x), 0.), FPlane(Vector(U.y), 0.),
                              FPlane(Vector(U.z), 0.), FPlane(Vector(U.p), 1.)));
}
}
