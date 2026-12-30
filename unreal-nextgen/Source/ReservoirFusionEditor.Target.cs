using UnrealBuildTool;

public class ReservoirFusionEditorTarget : TargetRules
{
    public ReservoirFusionEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Reservoir");
        ExtraModuleNames.Add("ReservoirEditor");
    }
}
