# Lingua Franklin

Lingua Franklin is a font that writes Spanish when you type English. The text stays English. The translation happens inside the font, in its OpenType substitution rules, as you type.

| You type | You see |
| --- | --- |
| My sister works in a hospital. | Mi hermana trabaja en un hospital. |
| My son loves strawberry ice cream. | A mi hijo le encanta el helado de fresa. |
| How old is your son? | ¿Cuántos años tiene tu hijo? |
| You will understand when you are older. | Entenderás cuando seas mayor. |

This is a rough version for short, everyday sentences. The Spanish is Latin American and uses tú. The web font is 181 KB. It needs no script and no server.

## How accurate it is

The rules were written against 596 sentences and then frozen. After that they were scored once, on 160 sentences written by a separate agent. Another agent, which had not written the rules, graded each result. No Spanish speaker has checked the grades.

| Grade | Sentences |
| --- | --- |
| Right | 129 of 160 (81%) |
| Understandable, with a mistake | 26 of 160 (16%) |
| Wrong | 5 of 160 (3%) |

`tests/bar.md` holds the pass rule, which was set before the first rule was written. `tests/first-run.tsv` holds every sentence, result and grade. Those 160 sentences have now been read, so the next version needs a new set.

## What it cannot do

- It knows about 930 nouns, 320 adjectives and 260 verbs. Any other word stays in English.
- Each line is translated alone, so a sentence that wraps loses its context at the break.
- Copied text and screen readers get the English.
- Safari draws ordinary spaces at full width whatever the font says, so gaps come out double. A page can send U+202F for each space and U+2011 for each hyphen, as `site/index.html` does.

## How it works

`sources/rules.py` is a list of passes. The first ones join letters into words, and each word becomes a zero-width mark. Later passes choose between the readings of a word, put adjectives after nouns, make articles and adjectives agree, conjugate verbs and drop pronouns. The last pass writes the marks out as letters. `sources/engine.py` compiles the passes into 1,085 lookups.

`font-variant-ligatures: no-contextual` turns the translation off.

## Build and test

```sh
python sources/build.py
python tests/translate.py "Where is the bathroom?"
python tests/browsers.py && node tools/browsers.cjs
node tools/page.cjs
```

The build needs `fonttools`, `brotli` and `uharfbuzz`, and it reads Katagami Sans from `~/repos/Katagami`. The browser checks need `playwright-core`. Shaped widths match HarfBuzz on all 596 tuning sentences in Chromium, in WebKit and in CoreText.

## License

The letters are Katagami Sans. The font is under the SIL Open Font License in `OFL.txt`.
