// coretext.swift: every tuning sentence shaped by CoreText, as native Mac apps do, against HarfBuzz. "-g sentence" prints glyphs with the letter each belongs to.
import Foundation
import CoreText
let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().path
let desc = (CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: root + "/fonts/LinguaFranklin.ttf") as CFURL) as! [CTFontDescriptor])[0]
let font = CTFontCreateWithFontDescriptor(desc, 100, nil)
func line(_ s: String) -> CTLine { CTLineCreateWithAttributedString(NSAttributedString(string: s, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font])) }
if CommandLine.arguments.count > 2 {
  let s = CommandLine.arguments[2], u = Array(s.utf16)
  for r in CTLineGetGlyphRuns(line(s)) as! [CTRun] {
    let n = CTRunGetGlyphCount(r); var g = [CGGlyph](repeating: 0, count: n), a = [CGSize](repeating: .zero, count: n), x = [CFIndex](repeating: 0, count: n)
    CTRunGetGlyphs(r, CFRange(), &g); CTRunGetAdvances(r, CFRange(), &a); CTRunGetStringIndices(r, CFRange(), &x)
    print((0..<n).map { "\(CTFontCopyNameForGlyph(font, g[$0]) as String? ?? "?")@\(x[$0])\(String(UnicodeScalar(u[x[$0]])!)):\(Int(a[$0].width))" }.joined(separator: " "))
  }
} else {
  let J = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: root + "/proofs/widths.json"))) as! [[Any]]; var ok = 0
  for j in J { let s = j[0] as! String, w = (j[1] as! NSNumber).doubleValue * 100, c = CTLineGetTypographicBounds(line(s), nil, nil, nil); if abs(w - c) < 1.5 { ok += 1 } else if J.count - ok < 6 { print(s, w, c) } }
  print("coretext", ok, "of", J.count, "match")
}
