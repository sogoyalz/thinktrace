// Can the language model that comes with macOS tell a right statement from a wrong one?
// A prototype. The website does not use it. What came out: docs/FEEDBACK_REPORT.md.
//
//   swiftc -O on_device_model.swift -o judge
//   ./judge <repository> dev facts          the verdict alone, with the reference solutions
//   ./judge <repository> dev none           the verdict alone, with the problem only
//   ./judge <repository> dev facts reason   a check or counterexample first, then the verdict
//
// Never run it on the set "final" to improve it.
import Foundation
import FoundationModels

@Generable enum Verdict: String { case right, wrong, unclear }

@Generable struct Quick {
  @Guide(description: "right if the claim is true for every input, wrong if it is false or fails for some input, unclear if it claims nothing that can be checked")
  var verdict: Verdict
}

@Generable struct Reasoned {
  @Guide(description: "One short sentence: a concrete check or counterexample for the claim")
  var check: String
  @Guide(description: "right if the claim is true for every input, wrong if it is false or fails for some input, unclear if it claims nothing that can be checked")
  var verdict: Verdict
}

func read(_ path: String) throws -> [String: Any] {
  try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: path))) as! [String: Any]
}

@main struct Judge {
  static func main() async throws {
    let args = CommandLine.arguments
    let withFacts = args[3] == "facts", reasoned = args.count > 4 && args[4] == "reason"
    let cases = try read("\(args[1])/apps/api/tests/data/feedback_\(args[2]).json")["cases"] as! [[String: Any]]
    let clock = ContinuousClock()
    for item in cases {
      func text(_ key: String) -> String { item[key] as! String }
      guard ["correctness", "complexity", "approach", "assumptions"].contains(text("part")) else { continue }
      let problem = try read("\(args[1])/content/problems/\(text("problem"))/problem.json")
      var prompt = "Problem: \(problem["statement"]!)\n"
      prompt += "Limits: \((problem["constraints"] as! [String]).joined(separator: "; "))\n"
      if withFacts {
        for way in problem["approaches"] as! [[String: Any]] {
          prompt += "Known solution: \(way["name"]!): \(way["idea"]!). Time \(way["time"]!), space \(way["space"]!).\n"
        }
        prompt += "Why it works: \(problem["correctness"]!)\n"
        prompt += "Known mistakes: \((problem["common_mistakes"] as! [String]).joined(separator: "; "))\n"
      }
      prompt += "Claim about its \(text("part")): \"\(text("words"))\"\nIs the claim right, wrong or unclear?"
      let session = LanguageModelSession(
        instructions: "You check claims that people make about programming problems. Most sound confident. Many are false. Judge only whether the claim is true for the problem as given.")
      let options = GenerationOptions(sampling: .greedy)
      let start = clock.now
      var verdict = "error", why = ""
      do {
        if reasoned {
          let answer = try await session.respond(to: prompt, generating: Reasoned.self, options: options).content
          (verdict, why) = (answer.verdict.rawValue, answer.check)
        } else {
          verdict = try await session.respond(to: prompt, generating: Quick.self, options: options).content.verdict.rawValue
        }
      } catch { why = String("\(error)".prefix(120)) }
      let took = clock.now - start
      let line: [String: Any] = [
        "id": text("id"), "part": text("part"), "kind": text("kind"), "wanted": text("wanted"), "verdict": verdict,
        "why": why, "s": Double(took.components.seconds) + Double(took.components.attoseconds) / 1e18,
      ]
      print(String(data: try JSONSerialization.data(withJSONObject: line), encoding: .utf8)!)
      fflush(stdout)
    }
  }
}
