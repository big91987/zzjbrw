#include "ReservoirRun.h"

#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/BoxComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/WindDirectionalSourceComponent.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Math/Float16Color.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Math/RotationMatrix.h"
#include "RenderUtils.h"
#include "Rendering/NaniteResources.h"
#include "Rendering/NaniteStreamingManager.h"
#include "RenderingThread.h"
#include "RHI.h"
#include "ReservoirStudy.h"
#include "StaticMeshResources.h"
#include "UnrealClient.h"

// The impounded head is fixed and the receiving pool cannot flow back
// through the free fall. Only this upstream solve can run ahead of gameplay.
struct FNextDischarge
{
    std::vector<ridge::Spillway> States;
    ridge::LiquidSurface Surface;
    float Spacing=0;
    int Count=0;
};

namespace Reservoir
{
UStaticMesh* LoadMesh(const FString& Id)
{
    UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *ObjectPath(MeshPath(Id)));
    if (!GIsEditor && Mesh && Mesh->HasValidNaniteData())
    {
        if (const Nanite::FResources* Resources = Mesh->GetRenderData()->NaniteResourcesPtr.Get())
        {
            ENQUEUE_RENDER_COMMAND(ReservoirPrefetchNanite)([Resources](FRHICommandListImmediate&)
            {
                if (!Nanite::GStreamingManager.IsAsyncUpdateInProgress() &&
                    Resources->RuntimeResourceID != INDEX_NONE)
                {
                    Nanite::GStreamingManager.PrefetchResource(Resources, 24);
                }
            });
        }
    }
    return Mesh;
}

void Lens(UCameraComponent& Camera, double VerticalDegrees)
{
    const auto* Client = Camera.GetWorld()->GetGameViewport();
    const FIntPoint Size = Client && Client->Viewport ? Client->Viewport->GetSizeXY() : FIntPoint(1600, 900);
    const double Aspect = Size.Y > 0 ? double(Size.X) / Size.Y : 16./9.;
    Camera.SetAspectRatio(float(Aspect));
    Camera.SetFieldOfView(float(FMath::RadiansToDegrees(2.*FMath::Atan(Aspect*FMath::Tan(
        FMath::DegreesToRadians(VerticalDegrees)*.5)))));
}

static void Configure(UStaticMeshComponent* Object, UStaticMesh* Mesh, const FString& Role, bool bInteractive = false)
{
    Object->SetStaticMesh(Mesh);
    if (Role == TEXT("rock") || Role == TEXT("landform")) Object->ComponentTags.Add(TEXT("LakeBed"));
    if (Role == TEXT("gravel")) Object->ComponentTags.Add(TEXT("Gravel"));
    if (bInteractive && (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("glazing") ||
                         Role == TEXT("mountain") || Object->ComponentHasTag(TEXT("LakeBed"))))
    {
        Object->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        Object->SetCollisionResponseToAllChannels(ECR_Block);
    }
    else
    {
        Object->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    Object->SetCanEverAffectNavigation(false);
    const bool bSky = Role == TEXT("sky");
    const bool bSheet = bSky || Role == TEXT("lake") || Role == TEXT("spill") || Role == TEXT("glazing");
    const bool bGroundCover = Role == TEXT("grass") || Role == TEXT("rush") || Role == TEXT("clutter") ||
                              Role == TEXT("gravel");
    Object->SetCastShadow(!bSheet);
    if (bSky) Object->SetVisibleInRayTracing(false);
    if (Role == TEXT("lake") || Role == TEXT("spill")) Object->SetEvaluateWorldPositionOffsetInRayTracing(true);
    Object->bAffectDistanceFieldLighting = !bSheet && !bGroundCover && Role != TEXT("fern");
    if (bSky) Object->bAffectDynamicIndirectLighting = false;
    if (Role == TEXT("grass") || Role == TEXT("fern")) Object->SetBoundsScale(1.21f);
}

static USceneComponent* PivotNode(AActor& Owner, USceneComponent* Parent, FVector Position)
{
    auto* Root = Part<USceneComponent>(Owner, Parent);
    Root->SetRelativeLocation(Position);
    Root->RegisterComponent();
    return Root;
}

static void SetTrack(UInstancedStaticMeshComponent& Component, const TArray<FTransform>& Current,
                     const TArray<FTransform>& Previous)
{
    if (Component.GetInstanceCount() == 0)
    {
        Component.SetHasPerInstancePrevTransforms(true);
        Component.AddInstances(Current, false, false, false);
    }
    else
    {
        // Each shoe moves relative to the hull. Keep the proxy and let UE track the instance deltas.
        Component.BatchUpdateInstancesTransforms(0, Current, Previous, false, false, false);
    }
}
}

bool FReservoirRun::Build()
{
    using namespace Reservoir;
    Scene = ReadJson(DataDir() / TEXT("scene.json"));
    TArray<uint8> Heights;
    if (!Scene || Scene->GetIntegerField(TEXT("format")) != 1 ||
        !FFileHelper::LoadFileToArray(Heights, *(DataDir() / TEXT("ground.bin"))) ||
        !Map.load(Heights.GetData(), size_t(Heights.Num()))) return false;
    const auto& Vehicle = Scene->GetObjectField(TEXT("scout"));
    const auto Spawn = ReadMatrix(Vehicle, TEXT("spawn"));
    Scout.start = {Spawn.p.x, Spawn.p.z};
    Scout.yaw = Vehicle->GetNumberField(TEXT("yaw"));
    Scout.viewYaw = Vehicle->GetNumberField(TEXT("viewYaw"));
    Scout.pitch = Vehicle->GetNumberField(TEXT("pitch"));
    Scout.gauge = Vehicle->GetNumberField(TEXT("halfGauge"));
    Scout.radius = Vehicle->GetNumberField(TEXT("radius"));
    Scout.wheelRadius = Vehicle->GetNumberField(TEXT("wheelRadius"));
    Scout.shoes = Vehicle->GetIntegerField(TEXT("shoes"));
    Scout.length = Vehicle->GetNumberField(TEXT("length"));
    Scout.beltHeight = Vehicle->GetNumberField(TEXT("height"));
    Scout.cruise = Vehicle->GetNumberField(TEXT("cruise"));
    Scout.boost = Vehicle->GetNumberField(TEXT("boost"));
    Scout.reverse = Vehicle->GetNumberField(TEXT("reverse"));
    if (!Scout.valid() || Vehicle->GetIntegerField(TEXT("axles")) != Scout.axles ||
        !Map.clear(Scout.start, Scout.yaw, true)) return false;
    FovTank = Vehicle->GetNumberField(TEXT("fov"));
    FovFoot = Scene->GetObjectField(TEXT("shore"))->GetNumberField(TEXT("fov"));
    const auto Socket = ReadMatrix(Vehicle, TEXT("turret"));
    const auto Mantlet = ReadMatrix(Vehicle, TEXT("gun"));
    InitialTurret = Scout.yaw + std::atan2(Socket.z.x, Socket.z.z);
    InitialGun = std::atan2(Mantlet.y.z, Mantlet.y.y);

    Environment = Owner.GetWorld()->SpawnActor<AActor>();
    if (!Environment) return false;
    auto* WorldRoot = Part<USceneComponent>(*Environment, nullptr, EComponentMobility::Static);
    WorldRoot->RegisterComponent();
    Wind = Part<UWindDirectionalSourceComponent>(*Environment, WorldRoot);
    Wind->SetRelativeRotation(FVector(.8, .6, 0.).Rotation());
    Wind->SetStrength(1.f);
    Wind->RegisterComponent();
    Hull = PivotNode(Owner, Owner.GetRootComponent(), FVector::ZeroVector);
    // The treaded vehicle is driven by Motion. Its moving chassis is a
    // kinematic obstacle to loose Chaos bodies, including fallen masonry.
    auto* Chassis = Part<UBoxComponent>(Owner, Hull);
    Chassis->SetBoxExtent(FVector((Scout.length*.5+Scout.radius)*100., (Scout.gauge+.23)*100., 76.));
    Chassis->SetRelativeLocation(FVector(0.,0.,87.));
    Chassis->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
    Chassis->SetCollisionObjectType(ECC_Pawn);
    Chassis->SetCollisionResponseToAllChannels(ECR_Ignore);
    Chassis->SetCollisionResponseToChannel(ECC_PhysicsBody,ECR_Block);
    Chassis->SetGenerateOverlapEvents(false);
    Chassis->SetCanEverAffectNavigation(false);
    Chassis->RegisterComponent();
    Turret = PivotNode(Owner, Hull, Vector(Socket.p.cm()));
    GunRestPos = Vector(Mantlet.p.cm());
    Gun = PivotNode(Owner, Turret, GunRestPos);

    if (!Populate(WorldRoot) || !Hunter.Load(Owner, Scene->GetObjectField(TEXT("hunter")))) return false;
    TInlineComponentArray<UStaticMeshComponent*> Landscape(Environment);
    for (UStaticMeshComponent* Mesh : Landscape)
    {
        const FBox Bounds = Mesh->Bounds.GetBox();
        if (Bounds.Min.Z <= (Map.water + ridge::Lake::maxHeight)*100. &&
            Bounds.Max.X >= Water.x0*100. && Bounds.Max.Y >= Water.y0*100. &&
            Bounds.Min.X < (Water.x0+Water.width*ridge::Lake::spacing)*100. &&
            Bounds.Min.Y < (Water.y0+Water.height*ridge::Lake::spacing)*100.)
            BindWater(*Mesh);
    }
    Light(WorldRoot);
    Arsenal.Init(*this);
    if (!Arsenal.MeshCannonShell || !Arsenal.MeshAtmMissile || !Arsenal.MeshBrassCase)
    {
        UE_LOG(LogTemp, Error, TEXT("Missing packaged ammunition meshes"));
        return false;
    }
    Reset();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_READY terrain=%d wheels=%d shoes=%d joints=%d"),
        Map.cells, Wheels->GetInstanceCount(), Treads->GetInstanceCount(), Hunter.Palette.Num());
    return true;
}

bool FReservoirRun::Populate(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    const bool bReference = Study.IsValid() && Study->IsReference();
    TArray<uint8> Positions;
    if (!FFileHelper::LoadFileToArray(Positions, *(DataDir() / TEXT("placements.bin")))) return false;
    const auto Data = Bytes(Positions);
    int32 Placed = 0;
    UStaticMeshComponent* Sheet = nullptr;
    UStaticMeshComponent* Chute = nullptr;
    TSharedPtr<FJsonObject> Discharge;
    for (const auto& Value : Scene->GetArrayField(TEXT("models")))
    {
        const auto& Item = Value->AsObject();
        const auto Role = Item->GetStringField(TEXT("role"));
        const auto Name = Item->GetStringField(TEXT("id"));
        UStaticMesh* Mesh = LoadMesh(Name);
        if (!Mesh)
        {
            UE_LOG(LogTemp, Error, TEXT("Missing mesh %s. Run the ReservoirBake commandlet."), *Name);
            return false;
        }
        const bool bVegetation = Role == TEXT("grass") || Role == TEXT("tree") ||
                                 Role == TEXT("fern") || Role == TEXT("rush");
        if (Item->HasField(TEXT("poses")))
        {
            const size_t Offset = size_t(Item->GetIntegerField(TEXT("poses")));
            const int32 Count = Item->GetIntegerField(TEXT("count"));
            if (Count < 1 || Count > 100000 || !Data.fits(Offset, Count*sizeof(ridge::Matrix))) return false;
            if (Count == 1)
            {
                auto* Object = Part<UStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
                Configure(Object, Mesh, Role, !bReference);
                FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset));
                if (!bReference && (Role == TEXT("rock") || Role == TEXT("landform")))
                    SeatShoreRock(*Mesh,Pose);
                Object->SetRelativeTransform(Pose);
                Object->RegisterComponent();
                if (Role == TEXT("sky")) SkyDome = Object;
                if (Role == TEXT("terrain")) Terrain = Object;
                if (Role == TEXT("lake"))
                {
                    Sheet = Object;
                    Waterline=Sheet->Bounds.GetBox();
                    Waterline.Min.Z=Map.water*100.-80.;
                    Waterline.Max.Z=Map.water*100.+90.;
                }
                if (Role == TEXT("spill"))
                {
                    Chute = Object;
                    if (!Item->HasTypedField<EJson::Object>(TEXT("flow"))) return false;
                    Discharge = Item->GetObjectField(TEXT("flow"));
                }
                if (bVegetation || Role == TEXT("lake")) WindAffected.Add(Object);
                if (Role == TEXT("building") || Role == TEXT("prop")) BuildingBases.Add(Pose.GetLocation());
            }
            else
            {
                if (Role == TEXT("rock") && !Name.StartsWith(TEXT("Ref"))) RockMeshIds.AddUnique(Name);
                if (Role == TEXT("tree") && PineMeshIds.Num() < 4) PineMeshIds.AddUnique(Name);
                auto* Group = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
                Configure(Group, Mesh, Role, !bReference && (Role==TEXT("landform") || Role==TEXT("rock")));
                int32 End = FMath::RoundToInt(Item->GetNumberField(TEXT("cull"))*100.);
                if (Role == TEXT("grass")) End = FMath::Min(End > 0 ? End : 4200, 4200);
                else if (Role == TEXT("tree") && End > 0) End = FMath::Max(End, 78000);
                else if (Role == TEXT("rock") && End >= 10000) End = 32000;
                if (End > 0) Group->SetCullDistances(int32(End*.80), End);
                if (Role == TEXT("grass") || Role == TEXT("fern") || Role == TEXT("rush") ||
                    (Role == TEXT("rock") && End > 0 && End < 9500))
                {
                    Group->WorldPositionOffsetDisableDistance = 2600;
                }
                else if (Role == TEXT("tree"))
                {
                    Group->WorldPositionOffsetDisableDistance = 5400;
                }
                TArray<FTransform> Rows;
                TArray<FTransform> Gravel;
                Rows.Reserve(Count);
                for (int32 I = 0; I < Count; ++I)
                {
                    FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset + I*sizeof(ridge::Matrix)));
                    if (!bReference && (Role == TEXT("rock") || Role == TEXT("landform")))
                    {
                        SeatShoreRock(*Mesh,Pose);
                        if (Role==TEXT("rock") && IsGravel(*Mesh,Pose))
                        {
                            Gravel.Add(Pose);
                            continue;
                        }
                    }
                    if (!bReference && Terrain && (Role == TEXT("grass") || Role == TEXT("fern")))
                    {
                        FVector Root = Pose.GetLocation();
                        if (FMath::Abs(Root.X) < 5700. && Root.Y > -20300. && Root.Y < -3000.)
                        {
                            const ridge::Point Site{Root.Y*.01, -Root.X*.01};
                            // Tilt the whole root plane to the cooked hillside. A horizontal
                            // tuft cuts off the uphill half and floats on the downhill side.
                            FVector GroundNormal;
                            Root.Z += 100.*(GroundContact(Site, &GroundNormal) - Map.height(Site));
                            if (Role == TEXT("grass") && GroundNormal.Z > .3)
                            {
                                const FQuat Tilt = FQuat::FindBetweenNormals(Pose.GetRotation().GetUpVector(), GroundNormal);
                                Pose.SetRotation((Tilt * Pose.GetRotation()).GetNormalized());
                            }
                            Pose.SetLocation(Root);
                        }
                    }
                    Rows.Add(Pose);
                    if (Role == TEXT("prop") && BuildingBases.Num() < 260) BuildingBases.Add(Pose.GetLocation());
                }
                Group->AddInstances(Rows, false, false, false);
                Group->RegisterComponent();
                if (Group->GetInstanceCount()+Gravel.Num()!=Count) return false;
                if (!Gravel.IsEmpty())
                {
                    auto* Small = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment,WorldRoot,EComponentMobility::Static);
                    Configure(Small,Mesh,TEXT("gravel"),false);
                    if (End>0) Small->SetCullDistances(int32(End*.80),End);
                    Small->AddInstances(Gravel,false,false,false);
                    Small->RegisterComponent();
                    if (Small->GetInstanceCount()!=Gravel.Num()) return false;
                }
                if (bVegetation) WindAffected.Add(Group);
                if (Role == TEXT("tree"))
                {
                    FTreeTrack Track;
                    Track.Group = Group;
                    Track.Mesh = Mesh;
                    Track.OriginalTransforms = MoveTemp(Rows);
                    Track.Destroyed.Init(false, Count);
                    Arsenal.TreeTracks.Add(MoveTemp(Track));
                }
            }
            Placed += Count;
        }
        else if (Role == TEXT("wheel") || Role == TEXT("shoe"))
        {
            auto* Assembly = Part<UInstancedStaticMeshComponent>(Owner, Hull);
            Configure(Assembly, Mesh, Role);
            Assembly->RegisterComponent();
            if (Role == TEXT("wheel")) Wheels = Assembly;
            else Treads = Assembly;
        }
        else
        {
            auto* Parent = Role == TEXT("gun") ? Gun : (Role == TEXT("turret") ? Turret : Hull);
            auto* Body = Part<UStaticMeshComponent>(Owner, Parent);
            Configure(Body, Mesh, Role);
            Body->SetRelativeTransform(Transform(ReadMatrix(Item, TEXT("mount"))));
            Body->RegisterComponent();
        }
    }
    if (!bReference) DressWorld(WorldRoot);
    UE_LOG(LogTemp,Display,TEXT("RESERVOIR_ROCK_SUPPORT checked=%d seated=%d gap_cm=%.3f"),
        BankStones,SeatedStones,MaxRockGapCm);
    if (!Sheet || !InitWater(*Sheet)) return false;
    if (Chute)
    {
        using Gate = ridge::Spillway;
        const FVector Lip = Chute->GetComponentLocation()*.01;
        Water.setSpillway(Lip.X, Lip.Y, Discharge->GetNumberField(TEXT("span")),
            Discharge->GetNumberField(TEXT("drop")), Discharge->GetNumberField(TEXT("speed")),
            Discharge->GetNumberField(TEXT("depth")));
        if (Water.spillway.field().empty()) return false;
        const auto& Flow=Water.spillway;
        // The imported spill provides the surveyed inlet and the material.
        // Its plane is replaced by the moving closed liquid surface.
        Stream=Part<UProceduralMeshComponent>(*Environment,WorldRoot);
        Stream->SetRelativeLocation(FVector(Flow.landingX(),Flow.landingY(),Map.water)*100.);
        Stream->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Stream->SetGenerateOverlapEvents(false);
        Stream->SetCanEverAffectNavigation(false);
        Stream->SetCastShadow(false);
        Stream->SetMaterial(0,Chute->GetMaterial(0));
        FProcMeshSection Bounds;
        Bounds.SectionLocalBox=FBox(FVector(-210.,-Flow.width()*50.-100.,-55.),
            FVector((Flow.reach()+Gate::apron)*100.+30.,Flow.width()*50.+100.,Flow.height()*100.+70.));
        Stream->SetProcMeshSection(0,Bounds);
        GateMaterial=Stream->CreateDynamicMaterialInstance(0);
        if (!GateMaterial) return false;
        Chute->DestroyComponent();
        GateMaterial->SetTextureParameterValue(TEXT("RippleField"), Ripples);
        GateMaterial->SetVectorParameterValue(TEXT("Discharge"), FLinearColor(
            Flow.discharge(),Flow.width(),Flow.speed(),1.f/Water.ripple.period()));
        NextDischarge=MakeShared<FNextDischarge>();
        DrawDischarge(0.,0);
        Stream->RegisterComponent();

        Outflow=UTexture2D::CreateTransient(Gate::poolSize,Gate::poolSize,PF_FloatRGBA);
        PreviousOutflow=UTexture2D::CreateTransient(Gate::poolSize,Gate::poolSize,PF_FloatRGBA);
        if (!Outflow || !PreviousOutflow) return false;
        for (auto* Texture : { Outflow, PreviousOutflow })
        {
            Texture->NeverStream = true;
            Texture->SRGB = false;
            Texture->Filter = TF_Bilinear;
            Texture->AddressX = Texture->AddressY = TA_Clamp;
            Texture->UpdateResource();
        }
        LakeMaterial->SetTextureParameterValue(TEXT("PoolField"),Outflow);
        LakeMaterial->SetTextureParameterValue(TEXT("PreviousPool"),PreviousOutflow);
        LakeMaterial->SetVectorParameterValue(TEXT("PoolUV"),FLinearColor(
            Flow.poolX()-.5f*Gate::cell,Flow.poolY()-.5f*Gate::cell,1.f/(Gate::poolSize*Gate::cell),0.f));
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_GATE flow_m3s=%.4f lanes=%d hz=%d"),
               Water.spillway.discharge(), Gate::lanes, Gate::hz);
    }
    return SurfaceField && Wheels && Treads && size_t(Placed)*sizeof(ridge::Matrix) == Data.size;
}

double FReservoirRun::GroundContact(ridge::Point Site, FVector* Normal) const
{
    const double Survey = Map.height(Site);
    FHitResult Contact;
    const FVector Pt = Reservoir::At(Site, Survey);
    const FVector Range(0., 0., 45.);
    const bool bHit = Terrain && Terrain->LineTraceComponent(Contact, Pt+Range, Pt-Range,
        FCollisionQueryParams(SCENE_QUERY_STAT(GroundProfile), true));
    if (Normal) *Normal = bHit ? FVector(Contact.ImpactNormal) : FVector::UpVector;
    return bHit ? Contact.ImpactPoint.Z*.01 : Survey;
}

bool FReservoirRun::IsGravel(const UStaticMesh& Mesh, const FTransform& Pose) const
{
    // Use world size, including instance scale, for both surveyed and
    // scattered rocks. Resolve smaller stones at the waterline.
    const FBox Box=Mesh.GetBoundingBox().TransformBy(Pose);
    return Box.GetSize().GetMax() < (Waterline.Intersect(Box) ? 16. : 100.*ridge::Lake::spacing);
}

void FReservoirRun::SeatShoreRock(const UStaticMesh& Mesh, FTransform& Pose)
{
    if (!Terrain || !Mesh.bAllowCPUAccess || !Mesh.GetRenderData() ||
        Mesh.GetRenderData()->LODResources.IsEmpty()) return;
    const FBox Bounds=Mesh.GetBoundingBox().TransformBy(Pose);
    if (!Waterline.Intersect(Bounds)) return;
    // A rotated bounding box can intersect the bottom while every real
    // vertex is in open water. Find the actual lowest point of this scan.
    const auto& Positions=Mesh.GetRenderData()->LODResources[0].VertexBuffers.PositionVertexBuffer;
    if (!Positions.GetNumVertices()) return;
    const FVector Up=Pose.InverseTransformVectorNoScale(FVector::UpVector)*Pose.GetScale3D();
    FVector Low(Positions.VertexPosition(0));
    double Z=Low|Up;
    for (uint32 I=1; I<Positions.GetNumVertices(); ++I)
    {
        const FVector V(Positions.VertexPosition(I));
        const double Height=V|Up;
        if (Height<Z) { Z=Height; Low=V; }
    }
    const FVector Base=Pose.TransformPosition(Low);
    const double Bed=100.*GroundContact({Base.Y*.01,-Base.X*.01});
    // Keep buried and stacked bedrock in place. Only lower exposed bases.
    const double Embed=FMath::Clamp(.15*Bounds.GetSize().GetMin(),.4,22.);
    const double Gap=Base.Z-Bed;
    if (Gap+Embed>0.)
    {
        Pose.AddToTranslation(FVector(0.,0.,-Gap-Embed));
        ++SeatedStones;
    }
    MaxRockGapCm=FMath::Max(MaxRockGapCm,Pose.TransformPosition(Low).Z-Bed);
    ++BankStones;
}

void FReservoirRun::DressWorld(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    // Keep the source placements and random sequence, including shoreline gravel.
    UStaticMesh* PebbleMeshes[3] = { nullptr, nullptr, nullptr };
    for (int32 K = 0; K < 3 && K < RockMeshIds.Num(); ++K)
    {
        PebbleMeshes[K] = LoadMesh(RockMeshIds[RockMeshIds.Num() - 1 - K]);
    }
    uint32 Rng = 0x3C71A905u;
    auto NextF = [&]() {
        Rng = Rng * 1664525u + 1013904223u;
        return float((Rng >> 8) & 0xFFFFFF) / 16777216.f;
    };
    FRandomStream Gravel(41683);
    int32 BeachStones=0;
    for (int32 MIdx = 0; MIdx < 3; ++MIdx)
    {
        if (!PebbleMeshes[MIdx]) continue;
        TArray<FTransform> Stones;
        Stones.Reserve(720);
        for (int32 I = 0; I < 720; ++I)
        {
            const double Gx = -182.0 + NextF() * 124.0;
            const double Gz = -38.0 + NextF() * 68.0;
            const double H = Map.height({Gx, Gz});
            if (H < Map.water - 0.35) continue;
            const bool bNearWater = FMath::Abs(H - Map.water) < 1.35;
            const float S = bNearWater ? (0.13f + NextF() * 0.24f) : (0.11f + NextF() * 0.19f);
            const FRotator Rot(NextF() * 24.f - 12.f, NextF() * 360.f, NextF() * 24.f - 12.f);
            const FVector Pos = At({Gx, Gz}, H - 0.03 * S);
            Stones.Emplace(Rot, Pos, FVector(S * (0.85f + NextF() * 0.35f), S * (0.85f + NextF() * 0.35f), S * (0.55f + NextF() * 0.35f)));
        }
        // Sort gravel into small pockets along the wetted, sloping beach.
        // Use the cooked surface normal and sink each base into its own bed.
        const FBox Chip = PebbleMeshes[MIdx]->GetBoundingBox();
        for (int32 I=0; I<660; ++I)
        {
            const ridge::Point Center{Gravel.FRandRange(-157.f,-84.f), Gravel.FRandRange(-41.f,-24.f)};
            if (FMath::Abs(Map.height(Center)-Map.water)>.31) continue;
            const int32 N=Gravel.RandRange(6,18);
            const float Deposit=Gravel.FRandRange(.07f,.34f);
            for (int32 J=0; J<N; ++J)
            {
                const ridge::Point Site{Center.x+Gravel.FRandRange(-.91f,.91f),
                                        Center.z+Gravel.FRandRange(-.41f,.41f)};
                FVector Up;
                const double H=GroundContact(Site,&Up);
                if (FMath::Abs(H-Map.water)>.48 || Up.Z<.69) continue;
                const double Size=Deposit*(.18+.82*FMath::Square(Gravel.FRand()))*100.;
                const double S=Size/Chip.GetSize().GetMax();
                const FVector Scale(S,S*Gravel.FRandRange(.76f,1.16f),S*Gravel.FRandRange(.53f,.94f));
                const auto Rot=FQuat(Up,Gravel.FRand()*UE_TWO_PI)*FQuat::FindBetweenNormals(FVector::UpVector,Up);
                const FVector Pos=At(Site,H)-Up*(Chip.Min.Z+.34*Chip.GetSize().Z)*Scale.Z;
                Stones.Emplace(Rot,Pos,Scale);
                ++BeachStones;
            }
        }
        TArray<FTransform> GravelPoses,RockPoses;
        for (auto& Stone : Stones)
        {
            SeatShoreRock(*PebbleMeshes[MIdx],Stone);
            (IsGravel(*PebbleMeshes[MIdx],Stone) ? GravelPoses : RockPoses).Add(Stone);
        }
        auto Place=[&](const TArray<FTransform>& Poses,bool bRock)
        {
            if (Poses.IsEmpty()) return;
            auto* Scree=Part<UHierarchicalInstancedStaticMeshComponent>(*Environment,WorldRoot,EComponentMobility::Static);
            Configure(Scree,PebbleMeshes[MIdx],bRock ? TEXT("rock") : TEXT("gravel"),bRock);
            Scree->SetCullDistances(3200,4400);
            Scree->AddInstances(Poses,false,false,false);
            Scree->RegisterComponent();
        };
        Place(GravelPoses,false);
        Place(RockPoses,true);
    }

    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_GRAVEL stones=%d"), BeachStones);

    // Plan 3: Clothe the previously bald distant reservoir ridges (West harbour hills x < -212,
    // East dam/station hills x > 56, North power-plant backdrop z < -195, South hills z > 112)
    // in lush 3D HISM pine forests so distant hillsides match the detailed foreground!
    const int32 NumPineSpecies = PineMeshIds.Num();
    int32 PlacedTrees = 0;
    if (NumPineSpecies > 0)
    {
        TArray<TArray<FTransform>> DistantPines;
        DistantPines.SetNum(NumPineSpecies);
        for (int32 S = 0; S < NumPineSpecies; ++S) DistantPines[S].Reserve(420);

        for (int32 Attempt = 0; Attempt < 5200; ++Attempt)
        {
            const double Gx = -312.0 + NextF() * 624.0;
            const double Gz = -312.0 + NextF() * 604.0;
            // Only populate the distant hillsides that Godot's original [-211..53] crop left bare!
            if (Gx >= -210.0 && Gx <= 55.0 && Gz >= -195.0 && Gz <= 110.0) continue;
            const double H = Map.height({Gx, Gz});
            if (H < Map.water + 1.6 || H > 39.5) continue;

            // Estimate terrain slope across a 3m baseline to avoid vertical cliff faces & graded roads.
            const double Hx = Map.height({Gx + 2.5, Gz}) - Map.height({Gx - 2.5, Gz});
            const double Hz = Map.height({Gx, Gz + 2.5}) - Map.height({Gx, Gz - 2.5});
            const double Grad = FMath::Sqrt(Hx * Hx + Hz * Hz) * 0.2;
            if (Grad > 0.62) continue;

            // Organic forest stand clumping so treelines form natural groves & clearings.
            const double Grove = FMath::Sin(Gx * 0.037 + 1.2) * FMath::Cos(Gz * 0.041 - 0.7)
                               + 0.5 * FMath::Sin((Gx + Gz) * 0.075);
            if (Grove + NextF() * 0.85 < -0.10) continue;

            const FVector WorldPos = At({Gx, Gz}, H - 0.35);
            bool bNearStructure = false;
            for (const FVector& BPos : BuildingBases)
            {
                if (FVector::DistSquared2D(WorldPos, BPos) < 2100.0 * 2100.0)
                {
                    bNearStructure = true;
                    break;
                }
            }
            if (bNearStructure) continue;

            const int32 Species = Attempt % NumPineSpecies;
            if (DistantPines[Species].Num() >= 380) continue;
            const float ScaleXZ = 0.86f + NextF() * 0.68f;
            const float ScaleY = ScaleXZ * (0.90f + NextF() * 0.26f);
            const FRotator Rot(NextF() * 5.f - 2.5f, NextF() * 360.f, NextF() * 5.f - 2.5f);
            DistantPines[Species].Emplace(Rot, WorldPos, FVector(ScaleXZ, ScaleXZ, ScaleY));
        }

        for (int32 S = 0; S < NumPineSpecies; ++S)
        {
            if (DistantPines[S].Num() == 0) continue;
            UStaticMesh* TreeMesh = LoadMesh(PineMeshIds[S]);
            if (!TreeMesh) continue;
            auto* Forest = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
            Configure(Forest, TreeMesh, TEXT("tree"), false);
            // Distant ridge trees sit beyond the 240m CSM cascade: skip shadow-map & WPO cost while reflecting in lake!
            Forest->SetCastShadow(false);
            Forest->bAffectDistanceFieldLighting = false;
            Forest->WorldPositionOffsetDisableDistance = 1000;
            Forest->SetCullDistances(62000, 82000);
            Forest->AddInstances(DistantPines[S], false, false, false);
            Forest->RegisterComponent();
            PlacedTrees += Forest->GetInstanceCount();
            WindAffected.Add(Forest);
        }
    }

    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_FOREST instances=%d species=%d"), PlacedTrees, NumPineSpecies);

    // Place the same scanned outcrops for both the renderer and the lake solver.
    auto PlaceScanInstances = [&](const TCHAR* MeshId, const FString& Role, int32 CullEndCm, TArray<FTransform>& Xforms)
    {
        if (Xforms.IsEmpty()) return;
        UStaticMesh* ScanMesh = LoadMesh(MeshId);
        if (!ScanMesh) return;
        auto* Group = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
        Configure(Group, ScanMesh, Role, Role == TEXT("landform") || Role == TEXT("rock"));
        if (Role == TEXT("rock") || Role == TEXT("landform"))
            for (auto& Pose : Xforms) SeatShoreRock(*ScanMesh,Pose);
        if (CullEndCm > 0) Group->SetCullDistances(int32(CullEndCm * 0.80f), CullEndCm);
        Group->AddInstances(Xforms, false, false, false);
        Group->RegisterComponent();
    };

    // Photoscanned 23k-tri cliff outcrops along rocky shoreline headlands & upper ridge bluffs (well outside drivable road).
    {
        struct FCliffSite { double Gx; double Gz; double LiftM; float YawDeg; float Scale; };
        const FCliffSite SitesA[] = {
            {-152.5, -18.5, -0.45, -54.f, 1.25f},
            {-166.0, -34.0, -0.55, -76.f, 1.36f},
            { -92.5, -14.0, -0.35, 112.f, 1.15f},
            { -83.0, -37.0, -0.75,  63.f, 1.02f},
            {-146.0,  26.5, -0.30, 212.f, 1.25f},
        };
        const FCliffSite SitesB[] = {
            {-159.0, -25.5, -0.50, -85.f, 1.21f},
            { -84.0, -22.5, -0.40, 117.f, 1.10f},
            { -76.0, -32.5, -0.50, 106.f, 1.26f},
        };
        TArray<FTransform> CliffsA, CliffsB;
        for (const auto& S : SitesA)
        {
            const double H = Map.height({S.Gx, S.Gz});
            CliffsA.Emplace(FRotator(0.f, S.YawDeg, 0.f), At({S.Gx, S.Gz}, H + S.LiftM), FVector(S.Scale));
        }
        for (const auto& S : SitesB)
        {
            const double H = Map.height({S.Gx, S.Gz});
            CliffsB.Emplace(FRotator(0.f, S.YawDeg, 0.f), At({S.Gx, S.Gz}, H + S.LiftM), FVector(S.Scale));
        }
        // A continuous bank of fractured granite, with the actual scanned
        // face looking out over the reservoir. Keep the rock near survey
        // scale: a magnified cliff also magnifies every grain and UV seam.
        TArray<FTransform> Ledge, Beds;
        Ledge.Emplace(FRotator(-4.,-9.,11.), At({-134.9,-43.5},Map.water-1.77), FVector(.86,.86,.82));
        CliffsB.Emplace(FRotator(-11.,-7.,8.), At({-128.2,-41.55},Map.water-1.55), FVector(.73,.78,.72));
        CliffsB.Emplace(FRotator(-13.,-32.,-9.), At({-104.9,-46.1},Map.water-1.38), FVector(1.12,1.12,1.09));
        CliffsA.Emplace(FRotator(-12.,-18.,-16.), At({-130.1,-39.9},Map.water-1.67), FVector(.94,.97,.89));
        CliffsA.Emplace(FRotator(-10.,12.,9.), At({-125.1,-42.9},Map.water-1.25), FVector(1.09,1.12,1.03));
        CliffsA.Emplace(FRotator(-16.,19.,-8.), At({-110.6,-44.1},Map.water-1.69), FVector(1.08,1.13,1.07));
        Beds.Emplace(FRotator(-8.,-34.,14.), At({-127.1,-39.2},Map.water-.82), FVector(.88));
        Beds.Emplace(FRotator(-17.,20.,-9.), At({-123.6,-41.8},Map.water-.63), FVector(1.07));
        Beds.Emplace(FRotator(-9.,38.,-13.), At({-107.2,-43.4},Map.water-.96), FVector(.94));
        PlaceScanInstances(TEXT("RefCliff_01"), TEXT("landform"), 0, CliffsA);
        PlaceScanInstances(TEXT("RefCliff_02"), TEXT("landform"), 0, CliffsB);
        PlaceScanInstances(TEXT("NamaqualandCliff02_01"), TEXT("landform"), 0, Ledge);
        PlaceScanInstances(TEXT("RockFace02_01"), TEXT("landform"), 0, Beds);
    }

    // Photoscanned 10k-tri mossy boulders, 101k-tri fallen dead tree trunks & 41k-tri forest stumps along banks & woods.
    {
        TArray<FTransform> MossA, MossB, Trunks, Stumps;
        for (int32 I = 0; I < 85; ++I)
        {
            const double Gx = -172.0 + NextF() * 102.0;
            const double Gz = -40.0 + NextF() * 68.0;
            // Keep spawn clearing & tank road lane completely unobstructed!
            if (FVector2D::Distance(FVector2D(Gx, Gz), FVector2D(Scout.start.x, Scout.start.z)) < 11.5) continue;
            if (Gx > -145.0 && Gx < -108.0 && Gz > -10.0 && Gz < 18.0) continue;
            const double H = Map.height({Gx, Gz});
            if (H < Map.water - 0.15 || H > Map.water + 9.5) continue;
            const float S = 0.85f + NextF() * 0.95f;
            const FRotator Rot(NextF() * 12.f - 6.f, NextF() * 360.f, NextF() * 12.f - 6.f);
            FTransform Xf(Rot, At({Gx, Gz}, H - 0.06), FVector(S));
            if (I % 2 == 0) MossA.Add(Xf);
            else MossB.Add(Xf);
        }
        for (int32 I = 0; I < 28; ++I)
        {
            const double Gx = -168.0 + NextF() * 96.0;
            const double Gz = -34.0 + NextF() * 62.0;
            if (FVector2D::Distance(FVector2D(Gx, Gz), FVector2D(Scout.start.x, Scout.start.z)) < 13.5) continue;
            if (Gx > -144.0 && Gx < -106.0 && Gz > -12.0 && Gz < 18.0) continue;
            const double H = Map.height({Gx, Gz});
            if (H < Map.water + 0.55 || H > Map.water + 12.0) continue;
            const FRotator Rot(NextF() * 8.f - 4.f, NextF() * 360.f, NextF() * 8.f - 4.f);
            if (I % 2 == 0)
                Trunks.Emplace(Rot, At({Gx, Gz}, H - 0.04), FVector(0.85f + NextF() * 0.45f));
            else
                Stumps.Emplace(Rot, At({Gx, Gz}, H - 0.05), FVector(0.90f + NextF() * 0.50f));
        }
        // Rockfall at the foot of the banks, embedded all the way into the
        // bed. Include the exact same placed geometry in the lake mask.
        struct FToe { double X, Z, Width, Height, Yaw; };
        const FToe Talus[] = {
            {-131.8,-39.2, 2.32, .98, 28.}, {-129.7,-37.4,1.67,.53,-11.},
            {-127.2,-37.9, 1.57, .32, 54.}, {-125.6,-38.5,1.60,.72,17.},
            {-124.1,-39.7, 2.82, .94,-31.}, {-123.2,-40.8,2.16,.58, 8.},
            {-122.1,-43.6, 1.93, .27, 42.}, {-110.7,-41.9,1.95,.65,37.},
            {-112.9,-43.1, 2.28, .51, 41.}, {-108.6,-41.6,2.37,.82,-13.},
            {-110.1,-40.7, 2.27, .47,  9.}, {-111.9,-41.5,2.15,.41,31.},
            {-127.9,-36.6, 2.71, .34, 37.}, {-126.1,-37.5,1.96,.28,-22.},
            {-117.4,-29.5, .65, .13, 52.}, {-117.8,-29.3,.29,.06,-23.},
            {-118.9,-28.6, .46, .17, 17.}, {-123.1,-29.2,.77,.21,31.},
            {-122.7,-28.9, .33, .08,-18.}, {-121.7,-29.1,.53,.09,25.}
        };
        // Use every shape from the same moss scan set. Fit an entire
        // boulder into the bed without stretching its tip into a spike.
        const auto* Sample=LoadMesh(TEXT("RefMossRock_01"));
        TArray<FString> Shapes;
        for (const FString& Id : RockMeshIds)
        {
            auto* Rock=LoadMesh(Id);
            if (Sample && Rock && Sample->GetMaterial(0)==Rock->GetMaterial(0) &&
                Rock->GetBoundingBox().GetSize().GetMax()>180.) Shapes.Add(Id);
        }
        if (Shapes.IsEmpty()) Shapes={TEXT("RefMossRock_01"),TEXT("RefMossRock_02")};
        for (int32 N=0; N<Shapes.Num(); ++N)
        {
            const auto* Rock=LoadMesh(Shapes[N]);
            if (!Rock) continue;
            const FBox Box=Rock->GetBoundingBox();
            const FVector Size=Box.GetSize();
            TArray<FTransform> Stones;
            for (int32 I=N; I<UE_ARRAY_COUNT(Talus); I+=Shapes.Num())
            {
                const auto& T=Talus[I];
                const double Bed=GroundContact({T.X,T.Z});
                const double Width=T.Width*100./FMath::Max(Size.X,Size.Y);
                const double H=FMath::Clamp(1.45*T.Height*100./Size.Z,.76*Width,1.22*Width);
                const FRotator Rot(0.,T.Yaw,0.);
                const FVector Scale(Width,Width,H);
                const FVector Foot(Box.GetCenter().X,Box.GetCenter().Y,Box.Min.Z+.18*Size.Z);
                const FVector Pos=At({T.X,T.Z},Bed)-Rot.RotateVector(Scale*Foot);
                Stones.Emplace(Rot,Pos,Scale);
            }
            // These large static rocks also catch shells and falling rubble.
            PlaceScanInstances(*Shapes[N], TEXT("landform"), 32000, Stones);
        }
        UE_LOG(LogTemp,Display,TEXT("RESERVOIR_TALUS shapes=%d rocks=%d"), Shapes.Num(),int32(UE_ARRAY_COUNT(Talus)));
        PlaceScanInstances(TEXT("RefMossRock_01"), TEXT("rock"), 32000, MossA);
        PlaceScanInstances(TEXT("RefMossRock_02"), TEXT("rock"), 32000, MossB);
        PlaceScanInstances(TEXT("RefTrunk_01"), TEXT("prop"), 28000, Trunks);
        PlaceScanInstances(TEXT("RefStump_01"), TEXT("prop"), 24000, Stumps);
    }
}

void FReservoirRun::Light(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    const auto& SunVector = Scene->GetArrayField(TEXT("sun"));
    OriginalSunDir = FVector(-SunVector[2]->AsNumber(), SunVector[0]->AsNumber(), SunVector[1]->AsNumber()).GetSafeNormal();

    SunLight = Part<UDirectionalLightComponent>(*Environment, WorldRoot);
    SunLight->SetAtmosphereSunLight(true);
    SunLight->SetAtmosphereSunLightIndex(0);
    SunLight->DynamicShadowDistanceMovableLight = 24000.f;
    SunLight->DynamicShadowCascades = 4;
    SunLight->CascadeDistributionExponent = 2.55f;
    SunLight->CascadeTransitionFraction = .18f;
    SunLight->ShadowDistanceFadeoutFraction = .12f;
    SunLight->SetCastShadows(true);
    SunLight->bPerPixelAtmosphereTransmittance = true;
    SunLight->bCastCloudShadows = true;
    SunLight->CloudShadowExtent = 5.f;
    SunLight->bEnableLightShaftOcclusion = false;
    SunLight->bEnableLightShaftBloom = false;
    SunLight->RegisterComponent();

    SkyAtmo = Part<USkyAtmosphereComponent>(*Environment, WorldRoot);
    // The reservoir datum is local. Put the atmosphere's spherical ground
    // below the deepest surveyed bed, or it eclipses underwater sunlight.
    SkyAtmo->TransformMode = ESkyAtmosphereTransformMode::PlanetTopAtComponentTransform;
    const double Altitude = Map.water - *std::min_element(Map.heights.begin(), Map.heights.end()) + 1.;
    SkyAtmo->SetRelativeLocation(FVector(0., 0., (Map.water - Altitude) * 100.));
    SkyAtmo->RegisterComponent();

    Clouds = Part<UVolumetricCloudComponent>(*Environment, WorldRoot);
    Clouds->SetLayerBottomAltitude(2.4f);
    Clouds->SetLayerHeight(6.5f);
    Clouds->SetViewSampleCountScale(1.f);
    Clouds->SetShadowViewSampleCountScale(0.50f);
    if (auto* CloudMat = LoadObject<UMaterialInterface>(
            nullptr, TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")))
    {
        Clouds->SetMaterial(CloudMat);
    }
    Clouds->RegisterComponent();

    HeightFog = Part<UExponentialHeightFogComponent>(*Environment, WorldRoot);
    HeightFog->SetRelativeLocation(FVector(0.,0.,Map.water*100.));
    HeightFog->SetVolumetricFog(true);
    HeightFog->RegisterComponent();

    SkyLight = Part<USkyLightComponent>(*Environment, WorldRoot);
    SkyLight->SetRelativeLocation(At(Scout.start, 15.));
    SkyLight->SkyDistanceThreshold = 198000.f;
    SkyLight->bRealTimeCapture = true;
    SkyLight->RegisterComponent();

    const bool bReference = Study.IsValid() && Study->IsReference();
    ApplyWeather(bReference ? 3 : 0);
    ApplyRayTracing(!bReference);
}

FString FReservoirRun::WeatherLabel() const
{
    switch (WeatherIndex)
    {
        case 0: return TEXT("山谷斜阳");
        case 1: return TEXT("晴朗午后");
        case 2: return TEXT("湖畔晨雾");
        default: return TEXT("原版对照天气");
    }
}

void FReservoirRun::ApplyRayTracing(bool bEnableHWRT)
{
    auto* Geometry = IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.Enable"));
    auto* Lumen = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.HardwareRayTracing"));
    const bool bSupported = IsRayTracingAllowed() && CanUseRayTracingShaders(GMaxRHIShaderPlatform)
                         && GRHISupportsRayTracingDispatchIndirect && Geometry && Lumen;
    const int32 Enable = bEnableHWRT && bSupported ? 1 : 0;
    // Rebuilding RT acceleration structures on every scene load wastes memory in software mode.
    if (Geometry && Geometry->GetInt() != Enable) Geometry->Set(Enable, ECVF_SetByCode);
    if (Lumen && Lumen->GetInt() != Enable) Lumen->Set(Enable, ECVF_SetByCode);
    bHardwareRayTracing = Enable && Geometry->GetInt() && Lumen->GetInt();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_HWRT supported=%d requested=%d enabled=%d"),
        int32(bSupported), int32(bEnableHWRT), int32(bHardwareRayTracing));
}

// Mips contain the first and second moments of the simulated slopes. UE
// must sample all levels, including those entirely inside a distant pixel.
static UTexture2D* WaveTexture(int32 Size)
{
    auto* Image = UTexture2D::CreateTransient(Size, Size, PF_FloatRGBA);
    if (!Image) return nullptr;
    for (int32 Width = Size/2; Width > 0; Width /= 2)
    {
        auto* Mip = new FTexture2DMipMap(Width, Width, 1);
        Image->GetPlatformData()->Mips.Add(Mip);
        Mip->BulkData.Lock(LOCK_READ_WRITE);
        const int32 Bytes = Width * Width * sizeof(FFloat16Color);
        FMemory::Memzero(Mip->BulkData.Realloc(Bytes), Bytes);
        Mip->BulkData.Unlock();
    }
    Image->NeverStream = true;
    Image->SRGB = false;
    // Near the horizon a pixel covers a long, narrow strip of water.
    // Isotropic trilinear filtering erased waves across the short axis.
    Image->LODGroup = TEXTUREGROUP_Project01;
    Image->Filter = TF_Default;
    Image->AddressX = Image->AddressY = TA_Wrap;
    Image->UpdateResource();
    return Image;
}

static void UploadWaves(UTexture2D* Texture, const ridge::WindSea& Band)
{
    auto Pixels = MakeShared<TArray<FFloat16Color>>();
    Pixels->SetNumUninitialized(Band.pixels().size());
    auto* Dst = Pixels->GetData();
    for (const auto& S : Band.pixels())
        *Dst++ = FFloat16Color(FLinearColor(S.height, S.dx, S.dy, S.slope2));

    // The render thread owns the array until the last mip has been copied.
    auto* Resource = Texture->GetResource();
    const int32 Size = Band.size();
    ENQUEUE_RENDER_COMMAND(ReservoirWindSea)(
        [Resource, Pixels, Size](FRHICommandListImmediate& Cmd)
        {
            const FFloat16Color* Src = Pixels->GetData();
            for (int32 Mip = 0, Width = Size; Width > 0; ++Mip, Width /= 2)
            {
                const FUpdateTextureRegion2D Rect(0, 0, 0, 0, Width, Width);
                Cmd.UpdateTexture2D(Resource->TextureRHI, Mip, Rect, Width * sizeof(FFloat16Color),
                                    reinterpret_cast<const uint8*>(Src));
                Src += Width * Width;
            }
        });
}

bool FReservoirRun::InitWater(UStaticMeshComponent& Sheet)
{
    auto* Material = Sheet.CreateDynamicMaterialInstance(0);
    if (!Material) return false;
    const FBox Bounds = Sheet.Bounds.GetBox();
    const FVector Direction = Wind->GetForwardVector();
    // Use the cooked LOD0 geometry, including instances placed by DressWorld.
    // A coarse collision box would fill gaps between individual boulders.
    std::vector<ridge::Lake::BedTriangle> Rocks;
    TArray<ridge::Vec3f> Points;
    int32 Instances = 0;
    TInlineComponentArray<UStaticMeshComponent*> Components(Environment);
    for (const UStaticMeshComponent* Object : Components)
    {
        if (!Object->ComponentHasTag(TEXT("LakeBed"))) continue;
        const UStaticMesh* Mesh = Object->GetStaticMesh();
        if (!Mesh || !Mesh->bAllowCPUAccess || !Mesh->GetRenderData() ||
            Mesh->GetRenderData()->LODResources.IsEmpty()) return false;
        const auto& Lod = Mesh->GetRenderData()->LODResources[0];
        const auto& Positions = Lod.VertexBuffers.PositionVertexBuffer;
        const auto Indices = Lod.IndexBuffer.GetArrayView();
        if (Indices.Num() < 3 || !Positions.GetNumVertices()) return false;
        const auto* Group = Cast<UInstancedStaticMeshComponent>(Object);
        const int32 Count = Group ? Group->GetInstanceCount() : 1;
        for (int32 I=0; I<Count; ++I)
        {
            FTransform Pose = Object->GetComponentTransform();
            if (Group && !Group->GetInstanceTransform(I, Pose, true)) return false;
            const FBox Box = Mesh->GetBoundingBox().TransformBy(Pose);
            if (!Bounds.IntersectXY(Box) || Box.Min.Z > (Map.water + ridge::Lake::maxHeight)*100. ||
                Box.Max.Z < (Map.water - 3.)*100. || Box.GetSize().GetMax() < ridge::Lake::spacing*100.) continue;
            Points.SetNumUninitialized(Positions.GetNumVertices());
            for (int32 V=0; V<Points.Num(); ++V)
            {
                const FVector P = Pose.TransformPosition(FVector(Positions.VertexPosition(V)))*.01;
                Points[V] = {float(P.X), float(P.Y), float(P.Z - Map.water)};
            }
            for (int32 T=0; T<Indices.Num(); T+=3)
                Rocks.push_back({Points[Indices[T]], Points[Indices[T+1]], Points[Indices[T+2]]});
            ++Instances;
        }
    }
    int32 SurveyPoints = 0;
    const int Blocked = Water.build(Map, Bounds.Min.X*.01, Bounds.Min.Y*.01,
        Bounds.Max.X*.01, Bounds.Max.Y*.01, Direction.X, Direction.Y, Rocks,
        [this,&SurveyPoints](float X, float Y) {
            ++SurveyPoints;
            return float(Map.water - GroundContact({Y,-X}));
        });
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_BANK contacts=%d"), SurveyPoints);
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_ROCKS instances=%d triangles=%lld blocked=%d"),
           Instances, int64(Rocks.size()), Blocked);
    SurfaceField = UTexture2D::CreateTransient(Water.width, Water.height, PF_FloatRGBA);
    PreviousHeight = UTexture2D::CreateTransient(Water.width, Water.height, PF_G16R16F);
    Chop = WaveTexture(Water.chop.size());
    PreviousChop = WaveTexture(Water.chop.size());
    Ripples = WaveTexture(Water.ripple.size());
    if (!SurfaceField || !PreviousHeight || !Chop || !PreviousChop || !Ripples) return false;
    LakeMaterial = Material;
    for (auto* Texture : { SurfaceField, PreviousHeight })
    {
        Texture->NeverStream = true;
        Texture->SRGB = false;
        Texture->Filter = TF_Bilinear;
        Texture->AddressX = Texture->AddressY = TA_Clamp;
        Texture->UpdateResource();
    }
    Material->SetTextureParameterValue(TEXT("SurfaceField"), SurfaceField);
    Material->SetTextureParameterValue(TEXT("PreviousHeight"), PreviousHeight);
    Material->SetTextureParameterValue(TEXT("Chop"), Chop);
    Material->SetTextureParameterValue(TEXT("PreviousChop"), PreviousChop);
    Material->SetTextureParameterValue(TEXT("RippleField"), Ripples);
    Material->SetVectorParameterValue(TEXT("WindUV"), FLinearColor(
        1.f/Water.chop.period(), 1.f/Water.ripple.period(), .5f/Water.chop.size(), .5f/Water.ripple.size()));
    const float dx = 1.f / (Water.width * ridge::Lake::spacing);
    const float dy = 1.f / (Water.height * ridge::Lake::spacing);
    // Bilinear sampling at the same cell centres as the rigid body probes.
    SurfaceUV = FLinearColor(.5f / Water.width - Water.x0 * dx, .5f / Water.height - Water.y0 * dy, dx, dy);
    Material->SetVectorParameterValue(TEXT("SurfaceUV"), SurfaceUV);
    Material->SetScalarParameterValue(TEXT("SurfaceStep"), ridge::Lake::spacing);
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_LAKE width=%d height=%d dx=%.3f origin=%.2f,%.2f"),
           Water.width, Water.height, ridge::Lake::spacing, Water.x0, Water.y0);
    return true;
}

void FReservoirRun::BindWater(UMeshComponent& Mesh)
{
    // Share the parameter binding across all copies of each scanned surface.
    for (int32 I = 0; I < Mesh.GetNumMaterials(); ++I)
    {
        auto* Parent = Mesh.GetMaterial(I);
        UTexture* Default = nullptr;
        if (!Parent || Parent->IsA<UMaterialInstanceDynamic>() ||
            !Parent->GetTextureParameterValue(FMaterialParameterInfo(TEXT("SurfaceField")), Default)) continue;
        auto& Mat = ShoreMaterials.FindOrAdd(Parent);
        if (!Mat.IsValid())
        {
            Mat.Reset(UMaterialInstanceDynamic::Create(Parent, Environment));
            Mat->SetTextureParameterValue(TEXT("SurfaceField"), SurfaceField);
            Mat->SetVectorParameterValue(TEXT("SurfaceUV"), SurfaceUV);
            Mat->SetScalarParameterValue(TEXT("WaterLevel"), Map.water);
        }
        Mesh.SetMaterial(I, Mat.Get());
    }
}

float FReservoirRun::DischargeSpacing() const
{
    return FVector::DistSquared(Camera.GetComponentLocation(),Stream->GetComponentLocation())<
        3800.*3800. ? .027f : .054f;
}

void FReservoirRun::PrepareDischarge(double Dt)
{
    if (!NextDischarge) return;
    auto& Work=*NextDischarge;
    Work.Count=Water.steps(Dt);
    if (!Work.Count) return;
    Work.Spacing=DischargeSpacing();
    if (int(Work.States.size())<Work.Count) Work.States.resize(Work.Count);
    Work.States.front()=Water.spillway;
    // No controller, UObject, terrain callback or live fluid state is
    // captured. A level can close while this last batch finishes.
    SolveDischarge=UE::Tasks::Launch(UE_SOURCE_LOCATION,[Job=NextDischarge]
    {
        for (int I=0; I<Job->Count; ++I)
        {
            if (I) Job->States[I]=Job->States[I-1];
            Job->States[I].advance();
        }
        Job->Surface.build(Job->States[Job->Count-1],Job->Spacing);
    });
}

void FReservoirRun::DrawDischarge(double Dt, int Steps)
{
    // Between 48 Hz solves the visible surface moves ballistically. Supply
    // the offset for this frame and the last one even on zero-step frames.
    const double Lead=Water.secondsSinceStep();
    GateMaterial->SetVectorParameterValue(TEXT("FlightTime"), FLinearColor(
        Lead,Lead-FMath::Clamp(Dt,0.,.125),0.f));
    const float Spacing=DischargeSpacing();
    if (!Steps && LiquidSpacing==Spacing) return;
    auto& Work=*NextDischarge;
    // A late frame, camera cut or reset can invalidate the mesh prediction.
    // Reconstruct from the committed pool only, maintaining its grid storage.
    if (!Steps || Steps!=Work.Count || Spacing!=Work.Spacing)
        Work.Surface.build(Water.spillway,Spacing);
    Liquid.vertices.swap(Work.Surface.vertices);
    Liquid.triangles.swap(Work.Surface.triangles);
    LiquidSpacing=Spacing;
    // A fixed conservative bounding box contains every possible crest.
    // Topology changes whenever a ligament separates or rejoins.
    auto& Section=*Stream->GetProcMeshSection(0);
    Section.ProcVertexBuffer.SetNum(int32(Liquid.vertices.size()),EAllowShrinking::No);
    Section.ProcIndexBuffer.Reset(int32(Liquid.triangles.size()));
    Section.ProcIndexBuffer.Append(Liquid.triangles.data(),int32(Liquid.triangles.size()));
    for (int32 I=0;I<Section.ProcVertexBuffer.Num();++I)
    {
        const auto& P=Liquid.vertices[I];
        auto& V=Section.ProcVertexBuffer[I];
        V.Position=Reservoir::Vector(P.position)*100.;
        V.Normal=Reservoir::Vector(P.normal).GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector);
        const FVector T=FMath::Abs(V.Normal.Z)<.95 ? FVector::UpVector : FVector::ForwardVector;
        V.Tangent=FProcMeshTangent((T^V.Normal).GetSafeNormal(),false);
        V.Color=FColor(uint8(FMath::Clamp(P.air,0.f,1.f)*255.f+.5f),uint8(P.breakup*255.f+.5f),0);
        // Trace both horizontal coordinates back to release. An averaged
        // lane number collapses to a constant around a folded ligament.
        const auto Lip=P.position-P.velocity*P.flight;
        V.UV0=FVector2D(Lip.y,Lip.x-Water.spillway.reach());
        V.UV1=FVector2D(P.flight,100.*P.thickness);
        // Mesh indices have no frame-to-frame identity. Reproject with
        // the water's velocity instead of the index of a previous vertex.
        V.UV2=FVector2D(P.velocity.x,P.velocity.y);
        V.UV3=FVector2D(P.velocity.z,P.flight);
    }
    Stream->MarkRenderStateDirty();
}

void FReservoirRun::StepWater(double Dt)
{
    const double Time = Owner.GetWorld()->GetTimeSeconds();
    // The previous height is required by UE's velocity pass. Without it the
    // temporal reconstruction reprojects wave crests as a stationary plane.
    auto Previous = MakeShared<TArray<FFloat16>>();
    Previous->SetNumUninitialized(2 * Water.width * Water.height);
    FFloat16* Last = Previous->GetData();
    for (const auto& P : Water.surface)
    {
        *Last++ = FFloat16(P.elevation);
        *Last++ = FFloat16(P.exposure);
    }
    const int Steps=Water.steps(Dt);
    std::span<ridge::Spillway> Prepared;
    if (NextDischarge && NextDischarge->Count)
    {
        SolveDischarge.Wait();
        Prepared=std::span(NextDischarge->States).first(NextDischarge->Count);
    }
    Water.advance(Time, Dt, Wind->Speed, Prepared);
    Arsenal.ApplyWaterForces(*this, Dt);
    // Rendering may consume this update several ticks later. Keep both buffers
    // alive until the RHI is finished, including during a level reset.
    if (!SurfaceField->GetResource() || !PreviousHeight->GetResource() || !Chop->GetResource() ||
        !PreviousChop->GetResource() || !Ripples->GetResource())
    {
        LiquidSpacing=0;
        return;
    }
    if (GateMaterial && Outflow->GetResource() && PreviousOutflow->GetResource())
    {
        using Gate = ridge::Spillway;
        Swap(Outflow, PreviousOutflow);
        auto Sheet = MakeShared<TArray<FFloat16Color>>();
        constexpr int N=Gate::poolSize;
        Sheet->SetNumUninitialized(N*N);
        auto* Dst = Sheet->GetData();
        DrawDischarge(Dt,Steps);
        const auto& Pool=Water.spillway.pool();
        const auto& Foam=Water.spillway.surfaceFoam();
        for (int J=0; J<N; ++J) for (int I=0; I<N; ++I)
        {
            const int Index=J*N+I;
            const float Dx=I>0 && I<N-1 ? (Pool[Index+1]-Pool[Index-1])/(2.f*Gate::cell) : 0.f;
            const float Dy=J>0 && J<N-1 ? (Pool[Index+N]-Pool[Index-N])/(2.f*Gate::cell) : 0.f;
            *Dst++=FFloat16Color(FLinearColor(Pool[Index],Dx,Dy,Foam[Index]));
        }
        auto Rect = MakeShared<FUpdateTextureRegion2D>(0, 0, 0, 0, N, N);
        Outflow->UpdateTextureRegions(0, 1, &Rect.Get(), N * sizeof(FFloat16Color),
            sizeof(FFloat16Color), reinterpret_cast<uint8*>(Sheet->GetData()),
            [Sheet, Rect](uint8*, const FUpdateTextureRegion2D*) {});
        LakeMaterial->SetTextureParameterValue(TEXT("PoolField"),Outflow);
        LakeMaterial->SetTextureParameterValue(TEXT("PreviousPool"),PreviousOutflow);
    }
    Swap(Chop, PreviousChop);
    UploadWaves(Chop, Water.chop);
    UploadWaves(Ripples, Water.ripple);
    LakeMaterial->SetTextureParameterValue(TEXT("Chop"), Chop);
    LakeMaterial->SetTextureParameterValue(TEXT("PreviousChop"), PreviousChop);
    auto Pixels = MakeShared<TArray<FFloat16Color>>();
    Pixels->SetNumUninitialized(Water.width * Water.height);
    FFloat16Color* Out = Pixels->GetData();
    for (const ridge::Lake::Sample& P : Water.surface)
        *Out++ = FFloat16Color(FLinearColor(P.elevation, P.exposure, P.recentHigh, P.foam));
    auto Region = MakeShared<FUpdateTextureRegion2D>(0, 0, 0, 0, Water.width, Water.height);
    PreviousHeight->UpdateTextureRegions(0, 1, &Region.Get(), Water.width * 2 * sizeof(FFloat16),
        2 * sizeof(FFloat16), reinterpret_cast<uint8*>(Previous->GetData()),
        [Previous, Region](uint8*, const FUpdateTextureRegion2D*) {});
    SurfaceField->UpdateTextureRegions(0, 1, &Region.Get(), Water.width * sizeof(FFloat16Color),
        sizeof(FFloat16Color), reinterpret_cast<uint8*>(Pixels->GetData()),
        [Pixels, Region](uint8*, const FUpdateTextureRegion2D*) {});
}

bool FReservoirRun::WaterIntersection(const FVector& Start, const FVector& End, FVector& OutHit) const
{
    double Fraction;
    if (!Water.intersect(Start.X*.01, Start.Y*.01, Start.Z*.01 - Map.water,
                         End.X*.01, End.Y*.01, End.Z*.01 - Map.water, Fraction)) return false;
    OutHit = FMath::Lerp(Start, End, Fraction);
    return true;
}

void FReservoirRun::Ripple(const FVector& Surface, float Strength)
{
    Water.disturb(.01*Surface.X, .01*Surface.Y, .40f + .48f*Strength, 1.7f*Strength);
}

void FReservoirRun::ApplyWeather(int32 Index)
{
    WeatherIndex = Study.IsValid() && Study->IsReference() ? 3 : ((Index % 3) + 3) % 3;
    const bool bPhysical = WeatherIndex != 3;
    constexpr float Speed[] = {4.3f, 5.65f, 1.7f, 3.8f};
    Wind->SetSpeed(Speed[WeatherIndex]);
    const FVector Dir = Wind->GetForwardVector();
    WindVelocity = Dir * Wind->Speed;
    // Our scanned and procedural meshes do not use the SpeedTree vertex factory.
    for (UStaticMeshComponent* Mesh : WindAffected)
        Mesh->SetCustomPrimitiveDataVector3(0, FVector(Dir.X, Dir.Y, Wind->Speed));
    if (SkyDome) SkyDome->SetVisibility(!bPhysical, true);
    if (SkyAtmo) SkyAtmo->SetVisibility(bPhysical, true);
    if (Clouds) Clouds->SetVisibility(bPhysical, true);

    auto& P = Camera.PostProcessSettings;
    P.bOverride_AutoExposureMinBrightness = P.bOverride_AutoExposureMaxBrightness = true;
    P.bOverride_AutoExposureBias = true;
    P.bOverride_BloomIntensity = true;
    P.bOverride_VignetteIntensity = true;
    P.bOverride_LumenFrontLayerTranslucencyReflections = true;
    P.LumenFrontLayerTranslucencyReflections = bPhysical;
    P.bOverride_ColorSaturation = true;
    P.bOverride_ColorContrast = true;
    P.bOverride_MotionBlurAmount = true;
    P.MotionBlurAmount = 0.f;

    SkyLight->SetRealTimeCapture(bPhysical);
    SkyLight->bLowerHemisphereIsBlack = bPhysical;
    SunLight->bPerPixelAtmosphereTransmittance = bPhysical;
    SunLight->SetUseTemperature(bPhysical);
    SunLight->bCastCloudShadows = bPhysical;
    SunLight->SetEnableLightShaftOcclusion(false);
    SunLight->bEnableLightShaftBloom = false;
    P.bOverride_LocalExposureHighlightContrastScale = bPhysical;
    P.bOverride_LocalExposureShadowContrastScale = bPhysical;
    P.bOverride_AutoExposureLowPercent = P.bOverride_AutoExposureHighPercent = bPhysical;
    if (bPhysical)
    {
        // Keep the source's light directions. The sun above the atmosphere
        // is the same emitter at every hour. Apply air transmittance once.
        const FVector Directions[] = {{.72, -.66, .225}, {.36, -.77, .53}, {.68, .71, .18}};
        SunLight->SetRelativeRotation((-Directions[WeatherIndex]).Rotation());
        SunLight->SetIntensity(110000.f);
        SunLight->SetLightColor(FLinearColor::White, false);
        SunLight->SetTemperature(5778.f);
        SunLight->LightSourceAngle = .5357f;
        SunLight->SetVolumetricScatteringIntensity(1.f);
        SkyLight->SetIntensity(1.f);
        SkyAtmo->SetRayleighScatteringScale(.0331f);
        SkyAtmo->SetMieAnisotropy(.75f);
        const float Aerosol[] = {.006f, .0038f, .010f};
        SkyAtmo->SetMieScatteringScale(Aerosol[WeatherIndex]);

        const float Density[] = {.0055f, .0025f, .021f};
        HeightFog->SetFogDensity(Density[WeatherIndex]);
        HeightFog->SetFogHeightFalloff(WeatherIndex == 2 ? .19f : .12f);
        HeightFog->FogInscatteringLuminance = FLinearColor::Black;
        HeightFog->SetFogMaxOpacity(.80f);
        HeightFog->SetStartDistance(0.f);
        HeightFog->SetFogCutoffDistance(0.f);
        HeightFog->SetVolumetricFog(true);
        HeightFog->SetVolumetricFogDistance(32000.f);
        HeightFog->SetVolumetricFogScatteringDistribution(.58f);
        HeightFog->SetVolumetricFogExtinctionScale(1.f);
        HeightFog->MarkRenderStateDirty();

        // Meter the actual field of view. Use the same camera response for
        // shade and sun, without painting a fill or boosting material colour.
        P.AutoExposureMinBrightness = 7.5f;
        P.AutoExposureMaxBrightness = 16.5f;
        P.AutoExposureLowPercent = 30.f;
        P.AutoExposureHighPercent = 96.f;
        P.AutoExposureBias = 0.f;
        P.LocalExposureHighlightContrastScale = .70f;
        P.LocalExposureShadowContrastScale = .70f;
        P.BloomIntensity = .23f;
        P.VignetteIntensity = .08f;
        P.ColorSaturation = FVector4(1., 1., 1., 1.);
        P.ColorContrast = FVector4(1., 1., 1., 1.);
    }
    else
    {
        // Original Godot baseline lighting for direct A/B comparison and benchmarks.
        SunLight->SetRelativeRotation((-OriginalSunDir).Rotation());
        SunLight->SetIntensity(72000.f);
        SunLight->SetLightColor(FLinearColor(1.f, .883f, .734f), true);
        SunLight->LightSourceAngle = .61f;
        SunLight->SetVolumetricScatteringIntensity(.66f);

        HeightFog->SetFogDensity(.013f);
        HeightFog->SetFogHeightFalloff(.097f);
        HeightFog->FogInscatteringLuminance = FLinearColor(4450.f, 5610.f, 7020.f);
        HeightFog->SetFogMaxOpacity(.86f);
        HeightFog->SetStartDistance(1040.f);
        HeightFog->SetFogCutoffDistance(205000.f);
        HeightFog->SetVolumetricFog(true);
        HeightFog->SetVolumetricFogDistance(17400.f);
        HeightFog->SetVolumetricFogScatteringDistribution(.48f);
        HeightFog->SetVolumetricFogExtinctionScale(.82f);
        HeightFog->MarkRenderStateDirty();

        SkyLight->SetIntensity(.92f);

        P.AutoExposureMinBrightness = 13.56f;
        P.AutoExposureMaxBrightness = 14.26f;
        P.AutoExposureBias = 0.f;
        P.BloomIntensity = .225f;
        P.VignetteIntensity = .215f;
        P.ColorSaturation = FVector4(1.015, .998, .994, .982);
        P.ColorContrast = FVector4(1.0, 1.0, 1.0, 1.0);
    }
    SunLight->MarkRenderStateDirty();
    SkyLight->MarkRenderStateDirty();
    if (!bPhysical) SkyLight->RecaptureSky();
    const FRotator Sun = (-SunLight->GetForwardVector()).Rotation();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SUN weather=%d elevation=%.2f azimuth=%.2f"),
           WeatherIndex, Sun.Pitch, FRotator::ClampAxis(Sun.Yaw));
}

void FReservoirRun::Reset()
{
    const bool bReference = Study.IsValid() && Study->IsReference();
    Motion.reset(Map, Scout);
    if (Terrain && !bReference)
    {
        Motion.wheelHeight = [this](ridge::Point Site) { return GroundContact(Site); };
        Motion.contact = [this](ridge::Point Site,double Yaw) {
            const FQuat Tilt = FRotationMatrix::MakeFromZX(
                FVector(Motion.slopeBack,-Motion.slopeSide,1.).GetSafeNormal(),FVector::ForwardVector).ToQuat();
            const FQuat Rot = Reservoir::View(Yaw,0.).Quaternion()*Tilt;
            const FVector Mid = Reservoir::At(Site,Motion.floor)+Rot.RotateVector(FVector(0.,0.,87.));
            return Arsenal.Contact(*this,Mid,Rot);
        };
    }
    if (!bReference && Map.clear(Scout.start, Scout.viewYaw, true))
    {
        // In interactive play, align hull and camera straight down the road just like Godot spawn,
        // so pressing W immediately drives forward instead of spinning 47 degrees in place.
        Motion.yaw = Scout.viewYaw;
        Motion.turret = Motion.view = Scout.viewYaw;
    }
    else
    {
        Motion.turret = InitialTurret;
    }
    PitchGun = InitialGun;
    TankBoom = Scene->GetObjectField(TEXT("scout"))->GetNumberField(TEXT("boom"));
    FootBoom = 3.35;
    Zoom = HintTime = 0.;
    ResetLookInput();
    Shoulder = ShoulderTarget = 1.;
    bRearGlance = false;
    bCut = true;
    if (NextDischarge)
    {
        if (SolveDischarge.IsValid()) SolveDischarge.Wait();
        NextDischarge->Count=0;
        LiquidSpacing=0;
    }
    Water.reset();
    Arsenal.ResetAll(*this);
    PlaceTank();
    Hunter.Pose(Motion, Map, 0.);
    Chase(0.);
}

void FReservoirRun::PlaceTank()
{
    using namespace Reservoir;
    const FQuat Tilt = FRotationMatrix::MakeFromZX(
        FVector(Motion.slopeBack, -Motion.slopeSide, 1.).GetSafeNormal(), FVector::ForwardVector).ToQuat();
    const FQuat Heading = View(Motion.yaw,0.).Quaternion();
    Hull->SetWorldLocationAndRotation(At(Motion.hull, Motion.floor), Heading*Tilt);
    Turret->SetRelativeRotation(View(Motion.turret-Motion.yaw,0.));
    Gun->SetRelativeLocation(GunRestPos - FVector(Arsenal.Recoil, 0., 0.));
    Gun->SetRelativeRotation(View(0.,PitchGun));

    Swap(Links, PreviousLinks);
    Swap(Hubs, PreviousHubs);
    Links.SetNum(2 * Scout.shoes);
    Hubs.SetNum(2 * Scout.axles);
    for (int32 Side = 0; Side < 2; ++Side)
    {
        for (int32 I = 0; I < Scout.shoes; ++I)
        {
            const auto P = Motion.shoe(Side, I);
            Links[Side*Scout.shoes+I] = FTransform(View(0.,P.pitch), At({P.x,P.z},P.y));
        }
        for (int32 I = 0; I < Scout.axles; ++I)
        {
            const auto P = Motion.wheel(Side, I);
            const FQuat Roll = View(0.,P.pitch).Quaternion();
            const FQuat Outward = FRotator(0., Side == 0 ? 180. : 0., 0.).Quaternion();
            Hubs[Side*Scout.axles+I] = FTransform(Roll*Outward, At({P.x,P.z},P.y));
        }
    }
    SetTrack(*Treads, Links, bCut ? Links : PreviousLinks);
    SetTrack(*Wheels, Hubs, bCut ? Hubs : PreviousHubs);
}
