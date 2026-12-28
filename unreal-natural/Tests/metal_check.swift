import Foundation
import Metal

// Use the OS shader compiler in a process with no AppKit window. This only
// checks the custom shader stages; UE compiles its own permutations at cook.
guard let gpu = MTLCreateSystemDefaultDevice() else {
    print("No Metal device")
    exit(1)
}
var stages = 0
for path in CommandLine.arguments.dropFirst() {
    do {
        let library = try gpu.makeLibrary(source: String(contentsOfFile: path, encoding: .utf8), options: nil)
        guard let name = library.functionNames.first, let function = library.makeFunction(name: name) else {
            print("No Metal function for \(path)")
            exit(1)
        }
        let expected: MTLFunctionType = path.hasSuffix(".vert.metal") ? .vertex : .fragment
        guard function.functionType == expected else {
            print("Unexpected stage \(name) \(path)")
            exit(1)
        }
        stages += 1
    } catch {
        print("Metal compilation failed \(path) \(error)")
        exit(1)
    }
}
print("Metal \(gpu.name) stages=\(stages) errors=0")
exit(stages == 0 ? 1 : 0)
