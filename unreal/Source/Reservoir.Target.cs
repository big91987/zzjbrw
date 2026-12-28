using UnrealBuildTool;

public class ReservoirTarget : TargetRules
{
    public ReservoirTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
    }
}
