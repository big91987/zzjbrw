#include "ReservoirArt.h"

#include "Engine/NaniteAssemblyData.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "Math/RotationMatrix.h"

namespace Reservoir
{
namespace
{
// Shoots are authored in cm along +X. Petiole and stem move together.
uint32 GrowPoint(FRawSection& Part, FVector3f P, FVector3f N, float Growth, float Wood, float Bend)
{
    const float T = FMath::Clamp(Bend, 0.f, 1.f);
    // Nanite voxelization reserves vertex B for coverage and A for NDF.
    // Keep branch compliance and tissue identity in the second UV set.
    return Part.Verts.Add(FRawVert{P, N, FVector2f(P.X,P.Y)*.01f, FVector2f(T*T, Wood),
                                   FVector4f(Growth, 0.f, 0.f, 1.f)});
}

void Stem(FRawSection& Part, FVector3f A, FVector3f B, float Radius, float Root, float Tip)
{
    const FVector3f D = (B-A).GetSafeNormal();
    FVector3f R, S;
    D.FindBestAxisVectors(R,S);
    const uint32 Start = Part.Verts.Num();
    for (int32 I=0; I<4; ++I)
    {
        const float Angle = I*UE_HALF_PI;
        const FVector3f N = R*FMath::Cos(Angle) + S*FMath::Sin(Angle);
        GrowPoint(Part,A+N*Radius,N,0,1,Root);
        GrowPoint(Part,B+N*(Radius*.26f),N,0,1,Tip);
        const uint32 L=Start+2*I, H=Start+2*((I+1)%4);
        Part.Tris.Append({L,H,L+1,H,H+1,L+1});
    }
}

// Width / span of the narrow, lateral and terminal sprays, clustered
// from 2,695 branch guides. Grow the shape into the branch to preserve
// the cross sections of needles and twigs under instancing.
constexpr float FirWidth[ShootVariants] = {.545f,.716f,.959f};

void FirShoot(FRawSection& Part, FRandomStream& RNG, float Width)
{
    // Older lateral shoots droop under their weight. New needles radiate
    // from the tip. Every needle tapers to a point and has a real silhouette.
    for (int32 I=0; I<=23; ++I)
    {
        const float T = (I+RNG.FRand()*.54f)/25.f;
        const float Angle = I*2.399963f + RNG.FRandRange(-.18f,.18f);
        const float Reach = (1.f-.71f*T)*RNG.FRandRange(27.f,53.f);
        const FVector3f A(T*100.f,0,0);
        const FVector3f B = A + FVector3f(.82f, Width*FMath::Cos(Angle),
            .64f*Width*(.48f*FMath::Sin(Angle)+.53f*T-.24f))*Reach;
        Stem(Part,A,B,.39f,T,B.X*.01f);
        const FVector3f D = (B-A).GetSafeNormal();
        FVector3f R, S;
        D.FindBestAxisVectors(R,S);
        const int32 Count = FMath::RoundToInt((B-A).Size()*3.05f);
        for (int32 J=0; J<Count; ++J)
        {
            const float U = (.5f+J)/Count;
            const float Roll = J*2.399963f + RNG.FRandRange(-.26f,.26f);
            const FVector3f Radial = R*FMath::Cos(Roll) + S*FMath::Sin(Roll);
            const FVector3f Root = A + (B-A)*U;
            const FVector3f Axis = (Radial+D*(.47f+.78f*U)).GetSafeNormal();
            const FVector3f Side = FVector3f::CrossProduct(Radial,D);
            const FVector3f N = FVector3f::CrossProduct(Side,Axis);
            const float Half = RNG.FRandRange(.075f,.17f);
            const float Age = T*U;
            const float Length = RNG.FRandRange(1.8f,3.8f);
            const FVector3f Bend = FVector3f(0.f,0.f,-.055f)*(Length*Length*.25f);
            const FVector3f Mid = Root + Axis*(Length*.70f) + Bend*.49f;
            const FVector3f Tip = Root + Axis*Length + Bend;
            const FVector3f N1 = FVector3f::CrossProduct(Side,Tip-Mid).GetSafeNormal();
            const uint32 V = GrowPoint(Part,Root-Side*Half,N,Age,0,Root.X*.01f);
            GrowPoint(Part,Root+Side*Half,N,Age,0,Root.X*.01f);
            GrowPoint(Part,Mid-Side*(Half*.85f),N1,Age,0,Mid.X*.01f);
            GrowPoint(Part,Mid+Side*(Half*.85f),N1,Age,0,Mid.X*.01f);
            GrowPoint(Part,Tip,N1,Age,0,Tip.X*.01f);
            Part.Tris.Append({V,V+2,V+1, V+1,V+2,V+3, V+2,V+4,V+3});
        }
    }
}

void BroadleafShoot(FRawSection& Part, FRandomStream& RNG)
{
    for (int32 I=0; I<12; ++I)
    {
        const float T = (I+.5f)/13.f;
        const float Sign = I%2 ? -1.f : 1.f;
        const FVector3f A(T*100.f,0,0);
        const FVector3f B = A+FVector3f(.57f,Sign,RNG.FRandRange(-.45f,.67f))*
                             RNG.FRandRange(17.f,32.f)*(1.f-T*.46f);
        Stem(Part,A,B,.44f,T,B.X*.01f);
        for (int32 J=0; J<6; ++J)
        {
            const float U=(.5f+J)/6.f;
            const float Roll = RNG.FRandRange(-.78f,.78f);
            const FVector3f Root = A+(B-A)*U;
            const FVector3f D = FVector3f(J%2 ? 1.f : -.7f,Sign*.91f,Roll).GetSafeNormal();
            const FVector3f S = D.Cross(FVector3f::UpVector).GetSafeNormal();
            const FVector3f N = S.Cross(D);
            const float Length = RNG.FRandRange(11.f,21.f);
            const float Pigment = RNG.FRand();
            const uint32 Base = Part.Verts.Num();
            for (int32 K=0; K<=4; ++K)
            {
                const float V = K*.25f;
                const float Width = .035f+.243f*FMath::Sin(V*UE_PI);
                const FVector3f Mid = Root + (D*V+N*(V*(.46f-.55f*V)))*Length;
                const FVector3f Normal = (N-D*(.46f-1.1f*V)).GetSafeNormal();
                for (float Side : {-1.f,1.f})
                {
                    const FVector3f P = Mid + (Side*S - .19f*Normal)*(Length*Width);
                    GrowPoint(Part, P, (Normal+Side*.19f*S).GetSafeNormal(), Pigment,0,P.X*.01f);
                }
                if (!K) continue;
                const uint32 L=Base+2*K-2;
                Part.Tris.Append({L,L+2,L+1,L+1,L+2,L+3});
            }
        }
    }
}
} // namespace

FRawSection GrowShoot(const FString& MaterialId, int32 Variant)
{
    FRawSection Part;
    Part.MaterialId = MaterialId;
    FRandomStream RNG(0x71AB5+Variant);
    if (MaterialId.StartsWith(TEXT("Needles_"))) FirShoot(Part,RNG,FirWidth[Variant]);
    else BroadleafShoot(Part,RNG);
    return Part;
}

bool AttachShoots(FRawSection& Guides, int32 Slot, FNaniteAssemblyData& Assembly)
{
    const FString Kind = Guides.MaterialId.Left(Guides.MaterialId.Find(TEXT("_")));
    // Each opposite pair on the survey gives the width axis at a station.
    const int32 Stride = Kind == TEXT("Needles") ? 8 : 12;
    if (Guides.Verts.IsEmpty() || Guides.Verts.Num()%Stride) return false;
    const int32 First = Assembly.Parts.Num();
    for (int32 I=0; I<ShootVariants; ++I)
    {
        const FString Part = FString::Printf(TEXT("%sShoot_%d"), *Kind,I);
        auto& Branch = Assembly.Parts.AddDefaulted_GetRef();
        Branch.MeshObjectPath = FSoftObjectPath(ObjectPath(MeshPath(Part)));
        Branch.MaterialRemap.Add(Slot);
    }
    TArray<FRawVert> Survey = MoveTemp(Guides.Verts);
    Guides.Tris.Reset();
    for (int32 I=0; I<Survey.Num(); I+=Stride)
    {
        const FVector3f A = (Survey[I].Pos+Survey[I+1].Pos)*.5f;
        const FVector3f B = (Survey[I+Stride-2].Pos+Survey[I+Stride-1].Pos)*.5f;
        const FVector3f Y = Survey[I+3].Pos-Survey[I+2].Pos;
        const float Length = (B-A).Size();
        if (Length < 1.f || Y.IsNearlyZero()) return false;
        const auto Frame = FRotationMatrix44f::MakeFromXY(B-A,Y);
        auto& Node = Assembly.Nodes.AddDefaulted_GetRef();
        int32 Variant = (I/Stride)%ShootVariants;
        if (Kind == TEXT("Needles"))
        {
            const float Aspect = Y.Size()/Length;
            for (int32 K=0; K<ShootVariants; ++K)
                if (FMath::Abs(Aspect-FirWidth[K]) < FMath::Abs(Aspect-FirWidth[Variant])) Variant=K;
        }
        Node.PartIndex = First + Variant;
        Node.Transform = FTransform3f(FQuat4f(Frame), A, FVector3f(Length*.01f));
        Stem(Guides,A,B,Length*.0062f,0.f,1.f);
    }
    return true;
}

bool PlaceRayTracingShoots(const FNaniteAssemblyData& Assembly, TArray<FRawSection>& Slots)
{
    // Transform the reduced branch by the same rotation and uniform scale
    // as the full assembly. Every ray sees the same branch arrangement.
    TArray<const FStaticMeshLODResources*> Parts;
    for (const auto& Part : Assembly.Parts)
    {
        const UStaticMesh* Mesh = Cast<UStaticMesh>(Part.MeshObjectPath.ResolveObject());
        if (!Mesh || !Mesh->GetRenderData() || !Mesh->GetNumLODs() ||
            Part.MaterialRemap.Num()!=1 || !Slots.IsValidIndex(Part.MaterialRemap[0])) return false;
        Parts.Add(&Mesh->GetRenderData()->LODResources[0]);
    }
    for (const auto& Node : Assembly.Nodes)
    {
        if (!Parts.IsValidIndex(Node.PartIndex)) return false;
        const auto& Lod = *Parts[Node.PartIndex];
        const auto& Buffers = Lod.VertexBuffers;
        const auto& Data = Buffers.StaticMeshVertexBuffer;
        const auto& Paint = Buffers.ColorVertexBuffer;
        if (Data.GetNumTexCoords()<2 || !Data.GetNumVertices()) return false;
        FRawSection& Out = Slots[Assembly.Parts[Node.PartIndex].MaterialRemap[0]];
        const uint32 Start = Out.Verts.Num();
        for (uint32 I=0; I<Data.GetNumVertices(); ++I)
        {
            const auto P = Node.Transform.TransformPosition(Buffers.PositionVertexBuffer.VertexPosition(I));
            const auto N = Node.Transform.TransformVectorNoScale(Data.VertexTangentZ(I)).GetSafeNormal();
            const auto Color = Paint.GetNumVertices() ? FLinearColor::FromSRGBColor(Paint.VertexColor(I)) : FLinearColor::White;
            Out.Verts.Add({P,N,Data.GetVertexUV(I,0),Data.GetVertexUV(I,1),FVector4f(Color.R,Color.G,0,1)});
        }
        const FIndexArrayView Indices = Lod.IndexBuffer.GetArrayView();
        for (int32 I=0; I<Indices.Num(); ++I) Out.Tris.Add(Start+Indices[I]);
    }
    return true;
}

void GrowMeadow(FRawSection& Clump)
{
    TArray<FRawVert> Survey = MoveTemp(Clump.Verts);
    Clump.Tris.Reset();
    FRandomStream RNG(0x691B);
    for (const auto& Blade : Survey)
    {
        if (Blade.UV0.Y < .99f) continue;
        const FVector3f Root(-Blade.UV1.Y*100.f,Blade.UV1.X*100.f,-2.f);
        const float Azimuth = FMath::Atan2(Blade.Norm.Y,Blade.Norm.X);
        const float Length = (Blade.Pos-Root).Size();
        // Leaves grow in tillers. The oldest, outer leaves arc toward the
        // soil. Integrate along the blade so bending preserves its length.
        for (int32 I=0; I<4; ++I)
        {
            const float Angle = Azimuth + I*2.39996f + RNG.FRandRange(-.35f,.35f);
            const FVector3f D(FMath::Cos(Angle),FMath::Sin(Angle),0.f);
            const FVector3f Side(-D.Y,D.X,0.f);
            const float Age = FMath::Clamp(.18f*I+.56f*Blade.UV0.X,0.f,1.f);
            const float Curve = RNG.FRandRange(.31f,.86f)+I*.46f;
            const float Height = Length*(1.f-I*.115f);
            const float HalfWidth = RNG.FRandRange(.24f,.58f);
            FVector3f P = Root;
            const uint32 Base = Clump.Verts.Num();
            for (int32 K=0; K<=4; ++K)
            {
                const float T=.25f*K;
                const float R=.08f + .085f*I + Curve*T*T;
                if (K) P += (D*FMath::Sin(R) + FVector3f::UpVector*FMath::Cos(R))*(Height*.25f);
                const FVector3f Normal = D*FMath::Cos(R) - FVector3f::UpVector*FMath::Sin(R);
                const float Width = HalfWidth*(1.f-.97f*T*T);
                for (float W : {-1.f,1.f})
                {
                    Clump.Verts.Add(FRawVert{P+Side*(W*Width), (Normal+Side*W*.22f).GetSafeNormal(),
                        FVector2f(Age,T), FVector2f(Height,Curve), FVector4f(1.f)});
                }
                if (!K) continue;
                const uint32 L=Base+2*K-2;
                Clump.Tris.Append({L,L+2,L+1,L+1,L+2,L+3});
            }
        }
    }
}
}
