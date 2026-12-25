# Lingua Franklin

Lingua Franklin is a font that translates English into Spanish. The text you type stays English. The font replaces the letters with Spanish ones through its OpenType substitution rules.

| You type | You see |
| --- | --- |
| My sister works in a hospital. | Mi hermana trabaja en un hospital. |
| My son loves strawberry ice cream. | A mi hijo le encanta el helado de fresa. |
| Do you still have that drill I lent you last year? | ¿Todavía tienes ese taladro que te presté el año pasado? |
| By the time we arrived, they had already eaten all the food. | Para cuando llegamos, ellos ya habían comido toda la comida. |

You can try it at https://workshop.generaltranslation.dev/lingua-franklin.

The translator is rule-based and rough. It handles short everyday sentences well, and it often makes mistakes in longer ones. The Spanish is Latin American and uses tú.

## Use

```css
@font-face { font-family: "Lingua Franklin"; src: url("LinguaFranklin.woff2"); }
p { font-family: "Lingua Franklin"; }
```

- The web font is 455 KB. It needs no script and no server.
- `font-variant-ligatures: no-contextual` turns the translation off.
- Safari draws ordinary spaces at full width whatever the font says, so gaps can come out double. A page can send U+202F for each space and U+2011 for each hyphen.
- Screen readers and copied text get the English.

## How accurate it is

The rules were frozen and then scored once on 200 sentences that a separate agent had written. Another agent, which had not written the rules, graded each result. No Spanish speaker has checked the grades.

| | Right | Understandable, with a mistake | Wrong | Needed to pass |
| --- | --- | --- | --- | --- |
| 100 short sentences | 91 | 7 | 2 | 80 right, at most 5 wrong |
| 100 longer casual sentences | 56 | 34 | 10 | 60 right, at most 15 wrong |

The short sentences passed. The longer sentences missed the pass mark by 4. `tests/bar2.md` holds the pass marks, which were set before the word list grew, and `tests/second-run.tsv` holds every sentence, result, grade and note.

Version 1 scored 129 of 160 on a different set of short sentences (`tests/first-run.tsv`).

## Limits

- The font knows 13,883 English word forms and 4,974 phrases. They cover 4,741 of the 5,000 most common entries in `tools/common.py`'s list. Any other word stays in English.
- It picks the sense of a word from the words around it and does not know what a sentence means. "The new manager seems nice" comes out as "parece bonito", which says that he looks pretty.
- Each line is translated alone, so a sentence that wraps loses its context at the break.
- Both test sets have now been read, so the next version needs a new one.

## How it works

`sources/rules.py` is a list of passes. The first ones join letters into words, and each word becomes a zero-width mark. Later passes choose between the readings of a word, put adjectives after nouns, make articles and adjectives agree, conjugate verbs and drop pronouns. The last pass writes the marks out as letters.

`sources/engine.py` compiles the passes into 2,331 substitution lookups. `sources/words.tsv`, `sources/phrases.txt` and `sources/lexicon.py` hold the vocabulary.

## Build and test

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python sources/build.py                                  # fonts/LinguaFranklin.ttf and .woff2
.venv/bin/python tests/translate.py "Where is the bathroom?"       # add -t to trace the passes
.venv/bin/python tests/score.py tests/dev.tsv                      # exact matches on the practice set
.venv/bin/python tests/browsers.py && node tools/browsers.cjs      # needs playwright-core
```

Chromium, WebKit and CoreText draw all 1,629 practice lines at the width HarfBuzz computes.

## License

The letters are Katagami Sans. The font is under the SIL Open Font License 1.1, in `OFL.txt`.
