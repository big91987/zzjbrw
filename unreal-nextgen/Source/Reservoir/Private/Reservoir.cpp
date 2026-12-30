#include "Modules/ModuleManager.h"

#if PLATFORM_MAC
#include "Mac/CocoaThread.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#endif

class FReservoirModule final : public FDefaultGameModuleImpl
{
    void StartupModule() override
    {
        FDefaultGameModuleImpl::StartupModule();
#if PLATFORM_MAC
        // Slate's offscreen viewport has no window, but AppKit can still
        // activate the process through the Dock. Only disallow that for
        // unattended captures. Normal launches keep the standard policy.
        if (FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen")) &&
            FParse::Param(FCommandLine::Get(), TEXT("unattended")))
        {
            const bool bBackground = MainThreadReturn<bool>(^bool{
                // A command-line editor may already have the prohibited
                // policy. AppKit can decline a redundant transition.
                if (NSApp.activationPolicy!=NSApplicationActivationPolicyProhibited)
                    [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
                return NSApp.activationPolicy==NSApplicationActivationPolicyProhibited;
            });
            if (!bBackground)
            {
                UE_LOG(LogTemp, Error, TEXT("RESERVOIR_FAILED could not disable AppKit activation"));
                FPlatformMisc::RequestExitWithStatus(false, 1, TEXT("Background capture unavailable"));
            }
            else
            {
                UE_LOG(LogTemp, Display, TEXT("RESERVOIR_OFFSCREEN activation=prohibited"));
            }
        }
#endif
    }
};

IMPLEMENT_PRIMARY_GAME_MODULE(FReservoirModule, Reservoir, "ReservoirFusion");
