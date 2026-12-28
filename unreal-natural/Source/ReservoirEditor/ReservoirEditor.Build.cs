using UnrealBuildTool;

public class ReservoirEditor : ModuleRules
{
    public ReservoirEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new [] {
            "Core", "CoreUObject", "Engine", "Json", "Reservoir", "UnrealEd",
            "AssetRegistry", "MeshDescription", "StaticMeshDescription", "MaterialEditor",
            "ImageCore", "RenderCore", "PhysicsCore"
        });
    }
}
