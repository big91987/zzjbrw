using UnrealBuildTool;

public class Reservoir : ModuleRules
{
    public Reservoir(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new [] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new [] {
            "ApplicationCore", "InputCore", "Json", "ProceduralMeshComponent", "RenderCore", "RHI", "Slate", "SlateCore"
        });
    }
}
