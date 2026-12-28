using UnrealBuildTool;

public class ReservoirNaturalEditorTarget : TargetRules
{
    public ReservoirNaturalEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
        ExtraModuleNames.Add("ReservoirEditor");
    }
}
