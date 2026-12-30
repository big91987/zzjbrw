using UnrealBuildTool;

public class ReservoirFusionTarget : TargetRules
{
    public ReservoirFusionTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
    }
}
