"""The 5,000 most common English word families, for the word list. Rank is the order of whole words in GPT-2's vocabulary, which was built from the most frequent strings in a large body of web text.
common.py tokenizer.json > tests/common.txt   (one family a line: the base form, then the other forms seen)"""
import json, re, subprocess, sys, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/sources'); import lexicon as lx
V = json.load(open(sys.argv[1]))['model']['vocab']; low = [k[1:] for k, i in sorted(V.items(), key=lambda x: x[1]) if re.fullmatch('Ġ[a-z]+', k)]
bad = set(subprocess.run([R + '/proofs/spell', 'en'], input='\n'.join(low), capture_output=True, text=True).stdout.split()); web2 = {w.strip() for w in open('/usr/share/dict/words')}
irr = {}
for l in lx.table(lx.VERBS): b, a, p = l[0].split(); irr.setdefault(a, b); irr.setdefault(p, b)
for b, p in lx.PLURAL.items(): irr[p] = b
for l in '''overcame overcome;arose arise;arisen arise;bore bear;borne bear;beat beat;beaten beat;bent bend;bet bet;bound bind;bled bleed;bred breed;burst burst;clung cling;crept creep;dealt deal;fled flee;forbade forbid;forbidden forbid;forgave forgive;forgiven forgive;ground grind;knelt kneel;laid lay;leapt leap;leant lean;lit light;meant mean;overthrown overthrow;proven prove;quit quit;rose rise;risen rise;sought seek;shook shake;shaken shake;shed shed;shot shoot;shrank shrink;shut shut;slid slide;spun spin;split split;spread spread;sprang spring;sprung spring;stuck stick;stung sting;struck strike;stricken strike;swore swear;sworn swear;swept sweep;swung swing;tore tear;torn tear;undergone undergo;underwent undergo;upheld uphold;wept weep;withdrew withdraw;withdrawn withdraw;woven weave;wove weave;wound wind;chose choose;thieves thief;criteria criterion;phenomena phenomenon;analyses analysis;crises crisis;theses thesis;bases base;feet foot;geese goose;lives life;calves calf;loaves loaf;better good;best good;worse bad;worst bad;further far;farther far;elder old;eldest old;less little;least little;did do;does do;done do;has have;had have;is be;are be;was be;were be;been be;am be;being be;an a;me i;him he;her she;us we;them they;his he;its it;our we;their they;my i;your you'''.split(';'): a, b = l.split(); irr[a] = b
ok = {w for w in low if w not in bad and (len(w) > 2 or w in 'a i am an as at be by do go he if in is it me my no of oh ok on or so to up us we ox ad tv ex hi'.split()) and (w in web2 or any(w.endswith(e) for e in ('s', 'ed', 'ing', 'er', 'est')) or len(w) > 3)}
def base(w):
    if w in irr: return irr[w]
    c = []
    if w.endswith('ies'): c += [w[:-3] + 'y']
    if w.endswith('es'): c += [w[:-2], w[:-1]]
    if w.endswith('s') and not w.endswith('ss'): c += [w[:-1]]
    if w.endswith('ied'): c += [w[:-3] + 'y']
    if w.endswith('ed'): c += [w[:-1], w[:-2]] + ([w[:-3]] if len(w) > 4 and w[-3] == w[-4] else [])
    if w.endswith('ing'): c += [w[:-3] + 'e', w[:-3]] + ([w[:-4]] if len(w) > 5 and w[-4] == w[-5] else [])
    return next((x for x in c if x in ok and len(x) > 2 and x in web2), w)
fam = {}
for w in low:
    if w in ok: fam.setdefault(base(w), []).append(w)
for b, ws in list(fam.items())[:int(sys.argv[2]) if len(sys.argv) > 2 else 5000]: print(b, *[w for w in ws if w != b])
