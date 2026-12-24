"""Build LinguaFranklin.ttf: Katagami Sans letters, plus an English to Spanish translator in its GSUB table."""
import os, re, sys, collections
from io import StringIO
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from engine import Engine, Names
import spanish as es, lexicon as lx
E = Engine(); T = E.tok; S = E.SET; TEXT = Names()                                  # TEXT: what a token finally prints
def lit(name, text): T(name); TEXT[name] = text; return name

# ---- the tokens ---------------------------------------------------------------
T('drop', 'cap', 'wb', 'we', 'unk', 'unkc', 'num', 'px0', 'cl0', 'mv0', 'mf0', 'mp0', 'cp', 'pz', 'start', 'startc', 'startq', 'startqc', 'startx', 'startxc'); FORMS = collections.defaultdict(list)       # english form -> [(kind, tokens)]
def form(f, kind, *toks): FORMS[f].append((kind, list(toks)))
SLOTS = 'pa0 ds0 av0 as1 as2 cd0 cs0 ns0 sl0 su0'.split(); T(*SLOTS)
FIN = 'pres pret impf fut cond imp sub2 subj'.split(); NONF = 'inf ger pp impc ppfs ppmp ppfp'.split(); T(*('f:'+x for x in FIN + NONF + ['B', '3', 'D', 'G', 'N', 'W']))
PER = '1s 2s 3m 3f 1p 3pm 3pf'.split(); T(*('p:'+x for x in PER + ['P', 'X', '3', '-']))
def noun_cluster(n): return ['pa0', 'ds0', n, 'av0', 'as1', 'as2', 'cd0', 'cs0']
def verb_cluster(v, f, p): return ['ns0', 'sl0', v, 'f:'+f, 'p:'+p, 'su0']
sets = collections.defaultdict(list)
def english_plural(w):
    if w in lx.PLURAL: return lx.PLURAL[w]
    h, _, t = w.rpartition(' '); h = h + ' ' if h else ''
    if t in lx.PLURAL: return h + lx.PLURAL[t]
    return h + (t[:-1] + 'ies' if re.search('[^aeiou]y$', t) else t + 'es' if re.search('(s|x|ch|sh|z)$', t) or t in ('potato', 'tomato') else t + 's')
for en, v in lx.table(lx.NOUNS):
    fl = v.split(); g = next(i for i, x in enumerate(fl) if x in 'mf' and i > 0); word, gen, flags = ' '.join(fl[:g]), fl[g], fl[g+1:]
    only_p = 'p' in flags; s, p = f'n:{en}', f'n:{en}:p'; forms = [(en, p if only_p else s, 'p' if only_p else 's')]
    if not only_p and 'u' not in flags: forms.append((english_plural(en), p, 'p'))
    if en == 'person': forms.append(('people2', p, 'p'))
    for f, t, num in forms:
        lit(t, ' ' + (word if num == 's' or only_p else es.plural(word))); c = gen + num; sets['N'+c].append(t); sets['N'].append(t)
        if 'a' in flags and num == 's': sets['Nel'].append(t)
        sets['Nh' if 'h' in flags else 'Nx'].append(t); [sets['N_'+k].append(t) for k in flags if k in 'jbti']
        form(f, 'N', *noun_cluster(t))
        if 'h' in flags and ' ' not in f: form(f + ("'" if f.endswith('s') else "'s"), 'N', *noun_cluster(t), 'poss')
T('poss')
AGR = ['ms', 'fs', 'mp', 'fp']
for en, v in lx.table(lx.ADJS):
    fl = v.split(); x = next((k for k in fl if k.startswith('x:')), None); words = [k for k in fl if not k.startswith('x:') and k not in ('e', 'b')]; a = f'a:{en}'; T(a)
    head = words[-1] if words[0] in ('más',) else words[0]; pre = ' ' + ' '.join(words[:-1] if words[0] == 'más' else []); pre = pre.rstrip() + ' '
    for k, w in zip(AGR, [head.replace('_', ' ')] * 4 if '_' in head else es.adjective(head)): lit(f'{a}:{k}', pre + w)
    sets['A'].append(a); sets['Ab' if 'b' in fl else 'Aa'].append(a); sets['Ae' if 'e' in fl else 'As'].append(a)
    if x: _, w, g = x.split(':'); lit(f'x:{en}', ' ' + w); sets['Ax'].append(a); sets['X'].append(f'x:{en}'); sets['Xf' if g == 'f' else 'Xm'].append(f'x:{en}')
    form(en, 'A', a)
for k, w in {'good': 'buen', 'bad': 'mal', 'great': 'gran', 'first': 'primer', 'third': 'tercer'}.items(): lit(f'a:{k}:short', ' ' + w)
VERBS = {}; VF = collections.defaultdict(list)                                    # VF: base -> its English forms
def add_verb(key, sp, flags=''):
    VERBS[key] = sp; T(key); sets['V'].append(key); [sets['V_'+c].append(key) for c in flags if c != '+']
    if key[0] == 'h' and sp.split()[0] in lx.REFLEX: sets['V_r'].append(key) if key not in sets['V_r'] else None
def third(b): return b[:-1] + 'ies' if re.search('[^aeiou]y$', b) else b + 'es' if re.search('(s|x|ch|sh|z|o)$', b) else b + 's'
def ing(b, dbl): return b[:-2] + 'ying' if b.endswith('ie') else b[:-1] + 'ing' if b.endswith('e') and not b.endswith('ee') else b + (b[-1] if dbl else '') + 'ing'
for l in lx.table(lx.VERBS):
    base, past, pp = l[0].split(); fl = l[1].split(); flags = ''.join(x for x in fl if len(x) == 1 and x != 'y'); sp = ' '.join(x for x in fl if len(x) > 1); key = 'v:' + base; add_verb(key, sp, flags)
    if past == 'x' or '-' in base: continue
    if base in ('do', 'have'): continue
    dbl = '+' in flags or base in ('get', 'put', 'cut', 'run', 'swim', 'sit', 'stop', 'win', 'plan', 'begin', 'forget')
    VF[base] = [(base, 'B', 'P'), (third(base), '3', '3'), (ing(base, dbl), 'G', '-')] + [(past, 'D', 'X')] * (past != base) + [(pp, 'N', '-')] * (pp not in (base, past))
    for w, a, b in VF[base]: form(w, 'V', *verb_cluster(key, a, b))
for v in lx.HIDDEN + 'bajar subir oler colgar cuidar tirar limpiar parar preguntar preocupar hacer pagar pensar mirar esperar pedir salir apurar llegar soñar'.split() + ['comer fuera']: add_verb('h:' + v, v)
add_verb('v:be', 'ser'); add_verb('h:tener', 'tener'); add_verb('h:hay', 'haber'); add_verb('h:llamar', 'llamar')
hv = 'v:have'; form('have', 'V', *verb_cluster(hv, 'B', 'P')); form('has', 'V', *verb_cluster(hv, '3', '3')); form('had', 'V', *verb_cluster(hv, 'D', 'X')); form('having', 'V', *verb_cluster(hv, 'G', '-'))
lit('c:que', ' que'); T('to', 'neg', 'poss', 'm:do', 'm:does', 'm:did', 'm:will', 'm:would', 'there', 'oclock', 'that', 'her', 'you', 'it')
for f, a, b in (('have to', 'B', 'P'), ('has to', '3', '3'), ('had to', 'D', 'X')): form(f, 'F', *verb_cluster(hv, a, b), 'c:que')
BE = {'am': ('pres', '1s'), 'is': ('pres', '3'), 'are': ('pres', 'P'), 'was': ('W', 'X'), 'were': ('W', 'P'), 'be': ('B', 'P'), 'been': ('N', '-'), 'being': ('G', '-')}
be = lambda w: verb_cluster('v:be', *BE[w])
for w in BE: form(w, 'F', *be(w))
PRON = dict(i='s:I', you='you', he='s:he', she='s:she', it='it', we='s:we', they='s:they'); T(*PRON.values(), 's:you', 's:it'); OBJ = dict(me='o:me', him='o:him', us='o:us', them='o:them'); T(*OBJ.values(), 'o:you', 'o:her', 'o:it')
for w, t in (PRON | OBJ | {'to': 'to', 'not': 'neg', 'do': 'm:do', 'does': 'm:does', 'did': 'm:did', 'will': 'm:will', 'would': 'm:would', 'that': 'that', 'her': 'her', "o'clock": 'oclock', 'there': 'there'}).items(): form(w, 'F', t)
form('doing', 'V', *verb_cluster('v:do', 'G', '-')); form('done', 'V', *verb_cluster('v:do', 'N', '-'))
MOD = {'can': ('h:poder', 'pres', 'X'), 'could': ('h:poder', 'cond', 'X'), 'may': ('h:poder', 'pres', 'X'), 'might': ('h:poder', 'cond', 'X'), 'should': ('h:deber', 'cond', 'X'), 'must': ('h:deber', 'pres', 'X')}
for w, a in MOD.items(): form(w, 'F', *verb_cluster(*a))
DET = dict(the='el la los las', a='un una unos unas', my='mi mi mis mis', your='tu tu tus tus', his='su su sus sus', our='nuestro nuestra nuestros nuestras', this='este esta estos estas', that_='ese esa esos esas', some='un_poco_de un_poco_de algunos algunas', any='- - - -', no='ningún ninguna ningún ninguna',
           many='mucho mucha muchos muchas', all='todo_el toda_la todos_los todas_las', every='cada cada todos_los todas_las', another='otro otra otros otras', howmany='cuánto cuánta cuántos cuántas', what='qué qué qué qué', few='unos_pocos unas_pocas unos_pocos unas_pocas', one='un una unos unas', both='ambos ambas ambos ambas', toomany='demasiado demasiada demasiados demasiadas', somany='tanto tanta tantos tantas', enough='suficiente suficiente suficientes suficientes', most='la_mayoría_del la_mayoría_de_la la_mayoría_de_los la_mayoría_de_las')
for d, fs in DET.items():
    T('d:'+d); sets['D'].append('d:'+d)
    for k, w in zip(AGR, fs.split()): lit(f'd:{d}:{k}', '' if w == '-' else ' ' + w.replace('_', ' '))
for w, d in {'the': 'the', 'a': 'a', 'an': 'a', 'my': 'my', 'your': 'your', 'his': 'his', 'its': 'his', 'their': 'his', 'our': 'our', 'this': 'this', 'these': 'this', 'those': 'that_', 'some': 'some', 'any': 'any', 'many': 'many', 'much': 'many', 'a lot of': 'many', 'lots of': 'many', 'all': 'all', 'all the': 'all', 'all my': 'all', 'every': 'every', 'each': 'every', 'another': 'another', 'how many': 'howmany', 'how much': 'howmany', 'which': 'what', 'what kind of': 'what',
             'a few': 'few', 'one': 'one', 'both': 'both', 'too many': 'toomany', 'too much': 'toomany', 'so many': 'somany', 'so much': 'somany', 'enough': 'enough', 'most of the': 'most'}.items(): form(w, 'D', 'pa0', 'd:'+d)
form('no', 'D', 'pa0', 'd:no'); lit('q:cuanto', ' cuánto')
WH = {'what': 'qué', 'where': 'dónde', 'when': 'cuándo', 'who': 'quién', 'why': 'por qué', 'how': 'cómo', 'how long': 'cuánto tiempo', 'how far': 'qué tan lejos', 'how often': 'con qué frecuencia', 'what time': 'a qué hora', 'how old': 'cuántos años', 'whose': 'de quién', 'what else': 'qué más', 'who else': 'quién más'}
for w, t in WH.items(): lit('w:'+w, ' ' + t); sets['WH'].append('w:'+w); form(w, 'F', 'w:'+w)
for w, t in {'what': 'lo que', 'where': 'donde', 'when': 'cuando', 'who': 'que', 'how': 'cómo', 'which': 'cuál'}.items(): lit('r:'+w, ' ' + t)
lit('w:cual', ' cuál'); sets['WH'].append('w:cual')
for kind, name in (('ADV', 'ADV'), ('LOC', 'LOC'), ('PREP', 'PREP'), ('CONJ', 'CONJ'), ('INTJ', 'INTJ'), ('CARDINAL', 'NUM'), ('NAMES', 'NAME')):
    for en, sp in lx.table(getattr(lx, kind)):
        t = f'{name}:{en}'
        if en in ('that', 'to', 'there') : continue
        lit(t, ' ' + sp); sets[name].append(t); form(en, name, t)
lit('PREP:to', ' a'); sets['PREP'].append('PREP:to'); lit('CONJ:that', ' que'); sets['CONJ'].append('CONJ:that'); lit('LOC:there', ' allí'); sets['LOC'].append('LOC:there')
for w, t in {'very': 'muy', 'too2': 'demasiado', 'so2': 'tan', 'quite': 'bastante', 'pretty2': 'bastante', 'really2': 'muy', 'more2': 'más', 'how2': 'qué tan'}.items(): lit('g:'+w, ' ' + t); sets['G'].append('g:'+w)
form('very', 'F', 'g:very'); form('quite', 'F', 'g:quite'); lit('g:mucho', ' mucho'); lit('g:mucha', ' mucha')
for t, w in {'t:no': 'no', 't:a': 'a', 't:de': 'de', 't:para': 'para', 't:esto': 'esto', 't:eso': 'eso', 't:yo': 'yo', 't:el': 'él', 't:ella': 'ella', 't:ellos': 'ellos', 't:tu': 'tú', 't:nosotros': 'nosotros', 't:uno': 'uno', 't:mi': 'mí', 't:ti': 'ti', 't:conmigo': 'conmigo', 't:contigo': 'contigo', 't:vamosa': 'vamos a', 't:sonlas': 'son las', 't:alas': 'a las', 't:eslas': 'las', 't:que': 'que', 't:algo': 'algo', 't:alguien': 'alguien', 't:dlm': 'de la mañana', 't:dlt': 'de la tarde', 't:dln': 'de la noche', 't:nadie': 'nadie', 't:todos': 'todos', 't:buentiempo': 'buen tiempo', 't:maltiempo': 'mal tiempo', 't:decompras': 'de compras', 't:anos': 'años', 't:razon': 'razón', 't:tarde': 'tarde', 't:aqui': 'aquí', 't:mio': 'mío', 't:hace': 'hace', 't:por': 'por', 't:al': 'al', 't:en': 'en', 't:hora': 'hora', 't:tanto': 'tanto', 't:tanta': 'tanta', 't:cln': ':', 't:antesde': 'antes de que', 't:despuesde': 'después de que', 't:hastaque': 'hasta que', 't:desdeque': 'desde que', 't:verdad': 'verdad', 't:unode': 'uno', 't:quien': 'quien'}.items(): lit(t, ' ' + w); sets['LIT'].append(t)
form("let's", 'F', 't:vamosa'); form('someone', 'F', 't:alguien'); form('somebody', 'F', 't:alguien'); form('anyone', 'F', 't:alguien'); form('nobody', 'F', 't:nadie'); form('everyone', 'F', 't:todos'); form('everybody', 'F', 't:todos'); form('mine', 'F', 't:mio')
for c, w in dict(me='me', te='te', lo='lo', la='la', le='le', nos='nos', los='los', les='les', se='se').items(): lit('c:'+c, ' ' + w); lit('e:'+c, w); sets['C'].append('c:'+c); sets['EN'].append('e:'+c)
for p, ch in (('qm', '?'), ('dot', '.'), ('com', ','), ('ex', '!'), ('cln', ':')): lit(p, ch)
sets['STOP'] = ['qm', 'dot', 'ex']; sets['NUM'].append('num')
sets['START'] = ['start', 'startc', 'startq', 'startqc', 'startx', 'startxc']; sets['STQ'] = ['startq', 'startqc']; sets['STN'] = ['start', 'startc', 'startx', 'startxc']; sets['STX'] = ['startx', 'startxc']
# people: a name keeps its letters, but the grammar may move it
for names, k in ((lx.WOMEN, 'NAMEf'), (lx.MEN, 'NAMEm')):
    for w in names.split():
        t = lit('NM:'+w, ' ' + w.capitalize()); sets['NAME'].append(t); sets['NM'].append(t); sets[k].append(t); form(w, 'NAME', 'pa0', t); form(w+"'s", 'NAME', 'pa0', t, 'poss')
# a man and a woman take different forms of the same noun: my teacher, mi maestra
sets['NF'], sets['NF+'], sets['NM_'], sets['NM+'] = [], [], [], []
for en, v in lx.table(lx.NOUNS):
    f = v.split(); g = next(i for i, x in enumerate(f) if x in 'mf' and i > 0); w = ' '.join(f[:g]); first, _, rest = w.partition(' ')
    if 'h' in f[g+1:] and f[g] == 'm' and en not in ('man', 'boy', 'father', 'dad', 'son', 'husband', 'uncle', 'brother', 'grandfather', 'grandpa', 'grandson', 'nephew', 'king', 'member', 'baby', 'parent', 'grandparent'):
        a = es.adjective(first); a = a if first.endswith(('o', 'or')) else [first, first, a[2], a[2]]; r = {'amigo': None}.get(rest, rest)
        if en == 'best friend': fs = ['mejor amiga', 'mejores amigas']
        elif en == 'boss': fs = ['jefa', 'jefas']
        elif en in ('dancer', 'boyfriend'): fs = ['bailarina', 'bailarinas'] if en == 'dancer' else ['novia', 'novias']
        else: fs = [a[1] + (' ' + rest if rest else ''), a[3] + (' ' + rest if rest else '')]
        for k, x, c in (('', fs[0], 'fs'), (':p', fs[1], 'fp')):
            t = lit(f'n:{en}{k}:f', ' ' + x); sets['NF'].append(f'n:{en}{k}'); sets['NF+'].append(t); [sets[q].append(t) for q in ('N', 'N'+c, 'Nh')]
            if 'j' in f: sets['N_j'].append(t)
# contractions
def contract(w, *parts): form(w, 'F', *[t for q in parts for t in (q if isinstance(q, list) else [q])])
wd = lambda w: FORMS[w][0][1]
for p in 'i you he she it we they'.split():
    contract(p + "'ll", wd(p), 'm:will'); contract(p + "'d", wd(p), 'm:would'); contract(p + {'i': "'m", 'he': "'s", 'she': "'s", 'it': "'s"}.get(p, "'re"), wd(p), be({'i': 'am', 'he': 'is', 'she': 'is', 'it': 'is'}.get(p, 'are')))
    if p not in ('he', 'she', 'it'): contract(p + "'ve", wd(p), verb_cluster(hv, 'B', 'P'))
for w in 'what where who how when'.split(): contract(w + "'s", 'w:'+w, be('is'))
contract("that's", 'that', be('is')); contract("there's", 'there', be('is')); contract("here's", 'LOC:here', be('is'))
for w, p in {"don't": ['m:do'], "doesn't": ['m:does'], "didn't": ['m:did'], "won't": ['m:will'], "wouldn't": ['m:would'], "can't": verb_cluster(*MOD['can']), 'cannot': verb_cluster(*MOD['can']), "couldn't": verb_cluster('h:poder', 'pret', 'X'), "shouldn't": verb_cluster(*MOD['should']), "mustn't": verb_cluster(*MOD['must']),
             "isn't": be('is'), "aren't": be('are'), "wasn't": be('was'), "weren't": be('were'), "haven't": verb_cluster(hv, 'B', 'P'), "hasn't": verb_cluster(hv, '3', '3'), "hadn't": verb_cluster(hv, 'D', 'X')}.items(): contract(w, p, 'neg')
# verb and particle: look for, get up. SPLIT holds the pairs that take an object in between: turn the light off
SPLIT = {}
for part in lx.PARTICLES.split(';'):
    w = part.split(); verb0, particle, sp, res = w[0], ' '.join(w[1:-2]), w[-2], w[-1]; key = 'h:' + sp
    if key not in VERBS: add_verb(key, sp)
    if verb0 not in VF: print('no verb', verb0); continue
    for f, a, b in VF[verb0]:
        if f'{f} {particle}' == 'worried about': continue
        extra = [] if res == '0' else [lit('t:'+res, ' '+res)]; contract(f'{f} {particle}', verb_cluster(key, a, b), *extra); sets['LIT'] += extra
        if res == '0' and particle in ('on', 'off', 'up', 'down', 'back', 'out', 'away'): SPLIT.setdefault(particle, []).append(f)
add_verb('h:nacer', 'nacer'); add_verb('h:recibir', 'recibir')
for w in ('was born', 'were born'): contract(w, verb_cluster('h:nacer', 'pret', 'X'))
# phrases whose verb changes: fall in love, get married, be able to, be back, used to, feel like
fv = lambda b: VF[b]
for f, a, b in fv('fall'): contract(f + ' in love with', verb_cluster('h:enamorar', a, b), lit('t:de', ' de')); contract(f + ' in love', verb_cluster('h:enamorar', a, b)); contract(f + ' asleep', verb_cluster('v:sleep', a, b))
for f, a, b in fv('get'): contract(f + ' married', verb_cluster('h:casar', a, b)); contract(f + ' lost', verb_cluster('v:lose', a, b))
for f, a, b in fv('feel'): contract(f + ' like', verb_cluster('h:tener', a, b), lit('t:ganasde', ' ganas de'))
for w in BE: contract(w + ' able to', verb_cluster('h:poder', *BE[w])); contract(w + ' back', verb_cluster('h:volver', *BE[w]))
SPLIT['back'] += list(BE); T('m:used'); contract('used to', ['m:used'])
for f, a, b in (('have', 'B', 'P'), ('has', '3', '3'), ('had', 'D', 'X'), ('having', 'G', '-')):
    for t in ('a good time', 'a great time'): contract(f'{f} {t}', verb_cluster('h:divertir', a, b))
for w, t in {'yours': 'tuyo', 'hers': 'suyo', 'ours': 'nuestro', 'theirs': 'suyo', 'mine': 'mío'}.items(): lit('mi:'+w, ' ' + t); lit('el:'+w, ' el ' + t); sets['MI'].append('mi:'+w); sets['EL'].append('el:'+w); sets['LIT'] += ['mi:'+w, 'el:'+w]; FORMS.pop(w, None); form(w, 'F', 'mi:'+w)
lit('t:anyone', ' alguien'); sets['LIT'].append('t:anyone')
for w in ('anyone', 'anybody'): FORMS.pop(w, None); form(w, 'F', 'pa0', 't:anyone')
for w, t in (('someone', 't:alguien'), ('somebody', 't:alguien'), ('nobody', 't:nadie'), ('everyone', 't:todos'), ('everybody', 't:todos')): FORMS[w] = [('F', ['pa0', t])]
form('most', 'D', 'pa0', 'd:most'); form('most', 'F', 'g:more2'); add_verb('v:ser', 'ser'); add_verb('h:preferir', 'preferir')
for p in 'i you he she we they'.split():
    for w in (f"{p}'d", f'{p} would'): contract(f'{w} rather', PRON[p], verb_cluster('h:preferir', 'cond', 'X'))
for f, a, b in (('have', 'B', 'P'), ('has', '3', '3'), ('had', 'D', 'X'), ('having', 'G', '-')): contract(f + ' a lot of fun', verb_cluster('h:divertir', a, b), 'ADV:a lot')
contract('do you mind if', lit('t:teimporta', ' te importa si')); lit('t:deque', ' de que'); lit('t:bien', ' bien'); lit('t:mas', ' más'); sets['LIT'] += ['t:deque', 't:teimporta']
form('which one', 'F', 'w:cual'); lit('w:cuales', ' cuáles'); sets['WH'].append('w:cuales')
# set phrases built from tokens
P = lambda w, *t: contract(w, *t)
for w, a, b in (('have', 'B', 'P'), ('has', '3', '3'), ('had', 'D', 'X'), ('having', 'G', '-')):
    for m, v in (('breakfast', 'desayunar'), ('lunch', 'almorzar'), ('dinner', 'cenar'), ('fun', 'divertir')): P(f'{w} {m}', verb_cluster('h:'+v, a, b))
for w, a, b in (('eat', 'B', 'P'), ('eats', '3', '3'), ('ate', 'D', 'X'), ('eating', 'G', '-'), ('eaten', 'N', '-')):
    for m, v in (('breakfast', 'desayunar'), ('lunch', 'almorzar'), ('dinner', 'cenar')): P(f'{w} {m}', verb_cluster('h:'+v, a, b))
for w, a, b in (('take', 'B', 'P'), ('takes', '3', '3'), ('took', 'D', 'X'), ('taking', 'G', '-')): P(f'{w} a shower', verb_cluster('h:duchar', a, b))
for w, a, b in (('go', 'B', 'P'), ('goes', '3', '3'), ('went', 'D', 'X'), ('going', 'G', '-')): P(f'{w} to bed', verb_cluster('h:acostar', a, b)); P(f'{w} shopping', verb_cluster('v:go', a, b), 't:decompras'); P(f'{w} to sleep', verb_cluster('v:sleep', a, b))
P('years old', noun_cluster('n:year:p')); P('year old', noun_cluster('n:year'))
P('shopping', verb_cluster('v:buy', 'G', '-'))

for w in ('see', 'have', 'be', 'am'): FORMS[w + '!'] = FORMS[w]
# ---- words into tokens --------------------------------------------------------
LET = "abcdefghijklmnopqrstuvwxyz'-"; DIG = '0123456789'
RAW = {}
for f in list(FORMS):
    for w in f.split(): RAW.setdefault(w, T('W:'+w))
    if ' ' in f: RAW[f] = T('W:'+f)
S.update(sets); S['P'] = ['p:'+x for x in PER + ['P', 'X', '3', '-']]; S['Pu'] = ['p:P', 'p:X', 'p:3']; S['O'] = ['o:me', 'o:you', 'o:him', 'o:her', 'o:it', 'o:us', 'o:them']; S['SUB'] = ['s:I', 's:you', 's:he', 's:she', 's:it', 's:we', 's:they']; S['M'] = ['m:used', 'm:do', 'm:does', 'm:did', 'm:will', 'm:would']; S['DO'] = S['M'][1:4]
S['MODV'] = ['h:poder', 'h:deber', 'h:preferir']; S['F'] = ['f:'+x for x in FIN + NONF + ['B', '3', 'D', 'G', 'N', 'W']]; S['FF'] = ['f:'+x for x in FIN if x != 'imp']; S['AND'] = ['CONJ:and', 'CONJ:or']; S['RAW'] = ['W:'+f for f in RAW]; S['UNK'] = ['unk', 'unkc']; S['PQ'] = ['p:'+x for x in PER + ['P', 'X', '3']]
S['MAIN'] = [t for k in 'V N A D WH ADV LOC PREP CONJ INTJ NUM NAME G LIT O SUB M UNK START STOP'.split() for t in S[k]] + 'to neg poss that her you it there oclock c:que com cln h:hay'.split()
for k in S: S[k] = [t.replace(' ', '_') for t in S[k]]
import rules
def base_font():
    "Katagami Sans at one weight, Latin only. Kept in proofs/ so a rebuild skips this step."
    os.makedirs(f'{ROOT}/proofs', exist_ok=True); p = f'{ROOT}/proofs/base.ttf'
    if os.path.exists(p): return TTFont(p)
    font = instantiateVariableFont(TTFont(os.path.expanduser('~/repos/Katagami/fonts/sans/KatagamiSans[wght].ttf')), {'wght': 500})
    o = subset.Options(); o.layout_features = ['kern']; o.name_IDs = ['*']; o.notdef_outline = True; sb = subset.Subsetter(o); sb.populate(unicodes=[*range(32, 127), *map(ord, 'áéíóúñüÁÉÍÓÚÑÜ¿¡’‘“”–…€')]); sb.subset(font)
    font.save(p); return TTFont(p)
def main():
    font = base_font()
    for t in font['cmap'].tables:
        if t.isUnicode(): t.cmap[0x202F], t.cmap[0x2011] = t.cmap[32], t.cmap[45]      # WebKit redraws a typed space at full width and lays lines out a word at a time; a page can send these unbreakable forms instead
    cm = font.getBestCmap(); real = lambda ch: cm[ord(ch)]
    rules.letters(E, real, LET, DIG, RAW); rules.expand(E, FORMS, RAW, SPLIT); rules.grammar(E, TEXT, VERBS, lit); rules.write(E, TEXT, VERBS, real)
    order = font.getGlyphOrder(); new = list(E.glyph.values()) + ['gap']; from fontTools.ttLib.tables._g_l_y_f import Glyph
    font.setGlyphOrder(order + new)
    for g in new: font['glyf'][g] = Glyph(); font['hmtx'][g] = (font['hmtx']['space'][0] if g == 'gap' else 0, 0)
    base = [g for g in order if g != '.notdef'] + ['gap']; fea = '@BASE = [' + ' '.join(base) + '];\n' + E.fea(); os.makedirs(f'{ROOT}/proofs', exist_ok=True); open(f'{ROOT}/proofs/engine.fea', 'w').write(fea)
    if 'GDEF' in font: del font['GDEF']
    if 'GSUB' in font: del font['GSUB']
    addOpenTypeFeaturesFromString(font, fea, tables=['GSUB', 'GDEF'])
    for r in font['name'].names:
        if r.nameID in (1, 3, 4, 6, 16): r.string = {6: 'LinguaFranklin-Regular', 4: 'Lingua Franklin'}.get(r.nameID, 'Lingua Franklin')
    os.makedirs(f'{ROOT}/fonts', exist_ok=True); font.save(f'{ROOT}/fonts/LinguaFranklin.ttf'); import json; json.dump({v: k for k, v in E.glyph.items()}, open(f'{ROOT}/proofs/tokens.json', 'w'))
    font['post'].formatType = 3.0; font.flavor = 'woff2'; font.save(f'{ROOT}/site/LinguaFranklin.woff2')
    print(len(font.getGlyphOrder()), 'glyphs', len(font['GSUB'].table.LookupList.Lookup), 'lookups', os.path.getsize(f'{ROOT}/fonts/LinguaFranklin.ttf')//1024, 'KB ttf', os.path.getsize(f'{ROOT}/site/LinguaFranklin.woff2')//1024, 'KB woff2')
if __name__ == '__main__': main()
