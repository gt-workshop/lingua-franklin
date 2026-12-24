#!/bin/zsh
# Build, translate the tuning sentences, and show only the lines that changed.
cd ${0:h}/.. && .venv/bin/python sources/build.py 2>&1 | /usr/bin/tail -3 | cut -c1-400 && { [ -f proofs/last.txt ] || touch proofs/last.txt; } && cat tests/tuning*.tsv > proofs/all.tsv && .venv/bin/python tests/translate.py proofs/all.tsv > proofs/now.txt && diff proofs/last.txt proofs/now.txt | /usr/bin/grep '^>' ; cp proofs/now.txt proofs/last.txt
