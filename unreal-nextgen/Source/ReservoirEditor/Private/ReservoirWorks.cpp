#include "ReservoirArt.h"

namespace Reservoir
{
namespace
{
// Positions in the station asset's metre frame. The whole works, including
// the additions below, still uses its original authored placement.
FVector3f StationPoint(float X, float Y, float Z)
{
    return FVector3f(-Z, X, Y)*100.f;
}

void Tube(FRawSection& Steel, FVector3f A, FVector3f B, float Radius, int Sides=6, float Wall=0.f)
{
    const FVector3f Axis = (B-A).GetSafeNormal();
    if (Axis.IsNearlyZero()) return;
    FVector3f U,V;
    Axis.FindBestAxisVectors(U,V);
    V = Axis ^ U;
    const uint32 First = Steel.Verts.Num();
    for (int I=0; I<Sides; ++I)
    {
        const float Angle = UE_TWO_PI*I/Sides;
        const FVector3f N = U*FMath::Cos(Angle) + V*FMath::Sin(Angle);
        for (FVector3f P : {A,B})
        {
            Steel.Verts.Add({P+Radius*N,N,FVector2f(0,0),FVector2f(0,P.Z*.01f),FVector4f(1,1,1,1)});
        }
        const uint32 P=First+2*I, Q=First+2*((I+1)%Sides);
        Steel.Tris.Append({P,P+1,Q, Q,P+1,Q+1});
    }
    if (Wall>0)
    {
        const uint32 Inside=Steel.Verts.Num();
        for (int I=0; I<Sides; ++I)
        {
            const FVector3f N=Steel.Verts[First+2*I].Norm;
            for (FVector3f P : {A,B})
                Steel.Verts.Add({P+(Radius-Wall)*N,-N,FVector2f(0,0),FVector2f(0,P.Z*.01f),FVector4f(1,1,1,1)});
            const uint32 P=Inside+2*I, Q=Inside+2*((I+1)%Sides);
            const uint32 R=First+2*I+1, S=First+2*((I+1)%Sides)+1;
            Steel.Tris.Append({P,Q,P+1, Q,Q+1,P+1, R,P+1,S, S,P+1,Q+1});
        }
        return;
    }
    for (int I=1; I<Sides-1; ++I)
    {
        const uint32 P=First+2*I;
        Steel.Tris.Append({First,P,P+2, First+1,P+3,P+1});
    }
}

// Preserve the cooler's measured radius, support ring and surviving rim.
// The source has one height per 1/88 turn and 26 lifts. Recover its break
// profile from both concrete skins so replacement rebar is rooted in it.
struct FCoolingCell
{
    FVector3f Centre;
    float Height;
    float Radius;
    static constexpr int Bays=88;
    float Rim[Bays]{};

    float At(float T) const
    {
        return Radius*FMath::Sqrt(.344f+1.22f*FMath::Square(T-.735f));
    }

    bool Read(FVector3f P)
    {
        const FVector3f D=P-Centre;
        const float T=(D.Z/Height-.092f)/.908f;
        if (T<-.001f || T>1.001f) return false;
        const float Depth=At(T)-D.Size2D();
        if (FMath::Min(FMath::Abs(Depth),FMath::Abs(Depth-41.f))>1.f) return false;
        const float Azimuth=FMath::Atan2(-D.X,D.Y)*Bays/UE_TWO_PI;
        const int I=(FMath::RoundToInt(Azimuth)+Bays)%Bays;
        Rim[I]=FMath::Max(Rim[I],FMath::RoundToFloat(T*26.f)/26.f);
        return true;
    }

    bool Build(FRawSection& Concrete, FRawSection& Steel) const
    {
        for (float T : Rim) if (T<=0.f) return false;
        constexpr int Steps=4;
        constexpr int Columns=Bays*Steps;
        constexpr int Rows=39;
        const float Lift=.908f*Height;
        FRandomStream Random(73219+int32(Radius));
        auto Edge = [&](int I)
        {
            const int B=(I/Steps)%Bays;
            const float T=FMath::Lerp(Rim[B],Rim[(B+1)%Bays],float(I%Steps)/Steps);
            if (T==1.f) return T;
            // Break along several adjacent pours at a time. Loose fragments
            // fall out between the bars, leaving the steel exposed.
            const float Shear=190.f*FMath::PerlinNoise1D(.076f*I)
                +62.f*FMath::PerlinNoise1D(.35f*I)+Random.FRandRange(-38.f,38.f);
            return FMath::Min(.998f,T+Shear/Lift);
        };
        FVector3f PreviousBar(0,0,0),PreviousLip(0,0,0);
        uint32 PrevColumn=0;
        for (int I=0; I<=Columns; ++I)
        {
            const uint32 Column=Concrete.Verts.Num();
            const float Top=Edge(I);
            const float A=UE_TWO_PI*I/Columns;
            const FVector3f Radial(-FMath::Sin(A),FMath::Cos(A),0);
            const FVector3f Across(-Radial.Y,Radial.X,0);
            const FVector3f Up(0,0,1);
            const FVector3f Lip=Centre+(At(Top)-22.f)*Radial+(.092f*Height+Top*Lift)*Up;
            for (int J=0; J<=Rows; ++J)
            {
                const float U=float(J)/Rows;
                // Keep all rows ordered through the steepest part of the tear.
                const float T=Top*U;
                const float R=At(T);
                const float Grade=Radius*Radius*1.22f*(T-.735f)/(R*Lift);
                const FVector3f N=(Radial-Up*Grade).GetSafeNormal();
                const float Scar=(Top<1.f && J==Rows) ? Random.FRandRange(-9.f,9.f) : 0.f;
                for (int Side=0; Side<2; ++Side)
                {
                    const float Z=.092f*Height+T*Lift;
                    const FVector3f P=Centre+(R-41.f*Side+Scar)*Radial+Up*Z;
                    Concrete.Verts.Add({P,Side ? -N : N,
                        FVector2f(float(I)/Columns,(Top-T)*Lift*.01f),
                        FVector2f(Radial.Y,Z*.01f),FVector4f(0,1,1,1)});
                }
                if (I==0) continue;
                const uint32 B=Column+2*J, H=PrevColumn+2*J;
                if (J>0)
                {
                    Concrete.Tris.Append({H-2,H,B-2, H,B,B-2,
                                           H-1,B-1,H+1, H+1,B-1,B+1});
                }
                if (J==Rows)
                {
                    // Split the sharp rim: interpolating between the inner
                    // and outer wall normals gives a zero normal at its centre.
                    const uint32 K=Concrete.Verts.Num();
                    const FVector3f Normal=((Concrete.Verts[B].Pos-Concrete.Verts[H].Pos)^
                        (Concrete.Verts[H+1].Pos-Concrete.Verts[H].Pos)).GetSafeNormal();
                    for (uint32 V : {H,H+1,B,B+1})
                    {
                        FRawVert Cap=Concrete.Verts[V];
                        Cap.Norm=Normal;
                        Concrete.Verts.Add(Cap);
                    }
                    Concrete.Tris.Append({K,K+1,K+2, K+2,K+1,K+3});
                }
                if (J==0) Concrete.Tris.Append({H,B,H+1, H+1,B,B+1});
            }
            PrevColumn=Column;
            if (Top<1.f)
            {
                const float Len=Random.FRandRange(31.f,176.f);
                const FVector3f Knee=Lip+Up*(.48f*Len);
                const FVector3f End=Knee+Up*(.52f*Len)+Across*Random.FRandRange(-36.f,36.f)
                                  + Radial*Random.FRandRange(-18.f,48.f);
                Tube(Steel,Lip-Up*42.f,Knee,1.9f);
                Tube(Steel,Knee,End,1.9f);
                if (!PreviousBar.IsNearlyZero())
                {
                    // Horizontal courses protrude from the steep sides of a
                    // tear. Root each one in the higher surviving wall.
                    const bool Higher=Lip.Z>PreviousLip.Z;
                    const FVector3f High=Higher ? Lip : PreviousLip;
                    const FVector3f Low=Higher ? PreviousLip : Lip;
                    const FVector3f Wall=(High-Centre).GetSafeNormal2D();
                    const FVector3f Toward=Higher ? -Across : Across;
                    for (float Z=Low.Z+32.f;Z<High.Z-4.f;Z+=Random.FRandRange(23.f,42.f))
                    {
                        const float T=(Z-Centre.Z-.092f*Height)/Lift;
                        const FVector3f Start=Centre+(At(T)-19.f)*Wall+(Z-Centre.Z)*Up;
                        const FVector3f Mid=Start+Toward*Random.FRandRange(38.f,68.f);
                        Tube(Steel,Start,Mid,1.6f);
                        Tube(Steel,Mid,Mid+Toward*Random.FRandRange(22.f,84.f)
                            +Radial*Random.FRandRange(-12.f,34.f)-Up*Random.FRandRange(0.f,35.f),1.6f);
                    }
                    if ((Knee-PreviousBar).Size()<91.f && Random.FRand()<.68f)
                        Tube(Steel,PreviousBar,Knee,1.35f);
                }
                PreviousBar=Knee;
                PreviousLip=Lip;
            }
            else
            {
                PreviousBar=FVector3f::ZeroVector;
                if (I%Steps!=0 || !I || Rim[(I/Steps+Bays-1)%Bays]<1.f) continue;
                // The existing crown is 39 cm thick. Mount a guard rail on
                // its intact segments; never span the missing shell.
                const float B=A-UE_TWO_PI/Bays;
                const FVector3f Prev=Centre+(At(1.f)+7.f)*FVector3f(-FMath::Sin(B),FMath::Cos(B),0)+Height*Up;
                const FVector3f Here=Centre+(At(1.f)+7.f)*Radial+Height*Up;
                if (Rim[(I/Steps+Bays-2)%Bays]<1.f)
                    Tube(Steel,Prev+Up*32.f,Prev+Up*144.f,3.f);
                Tube(Steel,Here+Up*32.f,Here+Up*144.f,3.f);
                for (float H : {90.f,144.f}) Tube(Steel,Here+Up*H,Prev+Up*H,2.45f);
            }
        }
        return true;
    }
};

// Both tapered stacks have three platforms. Bolt a caged ladder to
// the shell and support the outer edge of each deck from underneath.
void StackAccess(FRawSection& Steel, float X, float Height, float Angle)
{
    const FVector3f Base=StationPoint(X,0,4), Up(0,0,1);
    const FVector3f Out(-FMath::Sin(Angle),FMath::Cos(Angle),0), Side(-Out.Y,Out.X,0);
    auto Centre=[&](float Z){ return Base+Z*Up+(305.f-138.6f*Z/Height)*Out; };
    const float Top=Height*10.f/11.f+135.f;
    for (float Offset : {-28.f,28.f})
    {
        Tube(Steel,Centre(136.f)+Offset*Side,Centre(Top)+Offset*Side,3.1f);
        for (float Z=190.f; Z<Top; Z+=218.f)
            Tube(Steel,Centre(Z)+Offset*Side,Centre(Z)+Offset*Side-Out*95.f,3.3f);
    }
    int Rung=0;
    for (float Z=160.f; Z<=Top; Z+=30.f, ++Rung)
    {
        const FVector3f P=Centre(Z);
        Tube(Steel,P-Side*28.f,P+Side*28.f,1.86f);
        if (Z<390.f || Rung%4) continue;
        FVector3f Prev=P-Side*28.f;
        for (int K=0; K<=8; ++K)
        {
            const float A=UE_PI*K/8.f;
            const FVector3f Next=P+(26.f+FMath::Sin(A)*39.f)*Out-FMath::Cos(A)*39.f*Side;
            Tube(Steel,Prev,Next,1.75f);
            if (K%2==0 && Z+120.f<=Top) Tube(Steel,Next,Next+Centre(Z+120.f)-P,1.3f);
            Prev=Next;
        }
        Tube(Steel,Prev,P+Side*28.f,1.75f);
    }
    for (int Deck : {3,7,10})
    {
        const float Radius=224.f-12.6f*Deck;
        const FVector3f Level=Base+(Height*Deck/11.f)*Up;
        for (int K=0; K<12; ++K)
        {
            const float A=UE_TWO_PI*K/12.f, B=A+UE_TWO_PI/12.f;
            const FVector3f N(-FMath::Sin(A),FMath::Cos(A),0);
            const FVector3f M(-FMath::Sin(B),FMath::Cos(B),0);
            Tube(Steel,Level+(Radius-1.f)*N-72.f*Up,Level+(Radius+59.f)*N+2.f*Up,5.4f);
            Tube(Steel,Level+(Radius+63.7f)*N+68.f*Up,Level+(Radius+63.7f)*M+68.f*Up,2.4f);
        }
    }
}

// Collect runoff from both edges of the road. Follow the four surviving
// 21 m spans, clearing the flared pier heads and the two plinth courses.
void DeckDrains(FRawSection& Steel)
{
    for (int Pier=0; Pier<4; ++Pier) for (float Side : {-1.f,1.f})
    {
        const float X=-23.f-21.f*Pier;
        auto P=[&](float Offset,float Z,float Width)
        {
            return StationPoint(X+Offset,Z,Side*Width);
        };
        auto Joint=[&](FVector3f A,FVector3f B)
        {
            Tube(Steel,A,B,12.f,12);
            const FVector3f N=(B-A).GetSafeNormal();
            Tube(Steel,A-N*6.f,A+N*7.f,14.8f,12);
        };
        Joint(P(2.56f,13.71f,4.16f),P(2.56f,11.23f,4.16f));
        Joint(P(2.56f,11.23f,4.16f),P(2.56f,10.26f,2.26f));
        Joint(P(2.56f,10.26f,2.26f),P(1.18f,8.87f,2.26f));
        for (int I=0; I<4; ++I)
        {
            const float Z=8.87f-1.65f*I;
            Joint(P(1.18f,Z,2.26f),P(1.18f,Z-1.65f,2.26f));
            Tube(Steel,P(.93f,Z,2.26f),P(1.18f,Z,2.26f),4.2f);
            Tube(Steel,P(.95f,Z,2.26f),P(.99f,Z,2.26f),11.f,8);
        }
        // An open bell mouth directs the discharge clear of the footing.
        const FVector3f A=P(1.18f,2.27f,2.26f), B=P(1.67f,1.82f,2.26f);
        Tube(Steel,A,B,12.f,12,1.3f);
        Tube(Steel,A-FVector3f(0,0,5),A+FVector3f(0,0,6),14.8f,12);
    }
}

// Remove only faces being replaced. Compact the vertices as well so
// orphaned rods cannot affect the bounds or occlusion of the new shell.
template<class Predicate>
int RemoveFaces(FRawSection& Part, Predicate Replace)
{
    TArray<int32> Map;
    Map.Init(INDEX_NONE,Part.Verts.Num());
    TArray<FRawVert> Verts;
    int Write=0;
    for (int I=0; I<Part.Tris.Num(); I+=3)
    {
        if (Replace(Part.Verts[Part.Tris[I]].Pos)) continue;
        for (int K=0; K<3; ++K)
        {
            const uint32 V=Part.Tris[I+K];
            if (Map[V]==INDEX_NONE) Map[V]=Verts.Add(Part.Verts[V]);
            Part.Tris[Write++]=Map[V];
        }
    }
    const int Removed=(Part.Tris.Num()-Write)/3;
    Part.Tris.SetNum(Write);
    Part.Verts=MoveTemp(Verts);
    return Removed;
}
}

bool DetailPowerStation(const FString& Name, const FDocument& Catalog, TArray<FRawSection>& Sections)
{
    const bool Works=Name==TEXT("Works_01");
    if (!Works && Name!=TEXT("Sluice_01") && Name!=TEXT("Causeway_01")) return true;
    FRawSection *Panels=nullptr,*Steel=nullptr;
    for (auto& Section : Sections)
    {
        const auto& Spec=Catalog->GetObjectField(Section.MaterialId);
        if (Spec->GetStringField(TEXT("type"))!=TEXT("Patina")) continue;
        const auto& Map=Spec->GetObjectField(TEXT("textures"))->GetStringField(TEXT("Diffuse"));
        if (Map==TEXT("textures/concrete_panels/albedo.jpg")) Panels=&Section;
        if (Map==TEXT("textures/rusty_metal_sheet/albedo.jpg") && !Steel &&
            (!Works || Section.Verts.ContainsByPredicate(
                [](const FRawVert& V) { return V.Pos.Y<0 && V.Pos.Z>2400; }))) Steel=&Section;
    }
    if (!Panels) return false;
    FString CastMaterial;
    for (const auto& Pair : Catalog->Values)
    {
        const auto& Spec=Pair.Value->AsObject();
        if (Spec->GetStringField(TEXT("type"))==TEXT("Patina") &&
            Spec->GetObjectField(TEXT("textures"))->GetStringField(TEXT("Diffuse"))==
                TEXT("textures/concrete_floor_damaged_01/albedo.jpg"))
        {
            CastMaterial=FString(Pair.Key.ToView());
            break;
        }
    }
    if (CastMaterial.IsEmpty()) return false;
    if (!Works)
    {
        // Hydraulic concrete has casting joints and tie holes. The
        // corrugated cladding of the factory is not a concrete finish.
        Panels->MaterialId=CastMaterial;
        for (auto& V:Panels->Verts) V.Col.X=.5f;
        if (Name==TEXT("Causeway_01"))
        {
            if (!Steel) return false;
            DeckDrains(*Steel);
        }
        return true;
    }
    if (!Steel) return false;
    FCoolingCell Front{StationPoint(-21,0,-12),5500.f,1950.f};
    FCoolingCell Rear{StationPoint(23,0,-33),4600.f,1640.f};
    for (const auto& V:Panels->Verts)
        if (!Front.Read(V.Pos)) Rear.Read(V.Pos);
    const int Skin=RemoveFaces(*Panels,[&](FVector3f P){return Front.Read(P)||Rear.Read(P);});
    const int Rods=RemoveFaces(*Steel,[](FVector3f P){return P.Y<0.f && P.Z>2400.f;});
    FRawSection Shell{CastMaterial,{},{}};
    if (!Skin || !Rods || !Front.Build(Shell,*Steel) || !Rear.Build(Shell,*Steel)) return false;
    StackAccess(*Steel,9.f,5623.f,2.68f);
    StackAccess(*Steel,17.f,6470.f,.48f);
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_STATION shell=%d steel=%d replaced=%d rods=%d"),
           Shell.Tris.Num()/3,Steel->Tris.Num()/3,Skin,Rods);
    Sections.Add(MoveTemp(Shell));
    return true;
}
}
