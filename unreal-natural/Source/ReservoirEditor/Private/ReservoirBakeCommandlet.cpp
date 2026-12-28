#include "ReservoirBakeCommandlet.h"

#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/NaniteAssemblyData.h"
#include "Engine/Texture2D.h"
#include "SurfaceRelief.h"
#include "Engine/StaticMeshSourceData.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "Misc/PackageName.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/BoxElem.h"
#include "ReservoirArt.h"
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

// Weld scan seams while interpolating the curvature of coarse boulders.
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
                // Curved PN-midpoint bulge removes hexagonal low-poly boulder flat facets.
                const FVector3f Bulge = -0.135f * (SN0 * FVector3f::DotProduct(Edge, SN0) - SN1 * FVector3f::DotProduct(Edge, SN1));
                MidPos = 0.5f * (P0 + P1) + Bulge;
                SharedEdgeMidPos.Add(QEdge, MidPos);
            }

            FRawVert Mid;
            Mid.Pos = MidPos;
            Mid.Norm = (V0.Norm + V1.Norm).GetSafeNormal();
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

// Shared edges for the 1.25 m terrain and 0.48 m lake grids. Lake positions
// stay planar here; the wave field displaces them at runtime.
void SubdivideSurface(FRawSection& Sec, int32 Pass = 0)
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
            if (Depth < -.5f || (Pass == -2 && Depth > 2.8f)) return MAX_uint32;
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

// Cut the reveal between successive concrete pours. Both lips cast real
// shadows. Shared corners have one inset even where the mesh has hard normals.
static int32 CutLiftJoints(FRawSection& Sec, float Lift)
{
    constexpr float HalfWidth = .8f, Depth = .52f; // cm
    using FLoop = TArray<FRawVert, TInlineAllocator<8>>;
    FRawSection Out;
    Out.MaterialId = Sec.MaterialId;
    TMap<FIntVector, FVector3f> Insets;
    auto Emit = [&](const FLoop& Loop)
    {
        if (Loop.Num() < 3) return;
        const uint32 First = Out.Verts.Num();
        for (const auto& V : Loop)
        {
            Out.Verts.Add(V);
            const float Offset = FMath::Abs(V.Pos.Z - FMath::RoundToFloat(V.Pos.Z / Lift)*Lift);
            if (Offset < HalfWidth)
            {
                const FVector3f Side(V.Norm.X, V.Norm.Y, 0.f);
                Insets.FindOrAdd(QuantizePos(V.Pos, 10.f), FVector3f::ZeroVector) += Side;
            }
        }
        for (int32 I = 2; I < Loop.Num(); ++I)
            Out.Tris.Append({First, First + uint32(I-1), First + uint32(I)});
    };
    for (int32 T = 0; T < Sec.Tris.Num(); T += 3)
    {
        FLoop Rest{Sec.Verts[Sec.Tris[T]], Sec.Verts[Sec.Tris[T+1]], Sec.Verts[Sec.Tris[T+2]]};
        const float Low = FMath::Min3(Rest[0].Pos.Z, Rest[1].Pos.Z, Rest[2].Pos.Z);
        const float High = FMath::Max3(Rest[0].Pos.Z, Rest[1].Pos.Z, Rest[2].Pos.Z);
        const int32 Start = FMath::CeilToInt((Low - HalfWidth)/Lift);
        const int32 End = FMath::FloorToInt((High + HalfWidth)/Lift);
        for (int32 I = Start; I <= End; ++I)
        {
            for (float Z : {I*Lift - HalfWidth, I*Lift, I*Lift + HalfWidth})
            {
                if (Z <= Low || Z >= High) continue;
                FLoop Below, Above;
                for (int32 J = 0; J < Rest.Num(); ++J)
                {
                    const auto& A = Rest[J];
                    const auto& B = Rest[(J+1) % Rest.Num()];
                    if (A.Pos.Z <= Z) Below.Add(A);
                    if (A.Pos.Z >= Z) Above.Add(A);
                    if (FMath::Min(A.Pos.Z,B.Pos.Z) >= Z || FMath::Max(A.Pos.Z,B.Pos.Z) <= Z) continue;
                    const auto& L = A.Pos.Z < B.Pos.Z ? A : B;
                    const auto& H = A.Pos.Z < B.Pos.Z ? B : A;
                    const float U = (Z - L.Pos.Z)/(H.Pos.Z - L.Pos.Z);
                    FRawVert Cut;
                    Cut.Pos = FMath::Lerp(L.Pos, H.Pos, U);
                    Cut.Pos.Z = Z;
                    Cut.Norm = FMath::Lerp(L.Norm, H.Norm, U).GetSafeNormal();
                    Cut.UV0 = FMath::Lerp(L.UV0, H.UV0, U);
                    Cut.UV1 = FMath::Lerp(L.UV1, H.UV1, U);
                    Cut.Col = FMath::Lerp(L.Col, H.Col, U);
                    Above.Add(Cut);
                    Below.Add(Cut);
                }
                Emit(Below);
                Rest = MoveTemp(Above);
            }
        }
        Emit(Rest);
    }
    if (Insets.IsEmpty()) return 0;
    for (auto& V : Out.Verts)
    {
        const float Offset = FMath::Abs(V.Pos.Z - FMath::RoundToFloat(V.Pos.Z / Lift)*Lift);
        if (Offset >= HalfWidth) continue;
        const FVector3f N = Insets.FindChecked(QuantizePos(V.Pos, 10.f)).GetSafeNormal();
        V.Pos -= N * (Depth * (1.f - Offset/HalfWidth));
    }
    // Separate vertex instances on each lip preserve the break in slope.
    SurfaceNormals(Out);
    Sec = MoveTemp(Out);
    return Insets.Num();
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
        float Height = FMath::Lerp(Cm(Soil, .36f), Cm(Grass, .32f), Meadow);
        Height = FMath::Lerp(Height, Cm(Beach, .38f), Shore);
        Height = FMath::Lerp(Height, Cm(Road, .23f), Route);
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

// The source mesh starts at the exact boundary of the drivable square.
// Retain those edges, then sample the bare-earth survey out to the horizon.
// Ring spacing is logarithmic, so detail is concentrated on the near slopes.
static bool SurveyRange(FRawSection& Sec, float WaterM)
{
    TArray<uint8> File;
    if (!FFileHelper::LoadFileToArray(File, *(FPaths::ProjectDir()/TEXT("Survey/Range.bin"))) ||
        File.Num() < 36 || FMemory::Memcmp(File.GetData(), "DEM1", 4) != 0) return false;

    int32 Columns, Rings;
    float Edge, Radius;
    FMemory::Memcpy(&Columns, File.GetData()+4, 4);
    FMemory::Memcpy(&Rings, File.GetData()+8, 4);
    FMemory::Memcpy(&Edge, File.GetData()+12, 4);
    FMemory::Memcpy(&Radius, File.GetData()+16, 4);
    if (Columns < 4 || Rings < 1 || Edge <= 0.f || Radius <= Edge*1.42f ||
        int64(Columns)*Rings*2 + 36 != File.Num()) return false;

    TArray<FVector3f> Rim;
    for (const auto& V : Sec.Verts)
    {
        if (!FMath::IsNearlyEqual(FMath::Max(FMath::Abs(V.Pos.X), FMath::Abs(V.Pos.Y)),
                                   Edge*100.f, .05f)) break;
        Rim.Add(V.Pos);
    }
    const int32 Count = Rim.Num();
    if (Count < 4 || Columns%Count || Count%4 ||
        Rim[0].X < 0.f || Rim[0].Y < 0.f || Rim[1].X >= Rim[0].X) return false;

    const int32 Steps = Columns/Count;
    const auto* HeightDm = reinterpret_cast<const int16*>(File.GetData()+32);
    Sec.Verts.SetNumUninitialized(Columns*(Rings+1));
    for (int32 I=0; I<Count; ++I)
    {
        const FVector3f A = Rim[I];
        const FVector3f B = Rim[(I+1)%Count];
        for (int32 J=0; J<Steps; ++J)
        {
            const FVector3f P = FMath::Lerp(A, B, float(J)/Steps);
            const int32 K = I*Steps+J;
            Sec.Verts[K] = {P, FVector3f::UpVector, FVector2f(P.X,P.Y)*.01f,
                            FVector2f::ZeroVector, FVector4f(0,0,0,1)};
        }
    }
    float MaxZ = 0.f;
    Sec.Tris.Reset(Columns*Rings*6);
    for (int32 I=0; I<Columns; ++I)
    {
        const FVector3f EdgePoint = Sec.Verts[I].Pos;
        const float Dist = EdgePoint.Size2D();
        const float LogRatio = FMath::Loge(Radius*100.f/Dist)/Rings;
        for (int32 J=0; J<Rings; ++J)
        {
            const float Scale = FMath::Exp((J+1)*LogRatio);
            const float MeasuredZ = WaterM*100.f + HeightDm[J*Columns+I]*10.f;
            const float Blend = FMath::SmoothStep(0.f, 29500.f, Dist*(Scale-1.f));
            const FVector3f P(EdgePoint.X*Scale,EdgePoint.Y*Scale,
                              FMath::Lerp(EdgePoint.Z,MeasuredZ,Blend));
            MaxZ = FMath::Max(MaxZ, P.Z);
            Sec.Verts[(J+1)*Columns+I] = {P, FVector3f::UpVector, FVector2f(P.X,P.Y)*.01f,
                                          FVector2f::ZeroVector,FVector4f(0,0,0,1)};
        }
    }
    for (uint32 J=0; J<uint32(Rings); ++J)
    {
        for (uint32 I=0; I<uint32(Columns); ++I)
        {
            const uint32 A = J*Columns + I, B = J*Columns + (I+1)%Columns;
            Sec.Tris.Append({A, B+Columns, A+Columns, A, B, B+Columns});
        }
    }
    SurfaceNormals(Sec);
    for (auto& V : Sec.Verts)
    {
        // Exposed outcrops, talus and soil depend on the measured grade.
        const float Grade = V.Norm.Z;
        const float Stable = FMath::SmoothStep(.68f,.92f,Grade);
        const float BelowTreeline = 1.f-FMath::SmoothStep(95000.f,153000.f,V.Pos.Z-WaterM*100.f);
        V.Col = FVector4f(FMath::SmoothStep(.53f,.78f,Grade)*(1.f-Stable),Stable*BelowTreeline,0.f,1.f);
    }
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SURVEY boundary=%d range_m=%.0f max_m=%.1f triangles=%d"),
           Count, Radius, MaxZ*.01f-WaterM, Sec.Tris.Num()/3);
    return true;
}
} // namespace

static bool BuildMesh(const FString& Name, const FString& Role, const TArray<FRawSection>& Sections,
                      const FSurfaces& Materials, FNaniteAssemblyData Assembly)
{
    const bool bTree = Assembly.IsValid();
    const bool bSprig = Role == TEXT("shoot");
    const bool bMeadow = Role == TEXT("grass");
    UStaticMesh* Mesh = NewArt<UStaticMesh>(MeshPath(Name));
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
        if (bTree && (!(*Material)->GetUsageByFlag(MATUSAGE_NaniteAssemblies) ||
                      !(*Material)->GetUsageByFlag(MATUSAGE_Voxels)))
        {
            UE_LOG(LogTemp, Error, TEXT("Missing assembly or voxel usage on %s"), *Raw.MaterialId);
            return false;
        }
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
    // Only scanned UV materials read tangent-space normals. Triplanar and
    // displaced surfaces use their own world-space frame.
    const bool bUseUVTangents = Sections.ContainsByPredicate([](const FRawSection& Part)
    {
        return Part.MaterialId.StartsWith(TEXT("Bedrock_"));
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
    if (bAllowNanite || bTree || bSprig || bMeadow)
    {
        FMeshNaniteSettings& Nanite = Mesh->GetNaniteSettings();
        Nanite.bEnabled = true;
        // A single root page folds the cooling towers while the first camera
        // requests leaf pages. Assembly tree voxel clusters carry part bone
        // influences that can exceed the 32 KB root page limit, so trees keep
        // one root page and prefetch their streaming pages at startup instead.
        if (bSprig || Role == TEXT("building")) Nanite.TargetMinimumResidencyInKB = 512;
        else if (Role == TEXT("mountain") || Role == TEXT("terrain")) Nanite.TargetMinimumResidencyInKB = 4096;

        // Keep the authored geometry for ray hits and collision, including
        // the lips of the concrete joints and the displaced road surface.
        Nanite.bExplicitTangents = bUseUVTangents;
        Nanite.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
        Nanite.FallbackRelativeError = 0.f;
        Nanite.FallbackPercentTriangles = 1.f;
        if (bTree || bSprig || bMeadow)
        {
            Nanite.ShapePreservation = ENaniteShapePreservation::Voxelize;
            // Don't let the triangle decimator strip needles before the first
            // coverage estimate. Leaves are much narrower than their stems.
            if (bSprig || bTree)
            {
                Nanite.VoxelLevel = 1;
                Nanite.PositionPrecision = 5;
            }
            Nanite.bVoxelOpacity = true;
            Nanite.bVoxelNDF = true;
            Nanite.NaniteAssemblyData = MoveTemp(Assembly);
            // A shoot is reused hundreds of times. Reduce each variant
            // once, preserving its local orientation and material boundary.
            if (bSprig) Nanite.FallbackPercentTriangles = FMath::Min(1.f, 128.f / TriCount);
            if (bMeadow) Nanite.FallbackPercentTriangles = .20f;
        }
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
    else if (Role == TEXT("tree") && !bTree && TriCount >= 800)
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

    if (bTree)
    {
        // UE uses the high-resolution source plus its assembly for Nanite,
        // and LOD0 for hardware ray intersections. Reducing a whole tree
        // at once collapses unrelated twigs onto each other.
        Mesh->GetHiResSourceModel().BuildSettings = Build;
        Mesh->CreateHiResMeshDescription(Description);
        Mesh->CommitHiResMeshDescription();
        TArray<FRawSection> Branches;
        Branches.SetNum(Sections.Num());
        if (!PlaceRayTracingShoots(Mesh->GetNaniteSettings().NaniteAssemblyData, Branches)) return false;
        for (int32 I=0; I<Branches.Num(); ++I)
            if (!Branches[I].Tris.IsEmpty()) AddGeometry(Branches[I], FPolygonGroupID(I));
    }
    Mesh->CreateMeshDescription(0, MoveTemp(Description));
    Mesh->CommitMeshDescription(0);
    if (bTree) Mesh->RecacheNaniteAssemblyReferences();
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
    if (bTree)
    {
        const int32 Shoots = Mesh->GetNaniteSettings().NaniteAssemblyData.Nodes.Num();
        if (!Mesh->HasValidNaniteData() || !Mesh->IsNaniteAssembly() || Shoots <= 0 ||
            !Mesh->IsHiResMeshDescriptionValid() || Mesh->GetNumTriangles(0) <= TriCount) return false;
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_CANOPY tree=%s shoots=%d fallback=%d"),
            *Name, Shoots, Mesh->GetNumTriangles(0));
    }
    if (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("glazing") || Role == TEXT("landform") || Role == TEXT("mountain"))
    {
        Mesh->CreateBodySetup();
        if (UBodySetup* Body = Mesh->GetBodySetup())
        {
            Body->CollisionTraceFlag = CTF_UseComplexAsSimple;
            Body->InvalidatePhysicsData();
            Body->CreatePhysicsMeshes();
        }
    }
    else if (Role == TEXT("tree") || Role == TEXT("prop") || Role == TEXT("rock"))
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
                           ridge::Blob Source, const FSurfaces& Materials, float WaterM = 0.f)
{
    FNaniteAssemblyData Assembly;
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
        float LiftMetres = 0.f;
        if (Role == TEXT("building") && Part->TryGetNumberField(TEXT("lift"), LiftMetres))
        {
            if (!FMath::IsFinite(LiftMetres) || LiftMetres < .3f) return false;
            const int32 Cuts = CutLiftJoints(Raw, LiftMetres * 100.f);
            UE_LOG(LogTemp, Display, TEXT("RESERVOIR_CONCRETE %s inset_vertices=%d triangles=%d"),
                   *Name, Cuts, Raw.Tris.Num()/3);
        }
        else if (Role == TEXT("grass"))
        {
            GrowMeadow(Raw);
        }
        else if (Role == TEXT("tree") && (MaterialId.StartsWith(TEXT("Needles_")) ||
                                          MaterialId.StartsWith(TEXT("Leaves_"))))
        {
            if (!AttachShoots(Raw, Sections.Num(), Assembly)) return false;
        }
        else if (Role == TEXT("rock"))
        {
            SubdivideAndSculptBoulder(Raw);
        }
        else if (Role == TEXT("spill"))
        {
            // Sample both sides of each advected parcel along the arc.
            SubdivideSurface(Raw);
        }
        else if (Role == TEXT("terrain") || Role == TEXT("lake"))
        {
            SubdivideSurface(Raw);
            if (Role == TEXT("lake"))
            {
                SubdivideSurface(Raw, -1);
                SubdivideSurface(Raw, -2);
                UE_LOG(LogTemp, Display, TEXT("RESERVOIR_WATER_MESH vertices=%d triangles=%d"),
                       Raw.Verts.Num(), Raw.Tris.Num()/3);
            }
            if (Role == TEXT("terrain") && !AddTerrainRelief(Raw, *Materials.FindChecked(MaterialId)))
                return false;
        }
        else if (Role == TEXT("mountain"))
        {
            if (!SurveyRange(Raw, WaterM)) return false;
        }
        Sections.Add(MoveTemp(Raw));
    }

    return BuildMesh(Name, Role, Sections, Materials, MoveTemp(Assembly));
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
        return BuildMesh(Name,TEXT("ordnance"),Parts,Materials,{});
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
    int32 Count = 0;
    for (const auto& Pair : Materials)
    {
        if (!Pair.Key.StartsWith(TEXT("Needles_")) && !Pair.Key.StartsWith(TEXT("Leaves_"))) continue;
        for (int32 I=0; I<ShootVariants; ++I)
        {
            const FString Name = FString::Printf(TEXT("%sShoot_%d"), *Pair.Key.Left(Pair.Key.Find(TEXT("_"))), I);
            TArray<FRawSection> Shoots;
            Shoots.Add(GrowShoot(Pair.Key, I));
            if (!BuildMesh(Name, TEXT("shoot"), Shoots, Materials, {}))
            {
                UE_LOG(LogTemp, Error, TEXT("Failed to build branch %s"), *Name);
                return 3;
            }
            ++Count;
        }
    }
    for (const auto& Value : Scene->GetArrayField(TEXT("models")))
    {
        const auto& Item = Value->AsObject();
        if (!CreateGeometry(Item->GetStringField(TEXT("id")), Item->GetStringField(TEXT("role")),
                            Item->GetArrayField(TEXT("parts")), Bytes(Geometry), Materials, Scene->GetNumberField(TEXT("water"))))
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
        if (!CreateGeometry(GearName(Item.Key), TEXT("gear"), Item.Value, Bytes(Geometry), Materials)) return 5;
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
