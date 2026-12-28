using UnrealBuildTool;

public class ReservoirEditorTarget : TargetRules
{
    public ReservoirEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
        ExtraModuleNames.Add("ReservoirEditor");
    }
}
