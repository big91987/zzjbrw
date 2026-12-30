import AppKit
import CoreGraphics
import Darwin
import Foundation

// Audit the launched task and its children. No screen pixels, window titles or
// information about other applications are written to the test logs.
guard CommandLine.arguments.count == 2,
      let pid = pid_t(CommandLine.arguments[1]), pid > 1 else { exit(2) }
// The packaging driver launches the renderer as a descendant. Resolve
// ancestry only for on-screen owners and never persist their identities.
func belongsToTask(_ owner: pid_t) -> Bool {
    var current = owner
    while current > 1 {
        if current == pid { return true }
        var info = kinfo_proc()
        var size = MemoryLayout<kinfo_proc>.stride
        var mib: [Int32] = [CTL_KERN, KERN_PROC, KERN_PROC_PID, current]
        guard sysctl(&mib, 4, &info, &size, nil, 0) == 0, size > 0 else { return false }
        let parent = info.kp_eproc.e_ppid
        if parent == current { return false }
        current = parent
    }
    return false
}

var samples = 0
var hidden = false
// The capture consumer shares this study directory. Stop this launch through
// the normal supervisor if it can no longer accept full-resolution frames.
let failed = URL(fileURLWithPath: CommandLine.arguments[0])
    .deletingLastPathComponent().appendingPathComponent("capture.failed").path
while kill(pid, 0) == 0 {
    if FileManager.default.fileExists(atPath: failed) {
        print("FAILED: viewport encoder stopped")
        exit(1)
    }
    let clear: Bool = autoreleasepool {
        guard let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements],
                                                        kCGNullWindowID) as? [[String: Any]]
        else {
            print("FAILED: window list unavailable after \(samples) samples")
            return false
        }
        let owners = Set(windows.compactMap { $0[kCGWindowOwnerPID as String] as? pid_t })
        let visible = owners.contains(where: belongsToTask)
        let front = NSWorkspace.shared.frontmostApplication.map { belongsToTask($0.processIdentifier) } ?? false
        if visible || front {
            print("FAILED: samples=\(samples) visible=\(visible ? 1 : 0) frontmost=\(front ? 1 : 0)")
            return false
        }
        // Slate's offscreen viewport suppresses the game window. Also hide
        // this exact launch from AppKit before any auxiliary panels appear.
        if !hidden, let game = NSRunningApplication(processIdentifier: pid),
           game.bundleIdentifier == "local.redwolf.ReservoirFusion", game.isFinishedLaunching {
            hidden = game.isHidden || game.hide()
        }
        return true
    }
    if !clear {
        exit(1)
    }
    samples += 1
    RunLoop.current.run(until: Date(timeIntervalSinceNow: samples < 12 ? 0.1 : 0.47))
}
print("BACKGROUND samples=\(samples) visible=0 frontmost=0")
exit(samples == 0 ? 1 : 0)
