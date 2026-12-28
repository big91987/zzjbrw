using UnrealBuildTool;

public class ReservoirNaturalTarget : TargetRules
{
    public ReservoirNaturalTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
    }
}
