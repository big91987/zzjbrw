#include "ReservoirArsenal.h"

#include "Chaos/Convex.h"
#include "CollisionQueryParams.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/ConvexElem.h"
#include "ReservoirRun.h"
#include "ReservoirShard.h"
#include "ReservoirStudy.h"

namespace
{
// Query the actual convex in its current orientation. Start above the upper
// surface because the terrain triangles have no volume on the back side.
bool SweepTerrain(const FReservoirRun& Run, UReservoirShard& Part, FHitResult& Hit)
{
    if (!Run.Terrain) return false;
    const auto& Elem = Part.GetBodySetup()->AggGeom.ConvexElems[0];
    const FVector End = Part.GetComponentLocation();
    const double Radius = Elem.ElemBox.GetCenter().Size() + Elem.ElemBox.GetExtent().Size();
    const double Surface = Run.GroundContact({End.Y*.01,-End.X*.01})*100.;
    if (End.Z > Surface + 2.*Radius) return false;
    const FVector Start(End.X, End.Y, Surface + 2.*Radius + 1.);
    const FCollisionQueryParams Params(SCENE_QUERY_STAT(FractureGround), true);
    return Run.Terrain->SweepComponent(Hit,Start,End,Part.GetComponentQuat(),*Elem.GetChaosConvexMesh(),
        ECC_PhysicsBody,Params,FCollisionResponseParams::DefaultResponseParam,
        FCollisionObjectQueryParams::DefaultObjectQueryParam) && !Hit.bStartPenetrating;
}

// A fresh cut exposes small asperities outside the parent's simplified hull.
// CCD cannot sweep backwards through a collision that precedes body creation.
// Sweep each new convex against the same terrain triangles that support the
// tracks, then seat the entire group together so matching faces stay aligned.
double SeatFragments(const FReservoirRun& Run, const TArray<UReservoirShard*>& Parts)
{
    double Lift = 0.;
    for (UReservoirShard* Part : Parts)
    {
        FHitResult Hit;
        if (SweepTerrain(Run,*Part,Hit))
            Lift = FMath::Max(Lift,Hit.Location.Z-Part->GetComponentLocation().Z);
    }
    if (Lift>0.)
        for (UReservoirShard* Part : Parts) Part->AddWorldOffset(FVector(0.,0.,Lift));
    return Lift;
}

// A heavy block can squeeze a small chip through a one-sided triangle in the
// position solve, after CCD has swept its free motion. Only revisit contacts
// when the mass centre has actually crossed the surveyed terrain.
void ResolveBuriedContact(const FReservoirRun& Run, UReservoirShard& Part)
{
    if (!Part.RigidBodyIsAwake()) return;
    const FVector Center = Part.GetCenterOfMass();
    const ridge::Point Site{Center.Y*.01,-Center.X*.01};
    if (Center.Z>Run.Map.height(Site)*100.+45.) return;
    const double Below = Run.GroundContact(Site)*100.-Center.Z;
    if (Below<=0.) return;
    FHitResult Hit;
    if (!SweepTerrain(Run,Part,Hit)) return;
    const FVector N=Hit.Normal.GetSafeNormal();
    const FVector Sweep=Hit.Location-Part.GetComponentLocation();
    const double Depth=Sweep|N;
    if (Depth<=0. || N.Z<=0.) return;

    // Project only along the separating normal. Apply a perfectly inelastic
    // impulse at the measured contact, including the rotational effective
    // mass, so a glancing chip can keep sliding and tumbling down the slope.
    const FVector Point=Hit.ImpactPoint-Sweep;
    const double Approach=-(Part.GetPhysicsLinearVelocityAtPoint(Point)|N);
    const auto& Body=Part.BodyInstance;
    const FVector Arm=Body.GetMassSpaceToWorldSpace().InverseTransformVectorNoScale((Point-Center)^N);
    const FVector Inertia=Body.GetBodyInertiaTensor();
    const double Mass=Body.GetBodyMass();
    const FVector Offset=N*Depth;
    Part.AddWorldOffset(Offset,false,nullptr,ETeleportType::TeleportPhysics);
    if (Approach>0. && Mass>0. && Inertia.GetMin()>0.)
    {
        const double InverseMass=1./Mass + (Arm|(Arm/Inertia));
        Part.AddImpulseAtLocation(N*(Approach/InverseMass), Point+Offset);
    }
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_TERRAIN_CONTACT body=%s mass_kg=%.3f below_cm=%.3f depth_cm=%.3f at=%s"),
        *Part.GetName(),Mass,Below,Depth,*Hit.ImpactPoint.ToString());
}
}

UStaticMesh* FDestructibleProp::IntactMesh() const
{
    return FragmentOf ? nullptr : CastChecked<UStaticMeshComponent>(Mesh)->GetStaticMesh();
}

bool FReservoirArsenal::BreakApart(FReservoirRun& Run, FDestructibleProp& Prop, FVector Contact,
                                   double ImpactSpeed, double RockImpulse)
{
    const double Started = FPlatformTime::Seconds();
    const bool bExcavated = RockImpulse>0.;
    const bool bSecondary = Prop.FragmentOf && !bExcavated;
    auto* Source = Prop.FragmentOf ? Prop.FragmentOf : Prop.IntactMesh();
    const bool bWall = Source==MeshFortWall, bWood = Source==MeshCrateScan;
    TArray<UReservoirShard*> Parts;
    const auto Type = bExcavated ? EReservoirBreakMaterial::Rock : bWall ? EReservoirBreakMaterial::Masonry :
                      (bWood ? EReservoirBreakMaterial::Wood : EReservoirBreakMaterial::Concrete);
    TSharedPtr<const FReservoirFractureScan> Scan;
    if (!Prop.FragmentOf) Scan = FractureScans.FindRef(TPair<UStaticMesh*,FVector>(Source,Prop.Mesh->GetComponentScale()));
    const float Pitch = FractureSpacing.Contains(Source) ? FractureSpacing.FindChecked(Source) : 42.f;
    if (!UReservoirShard::Cut(*Prop.Mesh,Scan.Get(),Contact,Pitch,Type,Parts,
                              PendingWallCut.Get()))
    {
        UE_LOG(LogTemp, Warning, TEXT("RESERVOIR_CUT_REJECTED %s secondary=%d"), *Source->GetName(), int32(bSecondary));
        return false;
    }
    const FVector Velocity = Prop.bSimulating ? Prop.Mesh->GetPhysicsLinearVelocity() : FVector::ZeroVector;
    const FVector Spin = Prop.bSimulating ? Prop.Mesh->GetPhysicsAngularVelocityInRadians() : FVector::ZeroVector;
    const FVector Origin = bExcavated ? Contact : Prop.bSimulating ? Prop.Mesh->GetCenterOfMass() : Prop.Mesh->Bounds.Origin;
    const FVector WallAxis = Prop.Mesh->GetComponentTransform().GetUnitAxis(EAxis::Y);
    const auto* Parent = Cast<UReservoirShard>(Prop.Mesh);
    const FVector Normal = Parent ? Parent->ImpactNormal : FVector::ZeroVector;
    const bool bRubble = Parent && ImpactSpeed>0. && Parent->bHitRubble;
    const double Seating = bSecondary ? SeatFragments(Run,Parts) : 0.;
    double Volume = 0.;
    for (auto* Part : Parts) Volume += Part->VolumeCm3;
    const float Mass = bExcavated ? float(Volume*.00235) : Prop.MassKg;
    Prop.Mesh->DestroyComponent();
    Prop.Mesh = nullptr; // Props can reallocate after this point.

    const int32 First = Props.Num();
    Props.Reserve(First+Parts.Num());
    if (bWall && !bSecondary) BrokenWalls.Add({First,Parts.Num()});
    if (bWall && bSecondary)
    {
        AddedWallPieces += Parts.Num()-1;
        if (ImpactSpeed>0.) ++WallImpacts;
    }
    const bool bFree = !bWall || bSecondary;
    int32 Inclined=0, Contacts=0, Fine=0, Footings=0;
    double Fill=0., MinKg=DBL_MAX, MaxKg=0.;
    FVector MeanKick = FVector::ZeroVector;
    for (auto* Part : Parts)
    {
        FDestructibleProp& Piece = Props.AddDefaulted_GetRef();
        Piece.Mesh = Part;
        Piece.FragmentOf = Source;
        Piece.MassKg = Mass*Part->VolumeCm3/Volume;
        const auto& Hull = Part->GetBodySetup()->AggGeom.ConvexElems[0];
        Part->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Part->SetCollisionObjectType(ECC_PhysicsBody);
        Part->SetCollisionResponseToAllChannels(ECR_Block);
        Part->SetUseCCD(true);
        // At overlapping scan skirts, limit the solver's initial separation
        // speed to a fall of one fragment diameter. This affects only contacts
        // already penetrating at spawn, never a subsequent physical impact.
        if (!FractureSpacing.Contains(Source))
            Part->BodyInstance.SetMaxDepenetrationVelocity(FMath::Sqrt(1962.*std::cbrt(Part->VolumeCm3)));
        // Let Chaos sleep a supported island once even its smaller stones
        // have settled. A given angular velocity moves the rim of a chip
        // much less than that of a slab. Keep full-size and wet wood defaults.
        if (!bWood)
        {
            Part->BodyInstance.SleepFamily = ESleepFamily::Custom;
            Part->BodyInstance.CustomSleepThresholdMultiplier =
                FMath::Clamp(60. / Hull.ElemBox.GetSize().GetMax(), 1., 3.);
        }
        // A heavy block can press a thin chip into the ground. Resolve the
        // stack more accurately only in islands which contain rubble.
        Part->BodyInstance.SetOverrideIterationCounts(true);
        Part->BodyInstance.SetPositionSolverIterationCount(16);
        Part->BodyInstance.SetVelocitySolverIterationCount(4);
        Part->SetMassOverrideInKg(NAME_None,Piece.MassKg,true);
        Part->SetLinearDamping(.18f);
        Part->SetAngularDamping(.38f);
        Part->RegisterComponent();
        Piece.RestCenter = Part->Bounds.Origin;
        Fill += Part->VolumeCm3 / FMath::Max(1.,Hull.ElemBox.GetVolume());
        MinKg=FMath::Min(MinKg,double(Piece.MassKg));
        MaxKg=FMath::Max(MaxKg,double(Piece.MassKg));
        Fine += Piece.MassKg < 15.f;
        for (const auto& Face : Part->Contacts)
        {
            ++Contacts;
            const float Slope = FMath::Abs(Face.DownArea)/Face.Area;
            Inclined += Slope>.12f && Slope<.94f;
        }
        if (!bFree)
        {
            // Foundation contact is evaluated on the actual convex vertices,
            // including the downhill end of a wall on sloping ground.
            const FTransform& Pose = Part->GetComponentTransform();
            Piece.bFooting = Hull.VertexData.ContainsByPredicate([&](const FVector& V)
            {
                const FVector W = Pose.TransformPosition(V);
                return W.Z<=Run.GroundContact({W.Y*.01,-W.X*.01})*100.+.5;
            });
            Footings += Piece.bFooting;
            Piece.SpallSide = FMath::Sign((Piece.RestCenter-Origin)|WallAxis);
            const double DiameterCm = FMath::Pow(Part->VolumeCm3,1./3.);
            Piece.Health = 58.f + float(FMath::Min(36.,DiameterCm*.47));
        }
        else
        {
            Part->Contacts.Reset();
            Piece.bSimulating=true;
            Part->SetSimulatePhysics(true);
            const FVector C = Part->GetCenterOfMass();
            FVector Kick = Spin^(C-Origin);
            if (ImpactSpeed>0.)
            {
                // Crushed grains spread along the contact surface. Remove
                // their net kick below to keep the parent's linear momentum.
                const FVector Tangent = FVector::VectorPlaneProject(C-Contact,Normal).GetSafeNormal();
                const double Spread = FMath::Min(.46, .14*FMath::Pow(double(Mass/Piece.MassKg),.22));
                Kick += (Tangent+.3*Normal).GetSafeNormal() * (ImpactSpeed*Spread);
            }
            MeanKick += Kick * (Part->VolumeCm3/Volume);
            Part->SetPhysicsLinearVelocity(Velocity+Kick);
            Part->SetPhysicsAngularVelocityInRadians(Spin);
            if (bExcavated)
            {
                const FVector Side=FVector::VectorPlaneProject(C-Contact,Normal);
                const FVector Launch=(Normal+Side*.013).GetSafeNormal();
                const double Area=FMath::Pow(Part->VolumeCm3*1.e-6,2./3.);
                const double Pressure=RockImpulse/(1.+FVector::DistSquared(C,Contact)/14400.);
                const double Speed=FMath::Min(23.,Pressure*Area/Piece.MassKg);
                Part->AddImpulseAtLocation(Launch*(100.*Speed*Piece.MassKg),C-Side*.09);
            }
        }
        // A high-energy contact can crush a large detached stone once more.
        // Small chips and wood never recursively sprout new rigid bodies.
        if (!bWood && !bSecondary && !Piece.bFooting && Piece.MassKg>=48.f) Part->ListenForImpacts();
    }
    if (bFree && !MeanKick.IsNearlyZero())
        for (auto* Part : Parts) Part->SetPhysicsLinearVelocity(-MeanKick,true);
    if (ImpactSpeed>0.)
    {
        const double Energy = .5*Mass*FMath::Square(.01*ImpactSpeed);
        const float Width = FMath::Clamp(float(7.*std::cbrt(Energy)),48.f,205.f);
        if (Energy>220. && Contact.Z>Run.Map.water*100.)
            SpawnSmokePuff(Contact+FVector(0,0,8),.27f*Width,Width,FVector(0,0,.72*Width),2.6f,
                           FLinearColor(.38f,.32f,.25f),.52f,1.2f);
    }
    const double Ms = 1000.*(FPlatformTime::Seconds()-Started);
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_%s mesh=%s pieces=%d mass_kg=%.2f hull_m3=%.4f fine=%d ")
        TEXT("min_kg=%.3f max_kg=%.2f fill=%.3f joints=%d inclined=%d footings=%d impact_cm_s=%.2f rubble=%d seat_cm=%.3f ms=%.2f"),
        bSecondary ? TEXT("REBREAK") : TEXT("BREAK"), *Source->GetName(), Parts.Num(), Mass, Volume*1.e-6,
        Fine, MinKg, MaxKg, Fill/Parts.Num(), Contacts/2, Inclined/2, Footings, ImpactSpeed, int32(bRubble), Seating, Ms);
    return true;
}

bool FReservoirArsenal::BreakRock(FReservoirRun& Run, const FHitResult& Hit, double Impulse)
{
    auto* Body=Cast<UMeshComponent>(Hit.GetComponent());
    if (!IsValid(Body) || !Body->ComponentHasTag(TEXT("LakeBed")) || !Hit.IsValidBlockingHit()) return false;
    const double Started=FPlatformTime::Seconds();
    auto* Group=Cast<UInstancedStaticMeshComponent>(Body);
    FTransform Pose=Body->GetComponentTransform();
    if (Group && !Group->GetInstanceTransform(Hit.Item,Pose,true)) return false;
    FCutRock* Cut=CutRocks.FindByPredicate([Body](const FCutRock& R){return R.Remaining==Body;});
    auto* Original=Cut ? Cut->Original : Cast<UStaticMeshComponent>(Body);
    if (!IsValid(Original)) return false;
    UStaticMesh* Source=Original->GetStaticMesh();
    const FVector Point=Hit.ImpactPoint, Out=Hit.ImpactNormal;
    const double Radius=RockRadiusCm(Impulse);
    TArray<FProcMeshSection> Rest, Core;
    if (!UReservoirShard::Excavate(*Body,Pose,Point,Out,Radius,Rest,Core,PendingRockCut.Get()))
    {
        UE_LOG(LogTemp,Warning,TEXT("RESERVOIR_ROCK_REJECTED mesh=%s instance=%d at=%s"),
               *Source->GetName(),Hit.Item,*Point.ToString());
        return false;
    }
    const double Split=FPlatformTime::Seconds();
    // The scale is already in the vertex positions. Preserve the wet
    // materials of this instance on the fixed rock and on every new chip.
    auto MakePart=[&](TArray<FProcMeshSection>& Sections, bool bFixed)
    {
        auto* Part=Reservoir::Part<UReservoirShard>(*FxActor,FxActor->GetRootComponent());
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->bUseAsyncCooking=false;
        Part->bUseComplexAsSimpleCollision=bFixed;
        Part->SetWorldTransform(FTransform(Pose.GetRotation(),Pose.GetLocation()));
        Part->SetCollisionEnabled(bFixed ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
        // SetProcMeshSection cooks immediately. Allocate the slots, then
        // submit the entire rock in one cook, including the final section.
        const int32 Last=Sections.Num()-1;
        if (Last>0) Part->SetProcMeshSection(Last,FProcMeshSection{});
        for (int32 S=0;S<Sections.Num();++S)
        {
            auto& Section=Sections[S];
            Section.bEnableCollision=bFixed && !Section.ProcIndexBuffer.IsEmpty();
            if (S==Last) Part->SetProcMeshSection(S,Section);
            else *Part->GetProcMeshSection(S)=MoveTemp(Section);
            Part->SetMaterial(S,Body->GetMaterial(S));
        }
        if (bFixed)
        {
            Part->ComponentTags.Add(TEXT("LakeBed"));
            Part->SetCollisionObjectType(ECC_WorldStatic);
            Part->SetCollisionResponseToAllChannels(ECR_Block);
        }
        return Part;
    };
    auto* Ejecta=MakePart(Core,false);
    Ejecta->ImpactNormal=Out;
    FDestructibleProp Loose;
    Loose.Mesh=Ejecta;
    Loose.FragmentOf=Source;
    const int32 First=Props.Num();
    if (!BreakApart(Run,Loose,Point,0.,Impulse))
    {
        Ejecta->DestroyComponent();
        return false;
    }
    auto* Left=Rest.IsEmpty() ? nullptr : MakePart(Rest,true);
    const bool bRepeat=Cut!=nullptr;
    if (Cut) Body->DestroyComponent();
    else
    {
        if (Group)
        {
            if (!Group->RemoveInstance(Hit.Item))
            {
                if (Left) Left->DestroyComponent();
                for (int32 I=First;I<Props.Num();++I) Props[I].Mesh->DestroyComponent();
                Props.SetNum(First);
                return false;
            }
        }
        else
        {
            Original->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Original->SetVisibility(false);
        }
        Cut=&CutRocks.Add_GetRef({Original,Pose,nullptr});
    }
    Cut->Remaining=Left;
    if (Left) Left->RegisterComponent();
    const double Cook=FPlatformTime::Seconds();

    // Re-survey through all layers. Falling fragments displace water but
    // cannot permanently close a channel, and another rock may lie below.
    UWorld* World=Run.Owner.GetWorld();
    const double Datum=Run.Map.water*100.;
    const int32 Flooded=Run.Water.excavate(Point.X*.01,Point.Y*.01,Radius*.015,
        [&](float X,float Y)
        {
            const FVector Top(X*100.,Y*100.,Datum+12000.);
            const FVector Bottom(X*100.,Y*100.,100.*Run.GroundContact({Y,-X}));
            FCollisionObjectQueryParams Objects(ECC_WorldStatic);
            Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
            TArray<FHitResult> Hits;
            World->LineTraceMultiByObjectType(Hits,Top,Bottom,Objects,
                FCollisionQueryParams(SCENE_QUERY_STAT(ReservoirRockBed),true,&Run.Owner));
            double Z=Bottom.Z;
            for (const auto& Layer : Hits)
                if (const auto* M=Layer.GetComponent(); M && M->ComponentHasTag(TEXT("LakeBed")))
                    Z=FMath::Max(Z,Layer.ImpactPoint.Z);
            return float((Datum-Z)*.01);
        });
    if (Flooded) Run.Water.disturb(Point.X*.01,Point.Y*.01,Radius*.012,-.45f,.11f);
    if (Run.Study)
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_COST split_ms=%.2f bodies_ms=%.2f water_ms=%.2f radius_cm=%.3f"),
            (Split-Started)*1.e3,(Cook-Split)*1.e3,(FPlatformTime::Seconds()-Cook)*1.e3,Radius);
    PlaySfx(Run,SfxDebris,Point,.82f,1.f);
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_BREAK mesh=%s repeat=%d pieces=%d remaining=%d flooded=%d ")
           TEXT("at_cm=%.1f,%.1f,%.1f water_cm=%.1f ms=%.2f"),*Source->GetName(),int32(bRepeat),Props.Num()-First,
           int32(Left!=nullptr),Flooded,Point.X,Point.Y,Point.Z,Datum,(FPlatformTime::Seconds()-Started)*1000.);
    if (Left && Run.Study && !Run.Study->CheckCutSurface(*Left))
    {
        Run.Fail(TEXT("Rock collision does not match the excavated surface"));
        return false;
    }
    return true;
}

void FReservoirArsenal::StepBreakage(FReservoirRun& Run, float Dt)
{
    // Collision delegates run during physics dispatch. Replace bodies only
    // after dispatch, retaining the measured momentum of the parent.
    const int32 Existing=Props.Num();
    for (int32 I=0; I<Existing; ++I)
    {
        auto& P=Props[I];
        if (!P.FragmentOf || !P.bSimulating || !IsValid(P.Mesh)) continue;
        auto* Rock = CastChecked<UReservoirShard>(P.Mesh);
        ResolveBuriedContact(Run,*Rock);
        if (!Rock->bCanSplit || Rock->ImpactSpeed<=0.) continue;
        const double Speed=Rock->ImpactSpeed;
        Rock->ImpactSpeed=0.;
        const double Size=std::cbrt(Rock->VolumeCm3);
        // Fresh neighbours already touch. Require displacement first so the
        // initial blast cannot immediately crush its own brand new seams.
        if (Rock->bHitRubble && FVector::DistSquared(P.RestCenter,Rock->Bounds.Origin)<FMath::Square(.6*Size))
            continue;
        // Approximate specific impact work in J/m². The cm in the impulse
        // per unit mass and the cross-sectional area cancel.
        const double WorkPerArea=.5*P.MassKg*FMath::Square(Speed/Size);
        if (WorkPerArea < (P.FragmentOf==MeshFortWall ? 1500. : 2800.)) continue;
        Rock->bCanSplit=false;
        BreakApart(Run,P,Rock->ImpactSite,Speed);
    }
    for (const auto Wall : BrokenWalls)
    {
        auto Attached = [&](int32 I) {
            const auto& P = Props[Wall.First+I];
            return !P.bSimulating && IsValid(P.Mesh);
        };
        auto Stone = [&](int32 I) { return CastChecked<UReservoirShard>(Props[Wall.First+I].Mesh); };
        // No path through unbroken faces to the ground means no support,
        // even when an entire arch has detached as a single group.
        TArray<int32> Queue;
        TBitArray<> Connected(false,Wall.Count);
        for (int32 I=0; I<Wall.Count; ++I)
            if (Attached(I) && Props[Wall.First+I].bFooting)
            {
                Connected[I]=true;
                Queue.Add(I);
            }
        for (int32 Head=0; Head<Queue.Num(); ++Head)
            for (const auto& C : Stone(Queue[Head])->Contacts)
                if (!Connected[C.Other] && Attached(C.Other))
                {
                    Connected[C.Other]=true;
                    Queue.Add(C.Other);
                }
        TArray<int32> Release;
        for (int32 I=0; I<Wall.Count; ++I)
        {
            auto& P=Props[Wall.First+I];
            if (!Attached(I) || P.bFooting) continue;
            auto* Rock=Stone(I);
            double Rest=0., Bearing=0.;
            for (const auto& C : Rock->Contacts)
            {
                // Projected area carries compression. Side mortar carries a
                // much smaller shear load. Top faces cannot bear the block.
                if (C.DownArea < -.18*C.Area) continue;
                const double Capacity=FMath::Max(C.DownArea,.12f*C.Area);
                Rest+=Capacity;
                if (Attached(C.Other)) Bearing+=Capacity;
            }
            const double Fraction = Connected[I] ? (Rest>0. ? Bearing/Rest : 1.) : 0.;
            if (Fraction>=.48) continue;
            Rock->UnsupportedSeconds+=Dt;
            // Slip precedes loss of the next course. Propagate in waves so
            // construction order cannot determine the collapse direction.
            if (Rock->UnsupportedSeconds>=.035+.15*Fraction) Release.Add(I);
        }
        for (int32 I : Release)
        {
            auto& P=Props[Wall.First+I];
            P.Mesh->SetSimulatePhysics(true);
            P.bSimulating=true;
            ++LostSupport;
        }
    }
}
