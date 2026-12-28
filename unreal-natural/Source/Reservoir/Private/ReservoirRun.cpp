#include "ReservoirRun.h"

#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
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
#include "Math/RotationMatrix.h"
#include "RenderUtils.h"
#include "Rendering/NaniteResources.h"
#include "Rendering/NaniteStreamingManager.h"
#include "RenderingThread.h"
#include "RHI.h"
#include "ReservoirStudy.h"
#include "StaticMeshResources.h"
#include "UnrealClient.h"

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
    if (bInteractive && (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("glazing") || Role == TEXT("landform") || Role == TEXT("mountain")))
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
    const bool bGroundCover = Role == TEXT("grass") || Role == TEXT("rush") || Role == TEXT("clutter");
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

static void SetTrack(UInstancedStaticMeshComponent& Component, const TArray<FTransform>& Matrices)
{
    if (Component.GetInstanceCount() == 0)
    {
        Component.AddInstances(Matrices, false, false, false);
    }
    else
    {
        Component.BatchUpdateInstancesTransforms(0, Matrices, false, true, false);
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
    Turret = PivotNode(Owner, Hull, Vector(Socket.p.cm()));
    GunRestPos = Vector(Mantlet.p.cm());
    Gun = PivotNode(Owner, Turret, GunRestPos);
    Links.SetNum(2 * Scout.shoes);
    Hubs.SetNum(2 * Scout.axles);

    const bool bReference = Study.IsValid() && Study->IsReference();
    if (!Populate(WorldRoot) || !Hunter.Load(Owner, Scene->GetObjectField(TEXT("hunter")))) return false;
    if (!bReference) DressWorld(WorldRoot);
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
                const FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset));
                Object->SetRelativeTransform(Pose);
                Object->RegisterComponent();
                if (Role == TEXT("sky")) SkyDome = Object;
                if (Role == TEXT("terrain")) Terrain = Object;
                if (Role == TEXT("mountain")) Horizon = Object;
                if (Role == TEXT("lake") && !InitWater(*Object)) return false;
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
                if (Role == TEXT("tree") && Mesh->GetStaticMaterials().Num() > 1 &&
                    Mesh->GetMaterial(1) && Mesh->GetMaterial(1)->GetName().StartsWith(TEXT("MI_Needles_")))
                    PineMeshIds.AddUnique(Name);
                auto* Group = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
                Configure(Group, Mesh, Role, !bReference && Role == TEXT("landform"));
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
                Rows.Reserve(Count);
                for (int32 I = 0; I < Count; ++I)
                {
                    FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset + I*sizeof(ridge::Matrix)));
                    if (!bReference && Terrain && (Role == TEXT("grass") || Role == TEXT("fern")))
                    {
                        FVector Root = Pose.GetLocation();
                        if (FMath::Abs(Root.X) < 5700. && Root.Y > -20300. && Root.Y < -3000.)
                        {
                            const ridge::Point Site{Root.Y*.01, -Root.X*.01};
                            Root.Z += 100.*(GroundContact(Site) - Map.height(Site));
                            Pose.SetLocation(Root);
                        }
                    }
                    Rows.Add(Pose);
                    if (Role == TEXT("prop") && BuildingBases.Num() < 260) BuildingBases.Add(Pose.GetLocation());
                }
                Group->AddInstances(Rows, false, false, false);
                Group->RegisterComponent();
                if (Group->GetInstanceCount() != Count) return false;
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
    if (Chute)
    {
        using Gate = ridge::Spillway;
        const FVector Lip = Chute->GetComponentLocation()*.01;
        Water.setSpillway(Lip.X, Lip.Y, Discharge->GetNumberField(TEXT("span")),
            Discharge->GetNumberField(TEXT("drop")), Discharge->GetNumberField(TEXT("speed")),
            Discharge->GetNumberField(TEXT("depth")));
        if (Water.spillway.field().empty()) return false;
        GateMaterial = Chute->CreateDynamicMaterialInstance(0);
        Outflow = UTexture2D::CreateTransient(Gate::lanes, Gate::rows, PF_FloatRGBA);
        PreviousOutflow = UTexture2D::CreateTransient(Gate::lanes, Gate::rows, PF_FloatRGBA);
        if (!GateMaterial || !Outflow || !PreviousOutflow) return false;
        for (auto* Texture : { Outflow, PreviousOutflow })
        {
            Texture->NeverStream = true;
            Texture->SRGB = false;
            Texture->Filter = TF_Bilinear;
            Texture->AddressX = Texture->AddressY = TA_Clamp;
            Texture->UpdateResource();
        }
        GateMaterial->SetTextureParameterValue(TEXT("SurfaceField"), Outflow);
        GateMaterial->SetTextureParameterValue(TEXT("PreviousHeight"), PreviousOutflow);
        GateMaterial->SetVectorParameterValue(TEXT("SurfaceUV"), FLinearColor(
            .5f/Gate::lanes, .5f/Gate::rows, (Gate::lanes-1.f)/Gate::lanes, float(Gate::hz)/Gate::rows));
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_GATE flow_m3s=%.4f lanes=%d hz=%d"),
               Water.spillway.discharge(), Gate::lanes, Gate::hz);
    }
    return SurfaceField && Wheels && Treads && size_t(Placed)*sizeof(ridge::Matrix) == Data.size;
}

double FReservoirRun::GroundContact(ridge::Point Site) const
{
    const double Survey = Map.height(Site);
    FHitResult Contact;
    const FVector Pt = Reservoir::At(Site, Survey);
    const FVector Range(0., 0., 45.);
    return Terrain && Terrain->LineTraceComponent(Contact, Pt+Range, Pt-Range,
        FCollisionQueryParams(SCENE_QUERY_STAT(GroundProfile), true)) ? Contact.ImpactPoint.Z*.01 : Survey;
}

void FReservoirRun::DressWorld(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    // Place a mix of loose gravel and submerged shingle. The exported scan
    // origins vary, so use the actual bounds for diameter and burial depth.
    FRandomStream Gravel(0x3C71A905);
    for (int32 K = 0; K < 3 && K < RockMeshIds.Num(); ++K)
    {
        UStaticMesh* Mesh = LoadMesh(RockMeshIds[RockMeshIds.Num() - 1 - K]);
        if (!Mesh) continue;
        const FBox Bounds = Mesh->GetBoundingBox();
        const FVector Size = Bounds.GetSize();
        const double Diameter = FMath::Max(Size.X, Size.Y);
        if (Diameter < 1.) continue;
        TArray<FTransform> Stones;
        for (int32 Patch = 0; Patch < 720; ++Patch)
        {
            const ridge::Point Center{Gravel.FRandRange(-192.f, -42.f), Gravel.FRandRange(-44.f, 34.f)};
            const double Level = Map.height(Center) - Map.water;
            if (Level < -1.6) continue;
            const bool bShoal = Level < 1.0;
            const int32 Count = bShoal ? Gravel.RandRange(8, 22) : Gravel.RandRange(1, 5);
            for (int32 I = 0; I < Count; ++I)
            {
                const double Spread = Gravel.FRandRange(.12f, 2.2f);
                const ridge::Point Site = Center + ridge::forward(Gravel.FRand() * UE_TWO_PI) * Spread;
                const double H = GroundContact(Site);
                if (H < Map.water - 1.5) continue;
                const double Width = 3.5 + FMath::Square(Gravel.FRand()) * (bShoal ? 26. : 10.);
                const double Scale = Width / Diameter;
                const double HeightScale = Scale * Gravel.FRandRange(.65f, 1.1f);
                const double Sink = (Bounds.Min.Z + Size.Z * .26) * HeightScale;
                const FRotator Rot(Gravel.FRandRange(-10.f, 10.f), Gravel.FRand() * 360.f, Gravel.FRandRange(-10.f, 10.f));
                Stones.Emplace(Rot, At(Site, H - Sink * .01), FVector(Scale, Scale, HeightScale));
            }
        }
        if (Stones.IsEmpty()) continue;
        auto* Scree = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
        Configure(Scree, Mesh, TEXT("clutter"));
        Scree->SetCullDistances(4300, 5700);
        Scree->AddInstances(Stones, false, false, false);
        Scree->RegisterComponent();
    }

    uint32 Rng = 0x3C71A905u;
    auto NextF = [&]() {
        Rng = Rng * 1664525u + 1013904223u;
        return float((Rng >> 8) & 0xFFFFFF) / 16777216.f;
    };
    // Extend the existing tree line across the high banks and distant hills.
    const int32 NumPineSpecies = PineMeshIds.Num();
    if (NumPineSpecies > 0)
    {
        TArray<TArray<FTransform>> DistantPines;
        DistantPines.SetNum(NumPineSpecies);
        for (int32 S = 0; S < NumPineSpecies; ++S) DistantPines[S].Reserve(420);

        for (int32 Attempt = 0; Attempt < 8600; ++Attempt)
        {
            const bool bFarBank = Attempt < 2600;
            const double Gx = bFarBank ? -220.0 + NextF() * 290.0 : -312.0 + NextF() * 624.0;
            const double Gz = bFarBank ? -202.0 + NextF() * 144.0 : -312.0 + NextF() * 604.0;
            const double H = Map.height({Gx, Gz});
            const bool bExisting = Gx >= -210.0 && Gx <= 55.0 && Gz >= -195.0 && Gz <= 110.0;
            if (bExisting && (Gz > -58.0 || H < Map.water + 5.0)) continue;
            if (H < Map.water + 1.6 || H > 44.0) continue;

            // Estimate terrain slope across a 3m baseline to avoid vertical cliff faces & graded roads.
            const double Hx = Map.height({Gx + 2.5, Gz}) - Map.height({Gx - 2.5, Gz});
            const double Hz = Map.height({Gx, Gz + 2.5}) - Map.height({Gx, Gz - 2.5});
            const double Grad = FMath::Sqrt(Hx * Hx + Hz * Hz) * 0.2;
            if (Grad > 0.80) continue;

            // Prefer sheltered, gently sloping soil.
            if (NextF() < Grad*.62 + FMath::Max(0., H-26.)*.012) continue;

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

            const int32 Species = int32(NextF() * NumPineSpecies);
            if (DistantPines[Species].Num() >= 450) continue;
            const float ScaleXZ = 0.86f + NextF() * 0.68f;
            const float ScaleY = ScaleXZ * (0.90f + NextF() * 0.26f);
            const FRotator Rot(NextF() * 5.f - 2.5f, NextF() * 360.f, NextF() * 5.f - 2.5f);
            DistantPines[Species].Emplace(Rot, WorldPos, FVector(ScaleXZ, ScaleXZ, ScaleY));
        }

        // Seed stands on the surveyed slopes. The density falls off towards
        // the tree line used by the soil layer on the same mesh.
        int32 Established = 0;
        if (Horizon)
        {
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(HighForest), true);
            const double Top = Horizon->Bounds.GetBox().Max.Z + 100.;
            const double LakeZ = Map.water*100.;
            for (int32 Stand=0; Stand<4800; ++Stand)
            {
                const double Azimuth = NextF()*UE_TWO_PI;
                const double Radius = 32700. + 209000.*NextF();
                const FVector Center(FMath::Cos(Azimuth)*Radius, FMath::Sin(Azimuth)*Radius, 0.);
                const int32 Species = int32(NextF()*NumPineSpecies);
                const int32 Seeds = 7 + int32(NextF()*14.f);
                for (int32 J=0; J<Seeds; ++J)
                {
                    const double A = NextF()*UE_TWO_PI;
                    const FVector Root = Center + FVector(FMath::Cos(A), FMath::Sin(A), 0.) * (NextF()*3200.);
                    FHitResult Surface;
                    if (!Horizon->LineTraceComponent(Surface, Root+FVector(0.,0.,Top),
                                                       Root+FVector(0.,0.,LakeZ), Query)) continue;
                    const double Z = Surface.ImpactPoint.Z - LakeZ;
                    const double Cold = FMath::SmoothStep(95000., 153000., Z);
                    const double Soil = FMath::SmoothStep(.68, .92, Surface.ImpactNormal.Z);
                    if (Z < 160. || NextF() >= Soil*(1.-Cold)) continue;
                    const float Scale = (.64f + NextF()*.81f)*(1.f-.46f*float(Cold));
                    DistantPines[Species].Emplace(FRotator(0.f, NextF()*360.f, 0.f),
                        Surface.ImpactPoint-FVector(0.,0.,21.), FVector(Scale));
                    ++Established;
                }
            }
        }
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_HIGH_FOREST instances=%d"), Established);
        for (int32 S = 0; S < NumPineSpecies; ++S)
        {
            if (DistantPines[S].Num() == 0) continue;
            UStaticMesh* TreeMesh = LoadMesh(PineMeshIds[S]);
            if (!TreeMesh) continue;
            auto* Forest = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
            Configure(Forest, TreeMesh, TEXT("tree"), false);
            Forest->bAffectDistanceFieldLighting = false;
            Forest->WorldPositionOffsetDisableDistance = 1000;
            Forest->SetCullDistances(260000, 291000);
            Forest->AddInstances(DistantPines[S], false, false, false);
            Forest->RegisterComponent();
            WindAffected.Add(Forest);
        }
    }

    // Surveyed outcrops and forest debris.
    auto PlaceScanInstances = [&](const TCHAR* MeshId, const FString& Role, int32 CullEndCm, const TArray<FTransform>& Xforms)
    {
        if (Xforms.IsEmpty()) return;
        UStaticMesh* ScanMesh = LoadMesh(MeshId);
        if (!ScanMesh) return;
        auto* Group = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
        Configure(Group, ScanMesh, Role, Role == TEXT("landform"));
        if (CullEndCm > 0) Group->SetCullDistances(int32(CullEndCm * 0.80f), CullEndCm);
        Group->AddInstances(Xforms, false, false, false);
        Group->RegisterComponent();
        if (Role == TEXT("fern")) WindAffected.Add(Group);
    };

    // Use the meadow's existing root locations, which exclude roads, buildings
    // and deep water. Place small groups of scanned weeds in the same soil.
    TArray<FTransform> Herbs, Nettles, Branches;
    TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Cover(Environment);
    FRandomStream Seed(0x5A128E);
    for (const auto* Patch : Cover)
    {
        if (!Patch->GetStaticMesh() || !Patch->GetStaticMesh()->GetName().StartsWith(TEXT("SM_Grass_"))) continue;
        for (int32 I=0; I<Patch->GetInstanceCount(); ++I)
        {
            if (Seed.FRand() > .19f) continue;
            FTransform T;
            if (!Patch->GetInstanceTransform(I,T,true)) continue;
            const FVector Root = T.GetLocation();
            if (Root.Y < -19300. || Root.Y > -3800. || FMath::Abs(Root.X)>4850.) continue;
            const float Chance = Seed.FRand();
            const int32 Count = Chance<.11f ? 1 : Seed.RandRange(2,5);
            for (int32 J=0; J<Count; ++J)
            {
                ridge::Point Site{Root.Y*.01+Seed.FRandRange(-.48f,.48f), -Root.X*.01+Seed.FRandRange(-.48f,.48f)};
                const double Height = GroundContact(Site);
                if (Height < Map.water + .13) continue;
                const FRotator Rot(0.f, Seed.FRand()*360.f, 0.f);
                if (Chance < .11f)
                    Branches.Emplace(Rot, At(Site, Height+.024), FVector(Seed.FRandRange(.42f,.91f)));
                else if (Chance < .45f)
                    Nettles.Emplace(Rot, At(Site, Height-.011), FVector(Seed.FRandRange(.90f,2.12f)));
                else Herbs.Emplace(Rot, At(Site, Height-.006), FVector(Seed.FRandRange(1.f,1.87f)));
            }
        }
    }
    PlaceScanInstances(TEXT("RefWeed_01"), TEXT("fern"), 3100, Herbs);
    PlaceScanInstances(TEXT("RefNettle_01"), TEXT("fern"), 4200, Nettles);
    PlaceScanInstances(TEXT("RefBranch_01"), TEXT("clutter"), 4700, Branches);
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_GROUND_COVER weeds=%d nettles=%d branches=%d"),
        Herbs.Num(), Nettles.Num(), Branches.Num());

    // Photoscanned 23k-tri cliff outcrops along rocky shoreline headlands & upper ridge bluffs (well outside drivable road).
    {
        struct FCliffSite { double Gx; double Gz; double LiftM; float YawDeg; float Scale; };
        const FCliffSite SitesA[] = {
            {-152.5, -18.5, -0.45,  32.f, 2.25f},
            {-166.0, -34.0, -0.55,  54.f, 2.65f},
            { -92.5, -14.0, -0.35, -38.f, 2.15f},
            { -76.0, -32.5, -0.72, -62.f, 1.55f},
            {-146.0,  26.5, -0.30, 148.f, 2.05f},
        };
        const FCliffSite SitesB[] = {
            {-159.0, -25.5, -0.50,  44.f, 1.95f},
            { -84.0, -22.5, -0.40, -48.f, 2.10f},
            // Low, partly submerged outcrops on the flanks leave the inlet and sluice visible.
            {-141.0, -42.0, -0.92,  19.f, 1.12f},
            { -95.5, -40.0, -0.82, -27.f, 0.87f},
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
        PlaceScanInstances(TEXT("RefCliff_01"), TEXT("landform"), 0, CliffsA);
        PlaceScanInstances(TEXT("RefCliff_02"), TEXT("landform"), 0, CliffsB);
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
    SunLight->DynamicShadowDistanceMovableLight = 19000.f;
    SunLight->DynamicShadowCascades = 3;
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
    const double Altitude = Scene->GetObjectField(TEXT("site"))->GetNumberField(TEXT("altitude"));
    SkyAtmo->SetRelativeLocation(FVector(0., 0., (Map.water - Altitude) * 100.));
    SkyAtmo->RegisterComponent();

    Clouds = Part<UVolumetricCloudComponent>(*Environment, WorldRoot);
    Clouds->SetLayerBottomAltitude(2.4f);
    Clouds->SetLayerHeight(4.2f);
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
    Water.build(Map, Bounds.Min.X*.01, Bounds.Min.Y*.01, Bounds.Max.X*.01, Bounds.Max.Y*.01,
                Direction.X, Direction.Y);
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

void FReservoirRun::BindWater(UStaticMeshComponent& Mesh)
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
    Water.advance(Time, Dt, Wind->Speed);
    Arsenal.ApplyWaterForces(*this, Dt);
    // Rendering may consume this update several ticks later. Keep both buffers
    // alive until the RHI is finished, including during a level reset.
    if (!SurfaceField->GetResource() || !PreviousHeight->GetResource() || !Chop->GetResource() ||
        !PreviousChop->GetResource() || !Ripples->GetResource()) return;
    if (GateMaterial && Outflow->GetResource() && PreviousOutflow->GetResource())
    {
        using Gate = ridge::Spillway;
        Swap(Outflow, PreviousOutflow);
        auto Sheet = MakeShared<TArray<FFloat16Color>>();
        Sheet->SetNumUninitialized(Gate::lanes * Gate::rows);
        auto* Dst = Sheet->GetData();
        for (const auto& Parcel : Water.spillway.field())
            *Dst++ = FFloat16Color(FLinearColor(Parcel.x, Parcel.y, Parcel.z, Parcel.air));
        auto Rect = MakeShared<FUpdateTextureRegion2D>(0, 0, 0, 0, Gate::lanes, Gate::rows);
        Outflow->UpdateTextureRegions(0, 1, &Rect.Get(), Gate::lanes * sizeof(FFloat16Color),
            sizeof(FFloat16Color), reinterpret_cast<uint8*>(Sheet->GetData()),
            [Sheet, Rect](uint8*, const FUpdateTextureRegion2D*) {});
        GateMaterial->SetTextureParameterValue(TEXT("SurfaceField"), Outflow);
        GateMaterial->SetTextureParameterValue(TEXT("PreviousHeight"), PreviousOutflow);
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
    P.bOverride_ColorSaturation = !bPhysical;
    P.bOverride_ColorContrast = !bPhysical;
    P.bOverride_MotionBlurAmount = true;
    P.MotionBlurAmount = 0.f;

    // Use a single camera response from deep shade to direct sunlight.
    P.bOverride_LocalExposureHighlightContrastScale = bPhysical;
    P.bOverride_LocalExposureShadowContrastScale = bPhysical;
    P.LocalExposureHighlightContrastScale = 1.f;
    P.LocalExposureShadowContrastScale = 1.f;
    // Give sunlit slopes a vote when the lens is under dark foliage.
    // Cut the extreme tail (sun disc, specular flashes) out of the meter.
    P.bOverride_AutoExposureLowPercent = P.bOverride_AutoExposureHighPercent = bPhysical;
    P.AutoExposureLowPercent = 30.f;
    P.AutoExposureHighPercent = 96.f;
    P.AutoExposureBias = 0.f;
    P.BloomIntensity = 0.f;
    P.VignetteIntensity = 0.f;

    SkyLight->SetRealTimeCapture(bPhysical);
    SkyLight->bLowerHemisphereIsBlack = bPhysical;
    SkyLight->MarkRenderStateDirty();
    SunLight->bCastCloudShadows = bPhysical;
    SunLight->bPerPixelAtmosphereTransmittance = bPhysical;
    HeightFog->FogInscatteringLuminance = FLinearColor::Black;
    HeightFog->SetFogHeightFalloff(.09f);
    HeightFog->SetFogMaxOpacity(.76f);
    HeightFog->SetStartDistance(0.f);
    HeightFog->SetFogCutoffDistance(0.f);
    HeightFog->SetVolumetricFogDistance(24000.f);
    SkyAtmo->SetRayleighScatteringScale(.0331f);
    SkyAtmo->SetMieAnisotropy(.75f);

    if (bPhysical)
    {
        // Meter the actual scene instead of imposing a separate exposure
        // for each time of day. The limits are in EV100.
        P.AutoExposureMinBrightness = 7.5f;
        P.AutoExposureMaxBrightness = 16.5f;
        // One equinox day. Solar time sets the hour angle, and the survey
        // fixes the latitude and the bearing of UE +X relative to true north.
        static constexpr double SolarHours[] = {16.30, 13.25, 7.30};
        const auto& Site = Scene->GetObjectField(TEXT("site"));
        const double Lat = FMath::DegreesToRadians(Site->GetNumberField(TEXT("latitude")));
        const double Bearing = FMath::DegreesToRadians(Site->GetNumberField(TEXT("heading")));
        const double Angle = (SolarHours[WeatherIndex]-12.) * UE_DOUBLE_PI/12.;
        const double North = -FMath::Sin(Lat) * FMath::Cos(Angle);
        const double East = -FMath::Sin(Angle);
        const FVector Sun(North*FMath::Cos(Bearing) + East*FMath::Sin(Bearing),
                          East*FMath::Cos(Bearing) - North*FMath::Sin(Bearing),
                          FMath::Cos(Lat)*FMath::Cos(Angle));
        SunLight->SetRelativeRotation((-Sun).Rotation());
        UE_LOG(LogTemp, Display, TEXT("RESERVOIR_SUN weather=%d hours=%.2f elevation=%.2f azimuth=%.2f"),
            WeatherIndex, SolarHours[WeatherIndex], FMath::RadiansToDegrees(FMath::Asin(Sun.Z)),
            FMath::Fmod(360.+FMath::RadiansToDegrees(FMath::Atan2(East, North)), 360.));
        SunLight->SetIntensity(110000.f);
        SunLight->SetLightColor(FLinearColor::White, false);
        SunLight->LightSourceAngle = .5357f;
        SunLight->SetVolumetricScatteringIntensity(1.f);
        SkyLight->SetIntensity(1.f);
        SkyAtmo->SetAerialPespectiveViewDistanceScale(1.f);
        SkyAtmo->SetMieScatteringScale(WeatherIndex == 2 ? .009f : .0045f);
        HeightFog->SetVolumetricFogScatteringDistribution(.55f);
        HeightFog->SetVolumetricFogExtinctionScale(1.f);

        if (WeatherIndex == 0)
        {
            HeightFog->SetFogDensity(.009f);
        }
        else if (WeatherIndex == 1)
        {
            HeightFog->SetFogDensity(.006f);
        }
        else
        {
            HeightFog->SetFogDensity(.022f);
            HeightFog->SetFogHeightFalloff(.19f);
        }
    }
    else
    {
        // Keep the source sky and exposure for the Godot comparison.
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
        HeightFog->SetVolumetricFogDistance(17400.f);
        HeightFog->SetVolumetricFogScatteringDistribution(.48f);
        HeightFog->SetVolumetricFogExtinctionScale(.82f);
        SkyLight->SetIntensity(.92f);
        P.AutoExposureMinBrightness = 13.56f;
        P.AutoExposureMaxBrightness = 14.26f;
        P.BloomIntensity = .225f;
        P.VignetteIntensity = .215f;
        P.ColorSaturation = FVector4(1.015, .998, .994, .982);
        P.ColorContrast = FVector4(1.0, 1.0, 1.0, 1.0);
    }
    SunLight->MarkRenderStateDirty();
    HeightFog->MarkRenderStateDirty();
    if (!bPhysical) SkyLight->RecaptureSky();
}

void FReservoirRun::Reset()
{
    const bool bReference = Study.IsValid() && Study->IsReference();
    Motion.reset(Map, Scout);
    if (Terrain && !bReference)
    {
        Motion.wheelHeight = [this](ridge::Point Site) { return GroundContact(Site); };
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
    Zoom = TurnX = TurnY = IdleLook = HintTime = 0.;
    Shoulder = ShoulderTarget = 1.;
    bRearGlance = false;
    bCut = true;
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
    SetTrack(*Treads, Links);
    SetTrack(*Wheels, Hubs);
}
