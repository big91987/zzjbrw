#include "ReservoirShard.h"

#include "Async/ParallelFor.h"
#include "Chaos/Convex.h"
#include "Components/StaticMeshComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "Engine/StaticMesh.h"
#include "Generators/SphereGenerator.h"
#include "Operations/MeshBoolean.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/ConvexElem.h"
#include "ReservoirRun.h"
#include "Serialization/MemoryHasher.h"
#include "StaticMeshResources.h"
#include "Tasks/Task.h"
#include "Voronoi/Voronoi.h"

void UReservoirShard::GetMeshId(FString& OutMeshId)
{
    // UE 5.9 keys the body setup on its simple shapes and flags. Only the
    // provider knows the triangle data. Without this key, every excavation
    // can reuse the cached collision of a completely different outcrop.
    if (!ContainsPhysicsTriMeshData(false)) return;
    FMemoryHasherBlake3 Hash;
    for (int32 I=0; I<GetNumSections(); ++I)
    {
        auto& S=*GetProcMeshSection(I);
        if (!S.bEnableCollision) continue;
        int32 Count=S.ProcVertexBuffer.Num(), Indices=S.ProcIndexBuffer.Num();
        Hash << I << Count << Indices;
        for (auto& V : S.ProcVertexBuffer)
        {
            FVector3f P(V.Position);
            Hash.Serialize(&P,sizeof(P));
            Hash.Serialize(&V.UV0,sizeof(V.UV0));
        }
        if (Indices) Hash.Serialize(S.ProcIndexBuffer.GetData(),Indices*sizeof(uint32));
    }
    OutMeshId=TEXT("ReservoirCut_")+FGuid::NewGuidFromHash(Hash.Finalize()).ToString();
}

namespace
{
// Work in centimetres in a rigid frame. The scan scale is applied only once.
// Secondary fractures start from the actual, already clipped moving mesh.
using FSection = FProcMeshSection;
using FVertex = FProcMeshVertex;
struct FTriangle
{
    FBox Bounds;
    int32 Section;
    uint32 A, B, C;
};

}

struct FReservoirFractureScan
{
    TArray<FSection> Sections;
    TArray<FTriangle> Triangles;
    FBox Bounds{ForceInit};
    int32 Depth = 0;
    static constexpr int32 Resolution = 20;
    TArray<TArray<int32>> Bins;

    int32 Bin(double Value, int32 Axis) const
    {
        const double T = (Value - Bounds.Min[Axis]) / Bounds.GetSize()[Axis];
        return FMath::Clamp(int32(T * Resolution), 0, Resolution - 1);
    }

    bool Read(UMeshComponent& Body, const FVector* InstanceScale = nullptr)
    {
        if (auto* Moving = Cast<UReservoirShard>(&Body))
        {
            for (int32 I = 0; I < Moving->GetNumSections(); ++I)
                Sections.Add(*Moving->GetProcMeshSection(I));
        }
        else
        {
            UStaticMesh* Mesh = CastChecked<UStaticMeshComponent>(&Body)->GetStaticMesh();
            if (!Mesh || !Mesh->bAllowCPUAccess || !Mesh->GetRenderData() ||
                Mesh->GetRenderData()->LODResources.IsEmpty()) return false;
            const auto& LOD = Mesh->GetRenderData()->LODResources[0];
            const auto& Buffers = LOD.VertexBuffers;
            const auto& Vertices = Buffers.StaticMeshVertexBuffer;
            const auto& Positions = Buffers.PositionVertexBuffer;
            const auto Indices = LOD.IndexBuffer.GetArrayView();
            if (!Indices.Num() || Vertices.GetNumTexCoords() < 2 || !Positions.GetNumVertices()) return false;
            Sections.SetNum(Mesh->GetStaticMaterials().Num());
            const FVector Scale = InstanceScale ? *InstanceScale : Body.GetComponentScale();
            for (const FStaticMeshSection& Src : LOD.Sections)
            {
                FSection& Out = Sections[Src.MaterialIndex];
                const int32 Offset = Out.ProcVertexBuffer.Num();
                const uint32 First = Src.MinVertexIndex;
                for (uint32 I = First; I <= Src.MaxVertexIndex; ++I)
                {
                    auto& V = Out.ProcVertexBuffer.AddDefaulted_GetRef();
                    V.Position = FVector(Positions.VertexPosition(I)) * Scale;
                    V.Normal = (FVector(Vertices.VertexTangentZ(I)) / Scale).GetSafeNormal();
                    const FVector T = (FVector(Vertices.VertexTangentX(I)) * Scale).GetSafeNormal();
                    V.Tangent = FProcMeshTangent(T, ((V.Normal ^ T) | FVector(Vertices.VertexTangentY(I))) < 0.);
                    V.UV0 = FVector2D(Vertices.GetVertexUV(I,0));
                    V.UV1 = FVector2D(Vertices.GetVertexUV(I,1));
                    if (Buffers.ColorVertexBuffer.GetNumVertices())
                        V.Color = Buffers.ColorVertexBuffer.VertexColor(I);
                }
                for (uint32 I = 0; I < 3 * Src.NumTriangles; ++I)
                    Out.ProcIndexBuffer.Add(Offset + Indices[Src.FirstIndex + I] - First);
            }
        }
        for (int32 S = 0; S < Sections.Num(); ++S)
        {
            const auto& V = Sections[S].ProcVertexBuffer;
            const auto& Id = Sections[S].ProcIndexBuffer;
            for (int32 I = 0; I < Id.Num(); I += 3)
            {
                const uint32 A = Id[I], B = Id[I+1], C = Id[I+2];
                FBox Box(V[A].Position,V[A].Position);
                Box += V[B].Position;
                Box += V[C].Position;
                Triangles.Add({Box,S,A,B,C});
                Bounds += Box;
            }
        }
        if (Triangles.IsEmpty() || Bounds.GetSize().GetMin() < 1.) return false;
        // A scaled outcrop goes straight to a mesh boolean. Only the
        // smaller solid that comes out of it needs thickness queries.
        if (InstanceScale) return true;
        // A thickness ray through the scan avoids placing sites in air above
        // battlements or outside the sloped flanks of a concrete road barrier.
        Depth = Bounds.GetSize().X < Bounds.GetSize().Y ? 0 : 1;
        const int32 U = 1-Depth;
        Bins.SetNum(Resolution * Resolution);
        for (int32 I = 0; I < Triangles.Num(); ++I)
        {
            const FBox& B = Triangles[I].Bounds;
            for (int32 Z = Bin(B.Min.Z,2); Z <= Bin(B.Max.Z,2); ++Z)
            for (int32 X = Bin(B.Min[U],U); X <= Bin(B.Max[U],U); ++X)
                Bins[Z*Resolution+X].Add(I);
        }
        return true;
    }

    bool Contains(const FVector& P) const
    {
        if (!Bounds.IsInsideOrOn(P)) return false;
        const int32 U = 1-Depth;
        bool bFront = false, bBack = false;
        for (const int32 I : Bins[Bin(P.Z,2)*Resolution + Bin(P[U],U)])
        {
            const auto& F = Triangles[I];
            if (P[U] < F.Bounds.Min[U] || P[U] > F.Bounds.Max[U] ||
                P.Z < F.Bounds.Min.Z || P.Z > F.Bounds.Max.Z) continue;
            const auto& V = Sections[F.Section].ProcVertexBuffer;
            const FVector A = V[F.A].Position, B = V[F.B].Position - A, C = V[F.C].Position - A;
            const FVector Q = P - A;
            const double D = B[U]*C.Z-C[U]*B.Z;
            if (FMath::Abs(D) < 1.e-8) continue;
            const double S = (Q[U]*C.Z-C[U]*Q.Z)/D, T = (B[U]*Q.Z-Q[U]*B.Z)/D;
            if (S < 0. || T < 0. || S + T > 1.) continue;
            const double Side = S*B[Depth] + T*C[Depth] - Q[Depth];
            bFront |= Side >= 0.;
            bBack |= Side <= 0.;
            if (bFront && bBack) return true;
        }
        return false;
    }

    FVector SurfacePoint(const FVector& Contact) const
    {
        FVector Point = Bounds.GetCenter();
        double Best = DBL_MAX;
        for (const FTriangle& T : Triangles)
        {
            if (T.Bounds.ComputeSquaredDistanceToPoint(Contact) >= Best) continue;
            const auto& V = Sections[T.Section].ProcVertexBuffer;
            const FVector P = FMath::ClosestPointOnTriangleToPoint(Contact, V[T.A].Position,
                V[T.B].Position,V[T.C].Position);
            const double D = (P-Contact).SizeSquared();
            if (D < Best) { Best = D; Point = P; }
        }
        return Point;
    }
};

namespace
{
struct FBoundary
{
    FVector Normal;
    double Offset;
    int32 Other;
    TArray<FVector> Rim;

    double Side(const FVector& P) const { return (Normal | P) - Offset; }
};

struct FCell
{
    FBox Bounds{ForceInit};
    TArray<FBoundary> Faces;
    TArray<FSection> Sections;
    TArray<FVector> Hull;
    TArray<FStoneContact> Contacts;
    FVector Center = FVector::ZeroVector;
    TArray<FKConvexElem> Shapes;
    double SkinAreaY = 0.;

    void ClipAt(const FVector& P, const FVector& N)
    {
        Faces.Add({N,P | N,INDEX_NONE,{}});
    }
};

struct FCorner
{
    FVector Position;
    FVector Weights;
};

FVertex Interpolate(const FVertex& A, const FVertex& B, const FVertex& C, const FCorner& P)
{
    const FVector W = P.Weights;
    FVertex V;
    V.Position = P.Position;
    V.Normal = (A.Normal*W.X+B.Normal*W.Y+C.Normal*W.Z).GetSafeNormal(UE_SMALL_NUMBER,A.Normal);
    FVector X = A.Tangent.TangentX*W.X+B.Tangent.TangentX*W.Y+C.Tangent.TangentX*W.Z;
    X -= V.Normal*(V.Normal | X);
    V.Tangent = FProcMeshTangent(X.GetSafeNormal(UE_SMALL_NUMBER,A.Tangent.TangentX), A.Tangent.bFlipTangentY);
    V.UV0 = A.UV0*W.X+B.UV0*W.Y+C.UV0*W.Z;
    V.UV1 = A.UV1*W.X+B.UV1*W.Y+C.UV1*W.Z;
    V.Color = (A.Color.ReinterpretAsLinear()*W.X+B.Color.ReinterpretAsLinear()*W.Y+
               C.Color.ReinterpretAsLinear()*W.Z).ToFColor(false);
    return V;
}

// Clip the real exterior triangles, interpolating from the original three
// vertices only once. Keep intersections for the shared internal faces.
void Skin(const FReservoirFractureScan& Solid, FCell& Cell)
{
    Cell.Sections.SetNum(Solid.Sections.Num());
    TArray<FCorner,TInlineAllocator<12>> Polygon[2];
    auto Clip = [&](const FTriangle& F)
    {
        if (!Cell.Bounds.Intersect(F.Bounds)) return;
        const auto& V = Solid.Sections[F.Section].ProcVertexBuffer;
        const FVertex& A = V[F.A];
        const FVertex& B = V[F.B];
        const FVertex& C = V[F.C];
        int32 Read = 0;
        Polygon[0].Reset();
        Polygon[0].Add({A.Position,FVector(1,0,0)});
        Polygon[0].Add({B.Position,FVector(0,1,0)});
        Polygon[0].Add({C.Position,FVector(0,0,1)});
        bool bCut = false;
        for (const FBoundary& Face : Cell.Faces)
        {
            const auto& In = Polygon[Read];
            if (In.Num()<3) break;
            if (!In.ContainsByPredicate([&](const FCorner& P){ return Face.Side(P.Position)>0.; })) continue;
            auto& Out = Polygon[1-Read];
            Out.Reset();
            const FCorner* Last = &In.Last();
            double Distance = Face.Side(Last->Position);
            for (const auto& P : In)
            {
                const double D = Face.Side(P.Position);
                if ((Distance > 0.) != (D > 0.))
                {
                    const double T = Distance / (Distance-D);
                    Out.Add({FMath::Lerp(Last->Position,P.Position,T),FMath::Lerp(Last->Weights,P.Weights,T)});
                }
                if (D <= 0.) Out.Add(P);
                Distance = D;
                Last = &P;
            }
            bCut = true;
            Read = 1-Read;
        }
        const auto& Patch = Polygon[Read];
        if (Patch.Num() < 3) return;
        FSection& Dest = Cell.Sections[F.Section];
        const uint32 Start = Dest.ProcVertexBuffer.Num();
        if (bCut)
        {
            for (const auto& P : Patch)
            {
                Dest.ProcVertexBuffer.Add(Interpolate(A,B,C,P));
                for (auto& Face : Cell.Faces)
                    if (FMath::Abs(Face.Side(P.Position)) < 1.e-4) Face.Rim.Add(P.Position);
            }
        }
        else
        {
            Dest.ProcVertexBuffer.Add(A);
            Dest.ProcVertexBuffer.Add(B);
            Dest.ProcVertexBuffer.Add(C);
        }
        for (int32 I = 2; I < Patch.Num(); ++I)
        {
            const FVector Cross = (Patch[I-1].Position-Patch[0].Position)^(Patch[I].Position-Patch[0].Position);
            if (Cross.SizeSquared() < 1.e-10) continue;
            // Only the original exterior, before adding internal fracture faces.
            // Vertex normals fix winding on both sides of the scanned masonry.
            Cell.SkinAreaY += .5 * Cross.Y * FMath::Sign(Cross | (A.Normal+B.Normal+C.Normal));
            Dest.ProcIndexBuffer.Add(Start);
            Dest.ProcIndexBuffer.Add(Start+I-1);
            Dest.ProcIndexBuffer.Add(Start+I);
        }
    };
    // Only visit bins covered by this cell. A triangle crossing several bins
    // belongs to the first shared bin, so its area is counted exactly once.
    const int32 U = 1-Solid.Depth;
    const int32 X0 = Solid.Bin(Cell.Bounds.Min[U],U), X1 = Solid.Bin(Cell.Bounds.Max[U],U);
    const int32 Z0 = Solid.Bin(Cell.Bounds.Min.Z,2), Z1 = Solid.Bin(Cell.Bounds.Max.Z,2);
    if (X0 == 0 && Z0 == 0 && X1 == Solid.Resolution-1 && Z1 == Solid.Resolution-1)
    {
        for (const auto& F : Solid.Triangles) Clip(F);
        return;
    }
    for (int32 Z=Z0; Z<=Z1; ++Z)
    for (int32 X=X0; X<=X1; ++X)
    for (int32 Idx : Solid.Bins[Z*Solid.Resolution+X])
    {
        const auto& F = Solid.Triangles[Idx];
        if ((X>X0 && Solid.Bin(F.Bounds.Min[U],U)<X) ||
            (Z>Z0 && Solid.Bin(F.Bounds.Min.Z,2)<Z)) continue;
        Clip(F);
    }
}

// The point distribution follows the hit in the part's local frame. The
// outer population covers the whole object, including the unbroken masonry.
bool StoneCells(const FReservoirFractureScan& Solid, const FVector& Hit, double Pitch, bool bSecondary,
                EReservoirBreakMaterial Material, FRandomStream& Random, TArray<FCell>& Cells)
{
    const bool bMasonry = Material==EReservoirBreakMaterial::Masonry;
    const FBox& Box = Solid.Bounds;
    FVector Impact = Solid.SurfacePoint(Hit);
    TArray<FVector> Sites;
    auto Scatter = [&](int32 Target, double Radius, double Spacing)
    {
        const int32 Start = Sites.Num();
        for (int32 I = 0; I < Target*36 && Sites.Num() < Start+Target; ++I)
        {
            FVector P;
            for (int32 K = 0; K < 3; ++K)
            {
                const double Min = Radius > 0. ? FMath::Max(Box.Min[K],Impact[K]-Radius) : Box.Min[K];
                const double Max = Radius > 0. ? FMath::Min(Box.Max[K],Impact[K]+Radius) : Box.Max[K];
                P[K] = FMath::Lerp(Min,Max,Random.FRand());
            }
            if (Radius > 0. && (P-Impact).SizeSquared() > Radius*Radius) continue;
            if (!Solid.Contains(P)) continue;
            if (!Sites.ContainsByPredicate([&](const FVector& Q) {
                return (Q-P).SizeSquared() < Spacing*Spacing;
            })) Sites.Add(P);
        }
    };
    if (bSecondary)
    {
        // Preserve part of the core. Concentrate the fine fracture at the
        // surface that actually struck the floor or other rubble.
        const double Size = std::cbrt(Box.GetVolume());
        Scatter(Random.RandRange(4,6), 0., .19*Size);
        Scatter(Random.RandRange(5,8), .28*Size, FMath::Max(3.,.076*Size));
        Scatter(4, .12*Size, FMath::Max(2.2,.04*Size));
    }
    else if (Material==EReservoirBreakMaterial::Rock)
    {
        const double Size = std::cbrt(Box.GetVolume());
        const double Grain = FMath::Min(Pitch, .28*Size);
        // The pressure front is already bounded by the volume lost from
        // the rock. Concentrate comminution near the shell entry point.
        Scatter(FMath::Clamp(int32(.46*Box.GetVolume()/FMath::Pow(Grain,3.)), 12, 42),0.,.52*Grain);
        Scatter(22,1.3*Grain,.29*Grain);
        Scatter(15,.55*Grain,FMath::Max(1.7,.13*Grain));
    }
    else
    {
        const int32 Count = FMath::Clamp(FMath::RoundToInt(.81*Box.GetVolume()/FMath::Pow(Pitch,3.)),12,210);
        Scatter(Count,0.,.58*Pitch);
        const double Density = FMath::Clamp(Pitch/60.,.32,1.);
        Scatter(FMath::RoundToInt(62*Density),2.75*Pitch,.38*Pitch);
        Scatter(FMath::RoundToInt(52*Density),1.36*Pitch,.193*Pitch);
        Scatter(FMath::RoundToInt(34*Density),.58*Pitch,.107*Pitch);
        Scatter(FMath::RoundToInt(22*Density),.25*Pitch,FMath::Max(2.6,.049*Pitch));
        if (bMasonry && FMath::Abs(Impact.Y-Box.GetCenter().Y)>.2*Box.GetSize().Y)
        {
            // At the far face the reflected wave breaks out a second cone.
            // These sites remain supported unless the local load releases them.
            Impact.Y = Impact.Y<Box.GetCenter().Y ? Box.Max.Y : Box.Min.Y;
            Impact = Solid.SurfacePoint(Impact);
            Scatter(26,1.6*Pitch,.26*Pitch);
            Scatter(12,.70*Pitch,.14*Pitch);
        }
    }
    if (Sites.Num()<2) return false;
    // Horizontal mortar beds favour flatter breaks. Solve in stretched
    // space, then bring vertices and plane normals back into centimetres.
    const double Bedding = bMasonry ? 1.62 : 1.;
    const FVector Scale(1.,1.,Bedding);
    TArray<FVector> Seeds;
    Seeds.Reserve(Sites.Num());
    for (const auto& P : Sites) Seeds.Add(P*Scale);
    FVoronoiDiagram Diagram(Seeds,FBox(Box.Min*Scale,Box.Max*Scale),2.);
    TArray<FVoronoiCellInfo> Data;
    Diagram.ComputeAllCellsSerial(Data);
    if (Data.Num()!=Sites.Num()) return false;
    Cells.SetNum(Data.Num());
    for (int32 I=0; I<Data.Num(); ++I)
    {
        FCell& Cell = Cells[I];
        auto& D = Data[I];
        if (D.Vertices.IsEmpty()) return false;
        TArray<bool,TInlineAllocator<48>> Inside;
        for (FVector& P : D.Vertices)
        {
            P.Z /= Bedding;
            Cell.Bounds += P;
            Inside.Add(Solid.Contains(P));
        }
        Cell.Bounds = Cell.Bounds.ExpandBy(.001);
        int32 K = 0;
        for (const int32 Other : D.Neighbors)
        {
            const int32 Count = D.Faces[K++];
            if (Other>=0)
            {
                const FVector N = ((Seeds[Other]-Seeds[I])*Scale).GetSafeNormal();
                auto& Plane = Cell.Faces.Add_GetRef({N, N | ((Sites[I]+Sites[Other])*.5), Other, {}});
                // A chip deep inside a thick wall may never touch the exterior.
                for (int32 J=0; J<Count; ++J)
                {
                    const int32 Index = D.Faces[K+J];
                    if (Inside[Index]) Plane.Rim.Add(D.Vertices[Index]);
                }
            }
            K += Count;
        }
    }
    return true;
}

// Isolate lid, bottom and the four sides of the hollow case. Long grain
// splits between boards; a local cross-grain break tears a board obliquely.
void Boards(const FReservoirFractureScan& Solid, const FVector& Impact, double Pitch, FRandomStream& Random,
            TArray<FCell>& Cells)
{
    const FBox& Box = Solid.Bounds;
    FBox Body(ForceInit);
    const FSection* Shell = &Solid.Sections[0];
    for (const auto& S : Solid.Sections)
        if (S.ProcIndexBuffer.Num() > Shell->ProcIndexBuffer.Num()) Shell = &S;
    for (const FVertex& V : Shell->ProcVertexBuffer) Body += V.Position;
    const FVector Center = Body.GetCenter();
    const double Base = Box.Min.Z + Box.GetSize().Z*.16;
    const double Lid = Box.Min.Z + Box.GetSize().Z*.81;
    for (int32 Panel = 0; Panel < 6; ++Panel)
    {
        const int32 Axis = Panel/2;
        const double Sign = (Panel%2) ? 1. : -1.;
        const int32 Grain = Axis==1 ? 0 : 1;
        const int32 Cross = Axis==2 ? 0 : 2;
        FCell Side;
        Side.Bounds = Box;
        if (Axis==2)
        {
            Side.ClipAt(FVector(0,0,Sign>0 ? Lid : Base),FVector(0,0,-Sign));
        }
        else
        {
            Side.ClipAt(FVector(0,0,Base),-FVector::UpVector);
            Side.ClipAt(FVector(0,0,Lid),FVector::UpVector);
            for (double End : {-1.,1.})
            {
                FVector N = FVector::ZeroVector;
                N[Grain] = End;
                N[Axis] = -Sign;
                FVector Corner = Center;
                Corner[Grain] += End*Body.GetExtent()[Grain];
                Corner[Axis] += Sign*Body.GetExtent()[Axis];
                Side.ClipAt(Corner,N.GetSafeNormal());
            }
        }
        const double Width = Axis==2 ? Body.GetSize()[Cross] : Lid-Base;
        const int32 Strips = FMath::Clamp(FMath::RoundToInt(Width/Pitch),2,6);
        FVector Edge, Last;
        for (int32 I=0; I<Strips; ++I)
        {
            FCell Plank = Side;
            if (I) Plank.ClipAt(Edge,-Last);
            Edge = Center;
            Edge[Cross] = (Axis==2 ? Body.Min[Cross] : Base) +
                          Width*(I+1+Random.FRandRange(-.14f,.14f))/Strips;
            Last = FVector::ZeroVector;
            Last[Cross] = 1.;
            Last[Grain] = Random.FRandRange(-.038f,.038f);
            Last.Normalize();
            if (I+1<Strips) Plank.ClipAt(Edge,Last);

            if (Random.FRand() < .68f && Body.GetSize()[Grain]>Pitch*3.)
            {
                const double Span = Body.GetSize()[Grain];
                FVector P = Edge;
                P[Cross] -= .5*Width/Strips;
                P[Grain] += FMath::Clamp(.35*(Impact[Grain]-Center[Grain]),-.13*Span,.13*Span)
                          + Random.FRandRange(-.15f,.15f)*Span;
                FVector N = FVector::ZeroVector;
                N[Grain] = 1.;
                N[Cross] = Random.FRandRange(-1.4f,1.4f);
                N.Normalize();
                Cells.Add(Plank);
                Cells.Last().ClipAt(P,N);
                Plank.ClipAt(P,-N);
            }
            Cells.Add(MoveTemp(Plank));
        }
    }
}

// One polygon per real contact, assembled from the clipped scan and the
// Voronoi corners inside the solid. Both sides receive the same chipped face.
void CloseFace(FCell& A, FCell* B, FBoundary& Face, bool bWood, FRandomStream& Random, int32 Index)
{
    const FVector N = Face.Normal;
    FVector U, V;
    N.FindBestAxisVectors(U,V);
    V = N ^ U;
    TArray<FVector2D> Points, Loop;
    for (const auto& P : Face.Rim) Points.Add({P|U,P|V});
    Points.Sort([](const FVector2D& L,const FVector2D& R) {
        return L.X!=R.X ? L.X<R.X : L.Y<R.Y;
    });
    for (int32 Side=0; Side<2; ++Side)
    {
        const int32 First = Loop.Num();
        for (int32 I=0; I<Points.Num(); ++I)
        {
            const auto& P = Points[Side ? Points.Num()-I-1 : I];
            if (Loop.Num()>First && P.Equals(Loop.Last(),.0001)) continue;
            while (Loop.Num()>=First+2 && ((Loop.Last()-Loop.Last(1))^(P-Loop.Last()))<=1.e-6)
                Loop.Pop(EAllowShrinking::No);
            Loop.Add(P);
        }
        if (Loop.Num()>First) Loop.Pop(EAllowShrinking::No);
    }
    if (Loop.Num()<3) return;

    TArray<FVector> Rim;
    FVector Center = FVector::ZeroVector;
    double Area = 0.;
    for (int32 I=0; I<Loop.Num(); ++I)
    {
        Area += .5*(Loop[I]^Loop[(I+1)%Loop.Num()]);
        const FVector P = N*Face.Offset+U*Loop[I].X+V*Loop[I].Y;
        Rim.Add(P);
        Center += P;
    }
    if (Area < .0001) return;
    Center /= Rim.Num();
    A.Hull.Append(Rim);
    if (B)
    {
        B->Hull.Append(Rim);
        A.Contacts.Add({Face.Other,float(Area),float(-N.Z*Area)});
        B->Contacts.Add({Index,float(Area),float(N.Z*Area)});
    }

    auto Facet = [&](const FVector& P, const FVector& Q, const FVector& R)
    {
        const FVector Outward = ((Q-P)^(R-P)).GetSafeNormal();
        if (Outward.IsNearlyZero()) return;
        auto Emit = [&](FCell& Part, double Sign)
        {
            FSection& S = Part.Sections[0];
            const int32 First = S.ProcVertexBuffer.Num();
            for (const auto& Position : {P,Q,R})
            {
                FVertex& Vert = S.ProcVertexBuffer.AddDefaulted_GetRef();
                Vert.Position = Position;
                Vert.Normal = Outward*Sign;
                Vert.Tangent = FProcMeshTangent((U-Outward*(U|Outward)).GetSafeNormal(), Sign<0.);
                const FVector2D UV(Position|U,Position|V);
                Vert.UV0 = bWood ? FVector2D(.24,.26)+UV*.001 : UV*.013;
                Vert.UV1.X = bWood ? 0. : -1.;
            }
            S.ProcIndexBuffer.Add(First);
            S.ProcIndexBuffer.Add(First+(Sign>0. ? 2 : 1));
            S.ProcIndexBuffer.Add(First+(Sign>0. ? 1 : 2));
        };
        Emit(A,1.);
        if (B) Emit(*B,-1.);
    };
    // Keep the perimeter fixed. Fresh fracture relief on opposing surfaces
    // fits exactly and casts real shadows as the bond opens.
    const double Relief = FMath::Min(3.5, .086*FMath::Sqrt(Area));
    const bool bRelief = !bWood && Area>8.;
    const FVector Tip = Center + N*(bRelief ? Relief*Random.FRandRange(-.8f,.8f) : 0.);
    TArray<FVector> Ring, Inner;
    if (bRelief)
        for (const FVector& P : Rim)
            Ring.Add(FMath::Lerp(Center,P,Random.FRandRange(.42f,.72f)) +
                     N*(Relief*Random.FRandRange(-1.f,1.f)));
    // On broad slabs resolve smaller steps in the break instead of letting
    // long triangle fans converge at one prominent peak. The local stream
    // keeps detail on this face independent of the other contacts.
    if (bRelief && Area>400.)
    {
        FRandomStream Detail(Random.GetCurrentSeed());
        for (const FVector& P : Ring)
            Inner.Add(FMath::Lerp(Tip,P,Detail.FRandRange(.34f,.68f)) +
                      N*(Relief*Detail.FRandRange(-.56f,.56f)));
    }
    for (int32 I=0; I<Rim.Num(); ++I)
    {
        const int32 J=(I+1)%Rim.Num();
        if (bRelief)
        {
            Facet(Rim[I],Rim[J],Ring[J]);
            Facet(Rim[I],Ring[J],Ring[I]);
            if (Inner.IsEmpty()) Facet(Ring[I],Ring[J],Tip);
            else
            {
                Facet(Ring[I],Ring[J],Inner[I]);
                Facet(Inner[I],Ring[J],Inner[J]);
                Facet(Inner[I],Inner[J],Tip);
            }
        }
        else Facet(Rim[I],Rim[J],Tip);
    }
}

// Each convex belongs to one cell. Sample the outer scan and the undeformed
// contact rims, never the interlocking interior relief. This avoids explosive
// initial penetrations when neighbouring shapes are handed to Chaos.
bool Convex(const TArray<FVector>& Surface, TArray<FVector>& Hull, FVector& Center)
{
    if (Surface.Num() < 4) return false;
    for (int32 X=-2; X<=2; ++X)
    for (int32 Y=-2; Y<=2; ++Y)
    for (int32 Z=-2; Z<=2; ++Z)
    {
        if (FMath::Max3(FMath::Abs(X),FMath::Abs(Y),FMath::Abs(Z))!=2) continue;
        const FVector Axis(X,Y,Z);
        double Max = -DBL_MAX;
        FVector Point = FVector::ZeroVector;
        for (const auto& P : Surface)
        {
            const double Distance = P|Axis;
            if (Distance>Max) { Max=Distance; Point=P; }
        }
        if (!Hull.ContainsByPredicate([&](const FVector& P){ return Point.Equals(P,.015); }))
            Hull.Add(Point);
    }
    if (Hull.Num()<4) return false;
    Center=FVector::ZeroVector;
    for (const FVector& P : Hull) Center+=P;
    Center/=Hull.Num();
    for (FVector& P : Hull) P=(P-Center)*.981;
    const FVector* Far = &Hull[0];
    for (const auto& P : Hull)
        if (P.SizeSquared()>Far->SizeSquared()) Far=&P;
    FVector Normal = FVector::ZeroVector;
    for (const auto& P : Hull)
    {
        const FVector Candidate = P^*Far;
        if (Candidate.SizeSquared()>Normal.SizeSquared()) Normal=Candidate;
    }
    if (!Normal.Normalize()) return false;
    return Hull.ContainsByPredicate([&](const FVector& P){ return FMath::Abs(P|Normal)>.09; });
}
}

TSharedPtr<const FReservoirFractureScan> UReservoirShard::ReadScan(UMeshComponent& Body)
{
    auto Scan = MakeShared<FReservoirFractureScan>();
    if (!Scan->Read(Body)) return nullptr;
    return Scan;
}

namespace
{
struct FCutGeometry
{
    TArray<FCell> Cells;
    double SkinMs = 0., FacesMs = 0., HullsMs = 0.;
};

// Fracture seeds are keyed by the centimetre containing the contact.
FIntVector FractureSite(const FVector& Point)
{
    return {FMath::RoundToInt(Point.X),FMath::RoundToInt(Point.Y),FMath::RoundToInt(Point.Z)};
}

// Only immutable scan data and private geometry buffers cross the worker boundary.
FCutGeometry BuildGeometry(const FReservoirFractureScan& Solid, const FVector& Local,
                           float PitchCm, EReservoirBreakMaterial Material, bool bSecondary)
{
    FCutGeometry Result;
    const bool bWood = Material==EReservoirBreakMaterial::Wood;
    FRandomStream Random(GetTypeHash(FractureSite(Local)));
    auto& Cells = Result.Cells;
    if (bWood) Boards(Solid,Local,PitchCm,Random,Cells);
    else if (!StoneCells(Solid,Local,PitchCm,bSecondary,Material,Random,Cells))
        return {};

    // The workers operate on private mesh buffers. All UObject access and
    // physics-scene changes stay on the game thread after both joins.
    const double StartSkin = FPlatformTime::Seconds();
    ParallelFor(Cells.Num(), [&](int32 I)
    {
        FCell& Cell = Cells[I];
        Skin(Solid,Cell);
        for (const auto& Part : Cell.Sections)
        for (const auto& P : Part.ProcVertexBuffer)
            Cell.Hull.Add(P.Position);
    }, EParallelForFlags::Unbalanced);
    const double StartFaces = FPlatformTime::Seconds();
    for (int32 I=0; I<Cells.Num(); ++I)
    for (auto& Face : Cells[I].Faces)
    {
        if (Face.Other!=INDEX_NONE && Face.Other<I) continue;
        FCell* Other = Face.Other==INDEX_NONE ? nullptr : &Cells[Face.Other];
        if (Other)
        {
            const auto* Mate = Other->Faces.FindByPredicate([&](const FBoundary& B){ return B.Other==I; });
            if (Mate) Face.Rim.Append(Mate->Rim);
        }
        if (Face.Rim.Num()>=3) CloseFace(Cells[I],Other,Face,bWood,Random,I);
    }

    const double StartHulls = FPlatformTime::Seconds();
    ParallelFor(Cells.Num(), [&](int32 I)
    {
        FCell& Cell=Cells[I];
        TArray<FVector> Hull;
        if (!Convex(Cell.Hull,Hull,Cell.Center)) return;
        TArray<Chaos::FConvex::FVec3Type> Points;
        Points.Reserve(Hull.Num());
        for (const FVector& P : Hull) Points.Emplace(P);
        Chaos::FConvexPtr Shape(new Chaos::FConvex(Points,0.f));
        if (!Shape->IsValidGeometry() || !FMath::IsFinite(Shape->GetVolume()) || Shape->GetVolume()<1.) return;
        auto& Elem = Cell.Shapes.AddDefaulted_GetRef();
        Elem.VertexData = MoveTemp(Hull);
        Elem.UpdateElemBox();
        Elem.SetConvexMeshObject(MoveTemp(Shape));
        for (auto& Section : Cell.Sections)
        for (auto& V : Section.ProcVertexBuffer)
        {
            V.Position -= Cell.Center;
            Section.SectionLocalBox += V.Position;
        }
    }, EParallelForFlags::Unbalanced);
    Result.SkinMs = 1000.*(StartFaces-StartSkin);
    Result.FacesMs = 1000.*(StartHulls-StartFaces);
    Result.HullsMs = 1000.*(FPlatformTime::Seconds()-StartHulls);
    return Result;
}
}

static bool SplitRock(const FReservoirFractureScan& Scan, const FTransform& Pose, const FVector& Contact,
                      const FVector& Normal, double Radius, TArray<FSection>& Remaining, TArray<FSection>& Removed)
{
    using UE::Geometry::FDynamicMesh3;
    using UE::Geometry::FMeshBoolean;
    using EOp = FMeshBoolean::EBooleanOp;
    const FVector Scale = Pose.GetScale3D();
    const FVector Point = Pose.InverseTransformPositionNoScale(Contact);
    const FVector Axis = Pose.InverseTransformVectorNoScale(Normal).GetSafeNormal();
    if (Axis.IsNearlyZero()) return false;

    // Join the edges of UV islands for the solid operation. Keep the
    // original triangle ID as a group so the exterior can retain both UVs,
    // the painted vertex data, and the correct tangent at every seam.
    FDynamicMesh3 Rock, Break;
    Rock.EnableTriangleGroups();
    TMap<FIntVector,int32> Weld;
    auto Index = [&](const FVector& V)
    {
        const FIntVector Key(FMath::RoundToInt(V.X*1000.),FMath::RoundToInt(V.Y*1000.),
                             FMath::RoundToInt(V.Z*1000.));
        if (const int32* Prev=Weld.Find(Key)) return *Prev;
        return Weld.Add(Key,Rock.AppendVertex(V));
    };
    int32 Interior = 0;
    double Nearest = DBL_MAX;
    for (int32 I=0; I<Scan.Triangles.Num(); ++I)
    {
        const auto& F = Scan.Triangles[I];
        const auto& V = Scan.Sections[F.Section].ProcVertexBuffer;
        const double D = F.Bounds.ComputeSquaredDistanceToPoint(Point);
        if (D<Nearest) { Interior=F.Section; Nearest=D; }
        const int32 A=Index(V[F.A].Position), B=Index(V[F.B].Position), C=Index(V[F.C].Position);
        if (A==B || B==C || A==C) continue;
        // Some scans have separate layers meeting on a non-manifold edge.
        // Preserve those faces with independent corners instead of losing them.
        if (Rock.AppendTriangle(A,B,C,I)==FDynamicMesh3::NonManifoldID)
            Rock.AppendTriangle(Rock.AppendVertex(V[F.A].Position),Rock.AppendVertex(V[F.B].Position),
                                Rock.AppendVertex(V[F.C].Position),I);
    }
    if (!Rock.TriangleCount()) return false;
    if (Scale.X*Scale.Y*Scale.Z<0.) Rock.ReverseOrientation();

    // Bound the spall by joint planes through the body of the rock. The
    // opening spreads along bedding, then narrows into the compressed
    // core. Keep the local fracture field fixed across successive shots.
    const FVector Up=Pose.InverseTransformVectorNoScale(FVector::UpVector);
    FVector Along=Up^Axis, Lift;
    if (!Along.Normalize()) Axis.FindBestAxisVectors(Along,Lift);
    Lift=Axis^Along;
    const double Tilt=.28*FMath::PerlinNoise3D(Point*.006)+.16;
    const FVector Grain=(Along+Tilt*Lift).GetSafeNormal(), Cross=Axis^Grain;
    UE::Geometry::FSphereGenerator Sphere;
    Sphere.NumTheta=22;
    Sphere.NumPhi=12;
    Sphere.Generate();
    for (const auto& V : Sphere.Vertices)
    {
        const double X=V.X,Y=V.Y,Z=V.Z;
        const FVector D=Grain*X+Cross*Y+Axis*Z;
        // Oblique joints on either side of the impact are independent.
        const double S=FMath::Max3(FMath::Abs(.86*X-.13*Y)-.31*Z,
                                   FMath::Abs(1.29*Y+.09*X)-.24*Z,
                                   FMath::Abs(.72*X+.81*Y)-.48*Z);
        const double R=1./FMath::Max3(S,.98*Z,-1.16*Z+.30*X-.11*Y);
        const FVector Site=Point+D*(R*Radius);
        const double Split=1.+.35*FMath::PerlinNoise3D(Site*.017)+.19*FMath::PerlinNoise3D(Site*.061);
        Break.AppendVertex(Point+D*(Radius*R*Split));
    }
    for (const auto& T : Sphere.Triangles) Break.AppendTriangle(T);

    auto Extract = [&](EOp Op, TArray<FSection>& Sections)
    {
        FDynamicMesh3 Result;
        FMeshBoolean Boolean(&Rock,&Break,&Result,Op);
        Boolean.TrackPerTriangleSourceMesh.Emplace();
        const bool bWelded=Boolean.Compute();
        const auto& Sources=Boolean.TrackPerTriangleSourceMesh.GetValue();
        if (!bWelded && Sources.IsEmpty()) return false;
        if (Result.TriangleCount()==0) return Op==EOp::Difference;
        Sections.SetNum(Scan.Sections.Num());
        // Keep the original indexed scan outside the cut. Duplicate only
        // the new edges and caps, preserving authored UV and normal seams.
        TArray<TArray<int32>> Copied;
        Copied.SetNum(Scan.Sections.Num());
        for (int S=0; S<Copied.Num(); ++S)
            Copied[S].Init(INDEX_NONE,Scan.Sections[S].ProcVertexBuffer.Num());
        int32 Outer=0, Inner=0;
        for (int32 Id : Result.TriangleIndicesItr())
        {
            if (!Sources.IsValidIndex(Id)) return false;
            const bool bInner=Sources[Id]==1;
            const int32 Group=Result.GetTriangleGroup(Id);
            if (!bInner && !Scan.Triangles.IsValidIndex(Group)) return false;
            const FTriangle* F=bInner ? nullptr : &Scan.Triangles[Group];
            FSection& Section=Sections[F ? F->Section : Interior];
            const auto T=Result.GetTriangle(Id);
            const FVector N=Result.GetTriNormal(Id);
            if (N.IsNearlyZero()) continue;
            FVector X,Y;
            if (bInner)
            {
                N.FindBestAxisVectors(X,Y);
                ++Inner;
            }
            else ++Outer;
            for (int K=0; K<3; ++K)
            {
                const FVector P=Result.GetVertex(T[K]);
                FVertex V;
                if (F)
                {
                    const auto& Skin=Scan.Sections[F->Section].ProcVertexBuffer;
                    int32 Existing=INDEX_NONE;
                    for (auto Corner : {F->A,F->B,F->C})
                        if (P==Skin[Corner].Position) { Existing=Corner; break; }
                    if (Existing!=INDEX_NONE)
                    {
                        int32& Out=Copied[F->Section][Existing];
                        if (Out==INDEX_NONE)
                        {
                            Section.SectionLocalBox+=P;
                            Out=Section.ProcVertexBuffer.Add(Skin[Existing]);
                        }
                        Section.ProcIndexBuffer.Add(Out);
                        continue;
                    }
                    const auto &A=Skin[F->A], &B=Skin[F->B], &C=Skin[F->C];
                    const FVector Weights=FMath::ComputeBaryCentric2D(P,A.Position,B.Position,C.Position);
                    if (Weights.ContainsNaN()) return false;
                    V=Interpolate(A,B,C,{P,Weights});
                }
                else
                {
                    V.Position=P;
                    V.Normal=N;
                    V.Tangent=FProcMeshTangent(X,((N^X)|Y)<0.);
                    V.UV0=FVector2D(P|X,P|Y)*.013;
                    V.UV1.X=-1.;
                    V.Color=FColor::White;
                }
                Section.SectionLocalBox+=P;
                Section.ProcIndexBuffer.Add(Section.ProcVertexBuffer.Add(V));
            }
        }
        // Authored cliffs have open skirts. A cut may meet one of these
        // boundaries, but must always produce actual scanned exterior.
        return Outer>0 && (Op==EOp::Intersect || Inner>0);
    };
    bool bInside=false, bOutside=false;
    ParallelFor(2,[&](int32 I) {
        if (I==0) bInside=Extract(EOp::Intersect,Removed);
        else bOutside=Extract(EOp::Difference,Remaining);
    });
    return bInside && bOutside;
}

struct FReservoirRockCut
{
    struct FParts { TArray<FSection> Remaining, Removed; bool bValid=false; };
    TWeakObjectPtr<UMeshComponent> Body;
    FTransform Pose;
    FVector Contact, Normal;
    double Radius;
    UE::Tasks::TTask<FParts> Geometry;
};

TSharedPtr<FReservoirRockCut> UReservoirShard::PrepareRock(UMeshComponent& Body, const FTransform& Pose,
                                    const FVector& Contact, const FVector& Normal, double Radius)
{
    const FVector Scale=Pose.GetScale3D();
    auto Scan=MakeShared<FReservoirFractureScan>();
    if (!Scan->Read(Body,&Scale)) return nullptr;
    auto Cut=MakeShared<FReservoirRockCut>();
    Cut->Body=&Body;
    Cut->Pose=Pose;
    Cut->Contact=Contact;
    Cut->Normal=Normal;
    Cut->Radius=Radius;
    Cut->Geometry=UE::Tasks::Launch(UE_SOURCE_LOCATION,[Scan,Pose,Contact,Normal,Radius] {
        FReservoirRockCut::FParts Parts;
        Parts.bValid=SplitRock(*Scan,Pose,Contact,Normal,Radius,Parts.Remaining,Parts.Removed);
        return Parts;
    });
    return Cut;
}

bool UReservoirShard::Excavate(UMeshComponent& Body, const FTransform& Pose, const FVector& Contact,
                                const FVector& Normal, double Radius, TArray<FSection>& Remaining,
                                TArray<FSection>& Removed, FReservoirRockCut* Prediction)
{
    // A neighbouring instance may have been removed and swapped since
    // launch. Identity needs both the component and the actual placement.
    if (Prediction && Prediction->Body.Get()==&Body && Prediction->Pose.Equals(Pose,.0001) &&
        Prediction->Contact.Equals(Contact,.1) && Prediction->Normal.Equals(Normal,.001) &&
        FMath::IsNearlyEqual(Prediction->Radius,Radius,.05) && Prediction->Geometry.IsValid())
    {
        auto Task=MoveTemp(Prediction->Geometry);
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_PREPARED ready=%d"),int32(Task.IsCompleted()));
        auto& Parts=Task.GetResult();
        Remaining=MoveTemp(Parts.Remaining);
        Removed=MoveTemp(Parts.Removed);
        return Parts.bValid;
    }
    const FVector Scale=Pose.GetScale3D();
    FReservoirFractureScan Scan;
    return Scan.Read(Body,&Scale) && SplitRock(Scan,Pose,Contact,Normal,Radius,Remaining,Removed);
}

struct FReservoirWallCut
{
    TSharedPtr<const FReservoirFractureScan> Scan;
    FVector LocalHit;
    float PitchCm;
    UE::Tasks::TTask<FCutGeometry> Geometry;
};

TSharedPtr<FReservoirWallCut> UReservoirShard::PrepareWall(TSharedPtr<const FReservoirFractureScan> Scan,
                                                          const FVector& LocalHit, float PitchCm)
{
    auto Cut = MakeShared<FReservoirWallCut>();
    Cut->Scan = Scan;
    Cut->LocalHit = LocalHit;
    Cut->PitchCm = PitchCm;
    Cut->Geometry = UE::Tasks::Launch(UE_SOURCE_LOCATION, [Scan,LocalHit,PitchCm]
    {
        return BuildGeometry(*Scan,LocalHit,PitchCm,EReservoirBreakMaterial::Masonry,false);
    });
    return Cut;
}

bool UReservoirShard::Cut(UMeshComponent& Body, const FReservoirFractureScan* Prepared,
                          const FVector& Hit, float PitchCm, EReservoirBreakMaterial Material,
                          TArray<UReservoirShard*>& Pieces, FReservoirWallCut* Prediction)
{
    FReservoirFractureScan Uncached;
    if (!Prepared && !Uncached.Read(Body)) return false;
    const FTransform Pose = Body.GetComponentTransform();
    const FVector Local = Pose.InverseTransformPositionNoScale(Hit);
    const bool bSecondary = Body.IsA<UReservoirShard>() && Material!=EReservoirBreakMaterial::Rock;
    // Interactive frame lengths vary. Reuse the cut only within the same
    // seed cell and half a centimetre of the actual pressure centre.
    const bool bMatch = Prediction && !bSecondary && Material==EReservoirBreakMaterial::Masonry &&
        Prediction->Scan.Get()==Prepared && Prediction->PitchCm==PitchCm &&
        FractureSite(Prediction->LocalHit)==FractureSite(Local) &&
        FVector::DistSquared(Prediction->LocalHit,Local)<=.25 && Prediction->Geometry.IsValid();
    const bool bReady = bMatch && Prediction->Geometry.IsCompleted();
    FCutGeometry Geometry;
    if (bMatch)
    {
        auto Task = MoveTemp(Prediction->Geometry);
        Geometry = MoveTemp(Task.GetResult());
    }
    else Geometry = BuildGeometry(Prepared ? *Prepared : Uncached,Local,PitchCm,Material,bSecondary);
    auto& Cells = Geometry.Cells;
    if (Cells.IsEmpty()) return false;
    const double StartMeshes = FPlatformTime::Seconds();
    TArray<int32> Remap;
    Remap.Init(INDEX_NONE,Cells.Num());
    Pieces.Reserve(Cells.Num());
    AActor* Owner = Body.GetOwner();
    for (int32 I=0; I<Cells.Num(); ++I)
    {
        auto& Cell = Cells[I];
        if (Cell.Shapes.IsEmpty()) continue;
        auto* Part = Reservoir::Part<UReservoirShard>(*Owner,Owner->GetRootComponent());
        Part->SetCanEverAffectNavigation(false);
        // Physical hits use blocking contacts. No trigger depends on these
        // components, so synchronising a moving shard needs no overlap query.
        Part->SetGenerateOverlapEvents(false);
        Part->bUseAsyncCooking = false;
        Part->bUseComplexAsSimpleCollision = false;
        Part->SetWorldTransform(FTransform(Pose.GetRotation(),Pose.TransformPositionNoScale(Cell.Center)));
        for (int32 S=0; S<Cell.Sections.Num(); ++S)
        {
            auto& Section = Cell.Sections[S];
            if (!Section.ProcIndexBuffer.Num()) continue;
            // Install the final bounds before registration, then transfer
            // the immutable render buffers without a second full vertex copy.
            FSection Bounds;
            Bounds.SectionLocalBox = Section.SectionLocalBox;
            Part->SetProcMeshSection(S,Bounds);
            *Part->GetProcMeshSection(S) = MoveTemp(Section);
            Part->SetMaterial(S,Body.GetMaterial(S));
        }
        // SetProcMeshSection refreshes collision. Install the finished Chaos
        // shape only after the last section, before the body is registered.
        // Shards are immutable. A further split creates independent new bodies.
        UBodySetup* Setup = Part->GetBodySetup();
        Setup->CollisionTraceFlag = CTF_UseSimpleAsComplex;
        Setup->AggGeom.ConvexElems = MoveTemp(Cell.Shapes);
        Part->VolumeCm3 = Setup->AggGeom.GetScaledVolume(FVector::OneVector);
        Part->SkinAreaY = Cell.SkinAreaY;
        Part->Contacts = MoveTemp(Cell.Contacts);
        Remap[I] = Pieces.Add(Part);
    }
    if (!bSecondary)
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_CUT_TIMING cells=%d skin_ms=%.2f faces_ms=%.2f hulls_ms=%.2f mesh_ms=%.2f predicted=%d ready=%d"),
            Cells.Num(), Geometry.SkinMs, Geometry.FacesMs, Geometry.HullsMs,
            1000.*(FPlatformTime::Seconds()-StartMeshes),int32(bMatch),int32(bReady));
    if (Pieces.Num()<2)
    {
        for (auto* Part : Pieces) Part->DestroyComponent();
        Pieces.Reset();
        return false;
    }
    for (auto* Part : Pieces)
    {
        Part->Contacts.RemoveAll([&](const FStoneContact& C){ return Remap[C.Other]==INDEX_NONE; });
        for (auto& Contact : Part->Contacts) Contact.Other = Remap[Contact.Other];
    }
    return true;
}

double UReservoirShard::SubmergedFraction(double SurfaceZ, FVector& Center)
{
    const auto& Solid=*GetBodySetup()->AggGeom.ConvexElems[0].GetChaosConvexMesh();
    const FTransform& Pose=GetComponentTransform();
    Center=Pose.TransformPosition(FVector(Solid.GetCenterOfMass()));
    if (Bounds.Origin.Z-Bounds.BoxExtent.Z>SurfaceZ) return 0.;
    if (Bounds.Origin.Z+Bounds.BoxExtent.Z<SurfaceZ) return 1.;

    // Intersect the hull with the local liquid plane. The reference point
    // is on the plane, so the cut cap contributes no tetrahedral volume.
    const FVector Origin(Center.X,Center.Y,SurfaceZ);
    double SixVolume=0.;
    FVector Moment=FVector::ZeroVector;
    for (int32 F=0; F<Solid.NumPlanes(); ++F)
    {
        const int32 Count=Solid.NumPlaneVertices(F);
        if (Count<3) continue;
        auto Vertex=[&](int32 I) {
            return Pose.TransformPosition(FVector(Solid.GetVertex(Solid.GetPlaneVertex(F,I))))-Origin;
        };
        FVector First=FVector::ZeroVector, Last=FVector::ZeroVector;
        int32 N=0;
        auto Append=[&](const FVector& V) {
            if (N==0) First=V;
            if (N>=2)
            {
                const double Signed=(First^Last)|V;
                SixVolume+=Signed;
                Moment+=(First+Last+V)*Signed;
            }
            Last=V;
            ++N;
        };
        FVector A=Vertex(Count-1);
        for (int32 I=0; I<Count; ++I)
        {
            const FVector B=Vertex(I);
            if ((A.Z<0.)!=(B.Z<0.)) Append(A+(B-A)*(A.Z/(A.Z-B.Z)));
            if (B.Z<0.) Append(B);
            A=B;
        }
    }
    const double Total=Solid.GetVolume()*FMath::Abs(Pose.GetDeterminant());
    if (FMath::Abs(SixVolume)<1.e-6 || Total<=0.) return 0.;
    Center=Origin+Moment/(4.*SixVolume);
    return FMath::Clamp(FMath::Abs(SixVolume)/(6.*Total),0.,1.);
}

void UReservoirShard::ListenForImpacts()
{
    bCanSplit = true;
    OnComponentHit.AddDynamic(this, &UReservoirShard::RecordImpact);
    SetNotifyRigidBodyCollision(true);
}

void UReservoirShard::SampleApproach()
{
    if (bCanSplit)
        Approach.Emplace(FMotion{GetCenterOfMass(),GetPhysicsLinearVelocity(),GetPhysicsAngularVelocityInRadians()});
}

void UReservoirShard::RecordImpact(UPrimitiveComponent*, AActor*, UPrimitiveComponent* OtherComp,
                                   FVector NormalImpulse, const FHitResult& Hit)
{
    // Record one transient load per tick. Replace bodies after dispatch.
    if (!bCanSplit || !IsSimulatingPhysics() || !OtherComp) return;
    double Speed = NormalImpulse.Size() / FMath::Max(1.f,GetMass());
    if (Approach && Speed>=190.)
    {
        // A solver separating interlocking pieces can report an arbitrarily
        // large impulse. Bound the work by the closing speed at this contact
        // before the physics step, including rotation of both bodies.
        FVector Relative=Approach->At(Hit.ImpactPoint);
        const auto* Other=Cast<UReservoirShard>(OtherComp);
        if (Other && Other->Approach) Relative-=Other->Approach->At(Hit.ImpactPoint);
        else if (OtherComp->IsSimulatingPhysics())
            Relative-=OtherComp->GetPhysicsLinearVelocityAtPoint(Hit.ImpactPoint);
        Speed=FMath::Min(Speed,-(Relative|Hit.ImpactNormal));
    }
    if (Speed >= 190. && Speed > ImpactSpeed)
    {
        ImpactSpeed = Speed;
        ImpactSite = Hit.ImpactPoint;
        ImpactNormal = Hit.ImpactNormal.GetSafeNormal();
        bHitRubble = OtherComp->IsA<UReservoirShard>() && !OtherComp->ComponentHasTag(TEXT("LakeBed"));
    }
}
