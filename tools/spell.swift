// spell.swift: which words does macOS's own dictionary reject? spell es < words. One word per line, prints the rejected ones.
import AppKit
let c = NSSpellChecker.shared, lang = CommandLine.arguments[1]
guard c.availableLanguages.contains(where: { $0.hasPrefix(lang) }), c.setLanguage(lang) else { print("no dictionary for", lang, c.availableLanguages); exit(1) }
c.automaticallyIdentifiesLanguages = false
while let w = readLine() { if c.checkSpelling(of: w, startingAt: 0, language: lang, wrap: false, inSpellDocumentWithTag: 0, wordCount: nil).length > 0 { print(w) } }
