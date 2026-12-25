"""Build LinguaFranklin.ttf: Katagami Sans letters, plus an English to Spanish translator in its GSUB table."""
import os, re, sys, collections
from io import StringIO
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from engine import Engine, Names
from fontTools.otlLib.builder import AnySubstBuilder
def can_add(self, mapping):
    "fontTools rescans a lookup's whole mapping for every line added to it. This looks only at the lines that are new since the last call."
    if mapping is None: return True
    n, multi, liga = getattr(self, 'seen_', (0, False, False)); items = reversed(self.mapping.items())
    for _ in range(len(self.mapping) - n):
        k, v = next(items)
        if k[0] != self.SUBTABLE_BREAK_: multi, liga = multi or len(v) > 1, liga or len(k) > 1
    self.seen_ = (len(self.mapping), multi, liga)
    return not (multi and any(len(k) > 1 for k in mapping)) and not (liga and any(len(v) > 1 for v in mapping.values()))
AnySubstBuilder.can_add_mapping = can_add
import spanish as es, lexicon as lx
E = Engine(); T = E.tok; S = E.SET; TEXT = Names()                                  # TEXT: what a token finally prints
def lit(name, text): T(name); TEXT[name] = text; return name

# ---- the tokens ---------------------------------------------------------------
T('drop', 'cap', 'wb', 'we', 'unk', 'unkc', 'num', 'numy', 'px0', 'cl0', 'mv0', 'mf0', 'mp0', 'cp', 'pz', 'start', 'startc', 'startq', 'startqc', 'startx', 'startxc'); FORMS = collections.defaultdict(list)       # english form -> [(kind, tokens)]
def form(f, kind, *toks): FORMS[f].append((kind, list(toks)))
SLOTS = 'pa0 ds0 av0 as1 as2 cd0 cs0 ns0 sl0 su0'.split(); T(*SLOTS)
FIN = 'pres pret impf fut cond imp sub2 subj isub'.split(); NONF = 'inf ger pp impc ppfs ppmp ppfp'.split(); T(*('f:'+x for x in FIN + NONF + ['B', '3', 'D', 'G', 'N', 'W']))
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
        if 'h' in flags and ' ' not in f and f.endswith('s'): form(f + "'", 'N', *noun_cluster(t), 'poss')
T('poss')
AGR = ['ms', 'fs', 'mp', 'fp']
for en, v in lx.table(lx.ADJS):
    fl = v.split(); x = next((k for k in fl if k.startswith('x:')), None); words = [k for k in fl if not k.startswith('x:') and k not in ('e', 'b')]; a = f'a:{en}'; T(a)
    head = words[-1] if words[0] in ('más',) else words[0]; pre = ' ' + ' '.join(words[:-1] if words[0] == 'más' else []); pre = pre.rstrip() + ' '
    for k, w in zip(AGR, [head.replace('_', ' ').rstrip()] * 4 if '_' in head else es.adjective(head)): lit(f'{a}:{k}', pre + w)
    sets['A'].append(a); sets['Ab' if 'b' in fl else 'Aa'].append(a); sets['Ae' if 'e' in fl else 'As'].append(a)
    if x: _, w, g = x.split(':'); lit(f'x:{en}', ' ' + w); sets['Ax'].append(a); sets['X'].append(f'x:{en}'); sets['Xf' if g == 'f' else 'Xm'].append(f'x:{en}')
    form(en, 'A', a)
for k, w in {'good': 'buen', 'bad': 'mal', 'great': 'gran', 'first': 'primer', 'third': 'tercer'}.items(): lit(f'a:{k}:short', ' ' + w)
TILDE = []; LATER = []; VERBS = {}; VF = collections.defaultdict(list)                                    # VF: base -> its English forms
def add_verb(key, sp, flags=''):
    VERBS[key] = sp; T(key); sets['V'].append(key); [sets['V_'+c].append(key) for c in flags if c not in '+~']
    if key[0] == 'h' and key[-1] != '#' and sp.split()[0] in lx.REFLEX: sets['V_r'].append(key) if key not in sets['V_r'] else None
def third(b): return b[:-1] + 'ies' if re.search('[^aeiou]y$', b) else b + 'es' if re.search('(s|x|ch|sh|z|o)$', b) else b + 's'
def ing(b, dbl):
    dbl = dbl and b[-1] not in 'wxy'
    return b[:-2] + 'ying' if b.endswith('ie') else b[:-1] + 'ing' if b.endswith('e') and not b.endswith('ee') else b + (b[-1] if dbl else '') + 'ing'
for l in lx.table(lx.VERBS):
    base, past, pp = l[0].split(); fl = l[1].split(); flags = ''.join(c for x in fl if len(x) == 1 or re.fullmatch('[a-z]?[+~]+', x) for c in x if c != 'y'); sp = ' '.join(x for x in fl if len(x) > 1 and not re.fullmatch('[a-z]?[+~]+', x)); key = 'v:' + base; sp, _, tail = sp.partition(' '); add_verb(key, sp, flags); tail = [lit('+:' + tail, ' ' + tail)] if tail else []
    if past == 'x' or '-' in base: continue
    if base in ('do', 'have'): continue
    dbl = '+' in flags or base in ('get', 'put', 'cut', 'run', 'swim', 'sit', 'stop', 'win', 'plan', 'begin', 'forget')
    VF[base] = [(base, 'B', 'P'), (third(base), '3', '3'), (ing(base, dbl), 'G', '-')] + [(past, 'D', 'X')] * (past != base) + [(pp, 'N', '-')] * (pp not in (base, past))
    for w, a, b in VF[base]:
        if '~' in flags and a in 'B3': LATER.append((w, a, [*verb_cluster(key, a, b), *tail]))
        else: form(w, 'V', *verb_cluster(key, a, b), *tail)      # ~ marks a verb whose plain form is nearly always a noun or an adjective
for v in lx.HIDDEN + 'vencer notar arrancar mudar bajar subir oler colgar cuidar tirar limpiar parar preguntar preocupar hacer pagar pensar mirar esperar pedir salir apurar llegar soñar'.split() + ['comer fuera']: add_verb('h:' + v, v)
add_verb('h:contar', 'contar', 'd'); add_verb('h:saber', 'saber'); add_verb('v:be', 'ser'); add_verb('h:tener', 'tener'); add_verb('h:hay', 'haber'); add_verb('h:llamar', 'llamar')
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
           many='mucho mucha muchos muchas', all='todo_el toda_la todos_los todas_las', allp='todo toda todos todas', every='cada cada todos_los todas_las', another='otro otra otros otras', couple='un_par_de un_par_de un_par_de un_par_de', bunch='un_montón_de un_montón_de un_montón_de un_montón_de', howmany='cuánto cuánta cuántos cuántas', what='qué qué qué qué', few='unos_pocos unas_pocas unos_pocos unas_pocas', one='un una unos unas', both='ambos ambas ambos ambas', toomany='demasiado demasiada demasiados demasiadas', somany='tanto tanta tantos tantas', enough='suficiente suficiente suficientes suficientes', most='la_mayoría_del la_mayoría_de_la la_mayoría_de_los la_mayoría_de_las')
for d, fs in DET.items():
    T('d:'+d); sets['D'].append('d:'+d)
    for k, w in zip(AGR, fs.split()): lit(f'd:{d}:{k}', '' if w == '-' else ' ' + w.replace('_', ' '))
for w, d in {'the': 'the', 'a': 'a', 'an': 'a', 'my': 'my', 'your': 'your', 'his': 'his', 'its': 'his', 'their': 'his', 'our': 'our', 'this': 'this', 'these': 'this', 'those': 'that_', 'some': 'some', 'any': 'any', 'many': 'many', 'much': 'many', 'a lot of': 'many', 'lots of': 'many', 'all': 'all', 'all the': 'all', 'every': 'every', 'each': 'every', 'another': 'another', 'how many': 'howmany', 'how much': 'howmany', 'which': 'what', 'what kind of': 'what',
             'a few': 'few', 'one': 'one', 'both': 'both', 'too many': 'toomany', 'too much': 'toomany', 'so many': 'somany', 'so much': 'somany', 'enough': 'enough', 'most of the': 'most', 'a couple of': 'couple', 'a couple': 'couple', 'a bunch of': 'bunch', 'a ton of': 'bunch', 'tons of': 'bunch', 'plenty of': 'many', 'loads of': 'many', 'the whole': 'all', 'a whole': 'a', 'some of the': 'some'}.items(): form(w, 'D', 'pa0', 'd:'+d)
for w, d in {'my whole': 'my', 'your whole': 'your', 'his whole': 'his', 'our whole': 'our', 'their whole': 'his'}.items(): form(w, 'D', 'pa0', 'd:allp', 'ds0', 'd:' + d)
form('no', 'D', 'pa0', 'd:no'); lit('q:cuanto', ' cuánto')
WH = {'what': 'qué', 'where': 'dónde', 'when': 'cuándo', 'who': 'quién', 'why': 'por qué', 'how': 'cómo', 'how long': 'cuánto tiempo', 'how far': 'qué tan lejos', 'how often': 'con qué frecuencia', 'what time': 'a qué hora', 'how old': 'cuántos años', 'whose': 'de quién', 'what else': 'qué más', 'who else': 'quién más', 'which way': 'por dónde'}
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
for c, w in dict(me='me', te='te', lo='lo', lom='lo', la='la', le='le', nos='nos', los='los', las='las', les='les', se='se').items(): lit('c:'+c, ' ' + w); lit('e:'+c, w); sets['C'].append('c:'+c); sets['EN'].append('e:'+c)
for p, ch in (('qm', '?'), ('dot', '.'), ('com', ','), ('ex', '!'), ('cln', ':'), ('scl', ';')): lit(p, ch)
sets['STOP'] = ['qm', 'dot', 'ex', 'scl']; sets['NUM'] += ['num', 'numy']
sets['START'] = ['start', 'startc', 'startq', 'startqc', 'startx', 'startxc']; sets['STQ'] = ['startq', 'startqc']; sets['STN'] = ['start', 'startc', 'startx', 'startxc']; sets['STX'] = ['startx', 'startxc']
# people: a name keeps its letters, but the grammar may move it
for names, k in ((lx.WOMEN, 'NAMEf'), (lx.MEN, 'NAMEm')):
    for w in names.split():
        t = lit('NM:'+w, ' ' + w.capitalize()); sets['NAME'].append(t); sets['NM'].append(t); sets[k].append(t); form(w, 'NAME', 'pa0', t)
for w, out in (('father christmas', 'Papá Noel'), ('santa claus', 'Santa Claus'), ('santa', 'Santa')): t = lit('NM:'+w, ' ' + out); sets['NAME'].append(t); sets['NM'].append(t); sets['NAMEm'].append(t); form(w, 'NAME', 'pa0', t)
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
            if f'n:{en}{k}' not in TEXT: continue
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
    w = part.split(); verb0, particle, sp, res = w[0], ' '.join(w[1:-2]), w[-2], w[-1]; key = 'h:' + sp + '=' * (verb0 in ('put', 'set')); sets['PUT='] += [key] * (key[-1] == '=' and key not in sets['PUT='])
    if key not in VERBS: add_verb(key, sp)
    if verb0 not in VF: print('no verb', verb0); continue
    for f, a, b in VF[verb0]:
        if f'{f} {particle}' == 'worried about': continue
        extra = [] if res == '0' else [lit('t:'+res, ' '+res)]; contract(f'{f} {particle}', verb_cluster(key, a, b), *extra); sets['LIT'] += extra
        if res == '0' and w[0] + ' ' + particle not in 'get up;go out;go back;come back;go in;come in;grow up;hurry up;sit down;stand up;lie down;get back;get on;get off;run out;eat out;fall off;fall down;go away;run away;dress up'.split(';') and particle in ('on', 'off', 'up', 'down', 'back', 'out', 'away'): SPLIT.setdefault(particle, []).append(f)
add_verb('h:nacer', 'nacer'); add_verb('h:recibir', 'recibir')
for w in ('was born', 'were born'): contract(w, verb_cluster('h:nacer', 'pret', 'X'))
# phrases whose verb changes: fall in love, get married, be able to, be back, used to, feel like
fv = lambda b: VF[b]
for f, a, b in fv('fall'): contract(f + ' in love with', verb_cluster('h:enamorar', a, b), lit('t:de', ' de')); contract(f + ' in love', verb_cluster('h:enamorar', a, b)); contract(f + ' asleep', verb_cluster('v:sleep', a, b))
for f, a, b in fv('get'): contract(f + ' married', verb_cluster('h:casar', a, b)); contract(f + ' lost', verb_cluster('v:lose', a, b))
for f, a, b in fv('feel'): contract(f + ' like', verb_cluster('h:tener', a, b), lit('t:ganasde', ' ganas de'))
for w in BE: contract(w + ' back', verb_cluster('h:volver', *BE[w]))
SPLIT['back'] += list(BE); T('m:used'); contract('used to', ['m:used']); lit('a:used_to', ' acostumbrado')
for f, a, b in (('have', 'B', 'P'), ('has', '3', '3'), ('had', 'D', 'X'), ('having', 'G', '-')):
    for t in ('a good time', 'a great time'): contract(f'{f} {t}', verb_cluster('h:divertir', a, b))
for w, t in {'yours': 'tuyo', 'hers': 'suyo', 'ours': 'nuestro', 'theirs': 'suyo', 'mine': 'mío'}.items(): lit('mi:'+w, ' ' + t); lit('el:'+w, ' el ' + t); sets['MI'].append('mi:'+w); sets['EL'].append('el:'+w); sets['LIT'] += ['mi:'+w, 'el:'+w]; FORMS.pop(w, None); form(w, 'F', 'mi:'+w)
for w, fs in {'mine': 'mío mía míos mías', 'yours': 'tuyo tuya tuyos tuyas', 'hers': 'suyo suya suyos suyas', 'ours': 'nuestro nuestra nuestros nuestras', 'theirs': 'suyo suya suyos suyas'}.items():
    for k, x, a in zip(AGR, fs.split(), 'el la los las'.split()): lit(f'mi:{w}:{k}', ' ' + x); lit(f'el:{w}:{k}', f' {a} {x}'); sets['LIT'] += [f'mi:{w}:{k}', f'el:{w}:{k}']
lit('CONJ:ni', ' ni'); sets['CONJ'].append('CONJ:ni'); lit('t:dlc', ' de la ciudad'); sets['LIT'].append('t:dlc')
# the red one: a noun that prints nothing, and takes the gender of the noun it stands for
for t, k in (('n:one', 'ms'), ('n:one:f', 'fs'), ('n:ones', 'mp'), ('n:ones:f', 'fp')): lit(t, ''); [sets[q].append(t) for q in ('N', 'N' + k, 'Nx')]
form('ones', 'N', *noun_cluster('n:ones'))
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
lit('t:porx', ' por'); lit('t:enx', ' en'); lit('t:encasax', ' en casa')
# ---- phrases.txt: run out of, let me know, change your mind
S_OF = {'have': [('have', 'B', 'P'), ('has', '3', '3'), ('had', 'D', 'X'), ('having', 'G', '-')], 'do': [('do', 'B', 'P'), ('does', '3', '3'), ('did', 'D', 'X'), ('doing', 'G', '-'), ('done', 'N', '-')]}
for l in open(os.path.join(ROOT, 'sources', 'phrases.txt'), encoding='utf-8'):
    if l[0] == '#' or not l.strip(): continue
    en, sp, rest = (x.strip() for x in l.split(';')); split = en.endswith('*'); en = en.rstrip('* '); w0, _, tail = en.partition(' ')
    if sp == 'x': continue
    mark = sp[-1] if sp[-1] in '!@#' else ''; v, _, more = sp.rstrip('!@#').partition(' '); key = 'h:' + v + mark + '=' * (w0 in ('put', 'shut', 'cut', 'set', 'let', 'hit', 'quit', 'spread', 'hurt')); more = [lit('+:' + more, ' ' + more)] if more else []
    if key not in VERBS: add_verb(key, v, {'!': 'r', '@': 'd'}.get(mark, '')); sets['PUT='] += [key] * key.endswith('=')
    toks = more + [t if t[0] != '=' else lit('+:' + t[1:], ' ' + t[1:].replace('_', ' ')) for t in (t if t[0] == '=' or ':' in t or t in ('neg', 'to') else lit('t:' + t, ' ' + t) for t in rest.split())]
    sets['LIT'] += [t for t in toks if t.startswith('t:')]
    if not (S_OF.get(w0) or VF.get(w0)): print('no verb for the phrase', en)
    if w0 in ('run', 'come', 'become'): sets['RUNV'].append(key)
    for f, a, b in S_OF.get(w0) or VF[w0]:
        if tail: FORMS.pop(f'{f} {tail}', None); contract(f'{f} {tail}', verb_cluster(key, a, b), *toks)
        else: FORMS[f] = [x for x in FORMS[f] if x[0] != 'V']; form(f, 'V', *verb_cluster(key, a, b), *toks)
        if split: SPLIT.setdefault(tail, []).append(f)
sets['LIT'] = list(dict.fromkeys(sets['LIT']))
# myself, yourself: a reflexive after its verb, "él mismo" elsewhere
for w, (a, b) in {'myself': ('yo mismo', 'mí mismo'), 'yourself': ('tú mismo', 'ti mismo'), 'himself': ('él mismo', 'sí mismo'), 'herself': ('ella misma', 'sí misma'), 'itself': ('en sí', 'sí mismo'), 'ourselves': ('nosotros mismos', 'nosotros mismos'), 'themselves': ('ellos mismos', 'sí mismos')}.items():
    FORMS.pop(w, None); form(w, 'F', T('self:' + w)); lit('own:' + w, ' ' + a); lit('pown:' + w, ' ' + b); sets['SELF'].append('self:' + w); sets['OWN'].append('own:' + w); sets['POWN'].append('pown:' + w); sets['LIT'] += ['own:' + w, 'pown:' + w]
T('o:self', 's:guys', 'o:guys', 'guys', 't:supposedto', 't:ableto', 't:allowedto', 't:goingto')
for w in ('you guys', 'you all', "y'all", 'you two', 'all of you', 'both of you'): FORMS.pop(w, None); form(w, 'F', 'guys')
FORMS['supposed to'] = [('F', ['t:supposedto'])]; form('able to', 'F', 't:ableto'); form('allowed to', 'F', 't:allowedto')
for a, w in {'t:sesupone': 'se supone que', 't:sesuponia': 'se suponía que', 't:nosesupone': 'no se supone que', 't:nosesuponia': 'no se suponía que', 't:ojala': 'ojalá', 't:mejorno': 'mejor no', 't:deloque': 'de lo que', 't:comosi': 'como si', 't:yano': 'ya no', 't:yaque': 'ya que', 't:locual': 'lo que', 't:lomejor': 'lo mejor', 't:lopeor': 'lo peor', 't:lomismo': 'lo mismo', 't:lounico': 'lo único', 't:loprimero': 'lo primero', 't:loultimo': 'lo último', 't:sentido': 'sentido', 't:teimportaria': 'te importaría', 't:noverdad': 'no', 't:sin': 'sin', 't:nosedebe': 'mejor no', 't:tepone': 'te'}.items(): lit(a, ' ' + w); sets['LIT'].append(a)
for w, a in {'the best thing': 't:lomejor', 'the worst thing': 't:lopeor', 'the same thing': 't:lomismo', 'the only thing': 't:lounico', 'the first thing': 't:loprimero', 'the last thing': 't:loultimo', "let's not": 't:mejorno', 'i wish': 't:ojala', 'would you mind': 't:teimportaria', 'as if': 't:comosi', 'as though': 't:comosi'}.items(): FORMS.pop(w, None); contract(w, a)
contract("can't help it", verb_cluster(*MOD['can']), 'neg', verb_cluster(add_verb('h:evitar', 'evitar') or 'h:evitar', 'inf', '-'), 'o:it'); contract('such a', 'pa0', 'd:a', 'g:so2'); contract('such an', 'pa0', 'd:a', 'g:so2')
contract('been meaning to', verb_cluster('v:want', 'N', '-'), 'to'); contract('meant to', verb_cluster('v:want', 'D', 'X'), 'to')
for w in ("the point of", 'the use of'): contract("what's " + w, lit('w:quesentido', ' qué sentido tiene')); contract("what is " + w, 'w:quesentido')
sets['WH'].append('w:quesentido')
# he's got, would've, everybody's, the weather's
for p, w in dict(i="i've", you="you've", we="we've", they="they've", he="he's", she="she's", it="it's").items():
    a, b = ('3', '3') if p in ('he', 'she', 'it') else ('B', 'P'); contract(w + ' got', wd(p), verb_cluster(hv, a, b)); contract(w + ' got to', wd(p), verb_cluster(hv, a, b), 'c:que')
for w, m in {"would've": ['m:would'], "could've": verb_cluster('h:poder', 'cond', 'X'), "should've": verb_cluster('h:deber', 'cond', 'X'), "might've": verb_cluster('h:poder', 'cond', 'X'), "must've": verb_cluster('h:deber', 'pres', 'X')}.items():
    contract(w, m, verb_cluster(hv, 'B', 'P'))
    contract(w[:-3] + "n't have", m, 'neg', verb_cluster(hv, 'B', 'P'))
for p in 'i you he she we they'.split(): contract(f"{p}'d've", wd(p), 'm:would', verb_cluster(hv, 'B', 'P'))
contract("that'll", 'that', 'm:will'); contract("it'd", 'it', 'm:would'); contract("there'll", 'there', 'm:will'); contract("who's", 'w:who', be('is')) if "who's" not in FORMS else None; contract("ain't", be('is'), 'neg')
# one word each that a list could not say
FORMS['drums'] = FORMS['drums'][-1:]; sets['N_i'].append('n:drums'); FORMS.pop('last minute'); form('at the last minute', 'ADV', 'ADV:last minute'); lit('ADV:for nothing', ' en vano')
sets['PREP'].append(lit('PREP:locked out of', ' sin acceso a')); form('locked out of', 'PREP', 'PREP:locked out of')
for w in 'these those the this my'.split(): contract('after all ' + w, 'PREP:after', 'pa0', 'd:allp', 'pa0', FORMS[w][0][1][-1])
for w in 'cultivar tomar importar guardar cobrar lograr conocer'.split():
    if 'h:' + w not in VERBS: add_verb('h:' + w, w)
for a, w in {'t:todoloque': 'todo lo que', 't:losque': 'los que', 't:paraque': 'para que', 't:las': 'las', 't:ustedes': 'ustedes', 't:todaviano': 'todavía no', 't:con': 'con', 't:coma': ',', 't:desde': 'desde'}.items():
    if a not in TEXT or a == 't:coma': lit(a, w if w == ',' else ' ' + w); sets['LIT'].append(a)
for w in 'doing well,doing great,doing fine,doing okay,doing good'.split(','): FORMS.pop(w, None); form(w, 'ADV', 'ADV:well')
for w, a in {'right before': 'PREP:before', 'right after': 'PREP:after'}.items(): FORMS.pop(w, None); contract(w, lit('ADV:justo', ' justo'), a)
form('for cheap', 'ADV', lit('ADV:for cheap', ' barato')); sets['ADV'] += ['ADV:justo', 'ADV:for cheap']; lit('t:alcentro', ' al centro'); sets['LIT'].append('t:alcentro'); add_verb('h:relajar!', 'relajar', 'r'); add_verb('h:encontrar!', 'encontrar', 'r')
for f, a, b in VF['relax']: FORMS[f] = [x for x in FORMS[f] if x[0] != 'V']; form(f, 'V', *verb_cluster('h:relajar!', a, b))
for w in ("happy thanksgiving",): form(w, 'INTJ', lit('INTJ:' + w, ' feliz Día de Acción de Gracias')); sets['INTJ'].append('INTJ:' + w)
sets['V_d'] += [x for x in ('v:lie', 'v:happen', 'v:read', 'v:belong', 'v:sing', 'v:sell', 'v:present') if x in VERBS and x not in sets['V_d']]
if 'h:renunciar' not in VERBS: add_verb('h:renunciar', 'renunciar')
FORMS.pop('what happened'); FORMS.pop('you know what', None)
# May the month, and June 3rd
form('may', 'NAME', lit('NAME:may', ' mayo')); sets['NAME'].append('NAME:may'); lit('t:eld', ' el'); sets['LIT'].append('t:eld')
for i in range(1, 32):
    w = f"{i}{'th' if 10 < i < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(i % 10, 'th')}"; t = lit('NUM:' + w, ' 1º' if False else ' ' + str(i)); sets['NUM'].append(t); sets['ORD'].append(t); form(w, 'NUM', t)
CARD = 'uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve treinta treinta_y_uno'.split(); ORDW = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth twenty-ninth thirtieth thirty-first'.split()
for o, c in zip(ORDW, CARD):
    form(f'on_the_{o}!', 'ADV', lit(f'ADV:on the {o}!', ' el ' + ('primero' if o == 'first' else c.replace('_', ' ')))); sets['ADV'].append(f'ADV:on the {o}!')
    if o not in FORMS: a = lit(f'n:{o}', ' ' + c.replace('_', ' ')); form(o, 'N', *noun_cluster(a)); [sets[q].append(a) for q in ('N', 'Nms', 'Nx')]
sets['MONTH'] = ['NAME:' + m for m in 'january february march april may june july august september october november december'.split()]
# all of us, both of them, most of my friends
sets['TP'], sets['TS'], sets['TN'] = ['t:todos'], [], []
for k, w, t in (('TP', 'both of them', 'los dos'), ('TN', 'both of us', 'los dos'), ('TN', 'the two of us', 'nosotros dos'), ('TN', 'all of us', 'todos nosotros'), ('TN', 'most of us', 'la mayoría de nosotros'), ('TN', 'some of us', 'algunos de nosotros'), ('TS', 'one of us', 'uno de nosotros'), ('TS', 'none of us', 'ninguno de nosotros'), ('TS', 'one of them', 'uno de ellos'), ('TS', 'none of them', 'ninguno de ellos'), ('TS', 'neither of us', 'ninguno de los dos'), ('TS', 'neither of them', 'ninguno de los dos'), ('TS', 'neither one', 'ninguno de los dos'), ('TP', 'all of them', 'todos'), ('TP', 'most of them', 'la mayoría de ellos'), ('TP', 'some of them', 'algunos de ellos'), ('TP', 'some people', 'algunas personas'), ('TS', 'most people', 'la mayoría de la gente'), ('TP', 'everybody else', 'todos los demás'), ('TP', 'everyone else', 'todos los demás'), ('TS', 'someone else', 'alguien más'), ('TS', 'somebody else', 'alguien más'), ('TS', 'nobody else', 'nadie más'), ('TS', 'no one else', 'nadie más'), ('TS', 'anyone else', 'alguien más'), ('TS', 'anybody else', 'alguien más')):
    FORMS.pop(w, None); a = 't:' + w; lit(a, ' ' + t); sets[k].append(a); sets['LIT'].append(a); form(w, 'F', 'pa0', a)
for w, t in {'most of': 'la mayoría de', 'some of': 'algunos de', 'one of': 'uno de', 'none of': 'ninguno de', 'half of': 'la mitad de', 'half': 'la mitad de', 'each of': 'cada uno de', 'many of': 'muchos de', 'a lot of': 'muchos de', 'the rest of': 'el resto de', 'a few of': 'algunos de', 'any of': 'alguno de'}.items():
    a = lit('t:' + w, ' ' + t); sets['LIT'].append(a)
    for d in 'my your his her our their these those the'.split():
        if f'{w} {d}' not in FORMS: form(f'{w} {d}', 'F', 'pa0', a, *([x for x in FORMS[d][0][1] if x != 'pa0'] if d != 'her' else ['d:his']))
for w in 'my your his her our their the these those'.split():
    for q in ('both of', 'both'): form(f'{q} {w}', 'F', 'pa0', 'd:his' if w == 'her' else FORMS[w][0][1][-1], 'NUM:two')
    if f'all of {w}' not in FORMS and w != 'the': form(f'all of {w}', 'F', 'pa0', 'd:allp', 'd:his' if w == 'her' else FORMS[w][0][1][-1])
form('all of the', 'D', 'pa0', 'd:all')
for w in ("can't", 'cannot', "couldn't", 'cant'): contract(w + ' make it', FORMS["couldn't" if w[0:3] == 'cou' else "can't"][0][1], verb_cluster('v:go', 'inf', '-'))
form('sales', 'N', *noun_cluster(lit('n:sales', ' ventas'))); FORMS['sales'] = FORMS['sales'][-1:]; [sets[q].append('n:sales') for q in ('N', 'Nfp', 'Nx')]
for a, w, c in (('n:goalg', 'gol', 'ms'), ('n:goalg:p', 'goles', 'mp'), ('n:gasg', 'gas', 'ms'), ('n:campfire', 'fuego', 'ms'), ('n:seasony', 'estación', 'fs')):
    if a not in sets['N']: lit(a, ' ' + w); [sets[q].append(a) for q in ('N', 'N' + c, 'Nx')]
for a, w in {'t:siento': 'siento', 't:esta': 'esta', 't:conquien': 'con quien', 't:lapena': 'la pena'}.items(): lit(a, ' ' + w); sets['LIT'].append(a)
for w, sp, fl in (('caber', 'caber', ''), ('sentir', 'sentir', '+'), ('pasear', 'pasear', ''), ('convertir', 'convertir', ''), ('esconder!', 'esconder', 'r'), ('encender!', 'encender', 'r'), ('despertar#', 'despertar', ''), ('recaudar', 'recaudar', ''), ('mudar!', 'mudar', 'r'), ('ver!', 'ver', 'r'), ('ir!', 'ir', 'r'), ('unir!', 'unir', 'r'), ('parecer!', 'parecer', 'r'), ('criar', 'criar', ''), ('valer', 'valer', ''), ('mandar@', 'mandar', 'd'), ('reunir!', 'reunir', 'r'), ('dejar', 'dejar', ''), ('subir', 'subir', ''), ('quedar!', 'quedar', 'r'), ('torcer!', 'torcer', 'r'), ('hacerfrio', 'hacer frío', '')):
    if 'h:' + w not in VERBS: add_verb('h:' + w, sp, fl)
# casual spellings: gonna, wanna, gotta, dont, im
contract('gonna', verb_cluster('v:go', 'G', '-'), 'to'); contract('wanna', verb_cluster('v:want', 'B', 'P'), 'to')
form('got!', 'V', *verb_cluster('v:get', 'D', 'X'))
lit('n:petfish', ' pez'); [sets[q].append('n:petfish') for q in ('N', 'Nms', 'Nx')]
for w, a, c in (('feel_that!', 'B', 'P'), ('feels_that!', '3', '3'), ('felt_that!', 'D', 'X')): form(w, 'V', *verb_cluster('h:sentir', a, c), 'c:que')
FORMS['second!'] = [('A', next(v for k, v in FORMS['second'] if k == 'A'))] if any(k == 'A' for k, v in FORMS['second']) else FORMS['third']
form('much!', 'ADV', lit('ADV:much!', ' mucho')); sets['ADV'].append('ADV:much!')
for w in ('gotta', 'got to', 'have got to', "'ve got to"): contract(w, verb_cluster(hv, 'B', 'P'), 'c:que')
for w in "don't doesn't didn't won't wouldn't can't couldn't shouldn't isn't aren't wasn't weren't haven't hasn't i'm i've you're you've they're they've that's there's what's where's".split():
    if w.replace("'", '') not in FORMS: FORMS[w.replace("'", '')] = FORMS[w]
for w, d in {"tonight's": 0, "today's": 0, "yesterday's": 0, "tomorrow's": 0, "last night's": 0, "this morning's": 0, "this week's": 0, "last week's": 0, "this month's": 0, "last month's": 0, "next month's": 0, "monday's": 0, "tuesday's": 0, "wednesday's": 0, "thursday's": 0, "friday's": 0, "saturday's": 0, "sunday's": 0, "next week's": 0, "this year's": 0, "last year's": 0}.items(): FORMS[w] = [('D', ['pa0', 'd:the', 'a:' + w])]
for w, k in {'is due': ('pres', '3'), 'are due': ('pres', 'P'), 'was due': ('W', 'X'), 'were due': ('W', 'P'), 'be due': ('B', 'P')}.items(): contract(w, verb_cluster('h:vencer', *k))
for f in ("he's", "she's", "it's", "that's"): contract(f + ' due', wd(f[:-2]) if f != "that's" else 'that', verb_cluster('h:vencer', 'pres', '3'))
for w, k in (('could tell', ('h:notar', 'impf', 'X')), ('can tell', ('h:notar', 'pres', 'X'))): contract(w, verb_cluster(*k))
contract('came on', verb_cluster('h:encender!', 'D', 'X')); FORMS['stuck'] = [x for x in FORMS['stuck'] if x[0] == 'A']; contract("can't tell", verb_cluster('h:saber', 'pres', 'X'), 'neg'); contract("couldn't tell", verb_cluster('h:saber', 'impf', 'X'), 'neg')
lit('CONJ:or3', ' o'); sets['CONJ'].append('CONJ:or3'); sets['LIT'] += [lit('t:alrededorde', ' alrededor de'), lit('t:hacecomo', ' hace como'), lit('t:unos', ' unos'), lit('t:unas', ' unas'), lit('t:como', ' como'), lit('t:paraque2', ' para que'), lit('t:no2', ' no'), lit('t:aque', ' a que')]
for w in {x for f in FORMS for x in f.split() if x.endswith("'s")} - set(FORMS):       # doctor's appointment is a phrase, so doctor's needs its own reading
    if w[:-2] in FORMS: form(w, FORMS[w[:-2]][0][0], *FORMS[w[:-2]][0][1], 'poss')
for w, a, ts in LATER:                                                       # nearly always a noun or an adjective: a verb only after to, will, can and the like
    if w not in FORMS: form(w, 'V', *ts)
    elif a == 'B': TILDE.append(w); form(w + '!v', 'V', *ts)
sets['TILA'], sets['TILV'] = ['W:' + w for w in TILDE], ['W:' + w + '!v' for w in TILDE]; T(*sets['TILA'], *sets['TILV'])
# ---- words into tokens --------------------------------------------------------
LET = "abcdefghijklmnopqrstuvwxyz'-"; DIG = '0123456789'
RAW = {}
for f in list(FORMS):
    for w in f.split(): RAW.setdefault(w, T('W:'+w))
    if ' ' in f: RAW[f] = T('W:'+f)
S.update(sets); S['P'] = ['p:'+x for x in PER + ['P', 'X', '3', '-']]; S['Pu'] = ['p:P', 'p:X', 'p:3']; S['O'] = ['o:me', 'o:you', 'o:him', 'o:her', 'o:it', 'o:us', 'o:them', 'o:guys']; S['SUB'] = ['s:I', 's:you', 's:he', 's:she', 's:it', 's:we', 's:they', 's:guys']; S['M'] = ['m:used', 'm:do', 'm:does', 'm:did', 'm:will', 'm:would']; S['DO'] = S['M'][1:4]
S['MODV'] = ['h:poder', 'h:deber', 'h:preferir']; S['F'] = ['f:'+x for x in FIN + NONF + ['B', '3', 'D', 'G', 'N', 'W']]; S['FF'] = ['f:'+x for x in FIN if x != 'imp']; S['AND'] = ['CONJ:and', 'CONJ:or']; S['RAW'] = ['W:'+f for f in RAW]; S['UNK'] = ['unk', 'unkc']; S['PQ'] = ['p:'+x for x in PER + ['P', 'X', '3']]
S['RX'] = [x for x in TEXT if x.startswith('r:')]
S['MAIN'] = [t for k in 'V N A D WH ADV LOC PREP CONJ INTJ NUM NAME G LIT O SUB M UNK START STOP'.split() for t in S[k]] + 'to neg poss that her you it guys there oclock c:que com cln h:hay q:cuanto t:porx t:enx t:encasax'.split()
for k in S: S[k] = [t.replace(' ', '_') for t in S[k]]
import rules
def base_font():
    "Katagami Sans at one weight, Latin only. The letters are kept beside this file. Without them, they are cut again from a Katagami checkout."
    p = f'{ROOT}/sources/KatagamiSans500.ttf'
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
    if E.missing: print('not in the lists:', *sorted(E.missing))
    order = font.getGlyphOrder(); new = E.sorted() + ['gap']; from fontTools.ttLib.tables._g_l_y_f import Glyph
    font.setGlyphOrder(order + new)
    for g in new: font['glyf'][g] = Glyph(); font['hmtx'][g] = (font['hmtx']['space'][0] if g == 'gap' else 0, 0)
    base = [g for g in order if g != '.notdef'] + ['gap']; fea = '@BASE = [' + ' '.join(base) + '];\n' + E.fea(); os.makedirs(f'{ROOT}/proofs', exist_ok=True); open(f'{ROOT}/proofs/engine.fea', 'w').write(fea)
    if 'GDEF' in font: del font['GDEF']
    if 'GSUB' in font: del font['GSUB']
    addOpenTypeFeaturesFromString(font, fea, tables=['GSUB', 'GDEF'])
    for r in font['name'].names:
        if r.nameID in (1, 3, 4, 6, 16): r.string = {6: 'LinguaFranklin-Regular', 4: 'Lingua Franklin'}.get(r.nameID, 'Lingua Franklin')
    os.makedirs(f'{ROOT}/fonts', exist_ok=True); font.save(f'{ROOT}/fonts/LinguaFranklin.ttf'); import json; at = {v: k for k, v in E.glyph.items()}; json.dump([at.get(g, '') for g in order + new], open(f'{ROOT}/proofs/tokens.json', 'w'))
    if '-q' in sys.argv: return print(len(font.getGlyphOrder()), 'glyphs')          # a quick build for trying rules: no web font
    font['post'].formatType = 3.0; font.flavor = 'woff2'; font.save(f'{ROOT}/fonts/LinguaFranklin.woff2')
    print(len(font.getGlyphOrder()), 'glyphs', len(font['GSUB'].table.LookupList.Lookup), 'lookups', os.path.getsize(f'{ROOT}/fonts/LinguaFranklin.ttf')//1024, 'KB ttf', os.path.getsize(f'{ROOT}/fonts/LinguaFranklin.woff2')//1024, 'KB woff2')
if __name__ == '__main__': main()
