"""score.py file.tsv...: how many outputs equal one of the listed answers. Lines are 'English <tab> answers' or 'id <tab> English <tab> answers', answers cut by ' | '. -v prints the misses."""
import sys, re, os; from concurrent.futures import ProcessPoolExecutor
PATH = sys.argv[sys.argv.index('-f') + 1] if '-f' in sys.argv else None; V = '-v' in sys.argv; F = None
def flat(s): return re.sub(r'\s+', ' ', re.sub(r'[¿?¡!.,;:"“”]', ' ', re.sub(r'\b(yo|tú|él|ella|usted|nosotros|nosotras|ellos|ellas|ustedes)\b(?! mism)', ' ', s.lower()))).strip()   # a dropped subject pronoun is the same sentence
def run(ts):
    global F
    from translate import Font
    F = F or (Font(PATH) if PATH else Font()); return [F.text(t) for t in ts]
def many(ts, n=8):
    "Shape a list of sentences on several cores, in order."
    k = max(1, len(ts) // n + 1); cut = [ts[i:i+k] for i in range(0, len(ts), k)]
    with ProcessPoolExecutor(n) as x: return [o for part in x.map(run, cut) for o in part]
if __name__ == '__main__':
    for p in [a for a in sys.argv[1:] if a.endswith('.tsv')]:
        rows = [l.rstrip('\n').split('\t') for l in open(p, encoding='utf-8')]; rows = [c[1:] if re.fullmatch(r'[a-z]\d+', c[0]) else c for c in rows]; rows = [c for c in rows if len(c) > 1 and c[1]]
        outs = many([c[0] for c in rows]); ok = 0
        for c, out in zip(rows, outs):
            hit = flat(out) in {flat(x) for x in c[1].split('|')}; ok += hit
            if V and not hit: print(c[0], '→', out, '  [', c[1][:170], ']')
        print(p, ok, 'of', len(rows))
