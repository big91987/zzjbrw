import AppKit
import CoreGraphics
import Darwin
import Foundation

// Inspect only the given child. No screen pixels, window titles or
// information about other applications are written to the test logs.
guard CommandLine.arguments.count == 2,
      let pid = pid_t(CommandLine.arguments[1]), pid > 1 else { exit(2) }
var samples = 0
while kill(pid, 0) == 0 {
    let clear: Bool = autoreleasepool {
        guard let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements],
                                                        kCGNullWindowID) as? [[String: Any]]
        else { return false }
        let visible = windows.contains { ($0[kCGWindowOwnerPID as String] as? Int) == Int(pid) }
        let front = NSWorkspace.shared.frontmostApplication?.processIdentifier == pid
        return !visible && !front
    }
    if !clear {
        print("FAILED: unexpected window, frontmost game, or window list unavailable")
        exit(1)
    }
    samples += 1
    RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.47))
}
print("BACKGROUND samples=\(samples) visible=0 frontmost=0")
exit(samples == 0 ? 1 : 0)
