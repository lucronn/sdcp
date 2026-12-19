import Foundation
import Vision

for path in CommandLine.arguments.dropFirst() {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(url: URL(fileURLWithPath: path), options: [:]).perform([request])
    let output = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
    print(output)
}
