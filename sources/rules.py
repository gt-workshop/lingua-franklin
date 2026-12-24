"""English to Spanish, as ordered passes over word tokens. engine.py says how to read a rule."""
from collections import defaultdict
AGR = ['ms', 'fs', 'mp', 'fp']

# ---- letters into words ---------------------------------------------------------
def letters(E, real, LET, DIG, RAW):
    E.real = real; g, S = E.glyph, E.SET; low = [real(c) for c in 'abcdefghijklmnopqrstuvwxyzáéíóúñü']; up = [real(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÑÜ']; dig = [real(c) for c in DIG]
    word = low + dig + [real(c) for c in "'-$%€"]; mid = [real(c) for c in '.,:']; B = lambda x: '[' + ' '.join(x) + ']'; W, D, M = B(word), B(dig), B(mid)
    E.raw(''.join(f'  sub {u} by {g["cap"]} {l};\n' for u, l in zip(up, low)) + f'  sub {real("’")} by {real(chr(39))};\n  sub {real("‘")} by {real(chr(39))};\n')
    a = E.mapping({c: [g['start'], g['wb'], c] for c in word}); z = E.mapping({c: [c, g['we']] for c in word}); skip = '  lookupflag IgnoreMarks;\n'
    E.raw(f"  ignore sub {W} {W}';\n  ignore sub {D} {M} {D}';\n  sub {W}' lookup {a};\n", skip)
    E.raw(f"  ignore sub {W}' {W};\n  ignore sub {D}' {M} {D};\n  sub {W}' lookup {z};\n", skip)
    pm = E.mapping({real(c): [g[t]] for c, t in {'.': 'dot', ',': 'com', '?': 'qm', '!': 'ex', ':': 'cln', ';': 'scl'}.items()})
    E.raw(f"  ignore sub {D} {M}' {D};\n  sub {B([real(c) for c in '.,?!:;'])}' lookup {pm};\n"); E.raw(f"  sub {real(' ')} by {g['drop']};\n")
    E.go('we START STOP', 'start > 0 / we _')                                    # a sentence starts where no word stands before it
    E.go('cap we wb START scl', 'start > = / scl cap _', 'start > startc / cap _'); E.go('START STOP', 'start > startq / _ qm', 'startc > startqc / _ qm', 'start > startx / _ ex', 'startc > startxc / _ ex')
    flag = lambda see: E.flag(see).replace('IgnoreBaseGlyphs ', '')
    E.raw(''.join(f'  sub {g["wb"]} {" ".join(real(c) for c in w)} {g["we"]} by {g[t]};\n' for w, t in sorted(RAW.items()) if ' ' not in w), flag('wb we'))
    cap = E.mapping({l: [u] for l, u in zip(low, up)}); E.raw(f"  sub {g['cap']} {B(low)}' lookup {cap};\n  sub {g['cap']} {g['wb']} {B(low)}' lookup {cap};\n", flag('cap wb RAW'))
    p, d = E.mapping({real("'"): [g['poss']]}), E.mapping({real('s'): [g['drop']], g['we']: [g['drop']]})
    E.raw(f"  sub {real(chr(39))}' lookup {p} {real('s')}' lookup {d} {g['we']}' lookup {d};\n", flag('we'))
    n, u, c = (E.mapping({g['wb']: [g[x] for x in v]}) for v in (['num'], ['pa0', 'px0', 'unk'], ['pa0', 'px0', 'unkc']))
    E.raw(f"  sub {g['wb']}' lookup {n} {B(dig + [real('$')])};\n  sub {g['cap']} {g['wb']}' lookup {c};\n  sub {g['wb']}' lookup {u};\n", flag('wb cap RAW'))

# ---- words into tokens: phrases, then words with two readings --------------------
def expand(E, FORMS, RAW, SPLIT):
    g, S, T = E.glyph, E.SET, E.tok; see = 'RAW STOP com START UNK NUM poss'; S['KPREPr'], S['KADVr'], S['KCONJr'] = [['W:'+f for f, v in FORMS.items() if v[0][0] == k and f not in SPLIT] for k in ('PREP', 'ADV', 'CONJ')]; S['KNUMr'] = ['W:'+f for f, v in FORMS.items() if v[0][0] == 'NUM']
    E.go('START RAW', 'W:see > W:see! / START _ W:you', 'W:be > W:be! / START _ W:quiet', 'W:have > W:have! / START _ {W:a W:fun}'); E.go('RAW NUM', 'W:am > W:am! / {NUM KNUMr} _')
    fin = [T('pt:'+p) for p in SPLIT]; S['pt'] = fin
    # "Sleep well" is a wish only at the start of a clause, so "did you sleep well" keeps its verb
    wish = [f for f, v in FORMS.items() if ' ' in f and {k for k, _ in v} == {'INTJ'} and (f.split()[0] + ' ') in "sleep take watch look hold hang come keep wait enjoy get go make let guess mind bless stay don't love good nice great no long fair poor lucky my same be " and f not in ('good morning', 'good afternoon', 'good evening', 'good night', 'good luck', 'my name is')]; w = lambda f: ' '.join('W:'+x for x in f.split())
    say = lambda fs: E.go(see, *[f"{w(f)} > W:{f.replace(' ', '_')}{' 0' * f.count(' ')} / {{START com W:please W:and W:but W:so}} _" for f in sorted(fs, key=lambda f: -len(f))]); say([f for f in wish if f.count(' ') > 1])
    E.raw(''.join(f"  sub {' '.join(g['W:'+w] for w in f.split())} by {g['W:'+f]};\n" for f in sorted((f for f in FORMS if ' ' in f and f not in wish), key=lambda f: -len(f.split()))), E.flag(see)); say([f for f in wish if f.count(' ') == 1])
    E.go(see + ' pt', *[f'W:{p} > pt:{p} / _ {{STOP com W:please W:now W:and{" KPREPr KADVr KCONJr W:on" if p != "on" else ""}}}' for p in SPLIT])
    for p, vs in SPLIT.items():
        S['_see'] = ['W:'+v for v in vs] + fin + S['STOP']; b = ''
        for v in vs:
            m = E.mapping({g['W:'+v]: [g[f'W:{v} {p}']]}); b += f"  sub {g['W:'+v]}' lookup {m} {g['pt:'+p]};\n"
        E.raw(b, E.flag('_see')); b = f"  sub {E.cls([f'W:{v} {p}' for v in vs])} {g['pt:'+p]}' lookup {E.mapping({g['pt:'+p]: [g['drop']]})};\n"
        E.SET['_see'] = [f'W:{v} {p}' for v in vs] + fin + S['STOP']; E.raw(b, E.flag('_see'))
    K = defaultdict(list)
    for f, v in FORMS.items():
        ks = {k for k, _ in v}
        if len(ks) == 1: K[next(iter(ks))].append('W:'+f)
    alt = lambda f, k: T(f'W:{f}|{k}'); amb = defaultdict(list); final = {}
    for f, v in FORMS.items():
        by = {}
        for k, t in v: by.setdefault(k, t)
        if f == 'glasses': by = {'N': v[1][1], 'M': v[0][1]}
        if len(by) == 1: final['W:'+f] = next(iter(by.values())); continue
        amb['/'.join(sorted(by))].append(f)
        for k, t in by.items(): alt(f, k); final[f'W:{f}|{k}'] = t
        final['W:'+f] = by.get('INTJ') or by.get('N') or next(iter(by.values()))      # when no rule below picks a reading
    for k in 'N V A D F ADV LOC PREP CONJ INTJ NUM NAME'.split(): S['K'+k] = K[k]
    S['KG'] = ['W:very', 'W:quite']
    be = [f for f in FORMS if f in "am is are was were be been being i'm you're he's she's it's we're they're that's there's isn't aren't wasn't weren't what's where's who's how's".split()]
    S['BE'] = ['W:'+f for f in be]; S['SP'] = ['W:'+f for f in 'i he she we they you it who'.split()]; S['S3'] = ['W:'+f for f in 'he she it who that this'.split()] + S['UNK'] + S.get('KNAME', [])
    S['HV'] = ['W:'+f for f in "have has had having i've you've we've they've haven't hasn't hadn't".split()]
    S['TV'] = [w for w in S['KV'] if w not in S['BE']]; ALTS = []; S['ALT'] = ALTS
    for grp in amb.values():
        for f in grp: ALTS.extend(t for t in g if t.startswith(f'W:{f}|'))
    S['ALT'] = ALTS; S['AN'] = [t for t in ALTS if t.endswith('|N')]; S['AA'] = [t for t in ALTS if t.endswith('|A')]; S['AV'] = [t for t in ALTS if t.endswith('|V')]
    S['NN'] = [f'W:{f}' for ks, fs in amb.items() if 'N' in ks.split('/') for f in fs] + S['KN']; see2 = see + ' ALT'
    def pick(words, *cases):
        "cases: (kind, contexts...). The last case is the default."
        out = []
        for kind, *ctx in cases:
            S['_a'], S['_b'] = ['W:'+w for w in words], [f'W:{w}|{kind}' for w in words]
            out += [E.rule(f'_a > _b / {c}') if c else E.rule('_a > _b') for c in (ctx or [''])]
        E.raw(''.join(out), E.flag(see2))
    nv = amb['N/V']; ing = [w for w in nv if w.endswith('ing')]; sf = [w for w in nv if w.endswith('s') and not w.endswith('ss') and w != 'focus']; bare = [w for w in nv if w not in ing + sf]
    det = '{KD KA AA KPREP KNUM num poss W:her W:that W:no W:enough W:more W:less W:most}'
    soft = 'W:a_little W:a_bit W:still W:just W:always W:also W:already W:kind_of W:pretty W:probably W:both W:less W:more W:never'; pick(amb['A/ADV'], ('A', '{KD BE} _', '_ {NN}', '_ {KA AA} NN', 'KD {KA KG} _', 'BE SP _'), ('ADV',)); pick(['downtown'], ('N', '{KD KA W:of W:from} _'), ('LOC',)); pick([w for w in 'canceled cancelled delayed stolen'.split() if w in amb['A/V']], ('A', '{W:is W:are W:be} _', det + ' _', '{W:is W:are W:be} {W:always W:often W:still W:also} _'), ('V',))
    pick(['cold'], ('N', 'W:a _ {STOP com W:and W:but W:like W:right W:so KPREPr KADVr}'), ('A',)); pick(['every time', 'the first time', 'the last time', 'the next time', 'just in case'], ('CONJ', '_ {SP KD NN UNK KNAME W:i\'ve W:i\'m W:you\'re W:we\'re W:they\'re W:it\'s W:he\'s W:she\'s}'), ('ADV',)); pick(['whatever'], ('CONJ', '_ {SP KD NN UNK KNAME}'), ('INTJ',)); pick(['okay', 'ok'], ('LOC', '{BE KG W:really W:not W:feel W:are W:is W:be W:pretty W:so W:totally W:doing} _', 'BE {SP KN KNAME UNK W:that W:this W:everything W:everyone} _', 'BE KD NN _'), ('INTJ',)); pick(amb.get('F/INTJ', []), ('INTJ', '{START com} _'), ('F',))
    pick(['second'], ('N', '{W:a KNUM W:one} _')); pick(amb['A/N'], ('N', 'KD _ {STOP com KPREP KV KF KCONJ KADV KLOC}', '{TV KPREP} _ STOP'), ('A',)); pick(amb.get('A/LOC', []), ('A', '{BE KD W:not} _', '_ NN'), ('LOC',))
    pick(amb['A/V'], ('A', f'BE {{{soft}}} _', '{BE KG W:so W:too W:really W:get W:got W:not W:feel W:look} _', f'{det} _ {{NN KA AA}}', '{KD} _', 'BE {SP KN AN} _', 'BE KD {KN AN NN} _', 'BE KD KA {KN AN} _'), ('V',))
    pick([w for w in 'leaves starts ends stops looks works tastes smells sounds hurts wants needs takes closes opens costs moves falls keeps feels'.split() if w in nv], ('V', '{KD KA AA poss W:her} NN _', '{S3 KN AN KADV} _'), ('N', det + ' _'), ('N',))
    pick(ing, ('V', 'BE _', 'BE SP _'), ('N',)); pick(['may'], ('NAME', '{KPREP W:in W:this W:next W:last W:of W:early W:late W:every W:by W:since} _', '_ KNUM', 'START _ KNUM'), ('F',)); pick(sf, ('V', 'NN W:that _', '{W:anyone W:someone W:something W:anything W:everyone W:nobody W:nothing W:everything} {W:that W:who} _', 'W:who _'), ('N', det + ' _'), ('V', '{S3 KN AN KADV} _'), ('N',))
    work = 'W:work > W:work|N / {W:go W:goes W:went W:going W:drive W:drove W:drives W:come W:get W:got W:walked W:back W:bus W:train W:bike W:subway W:metro W:taxi W:car W:way} W:to _'; E.go(see2, work, 'W:work > W:work|N / NN W:to _ {STOP com}'); pick(bare, ('V', '{W:go W:come W:help W:let} _', '{W:help W:let} {SP KNAME UNK W:me W:him W:her W:us W:them} _'), ('N', det + ' _', '{TV AV HV} _', '_ BE'), ('V',))
    pick(['help'], ('INTJ', 'START _ STOP'), ('N', det + ' _', '{TV AV HV} _'), ('V',))
    pick(['most'], ('F', '_ {KA AA KADV}'), ('D',)); pick([f for f in amb['ADV/D'] if f != 'most'], ('D', '_ {NN AN KA AA}'), ('ADV',)); pick(amb['ADV/LOC'], ('LOC',))
    pick(['home'], ('N', '{KD KA AA W:from W:of} _'), ('ADV',)); pick(['glasses'], ('M', 'KNUM _', '_ W:of'), ('N',))
    pick(amb['ADV/PREP'], ('ADV', '_ {STOP com}'), ('PREP',)); pick(['left'], ('V', '{SP KN AN KNAME UNK HV W:just W:already W:never W:finally} _', '{SP KN AN KNAME UNK KADV KLOC} W:and _'), ('LOC',))
    one = [f'W:{w}{k}' for ks, ws in amb.items() if 'N' in ks.split('/') for w in ws if not w.endswith('s') for k in ('', '|N')] + [x for x in S['KN'] if not x.endswith('s')]; S['ONE1'] = one; S['DIDW'] = ['W:'+w for w in "did does do don't doesn't didn't will would won't wouldn't can could can't and people".split() if w in RAW]
    pick(['like'], ('V', 'DIDW {KD KA} ONE1 _', 'DIDW ONE1 _', 'W:people _', '{SP KNAME DIDW} _'), ('PREP', '{BE W:is} _', '{KD KA AA W:a} ONE1 _', '{W:act W:acts W:acted W:acting W:acts|V W:act|V W:smell W:seem W:seems W:seemed W:sounded W:tastes W:taste W:something W:anything W:nothing W:someone W:anyone} _', '{W:looks W:look W:looked W:feel W:smells W:sounds} _', 'BE KD {KN AN} _', '_ {W:this W:that W:these W:those} {W:one STOP com}', '_ {W:me W:him W:us W:them} {STOP com}'), ('V',)); pick(['no'], ('D', '_ {NN AN KA AA}'), ('INTJ',)); pick(['of course'], ('INTJ',))
    for p in SPLIT:
        if 'W:'+p in final: final['pt:'+p] = final['W:'+p]
        elif f'W:{p}|ADV' in final: final['pt:'+p] = final[f'W:{p}|ADV']
    E.raw(''.join(f"  sub {g[t]} by {' '.join(g[x] for x in v)};\n" for t, v in final.items()))
    alone = [w for w in RAW if ' ' not in w and w not in FORMS and '!' not in w]        # words known only inside a phrase stay in English
    E.raw(''.join(f"  sub {g['W:'+w]} by {g['pa0']} {g['px0']} {g['unk']} {' '.join(E.real(c) for c in w)};\n" for w in alone)); E.alone = alone

# ---- the grammar ------------------------------------------------------------------
def grammar(E, TEXT, VERBS, lit):
    S, T, go = E.SET, E.tok, E.go; has = lambda t: t in E.glyph
    for t, w in {'t:dejarde': 'de', 't:delmas': 'del', 'g:tanta': 'tanta', 'g:tanto': 'tanto', 'g:demasiada': 'demasiada', 'g:demasiadoo': 'demasiado'}.items(): lit(t, ' ' + w)
    for w in ('dejar', 'pasar', 'parecer', 'tocar', 'perder', 'ver'):
        if 'h:'+w not in VERBS: VERBS['h:'+w] = w; T('h:'+w); S['V'].append('h:'+w)
    cl = 'ns0 sl0 v:{} f:{} p:{} su0'.format; be3 = cl('be', 'pres', '3')
    pickset = lambda pre, w: [f'{pre}:{x}' for x in w.split() if has(f'{pre}:{x}')]
    S['BESIDE'] = pickset('n', 'sea ocean river lake beach window door road pool fire entrance station pier fireplace'); S['CARRY'] = pickset('n', 'umbrella jacket coat sweater bag backpack suitcase passport camera hat scarf lunch snack key key:p dog cat car trash garbage kid kid:p child:p')
    S['SUPER'] = pickset('a', 'best worst biggest oldest cheapest nicest tallest smallest largest fastest longest highest easiest prettiest funniest')
    S['SUBJ1'] = S['SUB']; S['PLACE'] = [t for t in ('n:city', 'n:town', 'n:place', 'n:restaurant', 'n:country', 'n:beach', 'n:museum', 'n:hotel', 'n:street', 'n:neighborhood')]
    S['MOVE'] = [x for x in ('h:ir', 'h:ir!') if has(x)] + ['v:come', 'v:leave', 'v:arrive', 'v:return', 'h:volver', 'h:salir']; S['TIMEW'] = S['N_t']
    # Greeting first, then the question: Hola, ¿cómo estás?
    go('MAIN', 'com > = / STQ INTJ _ CONJ:or', 'com > com startq / STQ {INTJ NAME UNK ADV:well CONJ} _'); go('START INTJ com NAME UNK CONJ ADV:well MAIN', 'startqc > startc / _ {INTJ NAME UNK ADV:well CONJ} com startq', 'startq > start / _ {INTJ NAME UNK ADV:well CONJ} com startq')
    T('sqi', 'sqic'); S['SBX'] = S['SUB'] + ['you', 'it', 'guys', 'there', 'that']; S['CLA'] = [x for x in ('CONJ:if', 'CONJ:because', 'CONJ:although', 'CONJ:even_though', 'CONJ:while', 'CONJ:as_soon_as', 'CONJ:every_time') if has(x)]
    said = ['CLA', 'w:when SBX', 'SBX {V M MODV}', 'SBX ADV {V M MODV}', 'D N V', 'D A N V', '{NAME UNK} V', 'INTJ SBX V']
    go('MAIN', *[f'startq > sqi / _ {c}' for c in said], *[f'startqc > sqic / _ {c}' for c in said]); go('sqi sqic com qm', *[f'com > com startq / {s}{x} _ qm' for s in ('sqi', 'sqic') for x in ('', ' com', ' com com')])
    go('sqi sqic com qm', 'sqi > start / _ com', 'sqic > startc / _ com', 'sqi > startq', 'sqic > startqc'); go('MAIN', '{CONJ:but CONJ:so} > {CONJ:but CONJ:so} startq / com startq _'); go('MAIN', 'startq > 0 / com _ {CONJ:but CONJ:so}')
    go('MAIN', '{t:porx t:enx} > 0 / _ {STOP com CONJ ADV LOC}', 't:encasax > PREP:in / _ {D N NAME UNK A NUM}'); S['UNITS'] = pickset('n', 'gallon pound hour night day week month year person kilo ounce dozen'); go('MAIN num', 'd:a > PREP:by / {n:dollar:p n:euro:p n:cent:p n:time:p n:times num} _ UNITS', 'd:this > g:so2 / _ A {STOP com CONJ}')
    # You're coming, right? Aren't you? Both are ¿verdad?
    go('MAIN', '{a:right LOC:right} > t:verdad / startq _ qm', *[f'{x} neg SBX > t:verdad 0 0 / startq _ qm' for x in ('M', 'V')], *[f'{x} SBX > t:verdad 0 / startq _ qm' for x in ('M', 'V')])
    S['GLAD'] = ['a:'+x for x in 'glad happy afraid surprised proud sad excited pleased'.split()]
    S['SPREP'] = [T('s'+p) for p in S['PREP']]; go('MAIN', 'PREP > SPREP / _ qm', *[f't:{a} > sPREP:{b} / _ qm' for a, b in (('con', 'with'), ('a', 'to'), ('de', 'of'), ('en', 'in'), ('por', 'by')) if has('t:' + a)]); go('MAIN', 'a:free > a:free2 / _ n:time', 'a:free > a:free2 / {SUB you Nh} v:be _', 'a:free > a:free2 / v:be {SUB you Nh} _')
    # Small words that depend on their neighbours
    go('MAIN', 'poss > = / _ N', 'poss > = / _ A N', 'poss > = / _ A A N', 'poss > = / _ NUM', f'poss > {be3} / UNK _', f'poss > {be3} / NAME _')
    go('MAIN', f'm:do > {cl("do", "B", "P")} / {{m:do m:does m:did m:will m:would}} neg _', 'm:do > = / _ neg', f'm:do > {cl("do", "B", "P")} / {{to MODV c:que t:vamosa}} _', 'm:do > = / _ {SUB you}', 'm:do > = / {d:what d:howmany w:what} N _', 'm:do > = / {d:what d:howmany w:what} A N _', 'm:do > = / WH _', *[f'm:do > {cl("do", "B", "P")} / {c}' for c in ('{SUB you N NAME UNK ADV} _', 'STN _ {d:your d:the}', 'STN INTJ _ {d:your d:the}')], f'm:does > {cl("do", "3", "3")} / {{SUB N NAME UNK ADV}} _ {{D N A that it O t:esto}}', f'm:did > {cl("do", "D", "X")} / {{SUB you N NAME UNK}} _ {{D N A that it O}}')
    go('MAIN', 'v:be > h:hay / d:howmany N _ {PREP LOC}', 'v:be > h:hay / d:howmany A N _ {PREP LOC}'); go('MAIN', 'v:be > h:hay / there _', 'v:be > h:hay / {STQ WH} _ there', 'v:be > h:hay / {STQ WH} _ neg there', 'v:be > h:hay / {d:what d:howmany} N _ there', 'v:be > h:hay / there M _', 'v:be > h:hay / there MODV _', 'v:be > h:hay / there M neg _')
    go('MAIN', 'there > 0 / _ h:hay', 'there > 0 / h:hay _', 'there > 0 / _ {M MODV}', 'there > LOC:there')
    # so expensive that, so many times that
    S['DEG'] = pickset('ADV', 'well fast hard far long often badly quickly slowly late early loud soon much'); go('MAIN', 'CONJ:so > g:so2 / _ {A DEG}'); go('g:so2 d:somany that STOP com', 'that > CONJ:that / {g:so2 d:somany} _'); go('MAIN', 'g:so2 ADV:hard > t:tanto 0', 'd:somany > t:tanto / _ {CONJ STOP com ADV PREP}')
    S['SAY,'] = [x for x in S['INTJ'] if any(k in x for k in ('sorry', 'thank', 'hello', 'hi', 'hey', 'yes', 'no_', 'okay')) or x == 'INTJ:no']; go('MAIN', 'SAY, > SAY, t:coma / _ {SUB you it that there} {V M MODV}')
    go('MAIN', 'that > t:deque / GLAD _', 'that > = / STQ v:be _ {you it}', 'that > CONJ:that / _ {SUB you it guys}', 'that > CONJ:that / CONJ:and _ D N V', 'that > t:eso / _ v:be {d:a NUM} N_t', 'd:what > t:locual / com _ {V M}')
    go('MAIN', 'that > CONJ:that / {V_c a:sorry INTJ:sorry} _ {SUB you it guys her there D N NAME UNK NUM TP TS TN t:nadie t:alguien t:anyone t:esto t:eso ADV:nothing ADV:something ADV:everything ADV:anything}', 'that > CONJ:that / INTJ:i\'m_sorry _', 'that > d:that_ / _ {N A NUM UNK d:one}', 'that > d:that_ / _ v:be {d:the d:my d:your d:his d:our d:a}', 'that > CONJ:that / N _', 'that > t:eso',
       'd:this > = / _ {N A NUM G UNK d:one}', *[f'd:this > = / {c}' for b in ('v:be', 'v:be neg') for c in (f'_ {b} {{d:the d:my d:your d:his d:our d:a her N NAME UNK}}',)], 'd:this > = / v:be _ {d:the d:my d:your d:his d:our d:a her}', 'd:this > t:esto', 'her > o:her / {v:make v:get v:drive} _ A {STOP com CONJ PREP ADV}', 'her > pa0 d:his / _ {N A NUM}', 'her > o:her')
    go('MAIN', 'INTJ:i\'m_sorry > t:siento / _ CONJ:that', 't:esto > t:esta / _ v:be {CONJ:the_first_time CONJ:the_last_time CONJ:the_next_time}', 'q:cuanto > =')
    S['CLAUSE'] = ['PREP:before', 'PREP:after', 'PREP:until', 'PREP:since', 'PREP:like', 'PREP:as', 'PREP:than']; go('MAIN', 'PREP:as > g:so2 / _ {A ADV} PREP:as', 'd:a > 0 / w:what _', 'd:one > t:unode / _ PREP:of', 'v:run > h:encontrar! / _ PREP:into {Nh NAME UNK you O STOP ADV PREP}', 'v:run > h:encontrar! / _ PREP:into D Nh', 'v:run > h:encontrar! / _ PREP:into D A Nh', 'PREP:into > PREP:to / {v:run v:go v:come v:walk v:jump} _')
    go('MAIN', 'PREP:into > PREP:with / h:encontrar! _', 'PREP:at > PREP:with / {a:mad a:angry a:upset a:furious} _')
    for w in ('you', 'it', 'guys'):
        go('MAIN', f'{w} > s:{w} / CLAUSE _ {{V M}}', f'{w} > o:{w} / {{to PREP LOC t:de t:en t:con t:a t:por}} _', f'{w} > s:{w} / {{v:be MODV M h:hay}} _', f'{w} > s:{w} / {{v:be MODV M}} neg _', f'{w} > s:{w} / v:have _ V', f'{w} > s:{w} / v:have _ ADV V', f'{w} > o:{w} / {{v:help v:let v:want v:make v:see v:hear}} _',
           f'{w} > s:{w} / _ {{V M}}', f'{w} > s:{w} / _ ADV {{V M}}', f'{w} > s:{w} / _ neg', f'{w} > o:{w} / {{V N ADV}} _', f'{w} > s:{w}')
    go('MAIN', 'to > = / _ V', 'to > = / _ ADV V', 'to > PREP:to')
    go('MAIN', 'ADV:too > g:too2 / _ {A ADV}', 'ADV:really > g:really2 / _ {A ADV}', 'a:pretty > g:pretty2 / _ A', 'ADV:more > g:more2 / _ A', 'w:how > g:how2 / _ {A ADV}')
    # the series you recommended: Spanish always says que
    LS = '{START com CONJ}'; S['D4'] = ['d:my', 'd:your', 'd:his', 'd:our']; S['WHN'] = ['w:when', 'CONJ:if', 'CONJ:because', 'CONJ:while', 'PREP:before', 'PREP:after', 'PREP:until', 'PREP:since']; S['THG'] = [x for x in 'ADV:something ADV:anything ADV:nothing t:lomejor t:lopeor t:lounico t:loprimero t:loultimo t:lomismo t:alguien t:anyone'.split() if has(x)]
    skip = [f'{LS} {a}PREP {d}N _' for a in ('', 'ADV ') for d in ('', 'D ', 'D A ', 'A ')] + [f'WHN SUB V {d}N _' for d in ('', 'D ', 'D A ', 'A ')] + [f'{LS} N _', f'{LS} ADV N _']
    go('MAIN', *[f'SUB > = / {c}' for c in skip], 'SUB > CONJ:that SUB / {d:the d:all d:every} N_t _ {V M}', 'SUB > CONJ:that SUB / d:the A N_t _ {V M}', 'SUB > = / N_t _', *[f'SUB > CONJ:that SUB / {x} _ {y}' for x in ('N', 'THG') for y in ('{V M MODV}', 'ADV {V M MODV}')], 'ADV:everything > t:todoloque / _ SUB', 'd:all > t:todoloque / _ SUB',
       *[f'D4 > = / {c}' for c in skip], 'D4 > CONJ:that D4 / d:the N _ N V', 'D4 > CONJ:that D4 / d:the A N _ N V', 'w:who > t:losque / t:todos _', 'w:who > r:who / {t:anyone t:alguien t:nadie} _'); go('WH V PREP N O NAME UNK SUB', 'w:who > PREP:with w:who / _ h:encontrar!', 'w:who > PREP:with w:who / _ SUB h:encontrar!'); go('WH V PREP N O NAME UNK STOP ADV D', 'PREP:with > 0 / w:who h:encontrar! _ {STOP PREP ADV}')
    S['LIKEV'] = [x for x in ('v:act', 'v:look', 'v:sound', 'v:feel', 'v:seem', 'h:sonar', 'h:parecer') if has(x)]; go('MAIN', 'PREP:like > t:comosi / LIKEV _ {SUB D N NAME UNK} V', 'PREP:like > t:comosi / LIKEV _ D N V', 's:I > t:ojala / _ v:wish {SUB D N NAME UNK}'); go('t:ojala V F P', 'v:wish F P > 0 0 0 / t:ojala _')
    go('MAIN', 'v:be > h:tener / _ D4 n:age', 'PREP:out_of > PREP:without / v:be _', 'PREP:than > t:deloque / _ SUB V', 'PREP:than > t:deloque / _ D N V', 'd:the a:same > t:lomismo 0 / _ {STOP com CONJ PREP}', 'a:good > a:good2 / {A} {CONJ:but CONJ:and} _', 'a:bad > a:bad2 / {A} {CONJ:but CONJ:and} _')
    S['OLDX'] = pickset('n', 'boss job teacher school apartment boyfriend girlfriend neighborhood roommate'); go('MAIN', 'a:old > a:former / _ OLDX', 'a:old > a:oldf / _ {n:friend n:friend:p}'); go('Nh NM s:he s:she s:they v:be a:nice STOP com CONJ', 'a:nice > a:nicep / {Nh NM s:he s:she s:they} v:be _', 'a:nice > a:nicep / _ Nh')
    go('MAIN', 'v:be > v:ser / _ {d:this d:that_} {d:the d:a d:my d:your d:his d:our}', 'ADV:home > LOC:at_home / v:be _', 'ADV:home > LOC:at_home / v:be {SUB you N NAME UNK} _', 'PREP:by > LOC:next_to / _ BESIDE', 'PREP:by > LOC:next_to / _ A BESIDE', 'PREP:by > LOC:next_to / _ D BESIDE', 'd:all > d:allp / _ {d:my d:your d:his d:our her d:this d:that_}', 'd:one > n:one av0 as1 as2 cd0 cs0 / A _', 'd:one > n:one av0 as1 as2 cd0 cs0 / {d:this d:that_ d:the d:another d:what} _', 'v:ask > v:make / _ d:a n:question', 'v:ask > v:make / _ O d:a n:question', 'ADV:home > LOC:at_home / v:stay _', 'PREP:for > PREP:by / _ NUM {n:euro:p n:dollar:p n:peso:p n:pound:p}')
    for m, v in (('breakfast', 'desayunar'), ('lunch', 'almorzar'), ('dinner', 'cenar')): go(f'V ADV:for_{m} STOP', f'{{v:have v:eat}} > h:{v} / _ ADV:for_{m}', f'ADV:for_{m} > 0 / h:{v} _')
    go('MAIN', 'LOC:in_town > t:dlc / SUPER N _', 'v:take > h:llevar / _ {Nh NAME CARRY o:him o:her o:them}', 'v:take > h:llevar / _ A {Nh CARRY}', 'v:take > h:llevar / _ D {Nh CARRY}', 'v:take > h:llevar / _ D A {Nh CARRY}'); go('N n:one n:ones', '{n:one n:ones} > {n:one:f n:ones:f} / {Nfs Nfp} _')
    go('MAIN', 'PREP:about > PREP:of / v:tell {O N NAME UNK t:todos t:alguien} _'); go('MAIN', 'v:tell > h:contar / _ {O N NAME UNK t:todos t:alguien} PREP:of')
    go('neg ADV:never t:nadie CONJ:or CONJ:but CONJ:if STOP STQ', 'CONJ:or > = / STQ neg _', 'CONJ:or > CONJ:ni / {neg ADV:never t:nadie CONJ:ni} _')
    S['SURE'] = ['a:sure']
    for c in ('_ SUB', '_ {you it}', '_ D N V', '_ {N NAME UNK} V'): go('MAIN', f'{{SURE GLAD}} > {{SURE GLAD}} t:deque / v:be {c}', f'{{SURE GLAD}} > {{SURE GLAD}} t:deque / v:be G {c}')
    S['DEFM'] = ['d:my', 'd:your', 'd:his', 'd:our']
    for a, b in (('before', 'antesde'), ('after', 'despuesde'), ('until', 'hastaque'), ('since', 'desdeque')): go('MAIN', f'PREP:{a} > t:{b} / _ {{THG t:todos t:nadie ADV:everything}} V'); go('MAIN', f'PREP:{a} > t:{b} / _ SUB', f'PREP:{a} > t:{b} / _ D N V', f'PREP:{a} > t:{b} / _ {{N NAME UNK}} V')
    go('MAIN', 'v:quit > h:renunciar / _ {STOP com CONJ PREP ADV}', 'v:quit > h:renunciar / _ D n:job', 'v:think > v:believe / _ {SUB D N NAME UNK CONJ:that t:esto t:eso}', 'a:true > t:verdad / v:be _', 'a:true > t:verdad / v:be {t:eso t:esto s:it} _', 'v:meet > h:encontrar / m:will _', 'v:meet > h:encontrar / m:will SUB _', 'v:try > v:taste / _ {N O D}', 'v:do > v:wash / _ d:the {n:dish:p n:laundry}', 'n:child > n:son / DEFM _', 'n:child:p > n:son:p / DEFM _', 'n:kid:p > n:son:p / DEFM _', 'n:kid > n:son / DEFM _', 'n:child:p > n:son:p / v:have NUM _', 'n:child:p > n:son:p / d:howmany _', 'a:nice > a:pleasant / n:weather v:be _', 'a:free > a:free2 / {n:seat n:table n:room n:chair n:taxi} _')
    go('MAIN', 't:desdeque > t:yaque / com _', 'LOC:downtown > t:alcentro / {v:go v:come v:drive v:walk v:run v:get v:move h:llegar} _')
    S['DEF'] = ['d:the', 'd:my', 'd:your', 'd:his', 'd:our']
    go('MAIN', 'd:howmany > = / _ {N A}', 'd:what > w:cual / _ {v:be M MODV}', 'd:howmany > q:cuanto', 'w:what > pa0 d:what / _ N', 'w:what > pa0 d:what / _ A N', 'w:what > w:cual / _ v:be DEF', 'w:what > = / {START PREP CONJ com v:decide v:wonder v:ask} _', 'w:what > r:what / {V O} _',
       'w:when > = / {STQ PREP} _', 'w:when > = / {v:know v:ask} _', 'w:when > = / {v:know v:ask v:tell} O _', 'w:when > r:when', 'w:where > r:where / {N ADV} _', 'w:who > r:who / {N NAME UNK} _', 'w:who > r:who / {N NAME UNK} com _')
    # supposed to, able to, allowed to
    S['SX'] = ['t:supposedto', 't:ableto', 't:allowedto']; go('V F neg SX', *[f'v:be > {v} / _ F {n}{x}' for n in ('', 'neg ') for x, v in (('t:supposedto', 'h:deber'), ('{t:ableto t:allowedto}', 'h:poder'))])
    go('V F neg SX', *[f'f:{a} > f:{b} / {v} _ {n}{x}' for n in ('', 'neg ') for a, b, v, x in (('pres', 'cond', 'h:deber', 't:supposedto'), ('W', 'impf', 'h:deber', 't:supposedto'), ('W', 'pret', 'h:poder', 't:ableto'), ('W', 'impf', 'h:poder', 't:allowedto'))]); go('SX', 'SX > 0')
    S['GROUP'] = pickset('n', 'band team club army navy group gym company church class committee choir military'); S['KIDS'] = S['Nh']; S['PRICE'] = pickset('n', 'rent price price:p tax tax:p rate rate:p temperature salary cost'); S['EXITS'] = pickset('n', 'house room office building home city town country party apartment hotel bar restaurant airport')
    dd = ('', 'D ', 'A ', 'D A ', 'O ', 'O D ', 'O A ', 'O D A '); ch = lambda a, b, n, x=dd: [f'{a} > {b} / _ {d}{n}' for d in x]
    go('MAIN RX', *ch('v:raise', 'h:criar', 'Nh', dd[:4]), *ch('v:throw', 'v:make', 'n:party'), *ch('v:throw', 'v:make', '{n:surprise_party n:birthday_party}'), *ch('v:charge', 'h:cobrar', '{n:fee n:late_fee n:dollar:p n:money NUM}', dd[:4]), 'v:charge > h:cobrar / _ {O ADV STOP com PREP:for}', *ch('v:raise', 'h:subir', 'PRICE', dd[:4]), *ch('v:grab', 'h:tomar', '{n:drink n:drink:p n:beer n:beer:p n:coffee n:seat n:taxi n:cab}', dd[:4]), *ch('v:score', 'v:score', 'N', ('',)), 'v:fit > h:caber / _ {PREP:in PREP:into t:enx}', 'v:fit > h:quedar@ / _ {O STOP com}', 'v:smell > = / _ D', 'n:light > n:traffic_light / {a:next a:red a:green} _', 'v:make > v:give / _ O Ax', 'v:make > v:give / _ O G Ax', 'v:twist > h:torcer! / _ D N_b', 'v:text > h:mandar@ / _ O {d:the d:a D4}', 'v:text > h:mandar@ / _ {d:the d:a D4} {N A}', 'v:be > h:valer / _ a:worth', 'v:be > h:valer / _ ADV a:worth', 'h:salir > h:ir! / {n:power n:light:p n:light n:electricity} _', 'h:parecer > h:parecer! / _ {d:my d:your d:his d:our} Nh', 'v:look > h:ver! / w:how {SUB you it N NAME UNK} _', 'v:look > h:ver! / w:how D N _', 'v:look > h:ver! / w:how {m:do m:does m:did} {SUB you it N NAME UNK} _', 'v:look > h:ver! / w:how {m:do m:does m:did} D N _', 'h:rendir > h:dejar / _ V', 'v:join > h:unir! / _ GROUP', 'v:join > h:unir! / _ D GROUP', 'v:join > h:unir! / _ D A GROUP', 'v:meet > h:reunir! / _ PREP:with')
    go('MAIN', 'a:worth {it o:it s:it} > t:lapena 0 / h:valer _', 'a:worth > 0 / h:valer _', 'a:worth > 0 / h:valer ADV _', 'd:the > PREP:to d:the / h:unir! _', 'h:enfriar! > h:hacerfrio / s:it _', 'v:answer > v:open / _ d:the n:door', 'd:a > 0 / {v:have CONJ:and com} _ {n:cough n:fever n:headache n:sore_throat}', 'd:a > PREP:to d:a / h:unir! _', 'D4 > PREP:to D4 / h:unir! _', 'd:the > PREP:from d:the / v:leave _ EXITS', 'd:a > PREP:from d:a / v:leave _ EXITS', 'D4 > PREP:from D4 / v:leave _ EXITS', 'd:this > PREP:from d:this / v:leave _ EXITS', '{n:goal n:goal:p} > {n:goalg n:goalg:p} / v:score _', '{n:goal n:goal:p} > {n:goalg n:goalg:p} / v:score {D NUM A} _', '{n:goal n:goal:p} > {n:goalg n:goalg:p} / v:score D {NUM A} _', 'n:gas > n:gasg / v:smell _', 'n:season > n:seasony / a:favorite _', 'n:fire > n:campfire / {PREP:by LOC:next_to PREP:around} _', 'n:fire > n:campfire / {PREP:by LOC:next_to PREP:around} D _')
    # Verb forms
    front = ['STN V _', 'STN INTJ V _', 'STN INTJ com V _', 'STN {ADV CONJ} V _', 'STN {ADV CONJ} com V _', 'STN {UNK NAME} com V _', 'STN INTJ com INTJ V _', 'com V _', 'com ADV V _', 'com INTJ V _', '{CONJ com} INTJ:please V _']
    go('MAIN F', *[f'f:B > f:sub2 / {c.replace("V _", "m:do neg V _")}' for c in front], 'f:B > f:sub2 / STN ADV:never V _', 'f:B > f:sub2 / {CONJ com} m:do neg V _', 'f:B > f:sub2 / INTJ:please m:do neg V _', *[f'f:B > f:imp / {c}' for c in front])
    S['AO'] = ['CONJ:and', 'CONJ:or']; go('to V F M SUB CONJ com STOP t:vamosa c:que WH START N', 'f:B > f:fut / m:will V F AO V _', 'f:B > f:cond / m:would V F AO V _', 'f:B > f:inf / MODV F V F AO V _', 'f:B > f:inf / to V F AO V _', 'f:B > f:fut / m:will V F N AO V _', 'f:B > f:cond / m:would V F N AO V _', 'f:B > f:inf / MODV F V F N AO V _', 'f:B > f:inf / to V F N AO V _')
    S['BPAST'] = [x for x in S['PUT='] + ['v:'+w for w in 'put cut hit quit let shut set bet read hurt cost fit spread'.split()] + ['h:renunciar'] if has(x)]; go('F V SUB you M CONJ START com STOP N to t:todos', *[f'f:B > {t} / {m} {x}V f:B CONJ:and V _' for m, t in (('m:did', 'f:D'), ('{m:do m:does}', 'f:pres'), ('m:will', 'f:fut'), ('m:would', 'f:cond')) for x in ('{SUB you N} ', '')], 'f:B > = / {MODV} F {SUB you Nmp Nfp} V _', 'f:B > = / M {SUB you Nmp Nfp} V _', 'f:B > = / BPAST _', 'f:B > f:pres / {SUB you} V _', 'f:B > f:pres / {START CONJ com} {Nmp Nfp} V _', 'f:B > f:pres / f:pres CONJ:and V _', 'f:B > f:pres / f:pres N CONJ:and V _')
    go('F V CONJ SUB START STOP you M to', 'f:B > f:imp / f:imp CONJ:and V _', 'f:B > f:inf / f:B CONJ:and V _')
    go('V F O N NAME UNK A', 'v:keep > h:seguir / _ F V f:G'); go('V F MAIN', 'f:B > f:inf / {v:go v:come PREP:than PREP:without LOC:about_to} V _', 'f:B > f:inf / {v:go v:come} F V _')
    go('M V F', *[f'm:would > ns0 sl0 v:have f:D p:X su0 / _ {n}V {{f:D f:N}}' for n in ('',)]); go('M V F neg', 'm:would > ns0 sl0 v:have f:D p:X su0 / _ neg V {f:D f:N}')
    seq = 'V F PREP LOC CONJ STOP com A WH to c:que M START'
    go(seq, 'v:be > v:go / _ F v:go f:G', *[f'v:be > {x} / _ F {x} f:G' for x in S['MOVE']]); go(seq, *[f'{x} f:G > 0 0 / {x} F _' for x in ['v:go'] + S['MOVE']])
    go(seq, 'f:G > f:ger / {v:be h:seguir} F V _', 'f:G > f:ger / f:ger CONJ:and V _')
    see = 'V F SUB N NAME UNK STOP CONJ com to PREP c:que START M WH A LIT'
    S['PAST'] = ['f:D', 'f:N']
    go(see, 'v:be > h:haber / {s:he s:she s:it that t:eso} _ F v:be f:N', 'v:be > h:haber / {s:he s:she} _ F {v:become v:go v:come v:arrive} f:N'); go(see, 'v:have > h:haber / _ F V PAST', 'v:have > h:haber / _ F {SUB N NAME UNK} V PAST'); go(see, 'PAST > f:pp / h:haber F V _', 'PAST > f:pp / h:haber F {SUB N NAME UNK} V _', 'PAST > f:pp / {v:be v:get} F V _')
    S['PST'] = ['f:pret', 'f:impf', 'f:W', 'f:cond']; S['SAME'] = ['v:'+w for w in 'set put cut read hit hurt let cost fit'.split()]; S['ONE3'] = ['s:he', 's:she', 's:it'] + S['Nms'] + S['Nfs'] + S['NAME'] + S['UNK']; S['AGO'] = [t for t in S['ADV'] if t.split(':')[1].startswith(('last', 'yesterday', 'ago'))]
    go('SAME f:B ONE3 M MODV START STOP to v:help v:make v:see AGO', *[f'f:B > = / {c} SAME _' for c in ('{M MODV v:help v:make v:see} ONE3', '{M MODV to}')], 'f:B > f:D / ONE3 SAME _', ); go('SAME f:B M MODV STOP to AGO', 'f:B > = / {M MODV to} SAME _', 'f:B > f:D / SAME _ AGO')
    S['PUTS'] = [x for x in S['PUT=']] + [x for x in ('v:put', 'v:cut', 'v:hit', 'v:quit', 'v:let', 'v:shut', 'v:set', 'v:bet', 'h:renunciar') if has(x)]; S['FREQ'] = [x for x in S['ADV'] if x.split(':')[1].startswith(('always', 'usually', 'often', 'never', 'sometimes', 'every', 'rarely', 'normally', 'generally'))]
    go('PUTS f:B SUB N NAME UNK M MODV to STOP FREQ START CONJ', 'f:B > = / {M MODV to FREQ CONJ:if} PUTS _', 'f:B > = / {M MODV CONJ:if} {SUB N NAME UNK} PUTS _', 'f:B > = / PUTS _ FREQ', 'f:B > f:D / {s:I s:we s:they s:he s:she s:it Nms Nfs NAME UNK} PUTS _')
    go('F MAIN', *[f'v:meet > h:ver! / _ {{f:inf f:pres f:fut f:ger f:B f:G}} {x}' for x in ('{STOP com ADV PREP LOC CONJ NUM}', 'NAME {STOP com ADV PREP LOC CONJ NUM}')])
    # Tonight, tomorrow and other times to come turn "I am leaving" into the plain present
    S['FUT'] = [t for t in S['ADV'] if t.split(':')[1].startswith(('tomorrow', 'tonight', 'next_', 'next ', 'on_', 'on ', 'this_weekend', 'this weekend', 'soon', 'later'))] + [t for t in S['NAME'] if t.split(':')[1] in 'monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december'.split()] + ['n:weekend', 'n:summer', 'n:winter']
    go('v:be F V FUT STOP com CONJ PQ p:-', *[f'v:be f:pres p:{p} V {{f:G f:ger}} p:- > 0 0 0 = f:pres p:{p} / _ {x}FUT' for x in ('', 'CONJ:and ') for p in ('1s', '3', 'P')])
    # playing after a noun says how: broke his arm playing
    go('V F N NAME UNK O PREP CONJ STOP com LIT', 'f:G > f:ger / {N NAME UNK O} V _')
    go('to V F M CONJ com STOP t:vamosa c:que WH START', 'f:B > f:inf / {to t:vamosa c:que} V _', 'f:B > f:inf / MODV F V _', 'f:B > f:fut / m:will V _', 'f:B > f:cond / m:would V _', 'f:B > f:pres / {m:do m:does} V _', 'f:B > f:D / m:did V _',
       'f:B > f:inf / {v:help v:let v:make v:see v:hear} F V _', 'f:B > f:impf / m:used V _', 'f:G > f:inf', 'f:B > f:pres'); go('F P', 'p:- > p:P / f:inf _')
    go('F V CONJ SUB N you STOP com NAME UNK t:todos t:nadie t:alguien', 'f:pres > f:inf / f:inf CONJ:and V _', 'f:pres > f:inf / f:inf N CONJ:and V _')
    S['DRINK'] = pickset('n', 'coffee coffee:p tea tea:p beer beer:p wine drink drink:p juice soda soda:p'); go('MAIN', 'v:have > h:tomar / _ {NUM d:a d:few d:couple} DRINK', 'v:have > h:tomar / _ {NUM d:a d:few d:couple} A DRINK')
    go('V F D MAIN', 'v:be > = / s:it _ F ADV:late', 'v:be > h:llegar / _ F {ADV:late ADV:early}'); go('V F D A r:when com STOP', 'f:D > f:impf / r:when v:be F A com v:have _'); go('V F D MAIN', 'f:D > f:pret / v:have _ d:a', 'f:D > f:impf / {V_w h:haber} _', '{f:D f:N} > f:pret', 'f:3 > f:pres')
    go('F V M neg WH RX', '{f:pret f:impf f:W} > f:isub / neg v:believe F V _')
    go('F V M neg', 'f:pres > f:subj / neg v:believe {f:pres f:subj} V _', 'f:pres > f:subj / neg v:believe {f:pres f:subj} V f:pres V _'); go('F V t:antesde t:hastaque', 'f:pres > f:subj / {t:antesde t:hastaque} V _'); go('F V GLAD t:deque', 'f:pres > f:subj / GLAD t:deque V _'); go('F V t:deque GLAD t:antesde t:ojala t:comosi t:paraque t:deloque STOP com', 'PST > f:isub / {t:antesde t:ojala t:comosi} V _', 'PST > f:isub / GLAD t:deque V _', 'f:pret > f:impf / t:deloque v:want _', 'f:pret > f:impf / t:deloque {v:expect v:think v:believe v:need v:remember} _')
    go('F V ADV:barely ADV:hardly', 'f:cond > f:impf / h:poder _ {ADV:barely ADV:hardly}')
    go('F V CONJ:that r:who SUB you it ADV:anything t:anyone t:nadie ADV:nothing', *[f'f:pres > f:subj / {{ADV:anything t:anyone t:nadie ADV:nothing}} {x}V _' for x in ('{CONJ:that r:who} ', '{CONJ:that r:who} SUB ', '{CONJ:that r:who} {you it} ')])
    S['SUGG'] = [x for x in ('v:suggest', 'v:recommend', 'v:insist', 'v:demand') if has(x)]; go('F V CONJ SUB you it N com STOP', *[f'f:pres > f:subj / SUGG {{f:pres f:pret f:inf f:fut}} {x}V _' for x in ('CONJ:that SUB ', 'SUB ', 'CONJ:that N ', 'CONJ:that {you it} ')]); go('F V CONJ', 'f:pres > f:subj / CONJ:unless V _', 'f:pres > f:subj / CONJ:just_in_case V _'); go('F V', 'f:subj > f:isub / SUGG f:pret V _')
    go('F V CONJ:that g:so2 g:tanta g:tanto d:somany', 'f:cond > f:pret / {g:so2 d:somany} CONJ:that h:poder _')
    # If I had known, I would have: past after if goes with a conditional
    gap = ['', 'V F ', 'com ', 'V F com ', 'com V F ', 'V F V F com ', 'V F com V F ']; go('CONJ:if V F com', 'f:cond > f:isub / CONJ:if V _', *[f'PST > f:isub / CONJ:if V _ {x}V f:cond' for x in gap], *[f'PST > f:isub / f:cond {x}CONJ:if V _' for x in gap[:4]])
    go('f:imp f:cond f:pres CONJ:so SUB STOP com h:poder', 'CONJ:so > = / com _', 'CONJ:so > t:paraque / f:imp _ SUB', 'CONJ:so > t:paraque / f:imp SUB _ SUB', 'CONJ:so > t:paraque / f:imp SUB f:pres _ SUB', 'CONJ:so > t:paraque / f:imp f:pres _ SUB', 'CONJ:so > t:paraque / _ SUB h:poder f:pres', 'CONJ:so > t:paraque / _ SUB h:poder f:cond', 'CONJ:so > t:paraque / _ SUB f:cond'); go('F V t:paraque', 'f:cond > f:isub / t:paraque V _'); go('F V neg CONJ:that', 'f:pres > f:subj / v:be F neg CONJ:that V _', 'f:pres > f:subj / v:be F neg CONJ:that neg V _'); go('F V t:paraque CONJ:so_that', 'f:pres > f:subj / {t:paraque CONJ:so_that} V _')
    go('V F D', 'f:ger > f:pp / h:estar F {v:sit v:stand} _')
    go('V F MAIN ns0', 'f:imp > f:subj / STN v:have _ d:a {a:good a:nice a:great a:safe}'); go('START V F ns0', 'ns0 > c:que / STN _ v:have f:subj')
    go('V F t:desdeque START', 't:desdeque > t:yaque / START _ V f:pres')
    # Which Spanish verb: be, know, play, love and a few more
    go('V F N NAME UNK STOP CONJ PREP LOC A', 'v:be > h:estar / _ F V f:ger', 'v:be > h:estar / _ F {N NAME UNK} V f:ger')
    go('MAIN', 'v:be > v:cost / q:cuanto _')
    go('V PREP LIT', 'v:care > = / _ PREP:for', '{v:care v:mind} > h:importar'); S['NERV'] = pickset('a', 'nervous sad angry mad sick uncomfortable jealous anxious'); S['CASH'] = pickset('n', 'money time energy water dollar:p'); S['GROWS'] = pickset('n', 'tomato tomato:p vegetable vegetable:p flower flower:p plant plant:p fruit fruit:p herb:p corn potato:p rice food'); S['TALE'] = pickset('n', 'story story:p joke joke:p secret secret:p')
    dd = ('', 'D ', 'A ', 'D A ', 'O ', 'O D ', 'O A ', 'O D A '); ch = lambda a, b, n, x=dd: [f'{a} > {b} / _ {d}{n}' for d in x]
    go('MAIN', *ch('v:make', 'h:poner', 'NERV', ('O ', 'D N ', 'NAME ', 'O G ')), *ch('v:tell', 'h:contar', 'TALE'), *ch('v:grow', 'h:cultivar', 'GROWS', dd[:4]), *ch('v:save', 'v:save', 'CASH', dd[:4]), 'v:save > h:guardar / _ {D O N}', 'v:get > v:be / _ V',
       *[f'n:game > n:match / {v} {d}_' for v in '{v:watch v:win v:lose v:see}'.split('|') for d in ('d:the ', 'd:the A ', 'D ')], 'v:know > h:conocer / _ {t:anyone t:alguien t:nadie}', 'v:try > v:taste / _ A N')
    S['TRIED'] = pickset('n', 'food dish restaurant soup recipe drink wine beer cake pizza')
    S['OLD'] = ['w:how_old']; S['AXL'] = [a for a in S['Ax'] if a not in ('a:hot', 'a:cold', 'a:sunny', 'a:windy')]; S['SKY'] = ['a:hot', 'a:cold', 'a:sunny', 'a:windy']; S['WHO'] = ['t:anyone', 't:alguien', 't:todos', 't:nadie'] + [x for x in S['SUB'] if x != 's:it'] + S['Nh'] + S['UNK'] + S['NAME'] + ['w:who', 'r:who']
    calm = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O SUB UNK START STOP to com c:que RX'
    go(calm + ' ADV', 'v:be > v:make / {ADV:today ADV:tomorrow ADV:yesterday ADV:tonight} _ SKY', 'v:get > v:make / s:it _ {SKY n:cold}'); go(calm, 'v:be > v:make / s:it _ SKY', 'v:be > v:make / _ s:it SKY', 'v:be > h:tener / {WHO START INTJ} _ Ax', 'v:be > h:tener / _ WHO Ax', 'v:be > h:tener / {N ADV} _ AXL', 'v:be > h:tener / _ N AXL', 'v:be > h:tener / _ NUM {n:year n:year:p}', 'v:be > h:tener / WHO _ NUM {STOP com CONJ PREP}', 'v:be > h:tener / OLD _')
    go(calm, 'Ax > X / {h:tener v:make v:give} _', 'Ax > X / v:give O _', 'Ax > X / {h:tener v:make} {WHO N} _', 'Ax > t:con X / A CONJ:and _ {STOP com CONJ PREP ADV}')
    go(calm, 'num > =', 'NUM > NUM t:anos / {START CONJ com t:que c:que WHO} h:tener _ {STOP com CONJ}', 'NUM > NUM t:anos / h:tener WHO _ {STOP com CONJ}')
    go('G X', 'g:very > g:mucha / _ Xf', 'g:very > g:mucho / _ Xm', 'g:so2 > g:tanta / _ Xf', 'g:so2 > g:tanto / _ Xm', 'g:too2 > g:demasiada / _ Xf', 'g:really2 > g:mucha / _ Xf', 'g:really2 > g:mucho / _ Xm')
    noun = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O UNK START STOP to com c:que RX'
    S['EVENT'] = ['n:'+x for x in 'party trip movie film exam test meeting concert match game class flight dinner lunch wedding journey show lesson interview race festival presentation vacation surprise accident'.split() if has('n:'+x)]
    S['STILL'] = [x for x in ('PREP:from', 'PREP:for', 'PREP:of', 'PREP:about', 'PREP:like', 'PREP:by', 'PREP:than') if has(x)]; S['PLC'] = [p for p in S['PREP'] if p not in S['STILL']]; S['THING'] = S['N'] + S['NAME'] + S['UNK'] + ['t:esto', 't:eso', 't:todos']
    S['STATE'] = ['v:cover', 'v:close', 'v:fill', 'v:lock', 'v:park', 'v:hang', 'v:book']; go('V F', 'v:be > h:estar / _ F STATE f:pp')
    S['SPL'] = ['sPREP:on', 'sPREP:in', 'sPREP:at']; go(noun + ' SPREP', 'v:be > v:ser / w:where _ sPREP:from', 'v:be > v:ser / w:where _ {N NAME UNK} sPREP:from', 'v:be > h:estar / _ N SPL')
    go(noun, 'v:be > = / _ PREP:on NAME', 'v:be > h:estar / {w:where w:how_far w:which_way} _', 'v:be > h:estar / w:where {N NAME UNK SUB} _', 'v:be > = / _ A N', 'v:be > = / _ {N NAME UNK} STILL', 'v:be > = / _ STILL', 'v:be > h:estar / {w:where w:how} _', 'v:be > h:estar / _ {LOC PLC Ae PREP:without}', 'v:be > h:estar / {STQ WH} _ THING {LOC PLC Ae}', 'v:be > h:estar / CONJ _ THING {LOC Ae}')
    S['TASTY'] = pickset('a', 'salty spicy bland sour bitter tasty delicious yummy')
    go('MAIN', 'v:be > h:estar / _ {ADV:together ADV:away ADV:well ADV:nowhere_to_be_found ADV:nowhere}', 'v:be > h:estar / {d:the d:this d:that_ D4} N _ TASTY', 'v:be > h:estar / {d:the d:this d:that_ D4} N _ G TASTY'); S['HAPPEN'] = pickset('n', 'accident fire storm earthquake explosion fight robbery'); go('F V N', 'f:W > f:pret / h:hay _ HAPPEN')
    go('F V', 'f:W > = / V_c F v:be _ V f:pp', 'f:W > f:impf / V_c F v:be _'); go('F V SUB N NAME UNK WH STOP CONJ', 'f:W > f:pret / w:how h:estar _', 'f:W > f:pret / v:be _ V f:pp', 'f:W > f:impf / {h:estar h:tener h:hay v:make v:go} _', 'f:W > f:impf / WHO v:be _', 'f:W > f:impf / {START WH} v:be _ WHO', 'f:W > f:pret / EVENT v:be _', 'f:W > f:impf / N v:be _', 'f:W > f:pret')
    nod = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O SUB UNK START STOP to com c:que ADV RX'
    S['TURN'] = pickset('n', 'bus train flight plane class call call:p game match meeting show movie deadline appointment chance opportunity turn stop exit lesson boat'); S['NXX'] = [n for n in S['Nx'] if n not in S['N_t']]; S['BALL'] = ['n:soccer', 'n:football', 'n:basketball', 'n:tennis']
    go(calm, 'v:know > h:conocer / _ {Nh NAME UNK PLACE o:him o:her o:them}', 'v:know > h:conocer / _ A {Nh PLACE}'); go('N SUB NAME UNK V STOP CONJ', 'v:work > h:funcionar / {NXX} _'); go(nod, 'PREP:to > PREP:in / {v:be h:estar} _', 'v:get > h:poner / _ A', 'v:get > h:llegar / _ PREP:to', 'v:play > h:tocar / _ {N_i n:music n:song}', 'v:love > = / _ {O Nh UNK s:it}', 'v:love > = / STOP _', 'v:love > h:encantar', 'v:leave > h:dejar / _ {N O}', 'v:look > h:parecer / _ A', 'v:look > h:parecer / _ {G ADV:a_little ADV:a_bit} A', 'v:taste > = / _ A N', 'v:taste > h:saber / _ {A ADV:better ADV:well PREP:like}', 'v:taste > h:saber / _ {G ADV:a_little ADV:a_bit} A', *[f'v:miss > h:perder / _ {d}TURN' for d in ('', 'D ', 'A ', 'D A ')],
       'v:spend > v:pass / _ {N_t n:time}', 'v:stop > h:dejar / _ V', 'v:get > h:recibir / _ {n:email n:letter n:message n:gift n:present}')
    S['GU'] = ['v:like', 'h:encantar', 'h:importar'];
    # Person: every verb learns its subject
    subj = [('s:I', '1s'), ('s:you', '2s'), ('{s:he s:it}', '3m'), ('s:she', '3f'), ('s:we', '1p'), ('{s:they s:guys TP}', '3pm'), ('TN', '1p'), ('TS', '3m'), ('Nms', '3m'), ('Nfs', '3f'), ('Nmp', '3pm'), ('Nfp', '3pf'), ('NAMEf', '3f'), ('{NAMEo UNK NUM t:anyone t:locual t:alguien t:nadie t:esto t:eso t:mio ADV:everything ADV:something ADV:nothing ADV:anything}', '3m')]
    S['ONE'] = S['SUB'] + S['N'] + S['NAME'] + S['UNK']; S['AUXV'] = ['v:be', 'v:ser', 'h:preferir', 'h:estar', 'h:tener', 'h:poder', 'h:deber', 'h:haber', 'v:make', 'v:cost']; S['HOWN'] = ['d:what', 'd:howmany']; S['LEAD'] = S['STQ'] + S['WH'] + ['r:what']
    go('V F PQ', 'PQ > p:3m / h:hay F _', 'PQ > p:2s / V {f:imp f:sub2} _')
    S['NAMEo'] = [t for t in S['NAME'] if t not in S['NAMEf']]; see = 'SUB N NAME UNK NUM t:anyone t:locual t:alguien t:nadie TP TN TS t:esto t:eso t:mio ADV:everything ADV:something ADV:nothing ADV:anything V F PQ STOP CONJ PREP START WH HOWN com q:cuanto r:what r:who LOC'
    go('V F P t:mejorno t:vamosa', 'Pu > p:1p / {t:mejorno t:vamosa} V F _')
    go('STQ V F P SUB N NAME UNK WH HOWN NUM LIT', 'Pu > p:2s / STQ {v:want v:need} FF _')
    go(see, 'p:X > = / V {f:inf} _',
       *[f'Pu > p:{p} / {c} AUXV FF _ {s}' for s, p in subj for c in ('LEAD', 'q:cuanto', 'HOWN N', 'CONJ:and')], *[f'Pu > p:{p} / STQ V FF _ {s}' for s, p in subj], *[f'Pu > p:{p} / WH V FF _ {s}' for s, p in subj[:7]],
       'Pu > p:1p / ONE CONJ:and s:I V FF _', 'Pu > p:1p / s:I CONJ:and ONE V FF _', 'Pu > p:3pm / {START com CONJ} ONE CONJ:and ONE V FF _', 'Pu > p:3pm / LEAD AUXV FF _ ONE CONJ:and ONE', *[f'Pu > p:{p} / {s} CONJ:that ONE V F {x}V FF _' for s, p in subj if s[0] == 'N' for x in ('', 'PQ ', 'V F ', 'PQ V F ', 'PQ V F PQ ')],
       *[f'Pu > p:{p} / {s} {{PREP LOC}} {{N NAME UNK NUM}} V FF _' for s, p in subj if s[0] == 'N'], *[f'Pu > p:{p} / {s} {c}{{CONJ:that r:who}} V FF _' for s, p in subj if s[0] == 'N' or 't:anyone' in s for c in ('', 'com ')], *[f'Pu > p:{p} / {s} V FF _' for s, p in subj], 'Pu > p:3m / {WH HOWN} V FF _')
    go('PQ STOP', *[f'Pu > p:{p} / p:{p} _' for p in ('1s', '2s', '3m', '3f', '1p', '3pm', '3pf')], 'Pu > p:3m')
    go('V P N NAME STOP CONJ PREP', '{NF} > {NF+} / v:be {p:3f p:3pf} _', '{NF} > {NF+} / v:be {p:3f p:3pf} {N NAMEf} _'); go('V F P w:cual', 'w:cual > w:cuales / _ v:be F {p:3pm p:3pf}')
    for a, b in (('3f', 'ppfs'), ('1p', 'ppmp'), ('3pm', 'ppmp'), ('3pf', 'ppfp')): go('V F PQ', f'f:pp > f:{b} / {{v:be h:estar}} F p:{a} V _')
    # hungry and a little bored: tengo hambre y estoy aburrido
    go('V F PQ X CONJ A STOP com', *[f'CONJ:and > CONJ:and h:estar f:{f} p:{p} / h:tener f:{f} p:{p} X _ Ae' for f in ('pres', 'impf', 'pret', 'fut') for p in ('1s', '2s', '3m', '3f', '1p', '3pm', '3pf')])
    # like and love turn around: me gusta el café
    who = {'1s': 'me', '2s': 'te', '3m': 'le', '3f': 'le', '1p': 'nos', '3pm': 'les', '3pf': 'les'}; refl = who | {'3m': 'se', '3f': 'se', '3pm': 'se', '3pf': 'se'}
    go('sl0 su0 V F P', 'su0 > e:le / GU f:inf {p:3m p:X p:-} _', 'sl0 > = / _ GU f:inf', *[f'sl0 > c:{c} / _ GU F p:{p}' for p, c in who.items()])
    go('GU F P N V STOP CONJ WH HOWN', 'P > p:3pm / GU F _ {Nmp Nfp}', 'P > p:3pm / HOWN {Nmp Nfp} GU F _', 'P > p:3m / GU F _')
    go('MAIN pa0', 'pa0 > = / {D A NUM} _', *[f'pa0 > t:a / _ {n} {m}GU' for m in ('', 'ADV ', 'M ', 'M neg ', 'M ADV ') for n in ('D pa0 N', 'D A pa0 N', '{UNK N NAME}', '{t:nadie t:todos t:anyone t:alguien}')])
    go('SUB GU MAIN', *[f's:{a} > t:a t:{b} / _ {m}GU' for m in ('', 'M ', 'M neg ', 'ADV ', 'M ADV ') for a, b in (('he', 'el'), ('she', 'ella'), ('they', 'ellos'))])
    S['MEAL'] = ['n:breakfast', 'n:lunch', 'n:dinner']; go('X PREP MAIN', 'PREP:of > PREP:to / {x:afraid x:scared} _'); go('MAIN', 'PREP:about > PREP:by / A _', 'PREP:for > PREP:by / {n:birthday INTJ:thank_you INTJ:thanks INTJ:thank_you_very_much INTJ:thank_you_so_much INTJ:sorry INTJ:i\'m_sorry} _', 'PREP:for > PREP:by / _ d:his n:birthday', 'PREP:for > PREP:by / _ {d:my d:your} n:birthday', 'PREP:in > PREP:of / SUPER N _', 'n:people > n:person:p / NUM _', 'n:people > n:person:p / NUM ADV:more _')
    S['INST'] = pickset('n', 'school church college university hospital prison jail'); S['LINKW'] = [x for x in 'CONJ:that t:deque c:que w:why w:how r:when CONJ:but CONJ:because CONJ:if CONJ:and CONJ:although CONJ:while t:antesde t:hastaque'.split() if has(x)]; S['HATE'] = [x for x in ('v:hate', 'v:prefer', 'h:preferir', 'h:odiar', 'v:adore', 'h:importar') if has(x)]; S['CLASS'] = pickset('n', 'class work school practice training')
    go('MAIN', 'A > d:the A / {GU HATE} _ N', 'A > d:the A / M _ N V', 'A > d:the A / LINKW _ Nmp {V M}', 'A > d:the A / LINKW _ Nfp {V M}')
    S['KIN'] = pickset('n', 'mom dad mommy daddy'); go('MAIN X ds0', 'ds0 > = / _ KIN', 'ds0 > d:the / {LINKW com} _ N {V M MODV}', 'ds0 > d:the / HATE _ N', 'ds0 > d:the / {PREP:in PREP:at} _ INST', 'ds0 > d:the / PREP:during _ N', 'ds0 > d:the / {PREP:before PREP:after} _ CLASS', 'ds0 > d:the / {v:cancel v:miss h:perder v:skip v:start v:finish} _ {INST CLASS}', 'ds0 > d:the / {PREP:since PREP:until PREP:before PREP:after} _ {n:noon n:thanksgiving}')
    S['INST'] = pickset('n', 'school church college university hospital prison jail'); go('MAIN X ds0', 'ds0 > d:the / GU _ N', 'ds0 > d:the / {PREP:from PREP:to} _ INST', 'ds0 > d:the / M _ N V', 'ds0 > t:a d:the / v:play _ BALL', 'ds0 > = / _ KIN', 'ds0 > d:the / START _ N', 'ds0 > d:the / {V STQ PREP} _ MEAL', 'ds0 > d:the / {X a:allergic} {PREP:of PREP:to} _ N', 'ds0 > d:the / PREP:to _ {n:work n:bed}', 'ds0 > d:the / PREP _ N NUM', 'ds0 > d:the / STQ MODV _ N')
    go('sl0 D N V MAIN', *[f'sl0 > c:{c} / d:{d} N_b _ v:hurt' for d, c in dict(my='me', your='te', his='le', our='nos').items()]); go('D N V MAIN', '{d:my d:your d:his d:our} > d:the / _ N_b v:hurt')
    # Object pronouns go before a finite verb and after an infinitive or a command
    S['VT'] = ['v:want', 'v:tell', 'v:remind', 'v:ask', 'h:pedir', 'v:need']; S['WHEN'] = ['r:when', 'ADV:as_soon_as_possible']; go('MAIN', 'v:ask > h:pedir / _ O to')
    go('V F O to WH', 'f:inf > f:subj / VT F O to V _'); go('V F O to PQ WH', *[f'PQ > p:{p} / VT F PQ o:{o} to V f:subj _' for o, p in dict(me='1s', you='2s', us='1p', him='3m', her='3f', them='3pm', it='3m', guys='3pm').items()])
    go('V O to WH', 'to > c:que / {v:tell v:remind h:pedir} O _ V', *[f'o:{o} to > c:que {t} / {{v:want v:need}} _ V' for o, t in dict(me='t:yo', him='t:el', her='t:ella', them='t:ellos', guys='t:ustedes').items()], 'O to > 0 c:que / {v:want v:need} _ V')
    go('V F N to', 'f:inf > f:subj / v:want F N to V _'); go('V F N to PQ su0', *[f'PQ > p:{p} / v:want F PQ su0 N{k} to V f:subj _' for k, p in dict(ms='3m', fs='3f', mp='3pm', fp='3pf').items()]); go('V su0 N to', 'su0 > c:que / v:want _ N to'); go('V N to', 'to > 0 / v:want N _')
    S['WHENX'] = ['r:when', 'CONJ:as_soon_as']; go('F WHENX STOP V', 'f:pres > f:subj / {f:imp f:fut f:cond} WHENX V _', 'f:pres > f:subj / {f:imp f:fut f:cond} V F WHENX V _', 'f:pres > f:subj / {f:imp f:fut f:cond h:poder} V F WHENX V _', 'f:pres > f:subj / {v:go h:poder} F V F WHENX V _', 'f:pres > f:subj / r:when V _ V {f:imp f:fut}', 'f:pres > f:subj / v:hope {f:pres} V _')
    go('V F P O N_b D', *[f'v:{a} > h:{b} / _ F P DEF N_b' for a, b in (('break', 'romper'), ('cut', 'cortar'), ('burn', 'quemar'))], 'v:wash > h:lavar / _ F P DEF N_b', 'v:brush > h:cepillar / _ F P DEF N_b', 'DEF > d:the / {h:lavar h:cepillar h:romper h:cortar h:quemar} F P _ N_b'); S['HP2'] = [x for x in ('v:grind', 'v:close', 'v:open', 'h:torcer!', 'v:shake', 'v:scratch') if has(x)]; go('V D N_b', 'DEF > d:the / HP2 _ N_b'); go('V D N', 'DEF > d:the / {h:poner h:poner= h:quitar h:probar} _')
    go('V F', 'f:subj > f:isub / {v:tell v:ask h:pedir v:want v:remind v:need} {f:pret f:impf} V _')
    go('V F t:a O', 't:a > 0 / {h:tomar@ h:quedar@} F _ O')
    fin, non, obj = '{f:pres f:pret f:impf f:fut f:cond f:sub2 f:subj f:isub}', '{f:inf f:ger f:imp}', []
    for o, d, i in (('me', 'me', 'me'), ('you', 'te', 'te'), ('us', 'nos', 'nos'), ('him', 'lo', 'le'), ('her', 'la', 'le'), ('it', 'lo', 'lo'), ('them', 'los', 'les'), ('guys', 'los', 'les')): obj += [(f'o:{o}', 'V_d', i), (f'o:{o}', 'V', d)]
    two = [('o:me', 'me'), ('o:you', 'te'), ('o:us', 'nos'), ('{o:him o:her o:them}', 'se')]; S['HE'] = ['h:estar', 'h:haber']
    vis = 'V F P O sl0 su0 MAIN'
    dat = [('o:me', 'me'), ('o:you', 'te'), ('o:us', 'nos'), ('{o:him o:her}', 'le'), ('{o:them o:guys}', 'les')]; mid = ('', 'N ', 'D N ', 'D A N ', 'A N ', 'NUM N ', '{t:esto t:eso ADV:something ADV:everything ADV:anything} ')
    go(vis, *[f'sl0 > c:{c} / _ V_d {fin} P su0 {m}PREP:to {o}' for m in mid for o, c in dat], *[f'sl0 > c:{c} / _ {h} P su0 {a}sl0 V_d {f} P su0 {m}PREP:to {o}' for a in ('', 'neg ', 'ADV ') for m in mid[:4] for o, c in dat for h, f in (('{h:estar h:seguir} F', 'f:ger'), ('h:haber F', 'f:pp'))])
    go(vis, *[f'su0 > e:{c} / V_d {{f:inf f:imp}} P _ {m}PREP:to {o}' for m in mid for o, c in dat]); go('V F P C EN MAIN', *[f'PREP:to O > 0 0 / {c}{m}_' for m in mid for c in (f'C V_d {fin} P ', 'V_d {f:inf f:imp} P EN ', 'C {h:haber h:estar} F P V_d F P ')])
    go(vis, *[f'sl0 > c:{c} c:lo / _ V {fin} P su0 o:it PREP:to {o}' for o, c in two], *[f'sl0 > c:{c} / _ {h} P su0 {a}sl0 {v} {f} P su0 {o}' for a in ('', 'ADV ', 'neg ') for o, v, c in obj for h, f in (('{h:estar h:seguir} F', 'f:ger'), ('h:haber F', 'f:pp'))], *[f'sl0 > c:{c} / _ {v} {fin} P su0 {o}' for o, v, c in obj])
    go(vis, *[f'su0 > e:{c} e:lo / V {non} P _ o:it PREP:to {o}' for o, c in two], *[f'su0 > e:{c} / {v} {{f:inf f:imp}} P _ {o}' for o, v, c in obj])
    go('V F O su0', *[f'su0 > e:{c} / {{v:help v:let}} F {x}o:{o} V_r f:inf _' for o, c in dict(me='me', you='te', us='nos').items() for x in ('su0 ', '')])
    go('sl0 su0 V F P O C', 'su0 > = / {v:make v:let} F PQ su0 sl0 V_r f:inf PQ _', 'su0 > = / {v:make v:let} F PQ su0 O sl0 V_r f:inf PQ _', *[f'sl0 > c:{c} / _ {h} F p:{p} su0 sl0 V_r {f}' for p, c in refl.items() for h, f in (('{h:estar h:seguir}', 'f:ger'), ('h:haber', 'f:pp'))], *[f'sl0 > c:{c} / _ V_r {fin} p:{p}' for p, c in refl.items()], *[f'su0 > e:{c} / V_r {{f:inf f:imp}} p:{p} _' for p, c in refl.items()])
    # We met in college, the door opened: with nobody on the receiving end the verb takes se
    S['LEAF'] = pickset('n', 'door window gate door:p window:p gate:p eye:p curtain box'); S['ANTI'] = [x for x in 'v:freeze v:break v:burn v:melt v:fill v:spread h:llenar h:encender h:apagar v:crack v:rip v:tear v:shatter v:empty v:clog v:jam h:calentar h:cerrar'.split() if has(x)]; end = '{STOP com CONJ ADV PREP LOC}'; third3 = '{p:3m p:3f p:3pm p:3pf}'
    go(vis, f'sl0 > c:nos / _ v:meet {fin} p:1p su0 {end}', f'sl0 > c:se / _ v:meet {fin} {{p:3pm p:3pf}} su0 {end}', f'sl0 > c:se / {{Nx UNK s:it}} _ ANTI {fin} {third3} su0 {end}', f'sl0 > c:se / LEAF _ {{v:open v:close}} {fin} {third3} su0 {end}')
    # myself: the object of its verb, or yo mismo
    go('V F P C EN sl0 su0 MAIN SELF', *[f'sl0 > c:{c} / _ V {fin} p:{p} su0 SELF' for p, c in refl.items()], *[f'su0 > e:{c} / V {{f:inf f:imp f:ger}} p:{p} _ SELF' for p, c in refl.items()], 'su0 > e:se / V f:inf P _ SELF'); go('V F P C EN sl0 su0 MAIN SELF', f'SELF > 0 / C V {fin} P su0 _', 'SELF > 0 / V F P EN _', 'SELF > POWN / PREP _', 'SELF > OWN')
    # Has the train left? The helper joins its verb: ¿El tren ha salido?
    go('START V F PQ N NAME UNK ns0', *[f'ns0 > h:haber f:{f} p:{p} / STQ ns0 h:haber f:{f} {{p:{p} p:{q}}} {{N NAME UNK}} _ V f:pp' for f in ('pres', 'impf') for p, q in (('3m', '3f'), ('3pm', '3pf'))]); go('START V F PQ N NAME UNK', 'h:haber F PQ > 0 0 0 / STQ _ {N NAME UNK} h:haber')
    go('F P EN', 'f:imp > f:impc / _ P EN')
    # Complement clauses, before pronouns go
    S['VQ'] = [v for v in S['V'] if v not in S['AUXV'] + S['GU'] + ['v:have', 'v:do', 'h:haber', 'h:deber', 'h:poder']]; go('V F ADV:everything N', 'f:inf > f:subj / v:make F {ADV:everything N} V _'); go('MAIN', 'SUB > c:que SUB / v:tell {t:todos t:alguien t:nadie} _')
    go('MAIN', 'SUB > c:que SUB / v:tell {NAME N UNK} _', 'SUB > c:que SUB / v:tell D N _'); go('V EN O MAIN RX', 'SUB > c:que SUB / V_c EN O _ {V M}'); go('MAIN su0 V RX', 'su0 > c:que / v:make _ {ADV:everything N} V', 'su0 > c:que / v:make _ D N V', 'su0 > c:que / VQ _ SUB {V M}', 'su0 > c:que / VQ _ SUB ADV {V M}', *[f'su0 > c:que / V_c _ {x}' for x in ('SUB', 'O SUB', 'O D N V', 'O D A N V', 'O {N UNK NAME} V', 'O {t:esto t:eso t:todos t:alguien t:nadie} V', '{t:todos t:alguien t:nadie} V', '{D} N V', 'N V', 'UNK V', 'NAME V', '{t:esto t:eso} V', 'd:that_ V', 'D A N V')])
    go('PREP O', *[f'o:{o} > t:{t} / {{PREP:than PREP:as PREP:like}} _' for o, t in dict(me='yo', you='tu', him='el', her='ella', us='nosotros', them='ellos', guys='ustedes').items()])
    go('V O PREP MAIN', 'PREP:to O > 0 0 / V o:it _', '{PREP:with t:con} o:me > t:conmigo 0', '{PREP:with t:con} o:you > t:contigo 0', *[f'o:{o} > t:{t} / {{PREP LOC t:de t:en t:con t:a t:por}} _' for o, t in dict(me='mi', you='ti', him='el', her='ella', us='nosotros', them='ellos', guys='ustedes', it='eso').items()])
    # I have already eaten: ya he comido. I have just eaten: acabo de comer
    go('V ADV SUB N', 'h:haber > h:acabar / _ ADV:just V', 'ADV:just > t:de / h:acabar _'); go('V F t:de', 'f:pp > f:inf / h:acabar F t:de V _')
    S['MOVEADV'] = [x for x in ('ADV:barely', 'ADV:hardly') if has(x)] + ['ADV:ever', 'ADV:already', 'ADV:never', 'ADV:always', 'ADV:also', 'ADV:still', 'ADV:finally', 'ADV:probably']; go('START V F PQ ADV:ever su0', 'su0 > ADV:ever / STQ h:haber F PQ su0 ADV:ever V F PQ _'); go('V F PQ ADV:ever su0', 'ADV:ever > 0 / h:haber F PQ su0 _ V F PQ ADV:ever')
    S['LY'] = pickset('ADV', 'completely totally accidentally finally officially recently nearly'); go('V F P LY su0', *[f'su0 > {a} / h:haber F P su0 {a} V F P _' for a in S['LY'] if a not in S['MOVEADV']]); go('V F P LY su0', 'LY > 0 / h:haber F P su0 _ V F P')
    go('ns0 V ADV SUB STOP com N NUM A', *[f'ns0 > {a} / _ {{h:haber h:poder h:estar v:be h:tener}} {c}{a}' for a in S['MOVEADV'] for c in ('', 'ns0 ')]); go('MAIN', 'MOVEADV > 0 / {ADV:barely ADV:hardly ADV:ever ADV:already ADV:never ADV:always ADV:also ADV:still ADV:finally ADV:probably} {h:haber h:poder h:estar v:be h:tener h:valer} _')
    # No, to, and the word a verb puts before an infinitive
    go('ns0 M neg SUB N NAME UNK V STOP CONJ that c:que ADV:nothing ADV:nowhere ADV:nowhere_to_be_found D', 'ns0 > t:no / M neg _', 'ns0 > t:no / M neg {SUB N NAME UNK} _', 'ns0 > t:no / M neg D N _', 'ns0 > t:no / _ V neg', 'ns0 > t:no / _ V {ADV:nothing d:no ADV:nowhere ADV:nowhere_to_be_found}', 'ns0 > t:no / _ V {t:nadie}'); go('V d:no', 'd:no > d:any / V _'); go('t:no t:anyone STOP CONJ', 't:anyone > t:nadie / t:no _'); go('PREP:without t:anyone ADV:anything ADV:something STOP com CONJ', 't:anyone > t:nadie / PREP:without _', '{ADV:anything ADV:something} > ADV:nothing / PREP:without _'); go('t:no ADV:anymore ADV:yet STOP com CONJ', 't:no > t:yano / _ ADV:anymore', 't:no > t:todaviano / _ ADV:yet'); go('t:yano t:todaviano ADV:anymore ADV:yet STOP com CONJ', 'ADV:anymore > 0 / t:yano _', 'ADV:yet > 0 / t:todaviano _'); go('START STOP neg t:no t:todaviano ADV:yet', 'ADV:yet > ADV:already / STQ _'); go('V MI MAIN', 'MI > = / v:be _', 'MI > = / STQ v:be {t:esto t:eso N NAME} _', 'MI > = / STQ v:be D N _', 'MI > EL')
    go('t:no ADV:anything STOP CONJ', 'ADV:anything > = / t:no _', 'ADV:anything > ADV:something')
    S['PURP'] = [x for x in ('v:'+w for w in 'call stop work study wake use sell sit save write text run rest pay fight stay live eat cook arrive travel drive walk fly leave buy open close sing smile wait meet read'.split()) if has(x)] + [x for x in ('h:salir', 'h:levantar', 'h:despertar', 'h:reunir!', 'h:llamar') if has(x)]
    S['EASY'] = [f'a:{x}' for x in 'easy difficult hard important necessary possible impossible nice good better best fun great'.split()]
    go('MAIN ns0', 'ns0 > t:a / v:help O _ V'); go('MAIN', 'n:time > t:hora / _ to', 'to > t:a / {V_m v:go} _', 'to > t:a / v:go {SUB N NAME UNK} _', 'to > t:a / v:go D N _', 'to > t:a / v:help O _', 'to > t:para / {a:ready} _', 'to > 0 / s:it v:be A _', 'to > 0 / s:it v:be {G ADV:more} A _', 'to > t:para / PURP _ V', *[f'to > 0 / v:take {x}N_t _' for x in ('', 'O ', 'D ', 'NUM ', 'O D ', 'O NUM ')], 'to > t:conquien / {t:alguien t:nadie t:anyone Nh} _ h:hablar t:con {STOP com CONJ}', 'to > 0 / {V WH START EASY} _', 'to > 0 / {V WH EASY} neg _', 'to > c:que / V O _', 'to > t:de / t:hora _', 'to > t:de / a:happy _', 'to > t:para / {N LOC ADV NAME UNK A O} _')
    go('MAIN', 't:con > 0 / t:conquien h:hablar _')
    go('ns0 V F MAIN', 'ns0 > t:a / {v:start v:begin v:go v:come} F _ V f:inf', 'ns0 > t:a / {v:go v:come} F ns0 _ V f:inf', 'ns0 > t:de / {h:dejar v:quit v:finish} F _ V f:inf')
    go('MAIN', 'NUM > t:las NUM / s:it v:be _ {STOP com}', 'NUM > t:las NUM / s:it v:be ADV _ {STOP com}'); go('V F P t:las', 'P > p:3pm / v:be F _ t:las')
    # Subjects that Spanish leaves out
    go('SUB t:paraque', '{s:he s:she s:they} > 0 / t:paraque _'); go('SUB V CONJ c:que N NAME STOP com', *[f'{s} > 0 / {s} {c} _' for s in ('s:he', 's:she', 's:they') for c in ('V {c:que CONJ}', 'V V {c:que CONJ}', 'V N {c:que CONJ}', 'V c:que CONJ', 'V N com CONJ', 'V V N {CONJ}')])
    alone = dict(me='yo', you='tu', him='el', her='ella', us='nosotros', them='ellos'); go('MAIN', *[f'o:{o} > t:{t} / {{START CONJ}} _ {{STOP com CONJ}}' for o, t in alone.items()], *[f's:{o} > t:{t} / {c}' for c in ('_ CONJ:and', 'START _ STOP') for o, t in dict(I='yo', you='tu', we='nosotros').items()])
    go('MAIN', 's:I > t:yo / CONJ:and _', 'SUB > 0 / WH _', 'SUB > 0 / WH M _', 'SUB > 0 / WH V _', 'SUB > 0 / N M _', 's:he > t:el', 's:she > t:ella', 's:they > t:ellos', 's:guys > t:ustedes', '{s:I s:you s:we s:it} > 0')
    E.digits(S['N'] + S['V'] + S['Aa'] + S['NM'] + S['ORD'])
    go('MAIN', 'PREP:on > 0 / _ MONTH ORD'); E.lift(S['ORD'], 'MONTH', 'MONTH _'); go('lo MONTH', 'MONTH > t:eld hs ls t:de MONTH / _ lo'); E.land(S['ORD'], False)
    # Whose: my brother's car becomes el carro de mi hermano
    go('N NM poss ds0', 'ds0 > d:the / {N NM} poss _ N')
    go('D N NM poss cd0', *[f'cd0 > t:de {d} / {d} N cd0 poss d:the N _' for d in S['D']], 'cd0 > t:de / N cd0 poss d:the N _', 'cd0 > t:de / NM poss d:the N _')
    S['NX'] = [n for n in S['Nx'] if n not in S['N_t']] + ['n:morning', 'n:night', 'n:evening', 'n:weekend']; people = S['N'] + S['NM']
    
    E.lift(S['N'], 'w:whose V t:esto t:eso', 'w:whose _ v:be'); go('lo w:whose V t:esto t:eso su0', '{t:esto t:eso} > {d:this d:that_} hs ls / lo v:be su0 _', 'su0 > = / lo v:be _ {t:esto t:eso}', 'su0 > d:the hs ls / lo v:be _'); E.land(S['N'])
    E.lift(people, 'poss N', '_ poss N'); go('lo poss N cs0', 'cs0 > hs ls / lo cs0 poss N _', 'cs0 > hs ls / lo poss N _'); E.land(people); go('D poss N', 'D > 0 / _ poss d:the N')
    thing = [n for n in S['N'] if n not in S['N_t']]; go('UNK poss px0 N', 'px0 > d:the hs ls t:de / _ UNK poss N'); E.lift(thing, 'UNK poss', 'UNK poss _'); E.land(thing, False)
    go('MAIN cd0', 'cd0 > t:de / NX cd0 N _'); E.lift(S['NX'], 'MAIN', '_ N'); go('lo N cs0', 'cs0 > hs ls / lo cs0 N _'); E.land(S['NX'])
    # Adjectives move behind the noun
    S['FRONT'] = S['Ab']; short = ['good', 'bad', 'great']
    def forms(names, k): return [f'{n}:{k}' for n in names]
    for k in AGR: S['Ab:'+k] = forms(S['Ab'], k); S['A:'+k] = forms(S['A'], k); S['D:'+k] = forms(S['D'], k)
    shorts = [f'a:{w} > a:{w}:short / _ Nms' for w in short + ['first', 'third']] + ['a:great > a:great:short / _ Nfs']
    go('MAIN', *[f'a:{w} > = / G _' for w in short], *shorts, *[f'a:{w} > a:{w}:{k} / _ N{k}' for w in short for k in AGR], *[f'Ab > Ab:{k} / _ {m}N{k}' for m in ('', 'A ', 'NUM ') for k in AGR])
    go('MAIN av0', *[f'av0 > {x} / {x} A N _' for x in S['G']]); go('A N G MAIN', 'G > 0 / _ A N')
    E.lift(S['Aa'], 'MAIN', '_ N'); go('lo N as1', 'as1 > hs ls / lo N _'); E.land(S['Aa'])
    E.lift(S['Aa'], 'MAIN', '_ N'); go('lo N A as2', 'as2 > hs ls / lo N A _'); E.land(S['Aa'])
    E.lift(S['Aa'], 'MAIN', '!N _', '!N A _', '_ {CONJ:and CONJ:but CONJ:or} N'); go('lo CONJ A N av0', *[f'av0 > hs ls {c} / lo {c} N _' for c in ('CONJ:and', 'CONJ:but', 'CONJ:or')]); go('lo CONJ N A', '{CONJ:and CONJ:but CONJ:or} > 0 / lo _ N'); E.land(S['Aa'])
    # Articles and agreement
    go('MAIN av0', 'av0 > t:mas / NUM ADV:more N _'); go('MAIN', 'ADV:more > 0 / NUM _ N', 'd:some > d:any / _ ADV:more', 'a:good > t:bien / {v:smell v:taste v:sound v:look v:feel} _')
    days = dict(monday='lunes', tuesday='martes', wednesday='miércoles', thursday='jueves', friday='viernes', saturday='sábado', sunday='domingo')
    for e in days.values(): lit('t:'+e, ' ' + e)
    go('MAIN', 'd:a > 0 / v:be _ N_j', 'd:a > 0 / v:be {SUB N NAME} _ N_j', 'd:a > 0 / v:be D N _ N_j'); S['DAY'] = [f'NAME:{d}' for d in days] + [x for x in S['NAME'] if x.split(':')[1] in 'january february march april may june july august september october november december christmas'.split()] + pickset('n', 'noon midnight christmas dinner lunch') + [x for x in S['ADV'] if x.split(':')[1].startswith(('tomorrow', 'next', 'tonight', 'now', 'then'))]
    go('MAIN oclock RX', 'PREP:by > = / _ NUM N', 'PREP:by > t:para / _ {DAY NUM}', 'PREP:by > t:para / _ d:the:ms n:end', 'PREP:by > t:para / _ {DD D} N_t', *[f'NAME:{d} > d:the:ms t:{e} / N PREP:from _ {{STOP com CONJ ADV RX}}' for d, e in days.items()], 'a:good > t:bien / {h:saber h:oler} _'); go('MAIN oclock', 'NUM > t:las NUM / {PREP:before PREP:after PREP:until PREP:since PREP:around t:para} _ {STOP com CONJ oclock ADV}')
    go('MAIN oclock', *[f'ADV:in_the_{a} > t:{b} / {{NUM oclock}} _' for a, b in (('morning', 'dlm'), ('afternoon', 'dlt'), ('evening', 'dln'))], 'ADV:at_night > t:dln / {NUM oclock} _'); go('V PREP N STOP com', 'PREP:for > t:por / {v:pay h:cobrar} N _', 'PREP:for > t:por / {v:pay h:cobrar} _', 'PREP:for > t:por / v:wait N_t _')
    go('MAIN', 'PREP:for > t:por / _ ADV {NUM d:a} N_t', 'PREP:for > t:por / _ ADV d:a A N_t', 'PREP:for > t:por / _ NUM N_t', 'PREP:for > t:por / _ d:a N_t', 'PREP:at > t:al / _ NUM n:percent', '{PREP:at t:a} > t:alas / _ NUM', 'PREP:for > t:por / _ {n:month:p n:week:p n:year:p n:hour:p n:day:p n:minute:p}', *[f'NAME:{d} > t:{e} / {{v:be PREP:from PREP:to PREP:from}} _' for d, e in days.items()], 'NUM > CONJ:and NUM / {t:alas t:las} NUM _ {STOP com CONJ ADV}', 'NUM > t:eslas NUM / v:be _ oclock', 'NUM > t:hace NUM / _ N_t ADV:ago', 'd:a > t:hace d:a / _ N_t ADV:ago', 'd:few > t:hace d:few / _ N_t ADV:ago', 'd:many > t:hace d:many / _ N_t ADV:ago')
    go('V F P NUM oclock', 'P > p:3pm / v:be F _ NUM oclock'); go('N_t ADV:ago', 'ADV:ago > 0 / N_t _')
    go('D N UNK', *[f'D > D:{k} / {c}{k}' for c in ('_ N', '_ D N') for k in AGR], 'D > D:ms')
    go('d:the:fs d:a:fs MAIN Ab:fs', 'd:the:fs > d:the:ms / _ Nel', 'd:a:fs > d:a:ms / _ Nel')
    S['LANG'] = [f'a:{x}' for x in 'spanish english french italian japanese chinese german'.split()]; S['LANG:ms'] = forms(S['LANG'], 'ms')
    go('MAIN', *[f'LANG > LANG:ms / {c} _' for c in ('{v:speak v:study v:learn v:understand v:read v:write v:teach v:know PREP:in START PREP:to PREP:from CONJ}', 'ADV')], 'A > A:ms / {t:alguien t:nadie ADV:something ADV:anything ADV:nothing} _', *[f'A > A:{k} / N{k} {c}_' for c in ('', 'G ', 'CONJ:and ', 'CONJ:but ', 'CONJ:or ', 'CONJ:and G ', 'CONJ:but G ') for k in AGR])
    go('N NM EL MI STOP', *[f'{x} > {x}:{k} / N{k} _' for x in S['EL'] + S['MI'] for k in AGR])
    S['HP'] = ['h:poner', 'v:make']; go('C V F P A EN', *[f'A > A:{k} / {c}' for o, k in (('la', 'fs'), ('los', 'mp'), ('nos', 'mp'), ('las', 'fp'), ('lo', 'ms')) for c in ([f'c:{o} HP F P _', f'HP F P e:{o} _'] if f'c:{o}' in E.glyph else [])])
    go('PQ A STOP', *[f'A > A:{k} / {p} _' for p, k in (('{p:3f}', 'fs'), ('{p:1p p:3pm}', 'mp'), ('p:3pf', 'fp'))], 'A > A:ms')
    # People as objects take a
    S['NOA'] = ['v:be', 'v:have', 'h:tener', 'h:hay', 'h:estar', 'v:need', 'v:want', 'h:parecer', 'v:cost', 'h:nacer'] + S['GU']; S['VA'] = [v for v in S['V'] if v not in S['NOA']]; S['DD'] = [f'd:{d}:{k}' for d in 'the my your his our this that_'.split() for k in AGR]
    S['INTR'] = [x for x in ('v:'+w for w in 'come go leave arrive return sleep work live run walk die cry laugh be seem'.split()) if has(x)] + ['h:salir', 'h:llegar', 'h:volver']; S['MEETS'] = [x for x in ('v:'+w for w in 'see visit help kiss hug marry hit kill hear call meet arrest hire attack rescue save find invite'.split()) if has(x)] + ['h:conocer']; S['PET'] = pickset('n', 'dog cat puppy kitten horse dog:p cat:p'); S['RX'] = [x for x in ('r:when', 'r:where', 'r:who', 'r:what') if has(x)]
    go('MAIN pa0 DD RX d:a:ms d:a:fs', 'pa0 > = / {INTR RX} _', 'pa0 > t:a / h:renunciar _ DD', 'pa0 > t:a / VA _ DD pa0 {Nh PET}', 'pa0 > t:a / MEETS _ {d:a:ms d:a:fs} pa0 Nh', 'pa0 > t:a / VA _ unkc', 'pa0 > t:a / VA _ {NM t:nadie t:todos t:anyone t:alguien}')
    S['DDP'] = [x for x in S['DD'] if x[-1] == 'p']; S['WHOMP'] = S['DDP'] + ['t:todos']; go('sl0 su0 V F P C EN MAIN DD', f'sl0 > c:les / _ V_d {fin} P su0 {{t:a PREP:to}} WHOMP', f'sl0 > c:les / _ V_d {fin} P su0 N PREP:to WHOMP', f'sl0 > c:les / _ V_d {fin} P su0 DD N PREP:to WHOMP', *[f'sl0 > c:les / _ h:haber F P su0 {n}sl0 V_d f:pp P su0 t:a WHOMP' for n in ('', 'neg ', 'ADV ')], f'su0 > e:les / V_d {non} P _ t:a WHOMP')
    S['WHOM'] = S['DD'] + S['Nh'] + S['NM'] + ['unkc', 't:nadie', 't:todos', 't:anyone', 't:alguien']; go('sl0 su0 V F P C EN MAIN DD', f'sl0 > c:le / _ V_d {fin} P su0 t:a WHOM', *[f'sl0 > c:le / _ h:haber F P su0 {n}sl0 V_d f:pp P su0 t:a WHOM' for n in ('', 'neg ', 'ADV ')], f'sl0 > c:le / _ V_d {fin} P su0 DD {{N t:esto t:eso}} PREP:to WHOM', f'sl0 > c:le / _ V_d {fin} P su0 PREP:to WHOM', f'su0 > e:le / V_d {non} P _ PREP:to WHOM', f'su0 > e:le / V_d {non} P _ DD {{N t:esto t:eso}} PREP:to WHOM', f'su0 > e:le / V_d {non} P _ t:a WHOM', f'su0 > e:le / V_d {non} P _ {{N t:esto t:eso}} PREP:to WHOM', f'sl0 > c:le / _ V_d {fin} P su0 {{N t:esto t:eso}} PREP:to WHOM'); go('F P EN', 'f:imp > f:impc / _ P EN')
    # A preposition left at the end goes to the front of the question
    S['WHX'] = S['WH'] + [f'd:what:{k}' for k in AGR]; go('WHX SPREP STOP', *[f'WHX > PREP:{p} WHX / _ sPREP:{p} qm' for p in 'from with for about to in at on of by'.split()])
    go('WH V M SUB N NAME UNK START PREP', 'w:who > PREP:to w:who / STQ _ {v:be h:estar M MODV h:haber} {SUB N NAME UNK} V', 'w:who > PREP:to w:who / STQ _ M SUB'); go('WH V P START PREP', 'w:who > PREP:to w:who / STQ _ {h:estar h:poder h:deber h:haber} {p:1s p:2s p:1p} V')
    # After a question word the verb stands before its subject
    S['WQ'] = S['WH'] + ['q:cuanto']; S['HOWK'] = [f'd:{d}:{k}' for d in ('what', 'howmany') for k in AGR]
    go('MAIN DD HOWK q:cuanto', *[f'M > cl0 mv0 mf0 mp0 cp / {c} _ {{DD N NAME UNK t:esto t:eso}}' for c in ('WQ', 'HOWK N')])
    embed = ('DD N', 'DD N A', 'DD A N', 'DD N t:de DD N', 'NAME', 'UNK', 'N'); S['WHI'] = [w for w in S['WH'] if w != 'w:why']; go('MAIN DD', *[f'WHI > WHI cl0 mv0 mf0 mp0 cp / {l} _ {e} V {{STOP com CONJ PREP LOC ADV}}' for l in ('{V INTJ}', 'V O', 'V {D N NAME}', 'V DD N') for e in embed])
    go('mf0 F', *[f'mf0 > {f} / _ {f}' for f in S['F']]); go('mp0 P', *[f'mp0 > {p} / _ {p}' for p in S['P']]); go('cl0 C V', *[f'cl0 > {c} / _ {c}' for c in S['C']])
    E.lift(S['V'], 'cp', 'cp _'); go('C lo STOP', 'C > 0 / _ lo'); go('lo F P pz', 'F P > 0 pz / lo _'); go('mv0', 'mv0 > hs ls'); E.land(S['V'], False)

# ---- tokens into letters ------------------------------------------------------------
def write(E, TEXT, VERBS, real):
    import spanish as es
    g, S = E.glyph, E.SET; sp = lambda t: [real(c) for c in t]
    al = {t: s[:-1] + 'al' for t, s in TEXT.items() if (s == ' a' or s.endswith(' a')) and t[0] in 'tP'}; de = {t: s + 'l' for t, s in TEXT.items() if s.endswith(' de') and t.split(':')[0] in ('t', 'PREP', 'LOC')}
    for t, s in (al | de).items(): E.tok(t + '+el'); TEXT[t + '+el'] = s
    S['CON'], S['CON+'] = list(al | de), [t + '+el' for t in al | de]; S['TXT'] = [t for t in TEXT if t not in ('d:any:ms', 'd:any:fs', 'd:any:mp', 'd:any:fp')]
    E.go('TXT V UNK', 'CON d:the:ms > CON+ 0')
    fs = {'B': 'pres', '3': 'pres', 'D': 'pret', 'G': 'ger', 'N': 'pp', 'W': 'impf'}; pp = {'1s': '1s', '2s': '2s', '1p': '1p', '3pm': '3p', '3pf': '3p'}; forms = {}
    for v, inf in VERBS.items():
        a, _, b = inf.partition(' '); f = es.verb(a); f = {k: ' ' + x + (' ' + b if b else '') for k, x in f.items()}
        if v == 'h:hay': f['pres3s'] = ' hay'
        forms[v] = f
    groups = defaultdict(list)
    for f in S['F']:
        k = fs.get(f[2:], f[2:])
        for p in S['P']: groups[k + pp.get(p[2:], '3s') if k in ('pres', 'pret', 'impf', 'fut', 'cond', 'subj', 'isub') else k].append((f, p))
    # A verb prints its stem and leaves a mark for its pattern of endings. Verbs with the same endings share one pattern.
    keys = list(groups); pat = {}; stem = {}
    for v in VERBS:
        w = [forms[v][k] for k in keys]; n = next(i for i in range(99) if len({x[i:i+1] for x in w}) > 1 or not w[0][i:i+1]); stem[v] = (w[0][:n], E.tok('k:' + str(pat.setdefault(tuple(x[n:] for x in w), len(pat)))))
    S['K'] = [f'k:{i}' for i in pat.values()]; E.raw(''.join(f"  sub {g[v]} by {' '.join(sp(t) + [g[k]])};\n" for v, (t, k) in stem.items()))
    b = ''
    for j, (k, fps) in enumerate(groups.items()):
        m = E.mapping({g[f'k:{i}']: sp(x[j]) or [g['drop']] for x, i in pat.items()}); F = sorted({f for f, _ in fps}); P = [p for p in S['P'] if any(q == p for _, q in fps)]
        b += f"  sub {E.cls(S['K'])}' lookup {m} {E.cls(F)} {E.cls(P)};\n"
    E.raw(b, E.flag('K F P')); print(len(VERBS), 'verbs', len(pat), 'patterns')
    E.raw(''.join(f"  sub {g[t]} by {' '.join(sp(s))};\n" for t, s in TEXT.items() if s) + ''.join(f"  sub {g[t]} by {real(' ')};\n" for t in ('unk', 'unkc', 'num')))
    low, up = 'abcdefghijklmnñopqrstuvwxyzáéíóúü', 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ'; L = E.cls([real(c) for c in low]); allc = [real(c) for c in low + up + '0123456789$']; s = real(' '); flag = E.flag('START').replace('IgnoreBaseGlyphs ', '')
    stop = E.cls([real(c) for c in '.?!,;:'] + allc); E.raw(f"  ignore sub {stop} {E.cls(S['START'])} {s}';\n  sub {E.cls(S['START'])} {s}' lookup {E.mapping({s: [g['drop']]})};\n", flag)
    capm = E.mapping({real(a): [real(b)] for a, b in zip(low, up)}); st = E.cls(['startc', 'startqc', 'startxc']); E.raw(f"  sub {st} {L}' lookup {capm};\n  sub {st} {s} {L}' lookup {capm};\n", flag)
    q = E.mapping({c: [real('¿'), c] for c in allc}); st = E.cls(S['STQ']); A = E.cls(allc); E.raw(f"  sub {st} {A}' lookup {q};\n  sub {st} {s} {A}' lookup {q};\n", flag)
    q = E.mapping({c: [real('¡'), c] for c in allc}); st = E.cls(S['STX']); E.raw(f"  sub {st} {A}' lookup {q};\n  sub {st} {s} {A}' lookup {q};\n", flag)
