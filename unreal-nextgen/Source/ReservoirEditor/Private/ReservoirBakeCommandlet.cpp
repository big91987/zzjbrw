#include "ReservoirBakeCommandlet.h"

#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "SurfaceRelief.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "Misc/PackageName.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/BoxElem.h"
#include "ReservoirArt.h"
#include "ReservoirFracture.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshOperations.h"
#include "StaticMeshResources.h"
#include "UObject/SavePackage.h"

namespace Reservoir
{
bool SaveArt(UObject* Asset)
{
    UPackage* Package = Asset->GetOutermost();
    const FString File = FPackageName::LongPackageNameToFilename(
        Package->GetName(), FPackageName::GetAssetPackageExtension());
    if (!IFileManager::Get().MakeDirectory(*FPaths::GetPath(File), true)) return false;
    FAssetRegistryModule::AssetCreated(Asset);
    Package->MarkPackageDirty();
    FSavePackageArgs Options;
    Options.TopLevelFlags = RF_Public | RF_Standalone;
    if (!UPackage::SavePackage(Package, Asset, *File, Options))
    {
        UE_LOG(LogTemp, Error, TEXT("Reservoir: cannot save %s"), *File);
        return false;
    }
    return true;
}

static FVector3f V3(ridge::Vec3f P) { return FVector3f(P.x, P.y, P.z); }

namespace
{
struct FQuantEdge
{
    FIntVector A;
    FIntVector B;
    bool operator==(const FQuantEdge& Other) const { return A == Other.A && B == Other.B; }
    friend uint32 GetTypeHash(const FQuantEdge& E)
    {
        return HashCombine(GetTypeHash(E.A), GetTypeHash(E.B));
    }
};

FIntVector QuantizePos(const FVector3f& P, float InvStep = 2.0f)
{
    return FIntVector(
        FMath::RoundToInt(P.X * InvStep),
        FMath::RoundToInt(P.Y * InvStep),
        FMath::RoundToInt(P.Z * InvStep));
}

bool LessIntVec(const FIntVector& L, const FIntVector& R)
{
    if (L.X != R.X) return L.X < R.X;
    if (L.Y != R.Y) return L.Y < R.Y;
    return L.Z < R.Z;
}

FQuantEdge MakeUndirectedEdge(const FIntVector& P0, const FIntVector& P1)
{
    return LessIntVec(P0, P1) ? FQuantEdge{P0, P1} : FQuantEdge{P1, P0};
}

float Hash31(int32 X, int32 Y, int32 Z)
{
    uint32 H = uint32(X) * 374761393u + uint32(Y) * 668265263u + uint32(Z) * 2246822519u;
    H = (H ^ (H >> 13)) * 1274126177u;
    return float((H ^ (H >> 16)) & 0xFFFFu) / 65535.f;
}

float ValueNoise3D(const FVector3f& P)
{
    const int32 X0 = FMath::FloorToInt(P.X), Y0 = FMath::FloorToInt(P.Y), Z0 = FMath::FloorToInt(P.Z);
    const float Fx = P.X - float(X0), Fy = P.Y - float(Y0), Fz = P.Z - float(Z0);
    const float U = Fx * Fx * (3.f - 2.f * Fx);
    const float V = Fy * Fy * (3.f - 2.f * Fy);
    const float W = Fz * Fz * (3.f - 2.f * Fz);
    auto Sample = [&](int32 Dx, int32 Dy, int32 Dz) { return Hash31(X0 + Dx, Y0 + Dy, Z0 + Dz); };
    const float C00 = FMath::Lerp(Sample(0,0,0), Sample(1,0,0), U);
    const float C10 = FMath::Lerp(Sample(0,1,0), Sample(1,1,0), U);
    const float C01 = FMath::Lerp(Sample(0,0,1), Sample(1,0,1), U);
    const float C11 = FMath::Lerp(Sample(0,1,1), Sample(1,1,1), U);
    return FMath::Lerp(FMath::Lerp(C00, C10, V), FMath::Lerp(C01, C11, V), W);
}

// Multi-octave 3D ridged rock fracture field in [-0.45, +0.55].
float RockFractureNoise3D(const FVector3f& P)
{
    const float R1 = 1.f - FMath::Abs(ValueNoise3D(P) * 2.f - 1.f);
    const float R2 = 1.f - FMath::Abs(ValueNoise3D(P * 2.17f + FVector3f(13.7f, -7.3f, 5.1f)) * 2.f - 1.f);
    const float R3 = ValueNoise3D(P * 4.63f + FVector3f(-3.9f, 19.1f, -11.4f)) - 0.5f;
    return (R1 * R1 - 0.48f) * 0.62f + (R2 * R2 - 0.48f) * 0.28f + R3 * 0.18f;
}

// Subdivide coarse 176-496 triangle boulders with crack-free welded PN curvature + craggy rock fracture relief.
void SubdivideAndSculptBoulder(FRawSection& Sec)
{
    const int32 InitialTris = Sec.Tris.Num() / 3;
    if (InitialTris <= 0 || InitialTris > 650) return;
    constexpr int32 Passes = 1;

    for (int32 Pass = 0; Pass < Passes; ++Pass)
    {
        TMap<FIntVector, FVector3f> WeldedNorms;
        WeldedNorms.Reserve(Sec.Verts.Num());
        for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
        {
            const FVector3f& A = Sec.Verts[Sec.Tris[T]].Pos;
            const FVector3f& B = Sec.Verts[Sec.Tris[T + 1]].Pos;
            const FVector3f& C = Sec.Verts[Sec.Tris[T + 2]].Pos;
            // Winding in UE left-handed cm: (C - A) x (B - A) points outward.
            FVector3f AreaN = FVector3f::CrossProduct(C - A, B - A);
            if (FVector3f::DotProduct(AreaN, Sec.Verts[Sec.Tris[T]].Norm) < 0.f) AreaN = -AreaN;
            WeldedNorms.FindOrAdd(QuantizePos(A, 5.f), FVector3f::ZeroVector) += AreaN;
            WeldedNorms.FindOrAdd(QuantizePos(B, 5.f), FVector3f::ZeroVector) += AreaN;
            WeldedNorms.FindOrAdd(QuantizePos(C, 5.f), FVector3f::ZeroVector) += AreaN;
        }
        for (auto& Pair : WeldedNorms) Pair.Value = Pair.Value.GetSafeNormal();

        TMap<FQuantEdge, FVector3f> SharedEdgeMidPos;
        TMap<uint64, uint32> SplitCache;
        TArray<uint32> NextTris;
        NextTris.Reserve(Sec.Tris.Num() * 4);

        auto GetMidVert = [&](uint32 I0, uint32 I1) -> uint32
        {
            const uint32 Lo = FMath::Min(I0, I1), Hi = FMath::Max(I0, I1);
            const uint64 Key = (uint64(Lo) << 32) | uint64(Hi);
            if (const uint32* Found = SplitCache.Find(Key)) return *Found;

            const FRawVert V0 = Sec.Verts[Lo];
            const FRawVert V1 = Sec.Verts[Hi];
            const FIntVector Q0 = QuantizePos(V0.Pos, 5.f);
            const FIntVector Q1 = QuantizePos(V1.Pos, 5.f);
            const FQuantEdge QEdge = MakeUndirectedEdge(Q0, Q1);

            FVector3f MidPos;
            if (const FVector3f* CachedPos = SharedEdgeMidPos.Find(QEdge))
            {
                MidPos = *CachedPos;
            }
            else
            {
                const FVector3f P0 = LessIntVec(Q0, Q1) ? V0.Pos : V1.Pos;
                const FVector3f P1 = LessIntVec(Q0, Q1) ? V1.Pos : V0.Pos;
                const FVector3f SN0 = WeldedNorms.FindRef(LessIntVec(Q0, Q1) ? Q0 : Q1);
                const FVector3f SN1 = WeldedNorms.FindRef(LessIntVec(Q0, Q1) ? Q1 : Q0);
                const FVector3f Edge = P1 - P0;
                const float EdgeLen = Edge.Size();
                // Curved PN-midpoint bulge removes hexagonal low-poly boulder flat facets.
                const FVector3f Bulge = -0.135f * (SN0 * FVector3f::DotProduct(Edge, SN0) - SN1 * FVector3f::DotProduct(Edge, SN1));
                const FVector3f SmoothMidN = (SN0 + SN1).GetSafeNormal();
                MidPos = 0.5f * (P0 + P1) + Bulge;
                const float Fracture = RockFractureNoise3D(MidPos * 0.021f);
                MidPos += SmoothMidN * (Fracture * FMath::Min(EdgeLen * 0.082f, 7.5f));
                SharedEdgeMidPos.Add(QEdge, MidPos);
            }

            FRawVert Mid;
            Mid.Pos = MidPos;
            Mid.Norm = (V0.Norm + V1.Norm).GetSafeNormal();
            Mid.UV0 = 0.5f * (V0.UV0 + V1.UV0);
            Mid.UV1 = 0.5f * (V0.UV1 + V1.UV1);
            Mid.Col = 0.5f * (V0.Col + V1.Col);
            const float CavAO = FMath::Clamp(0.84f + RockFractureNoise3D(MidPos * 0.035f) * 0.34f, 0.48f, 1.0f);
            Mid.Col.Y = FMath::Min(Mid.Col.Y, CavAO);

            const uint32 NewIdx = uint32(Sec.Verts.Add(Mid));
            SplitCache.Add(Key, NewIdx);
            return NewIdx;
        };

        const int32 OldTriLen = Sec.Tris.Num();
        for (int32 T = 0; T < OldTriLen; T += 3)
        {
            const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
            const uint32 M01 = GetMidVert(I0, I1);
            const uint32 M12 = GetMidVert(I1, I2);
            const uint32 M20 = GetMidVert(I2, I0);
            NextTris.Append({I0, M01, M20,  M01, I1, M12,  M20, M12, I2,  M01, M12, M20});
        }
        Sec.Tris = MoveTemp(NextTris);
    }

    // Recompute crisp geological normals (smooth across welded vertices, retaining natural strata definition).
    TMap<FIntVector, FVector3f> FinalWelded;
    FinalWelded.Reserve(Sec.Verts.Num());
    TArray<FVector3f> LocalAccum;
    LocalAccum.Init(FVector3f::ZeroVector, Sec.Verts.Num());
    for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        const FVector3f& A = Sec.Verts[I0].Pos;
        const FVector3f& B = Sec.Verts[I1].Pos;
        const FVector3f& C = Sec.Verts[I2].Pos;
        FVector3f FN = FVector3f::CrossProduct(C - A, B - A);
        if (FVector3f::DotProduct(FN, Sec.Verts[I0].Norm) < 0.f) FN = -FN;
        LocalAccum[I0] += FN;
        LocalAccum[I1] += FN;
        LocalAccum[I2] += FN;
        FinalWelded.FindOrAdd(QuantizePos(A, 5.f), FVector3f::ZeroVector) += FN;
        FinalWelded.FindOrAdd(QuantizePos(B, 5.f), FVector3f::ZeroVector) += FN;
        FinalWelded.FindOrAdd(QuantizePos(C, 5.f), FVector3f::ZeroVector) += FN;
    }
    for (int32 V = 0; V < Sec.Verts.Num(); ++V)
    {
        const FVector3f WN = FinalWelded.FindRef(QuantizePos(Sec.Verts[V].Pos, 5.f)).GetSafeNormal();
        const FVector3f LN = LocalAccum[V].GetSafeNormal();
        const FVector3f Blended = (WN * 0.72f + LN * 0.28f).GetSafeNormal();
        if (!Blended.IsNearlyZero()) Sec.Verts[V].Norm = Blended;
    }
}

// 1x PN-smooth & cliff-relief subdivision on Watershed terrain (2.5m -> 1.25m grid, 131k -> 524k tris):
// Smooths faceted hillside silhouettes & steep rocky banks while keeping drivable roads & outer Horizon border exact.
void SubdivideAndSmoothTerrain(FRawSection& Sec)
{
    if (Sec.Tris.Num() < 3) return;
    TMap<uint64, uint32> SplitCache;
    SplitCache.Reserve(Sec.Verts.Num() * 3);
    TArray<uint32> NextTris;
    NextTris.Reserve(Sec.Tris.Num() * 4);

    auto GetMidVert = [&](uint32 I0, uint32 I1) -> uint32
    {
        const uint32 Lo = FMath::Min(I0, I1), Hi = FMath::Max(I0, I1);
        const uint64 Key = (uint64(Lo) << 32) | uint64(Hi);
        if (const uint32* Found = SplitCache.Find(Key)) return *Found;

        const FRawVert V0 = Sec.Verts[Lo];
        const FRawVert V1 = Sec.Verts[Hi];
        FVector3f MidPos = 0.5f * (V0.Pos + V1.Pos);
        const FVector3f MidN = (V0.Norm + V1.Norm).GetSafeNormal();
        const bool bOuterBorder = FMath::Abs(MidPos.X) > 31880.f || FMath::Abs(MidPos.Y) > 31880.f;
        if (!bOuterBorder)
        {
            const FVector3f Edge = V1.Pos - V0.Pos;
            const float SlopeMask = FMath::Clamp((0.94f - MidN.Z) * 2.4f, 0.f, 1.f);
            // Keep flat tank roads exact (<1.5cm), curve hillside crests & sculpt rocky cliffs naturally.
            const float CurvStrength = FMath::Lerp(0.035f, 0.125f, SlopeMask);
            const FVector3f Bulge = -CurvStrength * (V0.Norm * FVector3f::DotProduct(Edge, V0.Norm) - V1.Norm * FVector3f::DotProduct(Edge, V1.Norm));
            MidPos += Bulge;
            if (SlopeMask > 0.05f)
            {
                const float CliffCrag = RockFractureNoise3D(MidPos * 0.0085f) * 16.0f * SlopeMask;
                MidPos += MidN * CliffCrag;
            }
        }

        FRawVert Mid;
        Mid.Pos = MidPos;
        Mid.Norm = MidN;
        Mid.UV0 = 0.5f * (V0.UV0 + V1.UV0);
        Mid.UV1 = 0.5f * (V0.UV1 + V1.UV1);
        Mid.Col = 0.5f * (V0.Col + V1.Col);

        const uint32 NewIdx = uint32(Sec.Verts.Add(Mid));
        SplitCache.Add(Key, NewIdx);
        return NewIdx;
    };

    const int32 OldTriLen = Sec.Tris.Num();
    for (int32 T = 0; T < OldTriLen; T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        const uint32 M01 = GetMidVert(I0, I1);
        const uint32 M12 = GetMidVert(I1, I2);
        const uint32 M20 = GetMidVert(I2, I0);
        NextTris.Append({I0, M01, M20,  M01, I1, M12,  M20, M12, I2,  M01, M12, M20});
    }
    Sec.Tris = MoveTemp(NextTris);

    TArray<FVector3f> SmoothAccum;
    SmoothAccum.Init(FVector3f::ZeroVector, Sec.Verts.Num());
    for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        FVector3f FN = FVector3f::CrossProduct(Sec.Verts[I2].Pos - Sec.Verts[I0].Pos, Sec.Verts[I1].Pos - Sec.Verts[I0].Pos);
        if (FVector3f::DotProduct(FN, Sec.Verts[I0].Norm) < 0.f) FN = -FN;
        SmoothAccum[I0] += FN;
        SmoothAccum[I1] += FN;
        SmoothAccum[I2] += FN;
    }
    for (int32 V = 0; V < Sec.Verts.Num(); ++V)
    {
        const FVector3f SN = SmoothAccum[V].GetSafeNormal();
        if (!SN.IsNearlyZero()) Sec.Verts[V].Norm = SN;
    }
}

// 4x native C++ subdivision + multi-octave alpine ridge/couloir sculpting + cirque/valley AO baking
// on Horizon distant mountains (168k -> 672k tris, seamless 1.25m outer border match with Watershed!).
void SubdivideAndSculptMountain(FRawSection& Sec)
{
    if (Sec.Tris.Num() < 3) return;
    TMap<uint64, uint32> SplitCache;
    SplitCache.Reserve(Sec.Verts.Num() * 3);
    TArray<uint32> NextTris;
    NextTris.Reserve(Sec.Tris.Num() * 4);

    auto EvalAlpineSculptCm = [](const FVector3f& PosCm, float& OutAO, float& OutCrest) -> float
    {
        const float BorderDistCm = FMath::Max(FMath::Abs(PosCm.X), FMath::Abs(PosCm.Y)) - 32000.f;
        const float DistFade = FMath::SmoothStep(2400.f, 15500.f, BorderDistCm);
        const float SeaFade = FMath::SmoothStep(-1500.f, 600.f, PosCm.Z);
        const float Fade = DistFade * SeaFade;
        if (Fade <= 0.001f)
        {
            OutAO = 1.0f;
            OutCrest = 0.0f;
            return 0.0f;
        }
        // Anisotropic alpine arête & erosion gully harmonics across 45m / 18m / 7m wavelengths.
        const FVector3f P = PosCm * 0.00022f;
        const float R1 = 1.f - FMath::Abs(ValueNoise3D(FVector3f(P.X * 1.15f, P.Y * 0.92f, P.Z * 0.35f)) * 2.f - 1.f);
        const float R2 = 1.f - FMath::Abs(ValueNoise3D(FVector3f(P.X * 2.65f + 9.4f, P.Y * 2.45f - 6.1f, P.Z * 0.55f)) * 2.f - 1.f);
        const float Gully = ValueNoise3D(FVector3f(P.X * 5.8f - 17.2f, P.Y * 5.8f + 11.8f, P.Z * 0.8f)) - 0.5f;
        const float Crag = ValueNoise3D(P * 12.4f + FVector3f(4.3f, -8.7f, 2.1f)) - 0.5f;

        const float RidgeShape = (FMath::Pow(R1, 2.15f) - 0.43f) * 0.68f
                               + (FMath::Pow(R2, 2.0f) - 0.44f) * 0.34f
                               + Gully * 0.24f + Crag * 0.11f;
        const float AmpCm = FMath::Clamp((PosCm.Z - 400.f) * 0.095f, 140.f, 1850.f) * Fade;
        OutAO = FMath::Clamp(0.86f + RidgeShape * 0.72f, 0.28f, 1.0f);
        OutCrest = FMath::Clamp(RidgeShape * 1.35f * Fade, 0.0f, 1.0f);
        return RidgeShape * AmpCm;
    };

    auto GetMidVert = [&](uint32 I0, uint32 I1) -> uint32
    {
        const uint32 Lo = FMath::Min(I0, I1), Hi = FMath::Max(I0, I1);
        const uint64 Key = (uint64(Lo) << 32) | uint64(Hi);
        if (const uint32* Found = SplitCache.Find(Key)) return *Found;

        const FRawVert V0 = Sec.Verts[Lo];
        const FRawVert V1 = Sec.Verts[Hi];
        FVector3f MidPos = 0.5f * (V0.Pos + V1.Pos);
        const FVector3f MidN = (V0.Norm + V1.Norm).GetSafeNormal();
        const bool bInnerBorder = FMath::Max(FMath::Abs(MidPos.X), FMath::Abs(MidPos.Y)) <= 32120.f;
        if (!bInnerBorder)
        {
            const FVector3f Edge = V1.Pos - V0.Pos;
            const FVector3f Bulge = -0.10f * (V0.Norm * FVector3f::DotProduct(Edge, V0.Norm) - V1.Norm * FVector3f::DotProduct(Edge, V1.Norm));
            MidPos += Bulge;
        }

        FRawVert Mid;
        Mid.Pos = MidPos;
        Mid.Norm = MidN;
        Mid.UV0 = 0.5f * (V0.UV0 + V1.UV0);
        Mid.UV1 = 0.5f * (V0.UV1 + V1.UV1);
        Mid.Col = 0.5f * (V0.Col + V1.Col);

        const uint32 NewIdx = uint32(Sec.Verts.Add(Mid));
        SplitCache.Add(Key, NewIdx);
        return NewIdx;
    };

    const int32 OldTriLen = Sec.Tris.Num();
    for (int32 T = 0; T < OldTriLen; T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        const uint32 M01 = GetMidVert(I0, I1);
        const uint32 M12 = GetMidVert(I1, I2);
        const uint32 M20 = GetMidVert(I2, I0);
        NextTris.Append({I0, M01, M20,  M01, I1, M12,  M20, M12, I2,  M01, M12, M20});
    }
    Sec.Tris = MoveTemp(NextTris);

    // Apply multi-octave alpine ridge/couloir sculpting & bake valley AO (Col.Y) + arête crest (Col.Z).
    for (FRawVert& V : Sec.Verts)
    {
        float ValleyAO = 1.0f, Crest = 0.0f;
        const float Dz = EvalAlpineSculptCm(V.Pos, ValleyAO, Crest);
        V.Pos.Z += Dz;
        V.Pos.X += V.Norm.X * (Dz * 0.22f);
        V.Pos.Y += V.Norm.Y * (Dz * 0.22f);
        V.Col.Y = ValleyAO;
        V.Col.Z = Crest;
        V.UV1.X = V.Pos.Z * 0.01f;
    }

    // Recompute smooth area-weighted alpine normals across all 672k triangles.
    TArray<FVector3f> SmoothAccum;
    SmoothAccum.Init(FVector3f::ZeroVector, Sec.Verts.Num());
    for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        FVector3f FN = FVector3f::CrossProduct(Sec.Verts[I2].Pos - Sec.Verts[I0].Pos, Sec.Verts[I1].Pos - Sec.Verts[I0].Pos);
        if (FVector3f::DotProduct(FN, Sec.Verts[I0].Norm) < 0.f) FN = -FN;
        SmoothAccum[I0] += FN;
        SmoothAccum[I1] += FN;
        SmoothAccum[I2] += FN;
    }
    for (int32 V = 0; V < Sec.Verts.Num(); ++V)
    {
        const FVector3f SN = SmoothAccum[V].GetSafeNormal();
        if (!SN.IsNearlyZero())
        {
            Sec.Verts[V].Norm = SN;
            Sec.Verts[V].UV1.Y = SN.Z;
        }
    }
}

// Shared edges for the 1.25 m terrain and 0.48 m lake grids. Lake positions
// stay planar here; the wave field displaces them at runtime.
void SubdivideSurface(FRawSection& Sec, int32 Pass = 0, FBox2f Pool = FBox2f(ForceInit))
{
    if (Sec.Tris.Num() < 3) return;
    TMap<uint64, uint32> SplitCache;
    SplitCache.Reserve(Pass ? Sec.Verts.Num()/2 : Sec.Verts.Num()*3);
    TArray<uint32> NextTris;
    NextTris.Reserve(Sec.Tris.Num() * (Pass ? 2 : 4));

    auto GetMidVert = [&](uint32 I0, uint32 I1) -> uint32
    {
        const uint32 Lo = FMath::Min(I0, I1), Hi = FMath::Max(I0, I1);
        const uint64 Key = (uint64(Lo) << 32) | uint64(Hi);
        if (const uint32* Found = SplitCache.Find(Key)) return *Found;

        const FRawVert& V0 = Sec.Verts[Lo];
        const FRawVert& V1 = Sec.Verts[Hi];
        FVector3f MidPos = 0.5f * (V0.Pos + V1.Pos);
        if (Pass < 0)
        {
            // Refine wetted edges to 24 cm and the shallow fringe to 12 cm.
            // Depth is relative to the surveyed bed, independent of the camera.
            const float Depth = .5f*(V0.UV1.X + V1.UV1.X);
            if (Depth < -.5f) return MAX_uint32;
            if (Pass < -2 || (Pass == -2 && Depth > 2.8f))
            {
                // In the plume refine to 6 cm, matching the air kernel.
                const FVector2f Site=(V0.UV0+V1.UV0)*.5f;
                if (!Pool.bIsValid || !Pool.IsInside(Site)) return MAX_uint32;
            }
        }
        if (Pass > 0)
        {
            // Decisions depend only on the shared edge. Adjacent triangles
            // therefore agree at both the shoreline and detail transitions.
            const FVector2f P = (V0.UV0 + V1.UV0)*.5f;
            if (P.X < -202.f || P.X > -31.f || P.Y < -51.f || P.Y > 42.f) return MAX_uint32;
            const FVector2f Site = (V0.UV1 + V1.UV1)*.5f;
            const bool bRoad = Site.X < (Pass == 4 ? 4.8f : 8.5f);
            const bool bBeach = FMath::Abs(Site.Y) < (Pass == 4 ? .65f : 1.8f);
            if (Pass > 2 && !bRoad && !bBeach) return MAX_uint32;
        }
        const FVector3f MidN = (V0.Norm + V1.Norm).GetSafeNormal();
        const bool bOuterBorder = FMath::Abs(MidPos.X) > 31880.f || FMath::Abs(MidPos.Y) > 31880.f;
        if (Pass == 0 && !bOuterBorder)
        {
            const FVector3f Edge = V1.Pos - V0.Pos;
            const float SlopeMask = FMath::Clamp((0.94f - MidN.Z) * 2.4f, 0.f, 1.f);
            // Keep flat tank roads exact (<1.5cm), curve hillside crests & sculpt rocky cliffs naturally.
            const float CurvStrength = FMath::Lerp(0.035f, 0.125f, SlopeMask);
            const FVector3f Bulge = -CurvStrength * (V0.Norm * FVector3f::DotProduct(Edge, V0.Norm) - V1.Norm * FVector3f::DotProduct(Edge, V1.Norm));
            MidPos += Bulge;

        }

        FRawVert Mid;
        Mid.Pos = MidPos;
        Mid.Norm = MidN;
        Mid.UV0 = 0.5f * (V0.UV0 + V1.UV0);
        Mid.UV1 = 0.5f * (V0.UV1 + V1.UV1);
        Mid.Col = 0.5f * (V0.Col + V1.Col);

        const uint32 NewIdx = uint32(Sec.Verts.Add(Mid));
        SplitCache.Add(Key, NewIdx);
        return NewIdx;
    };

    const int32 OldTriLen = Sec.Tris.Num();
    for (int32 T = 0; T < OldTriLen; T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        const uint32 M01 = GetMidVert(I0, I1);
        const uint32 M12 = GetMidVert(I1, I2);
        const uint32 M20 = GetMidVert(I2, I0);
        const uint32 V[] = {I0, I1, I2};
        const uint32 M[] = {M01, M12, M20};
        const int32 Count = int32(M01 != MAX_uint32) + int32(M12 != MAX_uint32) + int32(M20 != MAX_uint32);
        if (Count == 0) NextTris.Append({I0,I1,I2});
        else if (Count == 3) NextTris.Append({I0,M01,M20, M01,I1,M12, M20,M12,I2, M01,M12,M20});
        else
        {
            // Rotate so that AB is split, CA is intact and BC is optional.
            int32 A = 0;
            while (M[A] == MAX_uint32 || M[(A+2)%3] != MAX_uint32) ++A;
            const int32 B = (A+1)%3, C = (A+2)%3;
            NextTris.Append({V[A], M[A], V[C]});
            if (Count == 1) NextTris.Append({M[A], V[B], V[C]});
            else NextTris.Append({M[A], V[B], M[B], M[A], M[B], V[C]});
        }
    }
    Sec.Tris = MoveTemp(NextTris);
}

static void SurfaceNormals(FRawSection& Sec)
{
    TArray<FVector3f> SmoothAccum;
    SmoothAccum.Init(FVector3f::ZeroVector, Sec.Verts.Num());
    for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
    {
        const uint32 I0 = Sec.Tris[T], I1 = Sec.Tris[T + 1], I2 = Sec.Tris[T + 2];
        FVector3f FN = FVector3f::CrossProduct(Sec.Verts[I2].Pos - Sec.Verts[I0].Pos, Sec.Verts[I1].Pos - Sec.Verts[I0].Pos);
        if (FVector3f::DotProduct(FN, Sec.Verts[I0].Norm) < 0.f) FN = -FN;
        SmoothAccum[I0] += FN;
        SmoothAccum[I1] += FN;
        SmoothAccum[I2] += FN;
    }
    for (int32 V = 0; V < Sec.Verts.Num(); ++V)
    {
        const FVector3f SN = SmoothAccum[V].GetSafeNormal();
        if (!SN.IsNearlyZero()) Sec.Verts[V].Norm = SN;
    }
}

static bool AddTerrainRelief(FRawSection& Sec, UMaterialInterface& Material)
{
    auto Read = [&](const TCHAR* Name, ridge::SurfaceRelief& Relief)
    {
        UTexture* Map = nullptr;
        if (!Material.GetTextureParameterValue(FMaterialParameterInfo(FName(Name)), Map)) return false;
        auto* Texture = Cast<UTexture2D>(Map);
        TArray64<uint8> Data;
        if (!Texture || Texture->Source.GetFormat() != TSF_BGRA8 || !Texture->Source.GetMipData(Data, 0)) return false;
        return Relief.read(Data.GetData(), Texture->Source.GetSizeX(), Texture->Source.GetSizeY());
    };
    ridge::SurfaceRelief Road, Beach, Soil, Grass;
    if (!Read(TEXT("RoadN"), Road) || !Read(TEXT("BeachN"), Beach) ||
        !Read(TEXT("EarthN"), Soil) || !Read(TEXT("GrassN"), Grass)) return false;
    for (int32 Pass=1; Pass<=4; ++Pass) SubdivideSurface(Sec, Pass);
    float Low = 0.f, High = 0.f;
    for (FRawVert& V : Sec.Verts)
    {
        const FVector2f P = V.UV0;
        const float Outside = FMath::Max(FMath::Max(-195.f-P.X, P.X+38.f), FMath::Max(-44.f-P.Y, P.Y-35.f));
        if (Outside >= 6.f) continue;
        const float Fade = 1.f - FMath::SmoothStep(0.f, 6.f, Outside);
        const float Shore = FMath::SmoothStep(.25f, .80f, V.Col.Z);
        const float Route = (1.f - FMath::SmoothStep(2.65f, 4.65f, V.UV1.X)) * (1.f-Shore);
        const float Meadow = FMath::SmoothStep(.20f, .76f, V.Col.Y);
        auto Cm = [&](const ridge::SurfaceRelief& Profile, float Scale) {
            return Profile.sample(P.X*Scale, P.Y*Scale) * 100.f/Scale;
        };
        float Height = FMath::Lerp(Cm(Soil, .42f), Cm(Grass, .32f), Meadow);
        Height = FMath::Lerp(Height, Cm(Beach, .38f), Shore);
        Height = FMath::Lerp(Height, Cm(Road, .26f), Route);
        // Irregular bars, runnels and gravel in the drawdown zone. Move the
        // actual terrain and collision together, with no seam at the water level.
        const float BeachZone = 1.f-FMath::SmoothStep(.18f,.96f,FMath::Abs(V.UV1.Y));
        if (BeachZone > 0.f)
        {
            const FVector3f Site(P.X*.849f+P.Y*.528f, P.Y*.849f-P.X*.528f, 5.32f);
            const float Bank = ValueNoise3D(Site*.49f)-.5f;
            const float Rills = ValueNoise3D(Site*FVector3f(2.38f,1.37f,1.f))-.5f;
            const float Gravel = ValueNoise3D(Site*5.1f)-.5f;
            Height += BeachZone*(24.f*Bank + 9.5f*Rills + 3.5f*Gravel);
        }
        Height *= Fade;
        V.Pos.Z += Height;
        V.UV1.Y += .01f*Height;
        Low = FMath::Min(Low, Height);
        High = FMath::Max(High, Height);
    }
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_RELIEF vertices=%d triangles=%d min_cm=%.3f max_cm=%.3f"),
           Sec.Verts.Num(), Sec.Tris.Num()/3, Low, High);
    SurfaceNormals(Sec);
    return true;
}

// Bake 3D architectural corner/crevice Ambient Occlusion (Col.Y) & convex 90-degree edge chamfer wear (1 - Col.Z)
// across all sections of buildings & industrial props so large concrete/steel structures gain rich depth cues.
void BakeArchitecturalCurvatureAndAO(TArray<FRawSection>& Sections)
{
    struct FFirstFace
    {
        FVector3f Normal;
        FVector3f Center;
    };

    TMap<FQuantEdge, FFirstFace> EdgeFaces;
    TMap<FIntVector, float> ConcaveAO;
    TMap<FIntVector, float> ConvexWear;
    TMap<FIntVector, FVector3f> ConvexBevelSum;
    TMap<FIntVector, FVector4f> Voxels; // XYZ = area-weighted centroid sum, W = total area in m^2

    constexpr float InvPosStep = 1.0f; // 1 cm weld tolerance for architectural edges
    constexpr float InvVoxelCm = 1.0f / 95.0f;

    int32 TotalTris = 0;
    for (const FRawSection& S : Sections) TotalTris += S.Tris.Num() / 3;
    EdgeFaces.Reserve(FMath::Min(TotalTris * 2, 400000));

    for (const FRawSection& S : Sections)
    {
        for (int32 T = 0; T < S.Tris.Num(); T += 3)
        {
            const FRawVert& V0 = S.Verts[S.Tris[T]];
            const FRawVert& V1 = S.Verts[S.Tris[T + 1]];
            const FRawVert& V2 = S.Verts[S.Tris[T + 2]];

            FVector3f Cross = FVector3f::CrossProduct(V2.Pos - V0.Pos, V1.Pos - V0.Pos);
            const float DoubleAreaCm2 = Cross.Size();
            if (DoubleAreaCm2 < 1.0f) continue;
            FVector3f FaceN = Cross / DoubleAreaCm2;
            const FVector3f AvgVertN = (V0.Norm + V1.Norm + V2.Norm);
            if (FVector3f::DotProduct(FaceN, AvgVertN) < 0.f) FaceN = -FaceN;
            const FVector3f Center = (V0.Pos + V1.Pos + V2.Pos) * (1.f / 3.f);

            const float AreaM2 = FMath::Min(DoubleAreaCm2 * 0.00005f, 2.8f);
            const FIntVector VKey(
                FMath::FloorToInt(Center.X * InvVoxelCm),
                FMath::FloorToInt(Center.Y * InvVoxelCm),
                FMath::FloorToInt(Center.Z * InvVoxelCm));
            FVector4f& Cell = Voxels.FindOrAdd(VKey, FVector4f(0.f, 0.f, 0.f, 0.f));
            Cell.X += Center.X * AreaM2;
            Cell.Y += Center.Y * AreaM2;
            Cell.Z += Center.Z * AreaM2;
            Cell.W += AreaM2;

            const FIntVector Q[3] = {
                QuantizePos(V0.Pos, InvPosStep),
                QuantizePos(V1.Pos, InvPosStep),
                QuantizePos(V2.Pos, InvPosStep)
            };
            for (int32 E = 0; E < 3; ++E)
            {
                const FIntVector& QA = Q[E];
                const FIntVector& QB = Q[(E + 1) % 3];
                if (QA == QB) continue;
                const FQuantEdge Edge = MakeUndirectedEdge(QA, QB);
                if (const FFirstFace* Prev = EdgeFaces.Find(Edge))
                {
                    const float CosAng = FVector3f::DotProduct(Prev->Normal, FaceN);
                    if (CosAng < 0.90f)
                    {
                        const FVector3f Delta = (Center - Prev->Center).GetSafeNormal();
                        const float DihedralSign = FVector3f::DotProduct(Delta, Prev->Normal);
                        const float Sharpness = FMath::Clamp((0.90f - CosAng) * 0.90f, 0.f, 1.f);
                        if (DihedralSign > 0.07f)
                        {
                            // Concave inside corner (wall-floor, alcove, girder web): bake rich crevice AO!
                            const float AO = FMath::Lerp(0.76f, 0.36f, Sharpness);
                            float& A0 = ConcaveAO.FindOrAdd(QA, 1.0f);
                            float& A1 = ConcaveAO.FindOrAdd(QB, 1.0f);
                            A0 = FMath::Min(A0, AO);
                            A1 = FMath::Min(A1, AO);
                        }
                        else if (DihedralSign < -0.07f)
                        {
                            // Convex outer structural corner: bake edge chamfer wear & rounded bevel catchlight normal!
                            const float Wear = FMath::Clamp(Sharpness * 0.92f, 0.f, 0.95f);
                            float& W0 = ConvexWear.FindOrAdd(QA, 0.0f);
                            float& W1 = ConvexWear.FindOrAdd(QB, 0.0f);
                            W0 = FMath::Max(W0, Wear);
                            W1 = FMath::Max(W1, Wear);
                            if (CosAng > -0.15f)
                            {
                                const FVector3f CornerN = (Prev->Normal + FaceN).GetSafeNormal();
                                ConvexBevelSum.FindOrAdd(QA, FVector3f::ZeroVector) += CornerN;
                                ConvexBevelSum.FindOrAdd(QB, FVector3f::ZeroVector) += CornerN;
                            }
                        }
                    }
                }
                else
                {
                    EdgeFaces.Add(Edge, FFirstFace{FaceN, Center});
                }
            }
        }
    }

    for (FRawSection& S : Sections)
    {
        for (FRawVert& V : S.Verts)
        {
            const FIntVector Q = QuantizePos(V.Pos, InvPosStep);
            const float DihedralAO = ConcaveAO.Contains(Q) ? ConcaveAO[Q] : 1.0f;
            const float EdgeWear = ConvexWear.Contains(Q) ? ConvexWear[Q] : 0.0f;

            // Sample 3x3x3 spatial voxel neighborhood for broad roof-overhang / courtyard / under-bridge AO.
            const FIntVector BaseV(
                FMath::FloorToInt(V.Pos.X * InvVoxelCm),
                FMath::FloorToInt(V.Pos.Y * InvVoxelCm),
                FMath::FloorToInt(V.Pos.Z * InvVoxelCm));
            float Occ = 0.f;
            for (int32 Dz = -1; Dz <= 1; ++Dz)
            {
                for (int32 Dy = -1; Dy <= 1; ++Dy)
                {
                    for (int32 Dx = -1; Dx <= 1; ++Dx)
                    {
                        const FVector4f* Cell = Voxels.Find(BaseV + FIntVector(Dx, Dy, Dz));
                        if (!Cell || Cell->W < 0.08f) continue;
                        const FVector3f CellCenter(Cell->X / Cell->W, Cell->Y / Cell->W, Cell->Z / Cell->W);
                        const FVector3f ToCell = CellCenter - V.Pos;
                        const float DistSq = ToCell.SizeSquared();
                        if (DistSq < 1200.f || DistSq > 64000.f) continue;
                        const float CosDir = FVector3f::DotProduct(ToCell / FMath::Sqrt(DistSq), V.Norm);
                        if (CosDir > 0.24f)
                        {
                            Occ += CosDir * FMath::Clamp((Cell->W * 1800.f) / DistSq, 0.f, 0.22f);
                        }
                    }
                }
            }
            const float VoxelAO = FMath::Clamp(1.0f - Occ * 0.55f, 0.42f, 1.0f);
            V.Col.Y = FMath::Min(V.Col.Y, FMath::Clamp(DihedralAO * VoxelAO, 0.26f, 1.0f));
            V.Col.Z = 1.0f - EdgeWear;
            if (EdgeWear > 0.08f)
            {
                if (const FVector3f* Bevel = ConvexBevelSum.Find(Q))
                {
                    const FVector3f BN = Bevel->GetSafeNormal();
                    if (!BN.IsNearlyZero())
                    {
                        V.Norm = (V.Norm * 0.80f + BN * 0.20f).GetSafeNormal();
                    }
                }
            }
        }
    }
}
} // namespace

static bool BuildMesh(const FString& Name, const FString& Role, const TArray<FRawSection>& Sections,
                      const FSurfaces& Materials)
{
    UStaticMesh* Mesh = NewArt<UStaticMesh>(MeshPath(Name));
    // Runtime cuts need the original UVs and normals, including in cooked builds.
    const float Pitch = FractureSpacingCm(Name);
    Mesh->bAllowCPUAccess = Role == TEXT("landform") || Role == TEXT("rock") || Pitch > 0.f;
    FMeshDescription Description;
    FStaticMeshAttributes Attributes(Description);
    Attributes.Register();
    auto Positions = Attributes.GetVertexPositions();
    auto UVs = Attributes.GetVertexInstanceUVs();
    auto Normals = Attributes.GetVertexInstanceNormals();
    auto Tangents = Attributes.GetVertexInstanceTangents();
    auto Signs = Attributes.GetVertexInstanceBinormalSigns();
    auto Colors = Attributes.GetVertexInstanceColors();
    auto Slots = Attributes.GetPolygonGroupMaterialSlotNames();
    UVs.SetNumChannels(2);

    auto AddGeometry = [&](const FRawSection& Raw, FPolygonGroupID Group)
    {
        TArray<FVertexInstanceID> Instances;
        Instances.Reserve(Raw.Verts.Num());
        Description.ReserveNewVertices(Raw.Verts.Num());
        Description.ReserveNewVertexInstances(Raw.Verts.Num());
        Description.ReserveNewTriangles(Raw.Tris.Num() / 3);

        for (const FRawVert& V : Raw.Verts)
        {
            const FVertexID Vertex = Description.CreateVertex();
            const FVertexInstanceID Instance = Description.CreateVertexInstance(Vertex);
            Instances.Add(Instance);
            const FVector3f N = V.Norm.GetSafeNormal();
            Positions[Vertex] = V.Pos;
            Normals[Instance] = N;
            const FVector3f Reference = FMath::Abs(N.Z) > .96f ? FVector3f(0,1,0) : FVector3f(0,0,1);
            Tangents[Instance] = FVector3f::CrossProduct(Reference, N).GetSafeNormal();
            Signs[Instance] = 1.f;
            UVs.Set(Instance, 0, V.UV0);
            UVs.Set(Instance, 1, V.UV1);
            Colors[Instance] = V.Col;
        }
        TArray<FVertexInstanceID> Face;
        Face.SetNum(3);
        for (int32 T = 0; T < Raw.Tris.Num(); T += 3)
        {
            Face[0] = Instances[Raw.Tris[T]];
            Face[1] = Instances[Raw.Tris[T + 1]];
            Face[2] = Instances[Raw.Tris[T + 2]];
            Description.CreateTriangle(Group, Face, nullptr);
        }
    };

    int32 SlotIndex = 0;
    for (const FRawSection& Raw : Sections)
    {
        UMaterialInterface* const* Material = Materials.Find(Raw.MaterialId);
        if (!Material) return false;
        const FName Slot(*FString::Printf(TEXT("%s_%03d"), *Raw.MaterialId, SlotIndex++));
        Mesh->GetStaticMaterials().Emplace(*Material, Slot, Slot);
        const FPolygonGroupID Group = Description.CreatePolygonGroup();
        Slots[Group] = Slot;

        AddGeometry(Raw, Group);
    }

    const int32 TriCount = Description.Triangles().Num();
    if (TriCount == 0) return false;
    const bool bThin = Role == TEXT("grass") || Role == TEXT("fern") || Role == TEXT("rush") ||
        Role == TEXT("glazing") || Role == TEXT("sky") || Role == TEXT("ordnance") || Role == TEXT("lake") || Role == TEXT("spill") || Role == TEXT("mountain");
    const bool bTrack = Role == TEXT("wheel") || Role == TEXT("shoe") || Role == TEXT("gear");
    // Resolve tangents for every UV-mapped normal. Triplanar and
    // displaced surfaces use their own world-space frame.
    const bool bUseUVTangents = Sections.ContainsByPredicate([](const FRawSection& Part)
    {
        return Part.MaterialId.StartsWith(TEXT("Bedrock_")) ||
               Part.MaterialId.StartsWith(TEXT("Armor_")) ||
               Part.MaterialId.StartsWith(TEXT("Canvas_")) ||
               Part.MaterialId.StartsWith(TEXT("Grass_"));
    });
    if (bUseUVTangents)
    {
        // Resolve the chart frame once, before LOD generation. A collapsed
        // UV can leave Mikk's default X parallel to the scanned normal.
        FStaticMeshOperations::ComputeMikktTangents(Description, true);
        int32 Repaired = 0;
        for (const auto Instance : Description.VertexInstances().GetElementIDs())
        {
            const FVector3f N = Normals[Instance];
            FVector3f T = Tangents[Instance];
            T -= N * FVector3f::DotProduct(N,T);
            if (T.ContainsNaN() || !T.Normalize())
            {
                FVector3f B;
                N.FindBestAxisVectors(T,B);
                ++Repaired;
            }
            Tangents[Instance] = T;
            Signs[Instance] = Signs[Instance]<0.f ? -1.f : 1.f;
        }
        if (Repaired)
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_UV mesh=%s repaired=%d"), *Name, Repaired);
    }
    FMeshBuildSettings& Build = Mesh->AddSourceModel().BuildSettings;
    Build.bRecomputeNormals = false;
    Build.bRecomputeTangents = false;
    Build.bUseMikkTSpace = false;
    Build.bUseFullPrecisionUVs = true;
    Build.bGenerateLightmapUVs = false;
    Build.bRemoveDegenerates = true;
    Build.DistanceFieldResolutionScale = bThin || bTrack ? 0.f : (Role == TEXT("tree") ? .45f : 1.f);

    // Keep masked foliage and animated meshes on the conventional vertex path.
    bool bAllowNanite = (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("landform") || Role == TEXT("prop") ||
                         Role == TEXT("rock") || Role == TEXT("mountain")) && TriCount >= 512;
    if (bAllowNanite)
    {
        for (const FRawSection& Raw : Sections)
        {
            if (Raw.MaterialId.StartsWith(TEXT("Leaves_")) || Raw.MaterialId.StartsWith(TEXT("Fern_")) ||
                Raw.MaterialId.StartsWith(TEXT("Grass_")) || Raw.MaterialId.StartsWith(TEXT("Rush_")) ||
                Raw.MaterialId.StartsWith(TEXT("Reservoir_")) || Raw.MaterialId.StartsWith(TEXT("Spillway_")) ||
                Raw.MaterialId.StartsWith(TEXT("Glass_")) || Raw.MaterialId.StartsWith(TEXT("Sky_")))
            {
                bAllowNanite = false;
                break;
            }
        }
    }
    if (bAllowNanite)
    {
        FMeshNaniteSettings& Nanite = Mesh->GetNaniteSettings();
        Nanite.bEnabled = true;
        // Keep the tower silhouette resident while distant pages stream.
        if (Role == TEXT("building")) Nanite.TargetMinimumResidencyInKB = 512;
        else if (Role == TEXT("mountain") || Role == TEXT("terrain")) Nanite.TargetMinimumResidencyInKB = 4096;

        // Keep the authored geometry for ray hits and collision, including
        // scanned rocks and the road surface.
        Nanite.bExplicitTangents = bUseUVTangents;
        Nanite.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
        Nanite.FallbackRelativeError = 0.f;
        Nanite.FallbackPercentTriangles = 1.f;
    }

    if (Role == TEXT("fern") && TriCount >= 550)
    {
        Mesh->SetAutoComputeLODScreenSize(false);
        Mesh->GetSourceModel(0).ScreenSize.Default = 1.0f;
        FStaticMeshSourceModel& Lod1 = Mesh->AddSourceModel();
        Lod1.BuildSettings = Build;
        Lod1.ReductionSettings.PercentTriangles = 0.22f;
        Lod1.ScreenSize.Default = 0.26f;

        FStaticMeshSourceModel& Lod2 = Mesh->AddSourceModel();
        Lod2.BuildSettings = Build;
        Lod2.ReductionSettings.PercentTriangles = 0.07f;
        Lod2.ScreenSize.Default = 0.09f;
    }
    else if (Role == TEXT("tree") && TriCount >= 800)
    {
        Mesh->SetAutoComputeLODScreenSize(false);
        Mesh->GetSourceModel(0).ScreenSize.Default = 1.0f;
        FStaticMeshSourceModel& Lod1 = Mesh->AddSourceModel();
        Lod1.BuildSettings = Build;
        Lod1.ReductionSettings.PercentTriangles = 0.54f;
        Lod1.ScreenSize.Default = 0.14f;

        FStaticMeshSourceModel& Lod2 = Mesh->AddSourceModel();
        Lod2.BuildSettings = Build;
        Lod2.ReductionSettings.PercentTriangles = 0.25f;
        Lod2.ScreenSize.Default = 0.045f;
    }
    else if (!bAllowNanite && (Role == TEXT("rock") || Role == TEXT("prop")) && TriCount >= 650)
    {
        Mesh->SetAutoComputeLODScreenSize(false);
        Mesh->GetSourceModel(0).ScreenSize.Default = 1.0f;
        FStaticMeshSourceModel& Lod1 = Mesh->AddSourceModel();
        Lod1.BuildSettings = Build;
        Lod1.ReductionSettings.PercentTriangles = 0.38f;
        Lod1.ScreenSize.Default = 0.16f;

        FStaticMeshSourceModel& Lod2 = Mesh->AddSourceModel();
        Lod2.BuildSettings = Build;
        Lod2.ReductionSettings.PercentTriangles = 0.16f;
        Lod2.ScreenSize.Default = 0.055f;
    }

    Mesh->CreateMeshDescription(0, MoveTemp(Description));
    Mesh->CommitMeshDescription(0);
    TArray<FText> Errors;
    Mesh->Build(true, &Errors);
    FAssetCompilingManager::Get().FinishAllCompilation();
    for (const FText& Problem : Errors)
        UE_LOG(LogTemp, Warning, TEXT("%s: %s"), *Name, *Problem.ToString());
    if (!Mesh->GetRenderData() || Mesh->GetNumLODs() == 0) return false;
    // Inspect the actual fallback buffers, including vertices created by
    // simplification. Checking only the source mesh missed these defects.
    int64 VertexCount = 0, Invalid = 0;
    const auto& Levels = Mesh->GetRenderData()->LODResources;
    for (int32 Level=0; Level<Levels.Num(); ++Level)
    {
        const auto& Lod = Levels[Level];
        const auto& Buffer = Lod.VertexBuffers.StaticMeshVertexBuffer;
        const int64 Before = Invalid;
        VertexCount += Buffer.GetNumVertices();
        for (uint32 I=0; I<Buffer.GetNumVertices(); ++I)
        {
            const FVector3f X = Buffer.VertexTangentX(I);
            const FVector3f Y = Buffer.VertexTangentY(I);
            const FVector3f Z = Buffer.VertexTangentZ(I);
            if (X.ContainsNaN() || Y.ContainsNaN() || Z.ContainsNaN() ||
                X.IsNearlyZero() || Y.IsNearlyZero() || Z.IsNearlyZero()) ++Invalid;
        }
        if (Invalid != Before)
            UE_LOG(LogTemp, Error, TEXT("%s invalid tangent frames=%lld at LOD %d"), *Name,
                   Invalid-Before, Level);
    }
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_NORMALS mesh=%s vertices=%lld invalid=%lld uv=%d"),
        *Name, VertexCount, Invalid, bUseUVTangents);
    if (Invalid || !VertexCount) return false;
    if (Pitch > 0.f)
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_FRACTURE_SOURCE mesh=%s cpu=%d pitch_cm=%.1f triangles=%d"),
            *Name, int32(Mesh->bAllowCPUAccess), Pitch, TriCount);
    if (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("glazing") || Role == TEXT("landform") || Role == TEXT("mountain") || Role == TEXT("rock"))
    {
        Mesh->CreateBodySetup();
        if (UBodySetup* Body = Mesh->GetBodySetup())
        {
            Body->CollisionTraceFlag = CTF_UseComplexAsSimple;
            Body->InvalidatePhysicsData();
            Body->CreatePhysicsMeshes();
        }
    }
    else if (Role == TEXT("tree") || Role == TEXT("prop"))
    {
        Mesh->CreateBodySetup();
        if (UBodySetup* Body = Mesh->GetBodySetup())
        {
            const FBox Bounds = Mesh->GetBoundingBox();
            const FVector Center = Bounds.GetCenter();
            const FVector Size = Bounds.GetSize();
            FKBoxElem Trunk;
            Trunk.Center = Center;
            if (Role == TEXT("tree"))
            {
                Trunk.X = FMath::Clamp(Size.X * 0.10f, 18.f, 45.f);
                Trunk.Y = FMath::Clamp(Size.Y * 0.10f, 18.f, 45.f);
                Trunk.Z = Size.Z * .81;
                Trunk.Center.Z = Bounds.Min.Z + .5 * Trunk.Z;
            }
            else
            {
                Trunk.X = FMath::Max(Size.X * 0.90f, 1.f);
                Trunk.Y = FMath::Max(Size.Y * 0.90f, 1.f);
                Trunk.Z = FMath::Max(Size.Z * 0.90f, 1.f);
            }
            Body->AggGeom.BoxElems.Reset();
            Body->AggGeom.BoxElems.Add(Trunk);
            Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
            Body->InvalidatePhysicsData();
            Body->CreatePhysicsMeshes();
        }
    }
    return SaveArt(Mesh);
}

static bool CreateGeometry(const FString& Name, const FString& Role, const TArray<TSharedPtr<FJsonValue>>& Parts,
                           ridge::Blob Source, const FSurfaces& Materials, const FDocument& Catalog,
                           FBox2f Pool = FBox2f(ForceInit))
{
    TArray<FRawSection> Sections;
    Sections.Reserve(Parts.Num());
    for (const auto& Value : Parts)
    {
        const auto& Part = Value->AsObject();
        const auto S = Section(Source, Part);
        const FString MaterialId = Part->GetStringField(TEXT("material"));
        if (!S.valid() || !Materials.Contains(MaterialId)) return false;

        FRawSection Raw;
        Raw.MaterialId = MaterialId;
        const bool bPatina = MaterialId.StartsWith(TEXT("Patina_"));
        Raw.Verts.SetNumUninitialized(int32(S.count));
        for (size_t I = 0; I < S.count; ++I)
        {
            const auto UV = S.uv(I);
            const auto Aux = S.uv2(I);
            const auto Paint = S.color(I);
            FRawVert& Dst = Raw.Verts[int32(I)];
            Dst.Pos = V3(S.vertex(I).cm());
            Dst.Norm = V3(S.normal(I).axes()).GetSafeNormal();
            Dst.UV0 = FVector2f(UV.x, UV.y);
            Dst.UV1 = FVector2f(Aux.x, Aux.y);
            Dst.Col = FVector4f(Paint.r, Paint.g, Paint.b, Paint.a);
            // Red is reserved for the formwork profile on Patina. G/B/A
            // retain corner occlusion, chipped edges and painted wear.
            if (bPatina) Dst.Col.X = 1.f;
        }
        Raw.Tris.Reserve(int32(S.indices));
        for (size_t I = 0; I < S.indices; I += 3)
        {
            const uint32 A = S.unrealIndex(I), B = S.unrealIndex(I + 1), C = S.unrealIndex(I + 2);
            if (A >= S.count || B >= S.count || C >= S.count) return false;
            if (A == B || B == C || A == C) continue;
            Raw.Tris.Add(A);
            Raw.Tris.Add(B);
            Raw.Tris.Add(C);
        }
        if (Role == TEXT("rock"))
        {
            SubdivideAndSculptBoulder(Raw);
        }
        else if (Role == TEXT("terrain"))
        {
            SubdivideAndSmoothTerrain(Raw);
            if (!AddTerrainRelief(Raw, *Materials.FindChecked(MaterialId))) return false;
        }
        else if (Role == TEXT("lake"))
        {
            SubdivideSurface(Raw);
            SubdivideSurface(Raw, -1);
            SubdivideSurface(Raw, -2, Pool);
            if (Pool.bIsValid) SubdivideSurface(Raw, -3, Pool);
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_WATER_MESH vertices=%d triangles=%d"),
                   Raw.Verts.Num(), Raw.Tris.Num()/3);
        }
        else if (Role == TEXT("mountain"))
        {
            SubdivideAndSculptMountain(Raw);
        }
        Sections.Add(MoveTemp(Raw));
    }
    if (!DetailPowerStation(Name,Catalog,Sections)) return false;
    if (Role == TEXT("building") || Role == TEXT("prop"))
        BakeArchitecturalCurvatureAndAO(Sections);
    return BuildMesh(Name, Role, Sections, Materials);
}

struct FLatheRing
{
    float X;
    float R;
    FVector4f Col; // RGB = linear color, A = incandescent tracer heat (0..1)
    float Metal;
    float Rough;
};

static void AppendLatheSegment(TArray<FRawVert>& Verts, TArray<uint32>& Tris,
                               const FLatheRing& R0, const FLatheRing& R1, int32 Sides, float OutwardSign = 1.f)
{
    const float Dx = R1.X - R0.X;
    const float Dr = R1.R - R0.R;
    const uint32 Base = uint32(Verts.Num());
    for (int32 S = 0; S <= Sides; ++S)
    {
        const float Frac = float(S) / float(Sides);
        const float Ang = Frac * 2.f * PI;
        const float Cy = FMath::Cos(Ang), Sz = FMath::Sin(Ang);
        FVector3f N(-Dr, Dx * Cy, Dx * Sz);
        if (N.IsNearlyZero()) N = FVector3f(Dx >= 0.f ? 1.f : -1.f, 0.f, 0.f);
        N = (N.GetSafeNormal()) * OutwardSign;

        FRawVert V0;
        V0.Pos = FVector3f(R0.X, R0.R * Cy, R0.R * Sz);
        V0.Norm = N;
        V0.UV0 = FVector2f(Frac, 0.f);
        V0.UV1 = FVector2f(R0.Metal, R0.Rough);
        V0.Col = R0.Col;

        FRawVert V1;
        V1.Pos = FVector3f(R1.X, R1.R * Cy, R1.R * Sz);
        V1.Norm = N;
        V1.UV0 = FVector2f(Frac, 1.f);
        V1.UV1 = FVector2f(R1.Metal, R1.Rough);
        V1.Col = R1.Col;

        Verts.Add(V0);
        Verts.Add(V1);
    }
    auto EmitOriented = [&](uint32 I0, uint32 I1, uint32 I2) {
        if ((Verts[I0].Pos - Verts[I1].Pos).IsNearlyZero() ||
            (Verts[I1].Pos - Verts[I2].Pos).IsNearlyZero() ||
            (Verts[I2].Pos - Verts[I0].Pos).IsNearlyZero()) return;
        const FVector3f Cross = FVector3f::CrossProduct(Verts[I2].Pos - Verts[I0].Pos, Verts[I1].Pos - Verts[I0].Pos);
        const FVector3f TargetN = Verts[I0].Norm + Verts[I1].Norm + Verts[I2].Norm;
        if (FVector3f::DotProduct(Cross, TargetN) < 0.f) Swap(I1, I2);
        Tris.Append({I0, I1, I2});
    };
    for (int32 S = 0; S < Sides; ++S)
    {
        const uint32 A = Base + uint32(S * 2);
        const uint32 B = A + 1;
        const uint32 C = A + 3;
        const uint32 D = A + 2;
        EmitOriented(A, B, C);
        EmitOriented(A, C, D);
    }
}

static void AppendQuad(TArray<FRawVert>& Verts, TArray<uint32>& Tris,
                       const FVector3f& P0, const FVector3f& P1, const FVector3f& P2, const FVector3f& P3,
                       const FVector3f& OutwardN, const FVector4f& Col, float Metal, float Rough)
{
    const uint32 Base = uint32(Verts.Num());
    const FVector3f Pts[4] = {P0, P1, P2, P3};
    const FVector2f Uvs[4] = {FVector2f(0,0), FVector2f(1,0), FVector2f(1,1), FVector2f(0,1)};
    for (int32 K = 0; K < 4; ++K)
    {
        FRawVert V;
        V.Pos = Pts[K];
        V.Norm = OutwardN;
        V.UV0 = Uvs[K];
        V.UV1 = FVector2f(Metal, Rough);
        V.Col = Col;
        Verts.Add(V);
    }
    auto Emit = [&](uint32 I0, uint32 I1, uint32 I2) {
        const FVector3f Cross = FVector3f::CrossProduct(Verts[I2].Pos - Verts[I0].Pos, Verts[I1].Pos - Verts[I0].Pos);
        if (FVector3f::DotProduct(Cross, OutwardN) < 0.f) Swap(I1, I2);
        Tris.Append({I0, I1, I2});
    };
    Emit(Base + 0, Base + 1, Base + 2);
    Emit(Base + 0, Base + 2, Base + 3);
}

static bool CreateOrdnanceMeshes()
{
    UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Ordnance.M_Ordnance"));
    if (!Mat) return false;

    FSurfaces Materials;
    Materials.Add(TEXT("Ordnance"),Mat);
    auto SaveRound = [&](const TCHAR* Name, TArray<FRawVert>& Verts, TArray<uint32>& Tris)
    {
        TArray<FRawSection> Parts;
        Parts.Add(FRawSection{TEXT("Ordnance"),MoveTemp(Verts),MoveTemp(Tris)});
        return BuildMesh(Name,TEXT("ordnance"),Parts,Materials);
    };

    // Projectile axis is +X. Dimensions throughout this builder are cm.
    {
        TArray<FRawVert> V;
        TArray<uint32> T;
        const FVector4f TracerGlow(1.0f, 0.65f, 0.20f, 1.0f);
        const FVector4f DarkSteel(0.10f, 0.11f, 0.12f, 0.0f);
        const FVector4f CopperBand(0.82f, 0.36f, 0.14f, 0.0f);
        const FVector4f OliveBody(0.14f, 0.17f, 0.10f, 0.0f);
        const FVector4f CrimsonBand(0.78f, 0.11f, 0.05f, 0.0f);
        const FVector4f OgiveSteel(0.28f, 0.30f, 0.33f, 0.0f);

        const FLatheRing Rings[] = {
            {-42.f,  0.0f, TracerGlow,  0.10f, 0.30f},
            {-42.f,  7.2f, TracerGlow,  0.10f, 0.30f},
            {-44.f,  9.8f, DarkSteel,   0.85f, 0.38f},
            {-37.f, 12.2f, OliveBody,   0.38f, 0.48f},
            {-32.f, 12.2f, OliveBody,   0.38f, 0.48f},
            {-31.5f,13.1f, CopperBand,  0.95f, 0.22f},
            {-24.5f,13.1f, CopperBand,  0.95f, 0.22f},
            {-24.f, 12.3f, OliveBody,   0.36f, 0.46f},
            {  8.f, 12.3f, OliveBody,   0.36f, 0.46f},
            {  8.2f,12.35f,CrimsonBand, 0.18f, 0.36f},
            { 15.5f,12.2f, CrimsonBand, 0.18f, 0.36f},
            { 15.8f,12.15f,OgiveSteel,  0.88f, 0.26f},
            { 25.f, 10.4f, OgiveSteel,  0.88f, 0.26f},
            { 34.f,  7.2f, OgiveSteel,  0.90f, 0.24f},
            { 41.f,  3.3f, OgiveSteel,  0.92f, 0.22f},
            { 46.f,  0.0f, OgiveSteel,  0.94f, 0.20f},
        };
        for (int32 I = 0; I + 1 < UE_ARRAY_COUNT(Rings); ++I)
        {
            AppendLatheSegment(V, T, Rings[I], Rings[I + 1], 28);
        }
        if (!SaveRound(TEXT("CannonShell"), V, T)) return false;
    }

    // Finned missile, 154 cm from tail to nose.
    {
        TArray<FRawVert> V;
        TArray<uint32> T;
        const FVector4f NozzleFlame(1.0f, 0.62f, 0.16f, 1.0f);
        const FVector4f Gunmetal(0.14f, 0.16f, 0.18f, 0.0f);
        const FVector4f WhiteBody(0.80f, 0.78f, 0.74f, 0.0f);
        const FVector4f RedHead(0.76f, 0.08f, 0.04f, 0.0f);

        const FLatheRing Rings[] = {
            {-72.f, 0.0f, NozzleFlame, 0.10f, 0.25f},
            {-72.f, 5.8f, NozzleFlame, 0.10f, 0.25f},
            {-76.f, 7.8f, Gunmetal,    0.86f, 0.34f},
            {-63.f, 9.4f, Gunmetal,    0.86f, 0.34f},
            {-62.5f,9.5f, WhiteBody,   0.18f, 0.36f},
            {-12.f, 9.5f, WhiteBody,   0.18f, 0.36f},
            {-11.8f,9.55f,Gunmetal,    0.72f, 0.34f},
            { -3.f, 9.55f,Gunmetal,    0.72f, 0.34f},
            { -2.8f,9.5f, WhiteBody,   0.18f, 0.36f},
            { 34.f, 9.5f, WhiteBody,   0.18f, 0.36f},
            { 34.3f,9.5f, RedHead,     0.22f, 0.30f},
            { 48.f, 8.1f, RedHead,     0.22f, 0.30f},
            { 60.f, 5.4f, RedHead,     0.24f, 0.28f},
            { 70.f, 2.3f, RedHead,     0.26f, 0.26f},
            { 76.f, 0.0f, RedHead,     0.28f, 0.24f},
        };
        for (int32 I = 0; I + 1 < UE_ARRAY_COUNT(Rings); ++I)
        {
            AppendLatheSegment(V, T, Rings[I], Rings[I + 1], 24);
        }

        // 4 cruciform swept delta tail fins + 4 forward guidance strakes.
        auto AddFinSet = [&](float XBack, float XFront, float XTipBack, float XTipFront, float RInner, float ROuter, float HalfThick)
        {
            for (int32 F = 0; F < 4; ++F)
            {
                const float Ang = float(F) * HALF_PI + 0.25f * PI;
                const FVector3f Rad(0.f, FMath::Cos(Ang), FMath::Sin(Ang));
                const FVector3f Side(0.f, -FMath::Sin(Ang), FMath::Cos(Ang));
                const FVector3f B0 = FVector3f(XBack, 0, 0) + Rad * RInner;
                const FVector3f B1 = FVector3f(XFront, 0, 0) + Rad * RInner;
                const FVector3f T1 = FVector3f(XTipFront, 0, 0) + Rad * ROuter;
                const FVector3f T0 = FVector3f(XTipBack, 0, 0) + Rad * ROuter;
                const FVector3f Off = Side * HalfThick;
                AppendQuad(V, T, B0 + Off, B1 + Off, T1 + Off, T0 + Off, Side, Gunmetal, 0.84f, 0.32f);
                AppendQuad(V, T, B1 - Off, B0 - Off, T0 - Off, T1 - Off, -Side, Gunmetal, 0.84f, 0.32f);
                AppendQuad(V, T, B1 - Off, T1 - Off, T1 + Off, B1 + Off, FVector3f(0.7f, Rad.Y * 0.7f, Rad.Z * 0.7f).GetSafeNormal(), Gunmetal, 0.84f, 0.32f);
                AppendQuad(V, T, T0 - Off, T1 - Off, T1 + Off, T0 + Off, Rad, RedHead, 0.25f, 0.32f);
                AppendQuad(V, T, B0 - Off, T0 - Off, T0 + Off, B0 + Off, FVector3f(-1.f, 0.f, 0.f), Gunmetal, 0.84f, 0.32f);
            }
        };
        AddFinSet(-71.f, -36.f, -73.f, -52.f, 8.8f, 25.5f, 0.75f);
        AddFinSet(  8.f,  28.f,  10.f,  20.f, 9.0f, 17.5f, 0.55f);

        if (!SaveRound(TEXT("AtmMissile"), V, T)) return false;
    }

    // 3. SM_BrassCase: Spent 220mm bottlenecked gleaming brass artillery shell casing (+X mouth, hollow blackened neck).
    {
        TArray<FRawVert> V;
        TArray<uint32> T;
        const FVector4f Primer(0.32f, 0.28f, 0.22f, 0.0f);
        const FVector4f Brass(0.88f, 0.63f, 0.17f, 0.0f);
        const FVector4f ScorchNeck(0.34f, 0.24f, 0.11f, 0.0f);
        const FVector4f SootInside(0.03f, 0.028f, 0.025f, 0.0f);

        const FLatheRing Outer[] = {
            {-34.f,  0.0f, Primer,     0.75f, 0.38f},
            {-34.f,  4.2f, Primer,     0.75f, 0.38f},
            {-34.f, 13.4f, Brass,      0.94f, 0.24f},
            {-31.5f,13.4f, Brass,      0.94f, 0.24f},
            {-31.2f,11.6f, Primer,     0.80f, 0.36f},
            {-29.0f,11.6f, Primer,     0.80f, 0.36f},
            {-28.6f,12.3f, Brass,      0.95f, 0.20f},
            { 14.0f,12.0f, Brass,      0.95f, 0.21f},
            { 22.0f,10.6f, Brass,      0.93f, 0.24f},
            { 34.0f,10.5f, ScorchNeck, 0.72f, 0.44f},
            { 34.0f, 9.7f, ScorchNeck, 0.55f, 0.52f},
        };
        for (int32 I = 0; I + 1 < UE_ARRAY_COUNT(Outer); ++I)
        {
            AppendLatheSegment(V, T, Outer[I], Outer[I + 1], 24, 1.f);
        }
        const FLatheRing InnerA{34.0f, 9.7f, SootInside, 0.20f, 0.88f};
        const FLatheRing InnerB{18.0f, 9.5f, SootInside, 0.15f, 0.92f};
        const FLatheRing InnerC{18.0f, 0.0f, SootInside, 0.15f, 0.92f};
        AppendLatheSegment(V, T, InnerA, InnerB, 24, -1.f);
        AppendLatheSegment(V, T, InnerB, InnerC, 24, -1.f);

        if (!SaveRound(TEXT("BrassCase"), V, T)) return false;
    }
    return true;
}
}

UReservoirBakeCommandlet::UReservoirBakeCommandlet()
{
    IsClient = false;
    IsServer = false;
    IsEditor = true;
    LogToConsole = true;
}

int32 UReservoirBakeCommandlet::Main(const FString& Params)
{
    using namespace Reservoir;
    const FString Art = FPaths::ProjectDir() / TEXT("SourceArt");
    const auto Scene = ReadJson(DataDir() / TEXT("scene.json"));
    const auto Catalog = ReadJson(Art / TEXT("materials.json"));

    TArray<uint8> Geometry;
    if (!Scene || !Catalog || Scene->GetIntegerField(TEXT("format")) != 1 ||
        !FFileHelper::LoadFileToArray(Geometry, *(Art / TEXT("geometry.bin"))))
    {
        UE_LOG(LogTemp, Error, TEXT("Run Tools/reservoir.py prepare before baking."));
        return 1;
    }
    FSurfaces Materials;
    if (!CreateSurfaces(Catalog, Materials))
    {
        UE_LOG(LogTemp, Error, TEXT("Reservoir material preparation failed."));
        return 2;
    }
    // Lake UVs store the exported horizontal position in metres. Locate
    // the receiving pool from the sill, even when the sluice is moved.
    FBox2f Pool(ForceInit);
    for (const auto& Value : Scene->GetArrayField(TEXT("models")))
    {
        const auto& Item=Value->AsObject();
        if (Item->GetStringField(TEXT("role"))!=TEXT("spill")) continue;
        TArray<uint8> Poses;
        const size_t Offset=Item->GetIntegerField(TEXT("poses"));
        if (!FFileHelper::LoadFileToArray(Poses,*(DataDir()/TEXT("placements.bin"))) ||
            !Bytes(Poses).fits(Offset,sizeof(ridge::Matrix))) return 3;
        const auto Lip=Bytes(Poses).get<ridge::Matrix>(Offset).p;
        const auto& Flow=Item->GetObjectField(TEXT("flow"));
        const float Reach=Flow->GetNumberField(TEXT("speed"))*FMath::Sqrt(2.*Flow->GetNumberField(TEXT("drop"))/9.81);
        const FVector2f Impact(Lip.x,Lip.z+Reach);
        Pool+=Impact+FVector2f(-4.f,-2.f);
        Pool+=Impact+FVector2f(4.f,6.f);
    }
    int32 Count = 0;
    for (const auto& Value : Scene->GetArrayField(TEXT("models")))
    {
        const auto& Item = Value->AsObject();
        if (!CreateGeometry(Item->GetStringField(TEXT("id")), Item->GetStringField(TEXT("role")),
                            Item->GetArrayField(TEXT("parts")), Bytes(Geometry), Materials, Catalog, Pool))
        {
            UE_LOG(LogTemp, Error, TEXT("Failed to build %s"), *Item->GetStringField(TEXT("id")));
            return 3;
        }
        ++Count;
    }
    // Belt, revolver, goggles and other rigid pieces move as ten objects.
    // Their vertices never have to be skinned or uploaded again while walking.
    TMap<int32, TArray<TSharedPtr<FJsonValue>>> Gear;
    for (const auto& Part : Scene->GetObjectField(TEXT("hunter"))->GetArrayField(TEXT("parts")))
    {
        const auto& Info = Part->AsObject();
        if (Info->HasField(TEXT("rigid"))) Gear.FindOrAdd(Info->GetIntegerField(TEXT("rigid"))).Add(Part);
    }
    if (!FFileHelper::LoadFileToArray(Geometry, *(DataDir() / TEXT("hunter.bin")))) return 4;
    for (const auto& Item : Gear)
    {
        if (!CreateGeometry(GearName(Item.Key), TEXT("gear"), Item.Value, Bytes(Geometry), Materials, Catalog)) return 5;
        ++Count;
    }
    if (!CreateOrdnanceMeshes())
    {
        UE_LOG(LogTemp, Error, TEXT("Failed to build 3D ordnance meshes."));
        return 6;
    }
    Count += 3;
    FAssetCompilingManager::Get().FinishAllCompilation();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_BAKED models=%d materials=%d"), Count, Materials.Num());
    return Count > 0 ? 0 : 4;
}
