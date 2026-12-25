# The second bar, fixed on 2026-12-24 before the word list grew

The question is whether the font can translate most casual sentences once it knows the 5,000 most common English words.

- `heldout2.tsv` holds 200 sentences written by a separate agent that did not know the vocabulary or the rules. Part A is 100 simple everyday sentences, like the first test. Part B is 100 longer casual sentences as adults write them to friends and coworkers. The person writing the rules does not open the file until they are frozen.
- `dev.tsv` holds 300 other sentences from the same brief and a different agent. They are for building, and their score is never reported as the result.
- A second agent, which did not write the rules, grades each output right, understandable or wrong, by the same definitions as `bar.md`.
- Pass, part A: at least 80% right and at most 5% wrong. Pass, part B: at least 60% right and at most 15% wrong.
- The first graded run is the one that is reported.

## Result

The first run was on 2026-12-24 with the font at commit 3a55f8d. `second-run.tsv` holds it.

- Part A: 91 right, 7 understandable, 2 wrong. Passed.
- Part B: 56 right, 34 understandable, 10 wrong. Missed the 60 needed.
