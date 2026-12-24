"""Does this build still print the same Spanish as the frozen one? same.py proofs/frozen.ttf"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate as t
A, B = t.Font(sys.argv[1]), t.Font(); L = [l.strip() for l in t.tuning() if l.strip()]; H = [l.rstrip('\n').split('\t') for l in open(t.R + '/tests/first-run.tsv')]; H = [r for r in H if r[0][:1] == 'h']
print('tuning', sum(A.text(s) == B.text(s) for s in L), 'of', len(L), '| held-out', sum(B.text(r[1]) == r[2] for r in H), 'of', len(H))
for s in [s for s in L if A.text(s) != B.text(s)][:6]: print(s, '|', A.text(s), '|', B.text(s))
