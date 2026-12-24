# The bar, fixed on 2026-12-24 before any rule was written

The question is whether a font can translate simple English sentences it has never seen into Spanish well enough to build properly.

- `heldout.tsv` holds 160 everyday sentences written by a separate agent that did not know the vocabulary or the rules. The person writing the rules does not open it until they are frozen.
- A second agent, which did not write the rules, reads each English sentence and the font's output and gives one grade: right (correct Spanish a native speaker would accept), understandable (the meaning survives with a grammar or word-choice slip, or an English word left in), or wrong (the meaning is lost or changed).
- Go: at least 60% right and at most 15% wrong. Below 40% right: stop. Between the two: a judgment for Kevin.
- The first graded run is the one that is reported.
