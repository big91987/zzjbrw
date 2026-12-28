#include "ReservoirRun.h"

#include "Camera/CameraComponent.h"
#include "Components/DecalComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PlanarReflectionComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Math/RotationMatrix.h"
#include "ReservoirStudy.h"
#include "UnrealClient.h"

namespace Reservoir
{
UStaticMesh* LoadMesh(const FString& Id)
{
    return LoadObject<UStaticMesh>(nullptr, *ObjectPath(MeshPath(Id)));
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
    if (bInteractive && (Role == TEXT("terrain") || Role == TEXT("building") || Role == TEXT("landform")))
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
    const bool bSheet = bSky || Role == TEXT("lake") || Role == TEXT("spill") || Role == TEXT("mountain");
    const bool bGroundCover = Role == TEXT("grass") || Role == TEXT("rush") || Role == TEXT("clutter");
    Object->SetCastShadow(!bSheet && !bGroundCover);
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
    Hull = PivotNode(Owner, Owner.GetRootComponent(), FVector::ZeroVector);
    Turret = PivotNode(Owner, Hull, Vector(Socket.p.cm()));
    GunRestPos = Vector(Mantlet.p.cm());
    Gun = PivotNode(Owner, Turret, GunRestPos);
    Links.SetNum(2 * Scout.shoes);
    Hubs.SetNum(2 * Scout.axles);

    const bool bBench = Study.IsValid() && Study->Mode != TEXT("verify_shots");
    if (!Populate(WorldRoot) || !Hunter.Load(Owner, Scene->GetObjectField(TEXT("hunter")))) return false;
    if (!bBench) DressWorld(WorldRoot);
    Light(WorldRoot);
    Arsenal.Init(*this);
    Reset();
    UE_LOG(LogTemp, Display, TEXT("RESERVOIR_READY terrain=%d wheels=%d shoes=%d joints=%d"),
        Map.cells, Wheels->GetInstanceCount(), Treads->GetInstanceCount(), Hunter.Palette.Num());
    return true;
}

bool FReservoirRun::Populate(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    const bool bBench = Study.IsValid() && Study->Mode != TEXT("verify_shots");
    TArray<uint8> Positions;
    if (!FFileHelper::LoadFileToArray(Positions, *(DataDir() / TEXT("placements.bin")))) return false;
    const auto Data = Bytes(Positions);
    int32 Placed = 0;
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
        if (Item->HasField(TEXT("poses")))
        {
            const size_t Offset = size_t(Item->GetIntegerField(TEXT("poses")));
            const int32 Count = Item->GetIntegerField(TEXT("count"));
            if (Count < 1 || Count > 100000 || !Data.fits(Offset, Count*sizeof(ridge::Matrix))) return false;
            if (Count == 1)
            {
                auto* Object = Part<UStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
                Configure(Object, Mesh, Role, !bBench);
                const FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset));
                Object->SetRelativeTransform(Pose);
                Object->RegisterComponent();
                if (Role == TEXT("sky")) SkyDome = Object;
                if (Role == TEXT("lake")) ReflectionHidden.Add(Object);
                if (Role == TEXT("building") || Role == TEXT("prop")) BuildingBases.Add(Pose.GetLocation());
            }
            else
            {
                if (Role == TEXT("rock") && !Name.StartsWith(TEXT("Ref"))) RockMeshIds.AddUnique(Name);
                if (Role == TEXT("tree") && PineMeshIds.Num() < 5) PineMeshIds.AddUnique(Name);
                auto* Group = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
                Configure(Group, Mesh, Role, !bBench && Role == TEXT("landform"));
                int32 End = FMath::RoundToInt(Item->GetNumberField(TEXT("cull"))*100.);
                if (Role == TEXT("grass")) End = FMath::Min(End > 0 ? End : 4200, 4200);
                else if (Role == TEXT("tree") && End > 0) End = FMath::Max(End, 78000);
                else if (Role == TEXT("rock") && End >= 10000) End = 32000;
                if (End > 0) Group->SetCullDistances(int32(End*.80), End);
                if (Role == TEXT("grass") || Role == TEXT("fern") || Role == TEXT("rush") ||
                    (Role == TEXT("rock") && End > 0 && End < 9500))
                {
                    Group->WorldPositionOffsetDisableDistance = 2600;
                    ReflectionHidden.Add(Group);
                }
                else if (Role == TEXT("tree"))
                {
                    Group->WorldPositionOffsetDisableDistance = 5400;
                }
                TArray<FTransform> Rows;
                Rows.Reserve(Count);
                for (int32 I = 0; I < Count; ++I)
                {
                    const FTransform Pose = Transform(Data.get<ridge::Matrix>(Offset + I*sizeof(ridge::Matrix)));
                    Rows.Add(Pose);
                    if (Role == TEXT("prop") && BuildingBases.Num() < 260) BuildingBases.Add(Pose.GetLocation());
                }
                Group->AddInstances(Rows, false, false, false);
                Group->RegisterComponent();
                if (Group->GetInstanceCount() != Count) return false;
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
    return Wheels && Treads && size_t(Placed)*sizeof(ridge::Matrix) == Data.size;
}

void FReservoirRun::DressWorld(USceneComponent* WorldRoot)
{
    using namespace Reservoir;
    // Plan 2A: Deferred foundation, road-rut, and shoreline contact decals.
    if (auto* BaseDecalMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reservoir/Materials/M_Decal.M_Decal")))
    {
        auto* MossDecal = UMaterialInstanceDynamic::Create(BaseDecalMat, Environment);
        MossDecal->SetVectorParameterValue(TEXT("DecalTint"), FLinearColor(0.032f, 0.042f, 0.025f, 0.72f));
        MossDecal->SetScalarParameterValue(TEXT("DecalRough"), 0.90f);

        auto* RoadDecal = UMaterialInstanceDynamic::Create(BaseDecalMat, Environment);
        RoadDecal->SetVectorParameterValue(TEXT("DecalTint"), FLinearColor(0.025f, 0.024f, 0.022f, 0.56f));
        RoadDecal->SetScalarParameterValue(TEXT("DecalRough"), 0.74f);

        auto* ShoreDecal = UMaterialInstanceDynamic::Create(BaseDecalMat, Environment);
        ShoreDecal->SetVectorParameterValue(TEXT("DecalTint"), FLinearColor(0.018f, 0.026f, 0.024f, 0.65f));
        ShoreDecal->SetScalarParameterValue(TEXT("DecalRough"), 0.22f);

        auto PutDecal = [&](UMaterialInterface* Mat, const FVector& Pos, const FVector& Extent, float YawDeg) {
            auto* D = Part<UDecalComponent>(*Environment, WorldRoot, EComponentMobility::Static);
            D->SetDecalMaterial(Mat);
            D->DecalSize = Extent;
            D->FadeScreenSize = 0.008f;
            D->SetWorldLocationAndRotation(Pos, FRotator(-90.f, YawDeg, 0.f));
            D->RegisterComponent();
        };

        // Grounding contact grime/moss decals under buildings and props.
        int32 PlacedDecals = 0;
        for (const FVector& BPos : BuildingBases)
        {
            if (PlacedDecals >= 60) break;
            const double Gx = BPos.Y * 0.01, Gz = -BPos.X * 0.01;
            const double H = Map.height({Gx, Gz}) * 100.0;
            if (FMath::Abs(BPos.Z - H) < 1800.0)
            {
                PutDecal(MossDecal, FVector(BPos.X, BPos.Y, H + 20.0), FVector(240.f, 520.f, 520.f), float(PlacedDecals * 37));
                ++PlacedDecals;
            }
        }
        // Road wear & shoreline dampness patches across the southern bank test area.
        uint32 Seed = 0x91E42C11u;
        auto Rand01 = [&]() {
            Seed = Seed * 1664525u + 1013904223u;
            return float((Seed >> 8) & 0xFFFFFF) / 16777216.f;
        };
        for (int32 I = 0; I < 36; ++I)
        {
            const double Gx = -152.0 + I * 2.4 + (Rand01() - 0.5) * 3.5;
            const double Gz = 24.0 - I * 1.45 + (Rand01() - 0.5) * 3.0;
            const double H = Map.height({Gx, Gz});
            if (H > Map.water + 0.25)
            {
                PutDecal(RoadDecal, At({Gx, Gz}, H + 0.1), FVector(120.f, 340.f, 260.f), Rand01() * 360.f);
            }
        }
        for (int32 I = 0; I < 32; ++I)
        {
            const double Gx = -175.0 + I * 3.8;
            for (double ProbeZ = 10.0; ProbeZ >= -42.0; ProbeZ -= 1.6)
            {
                const double H = Map.height({Gx, ProbeZ});
                if (H <= Map.water + 0.35 && H >= Map.water - 0.15)
                {
                    PutDecal(ShoreDecal, At({Gx, ProbeZ}, H + 0.05), FVector(110.f, 420.f, 320.f), Rand01() * 360.f);
                    break;
                }
            }
        }
    }

    // Plan 2B: PCG-style procedural micro-scree (pebbles, roadside gravel, shoreline shingle, foundation rubble)
    // breaking up the 2.5m terrain quads around the player without shadow cost!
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
    for (int32 MIdx = 0; MIdx < 3; ++MIdx)
    {
        if (!PebbleMeshes[MIdx]) continue;
        auto* Scree = Part<UHierarchicalInstancedStaticMeshComponent>(*Environment, WorldRoot, EComponentMobility::Static);
        Configure(Scree, PebbleMeshes[MIdx], TEXT("clutter"), false);
        Scree->SetCullDistances(3200, 4400);
        ReflectionHidden.Add(Scree);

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
        if (Stones.Num() > 0)
        {
            Scree->AddInstances(Stones, false, false, false);
            Scree->RegisterComponent();
        }
    }

    // Plan 3: Clothe the previously bald distant reservoir ridges (West harbour hills x < -212,
    // East dam/station hills x > 56, North power-plant backdrop z < -195, South hills z > 112)
    // in lush 3D HISM pine forests so distant hillsides match the detailed foreground!
    const int32 NumPineSpecies = FMath::Min(4, PineMeshIds.Num());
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
        }
    }

    // Plan 3C: Dress the reservoir ridge cutbanks, shoreline promontories & forest clearings with
    // high-poly photoscanned PolyHaven / Megascans Nanite cliffs, mossy boulders, fallen trunks & stumps!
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
    };

    // Photoscanned 23k-tri cliff outcrops along rocky shoreline headlands & upper ridge bluffs (well outside drivable road).
    {
        struct FCliffSite { double Gx; double Gz; double LiftM; float YawDeg; float Scale; };
        const FCliffSite SitesA[] = {
            {-152.5, -18.5, -0.45,  32.f, 2.25f},
            {-166.0, -34.0, -0.55,  54.f, 2.65f},
            { -92.5, -14.0, -0.35, -38.f, 2.15f},
            { -76.0, -32.5, -0.50, -62.f, 2.75f},
            {-146.0,  26.5, -0.30, 148.f, 2.05f},
        };
        const FCliffSite SitesB[] = {
            {-159.0, -25.5, -0.50,  44.f, 1.95f},
            { -84.0, -22.5, -0.40, -48.f, 2.10f},
            {-134.0, -42.0, -0.65,  12.f, 2.45f},
            {-102.0, -46.0, -0.60, -18.f, 2.35f},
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
    SunLight->DynamicShadowDistanceMovableLight = 24000.f;
    SunLight->DynamicShadowCascades = 4;
    SunLight->CascadeDistributionExponent = 2.6f;
    SunLight->CascadeTransitionFraction = .18f;
    SunLight->ShadowDistanceFadeoutFraction = .12f;
    SunLight->SetCastShadows(true);
    SunLight->bCastCloudShadows = false;
    SunLight->bEnableLightShaftOcclusion = false;
    SunLight->bEnableLightShaftBloom = true;
    SunLight->RegisterComponent();

    SkyAtmo = Part<USkyAtmosphereComponent>(*Environment, WorldRoot);
    SkyAtmo->RegisterComponent();

    Clouds = Part<UVolumetricCloudComponent>(*Environment, WorldRoot);
    Clouds->SetLayerBottomAltitude(2.4f);
    Clouds->SetLayerHeight(6.5f);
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
    SkyLight->bLowerHemisphereIsBlack = false;
    SkyLight->bRealTimeCapture = false;
    SkyLight->RegisterComponent();

    // Crisp half-res Planar Reflection on the reservoir lake plane (sampled directly in M_Reservoir with
    // 18-degree ExtraFOV guard band & disabled screen-space/temporal SLW LumenReflections so camera pans onto
    // the water have ZERO disocclusion, ZERO border smear, and ZERO convergence lag!).
    const bool bBench = Study.IsValid() && Study->Mode != TEXT("verify_shots");
    if (!bBench)
    {
        if (auto* WaterReflVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Water.SingleLayer.Reflection")))
        {
            WaterReflVar->Set(0, ECVF_SetByCode);
        }
        WaterReflection = Part<UPlanarReflectionComponent>(*Environment, WorldRoot);
        WaterReflection->SetWorldLocationAndRotation(FVector(0.0, 0.0, Map.water * 100.0), FRotator::ZeroRotator);
        WaterReflection->SetWorldScale3D(FVector(650.0, 650.0, 1.0));
        WaterReflection->ScreenPercentage = 50;
        WaterReflection->PrefilterRoughness = 0.032f;
        WaterReflection->PrefilterRoughnessDistance = 7500.f;
        WaterReflection->NormalDistortionStrength = 68.f;
        WaterReflection->ExtraFOV = 18.f;
        WaterReflection->DistanceFromPlaneFadeoutStart = 800.f;
        WaterReflection->DistanceFromPlaneFadeoutEnd = 1500.f;
        WaterReflection->AngleFromPlaneFadeStart = 25.f;
        WaterReflection->AngleFromPlaneFadeEnd = 70.f;
        WaterReflection->bRenderSceneTwoSided = false;
        for (UPrimitiveComponent* Comp : ReflectionHidden)
        {
            if (Comp) WaterReflection->HideComponent(Comp);
        }
        WaterReflection->RegisterComponent();
    }

    ApplyWeather(bBench ? 3 : 0);
    if (!bBench) ApplyRayTracing(false);
}

FString FReservoirRun::WeatherLabel() const
{
    switch (WeatherIndex)
    {
        case 0: return TEXT("黄金日落 · 丁达尔光");
        case 1: return TEXT("晴朗午后 · 通透日光");
        case 2: return TEXT("晨雾破晓 · 湖面薄雾");
        default: return TEXT("原版对照天气");
    }
}

void FReservoirRun::ApplyRayTracing(bool bEnableHWRT)
{
    if (auto* Var = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.HardwareRayTracing")))
    {
        Var->Set(bEnableHWRT ? 1 : 0, ECVF_SetByCode);
        bHardwareRayTracing = Var->GetInt() != 0;
    }
    else
    {
        bHardwareRayTracing = false;
    }
    // Use fast Surface Cache (0) instead of heavy Hit Lighting (2) so HWRT stays playable on M3 Max!
    if (auto* ModeVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.HardwareRayTracing.LightingMode")))
    {
        ModeVar->Set(0, ECVF_SetByCode);
    }
}

void FReservoirRun::ApplyWeather(int32 Index)
{
    WeatherIndex = ((Index % 4) + 4) % 4;
    const bool bPhysical = WeatherIndex != 3;
    if (SkyDome) SkyDome->SetVisibility(!bPhysical, true);
    if (SkyAtmo) SkyAtmo->SetVisibility(bPhysical, true);
    if (Clouds) Clouds->SetVisibility(bPhysical, true);

    auto& P = Camera.PostProcessSettings;
    P.bOverride_AutoExposureMinBrightness = P.bOverride_AutoExposureMaxBrightness = true;
    P.bOverride_AutoExposureBias = true;
    P.bOverride_BloomIntensity = true;
    P.bOverride_VignetteIntensity = true;
    P.bOverride_ColorSaturation = true;
    P.bOverride_ColorContrast = true;
    P.bOverride_MotionBlurAmount = true;
    P.MotionBlurAmount = 0.f;

    if (WeatherIndex == 0)
    {
        // Golden hour sunset over the reservoir: dramatic low sun, volumetric god rays, golden water reflections.
        const FVector ToSun = FVector(0.72, -0.66, 0.225).GetSafeNormal();
        SunLight->SetRelativeRotation((-ToSun).Rotation());
        SunLight->SetIntensity(92000.f);
        SunLight->SetLightColor(FLinearColor(1.f, 0.86f, 0.68f), true);
        SunLight->LightSourceAngle = 1.35f;
        SunLight->SetVolumetricScatteringIntensity(2.4f);
        SunLight->SetEnableLightShaftOcclusion(false);
        SunLight->bEnableLightShaftBloom = true;
        SunLight->SetBloomScale(0.28f);
        SunLight->SetBloomThreshold(4.5f);
        SunLight->bCastCloudShadows = false;

        SkyAtmo->SetRayleighScatteringScale(0.036f);
        SkyAtmo->SetMieScatteringScale(0.0085f);
        SkyAtmo->SetSkyLuminanceFactor(FLinearColor(1.05f, 0.96f, 0.92f));

        HeightFog->SetFogDensity(0.0042f);
        HeightFog->SetFogHeightFalloff(0.14f);
        HeightFog->FogInscatteringLuminance = FLinearColor(0.f, 0.f, 0.f, 1.f);
        HeightFog->SetFogMaxOpacity(0.75f);
        HeightFog->SetStartDistance(2200.f);
        HeightFog->SetFogCutoffDistance(240000.f);
        HeightFog->SetVolumetricFog(true);
        HeightFog->SetVolumetricFogDistance(32000.f);
        HeightFog->SetVolumetricFogScatteringDistribution(0.74f);
        HeightFog->SetVolumetricFogExtinctionScale(0.95f);
        HeightFog->MarkRenderStateDirty();

        SkyLight->bRealTimeCapture = false;
        SkyLight->SetIntensity(1.15f);
        SkyLight->MarkRenderStateDirty();
        SkyLight->RecaptureSky();

        P.AutoExposureMinBrightness = 11.2f;
        P.AutoExposureMaxBrightness = 14.8f;
        P.AutoExposureBias = 0.30f;
        P.BloomIntensity = 0.38f;
        P.VignetteIntensity = 0.28f;
        P.ColorSaturation = FVector4(1.08, 1.04, 1.02, 1.0);
        P.ColorContrast = FVector4(1.06, 1.05, 1.05, 1.0);
    }
    else if (WeatherIndex == 1)
    {
        // Crisp sunny afternoon: deep azure sky, high contrast sunlight, clear turquoise water.
        const FVector ToSun = FVector(0.36, -0.77, 0.53).GetSafeNormal();
        SunLight->SetRelativeRotation((-ToSun).Rotation());
        SunLight->SetIntensity(115000.f);
        SunLight->SetLightColor(FLinearColor(1.f, 0.97f, 0.92f), true);
        SunLight->LightSourceAngle = 0.58f;
        SunLight->SetVolumetricScatteringIntensity(1.1f);
        SunLight->SetEnableLightShaftOcclusion(false);
        SunLight->bEnableLightShaftBloom = true;
        SunLight->SetBloomScale(0.14f);
        SunLight->SetBloomThreshold(6.0f);
        SunLight->bCastCloudShadows = false;

        SkyAtmo->SetRayleighScatteringScale(0.0331f);
        SkyAtmo->SetMieScatteringScale(0.0038f);
        SkyAtmo->SetSkyLuminanceFactor(FLinearColor(1.f, 1.f, 1.f));

        HeightFog->SetFogDensity(0.0020f);
        HeightFog->SetFogHeightFalloff(0.12f);
        HeightFog->FogInscatteringLuminance = FLinearColor(0.f, 0.f, 0.f, 1.f);
        HeightFog->SetFogMaxOpacity(0.55f);
        HeightFog->SetStartDistance(4000.f);
        HeightFog->SetFogCutoffDistance(280000.f);
        HeightFog->SetVolumetricFog(true);
        HeightFog->SetVolumetricFogDistance(24000.f);
        HeightFog->SetVolumetricFogScatteringDistribution(0.50f);
        HeightFog->SetVolumetricFogExtinctionScale(0.65f);
        HeightFog->MarkRenderStateDirty();

        SkyLight->bRealTimeCapture = false;
        SkyLight->SetIntensity(1.05f);
        SkyLight->MarkRenderStateDirty();
        SkyLight->RecaptureSky();

        P.AutoExposureMinBrightness = 12.2f;
        P.AutoExposureMaxBrightness = 15.2f;
        P.AutoExposureBias = 0.15f;
        P.BloomIntensity = 0.25f;
        P.VignetteIntensity = 0.20f;
        P.ColorSaturation = FVector4(1.06, 1.06, 1.05, 1.0);
        P.ColorContrast = FVector4(1.05, 1.05, 1.05, 1.0);
    }
    else if (WeatherIndex == 2)
    {
        // Misty dawn: low cool-peach sun over the power plant, thick volumetric lake mist & light shafts.
        const FVector ToSun = FVector(0.68, 0.71, 0.18).GetSafeNormal();
        SunLight->SetRelativeRotation((-ToSun).Rotation());
        SunLight->SetIntensity(72000.f);
        SunLight->SetLightColor(FLinearColor(1.f, 0.87f, 0.77f), true);
        SunLight->LightSourceAngle = 1.5f;
        SunLight->SetVolumetricScatteringIntensity(3.1f);
        SunLight->SetEnableLightShaftOcclusion(false);
        SunLight->bEnableLightShaftBloom = true;
        SunLight->SetBloomScale(0.32f);
        SunLight->SetBloomThreshold(3.8f);
        SunLight->bCastCloudShadows = false;

        SkyAtmo->SetRayleighScatteringScale(0.040f);
        SkyAtmo->SetMieScatteringScale(0.011f);
        SkyAtmo->SetSkyLuminanceFactor(FLinearColor(0.95f, 0.98f, 1.08f));

        HeightFog->SetFogDensity(0.0082f);
        HeightFog->SetFogHeightFalloff(0.20f);
        HeightFog->FogInscatteringLuminance = FLinearColor(0.f, 0.f, 0.f, 1.f);
        HeightFog->SetFogMaxOpacity(0.84f);
        HeightFog->SetStartDistance(900.f);
        HeightFog->SetFogCutoffDistance(220000.f);
        HeightFog->SetVolumetricFog(true);
        HeightFog->SetVolumetricFogDistance(36000.f);
        HeightFog->SetVolumetricFogScatteringDistribution(0.82f);
        HeightFog->SetVolumetricFogExtinctionScale(1.25f);
        HeightFog->MarkRenderStateDirty();

        SkyLight->bRealTimeCapture = false;
        SkyLight->SetIntensity(1.10f);
        SkyLight->MarkRenderStateDirty();
        SkyLight->RecaptureSky();

        P.AutoExposureMinBrightness = 10.6f;
        P.AutoExposureMaxBrightness = 14.4f;
        P.AutoExposureBias = 0.28f;
        P.BloomIntensity = 0.40f;
        P.VignetteIntensity = 0.26f;
        P.ColorSaturation = FVector4(1.03, 1.04, 1.06, 1.0);
        P.ColorContrast = FVector4(1.04, 1.04, 1.05, 1.0);
    }
    else
    {
        // Original Godot baseline lighting for direct A/B comparison and benchmarks.
        SunLight->SetRelativeRotation((-OriginalSunDir).Rotation());
        SunLight->SetIntensity(72000.f);
        SunLight->SetLightColor(FLinearColor(1.f, .883f, .734f), true);
        SunLight->LightSourceAngle = .61f;
        SunLight->SetVolumetricScatteringIntensity(.66f);
        SunLight->SetEnableLightShaftOcclusion(false);
        SunLight->bEnableLightShaftBloom = false;
        SunLight->bCastCloudShadows = false;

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

        SkyLight->bRealTimeCapture = false;
        SkyLight->SetIntensity(.92f);
        SkyLight->MarkRenderStateDirty();
        SkyLight->RecaptureSky();

        P.AutoExposureMinBrightness = 13.56f;
        P.AutoExposureMaxBrightness = 14.26f;
        P.AutoExposureBias = 0.f;
        P.BloomIntensity = .225f;
        P.VignetteIntensity = .215f;
        P.ColorSaturation = FVector4(1.015, .998, .994, .982);
        P.ColorContrast = FVector4(1.0, 1.0, 1.0, 1.0);
    }
}

void FReservoirRun::Reset()
{
    const bool bBench = Study.IsValid() && Study->Mode != TEXT("verify_shots");
    Motion.reset(Map, Scout);
    if (!bBench && Map.clear(Scout.start, Scout.viewYaw, true))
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
