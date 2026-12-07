import Foundation
import Vision
import AppKit
// usage: faces <image>...  -> une ligne JSON par image : boîtes normalisées (origine en haut à gauche)
for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("{\"file\":\"\(path)\",\"error\":1}"); continue }
    let req = VNDetectFaceRectanglesRequest()
    if #available(macOS 12.0, *) { req.revision = VNDetectFaceRectanglesRequestRevision3 }
    let h = VNImageRequestHandler(cgImage: cg, options: [:])
    try? h.perform([req])
    let boxes = (req.results ?? []).map { o -> String in
        let b = o.boundingBox
        return String(format: "[%.4f,%.4f,%.4f,%.4f,%.2f]", b.minX, 1 - b.maxY, b.width, b.height, o.confidence)
    }
    print("{\"file\":\"\(path)\",\"w\":\(cg.width),\"h\":\(cg.height),\"faces\":[\(boxes.joined(separator: ","))]}")
}
