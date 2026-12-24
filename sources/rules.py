"""English to Spanish, as ordered passes over word tokens. engine.py says how to read a rule."""
from collections import defaultdict
AGR = ['ms', 'fs', 'mp', 'fp']

# ---- letters into words ---------------------------------------------------------
def letters(E, real, LET, DIG, RAW):
    E.real = real; g, S = E.glyph, E.SET; low = [real(c) for c in 'abcdefghijklmnopqrstuvwxyz']; up = [real(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']; dig = [real(c) for c in DIG]
    word = low + dig + [real(c) for c in "'-$%€"]; mid = [real(c) for c in '.,:']; B = lambda x: '[' + ' '.join(x) + ']'; W, D, M = B(word), B(dig), B(mid)
    E.raw(''.join(f'  sub {u} by {g["cap"]} {l};\n' for u, l in zip(up, low)) + f'  sub {real("’")} by {real(chr(39))};\n  sub {real("‘")} by {real(chr(39))};\n')
    a = E.mapping({c: [g['start'], g['wb'], c] for c in word}); z = E.mapping({c: [c, g['we']] for c in word}); skip = '  lookupflag IgnoreMarks;\n'
    E.raw(f"  ignore sub {W} {W}';\n  ignore sub {D} {M} {D}';\n  sub {W}' lookup {a};\n", skip)
    E.raw(f"  ignore sub {W}' {W};\n  ignore sub {D}' {M} {D};\n  sub {W}' lookup {z};\n", skip)
    pm = E.mapping({real(c): [g[t]] for c, t in {'.': 'dot', ',': 'com', '?': 'qm', '!': 'ex', ':': 'cln'}.items()})
    E.raw(f"  ignore sub {D} {M}' {D};\n  sub {B([real(c) for c in '.,?!:'])}' lookup {pm};\n"); E.raw(f"  sub {real(' ')} by {g['drop']};\n")
    E.go('we START STOP', 'start > 0 / we _')                                    # a sentence starts where no word stands before it
    E.go('cap we wb START', 'start > startc / cap _'); E.go('START STOP', 'start > startq / _ qm', 'startc > startqc / _ qm', 'start > startx / _ ex', 'startc > startxc / _ ex')
    flag = lambda see: E.flag(see).replace('IgnoreBaseGlyphs ', '')
    E.raw(''.join(f'  sub {g["wb"]} {" ".join(real(c) for c in w)} {g["we"]} by {g[t]};\n' for w, t in sorted(RAW.items()) if ' ' not in w), flag('wb we'))
    cap = E.mapping({l: [u] for l, u in zip(low, up)}); E.raw(f"  sub {g['cap']} {B(low)}' lookup {cap};\n  sub {g['cap']} {g['wb']} {B(low)}' lookup {cap};\n", flag('cap wb RAW'))
    p, d = E.mapping({real("'"): [g['poss']]}), E.mapping({real('s'): [g['drop']], g['we']: [g['drop']]})
    E.raw(f"  sub {real(chr(39))}' lookup {p} {real('s')}' lookup {d} {g['we']}' lookup {d};\n", flag('we'))
    n, u, c = (E.mapping({g['wb']: [g[x] for x in v]}) for v in (['num'], ['pa0', 'px0', 'unk'], ['pa0', 'px0', 'unkc']))
    E.raw(f"  sub {g['wb']}' lookup {n} {B(dig + [real('$')])};\n  sub {g['cap']} {g['wb']}' lookup {c};\n  sub {g['wb']}' lookup {u};\n", flag('wb cap RAW'))

# ---- words into tokens: phrases, then words with two readings --------------------
def expand(E, FORMS, RAW, SPLIT):
    g, S, T = E.glyph, E.SET, E.tok; see = 'RAW STOP com START UNK NUM poss'; S['KPREPr'], S['KADVr'] = [['W:'+f for f, v in FORMS.items() if ' ' not in f and v[0][0] == k and f not in SPLIT] for k in ('PREP', 'ADV')]; S['KNUMr'] = ['W:'+f for f, v in FORMS.items() if v[0][0] == 'NUM']
    E.go('START RAW', 'W:see > W:see! / START _ W:you', 'W:be > W:be! / START _ W:quiet', 'W:have > W:have! / START _ {W:a W:fun}'); E.go('RAW NUM', 'W:am > W:am! / {NUM KNUMr} _')
    fin = [T('pt:'+p) for p in SPLIT]; S['pt'] = fin
    E.go(see + ' pt', *[f'W:{p} > pt:{p} / _ {{STOP com W:please W:now W:and{" KPREPr KADVr" if p != "on" else ""}}}' for p in SPLIT])
    for p, vs in SPLIT.items():
        S['_see'] = ['W:'+v for v in vs] + fin + S['STOP']; b = ''
        for v in vs:
            m = E.mapping({g['W:'+v]: [g[f'W:{v} {p}']]}); b += f"  sub {g['W:'+v]}' lookup {m} {g['pt:'+p]};\n"
        E.raw(b, E.flag('_see')); b = f"  sub {E.cls([f'W:{v} {p}' for v in vs])} {g['pt:'+p]}' lookup {E.mapping({g['pt:'+p]: [g['drop']]})};\n"
        E.SET['_see'] = [f'W:{v} {p}' for v in vs] + fin + S['STOP']; E.raw(b, E.flag('_see'))
    b = ''.join(f"  sub {' '.join(g['W:'+w] for w in f.split())} by {g['W:'+f]};\n" for f in sorted((f for f in FORMS if ' ' in f), key=lambda f: -len(f.split())))
    E.raw(b, E.flag(see + ' pt'))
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
    nv = amb['N/V']; ing = [w for w in nv if w.endswith('ing')]; sf = [w for w in nv if w.endswith('s')]; bare = [w for w in nv if w not in ing + sf]
    det = '{KD KA AA KPREP KNUM num poss W:her W:that W:no W:enough W:more W:less W:most}'
    pick(['second'], ('N', '{W:a KNUM W:one} _')); pick(amb['A/N'], ('N', 'KD _ {STOP com KPREP KV KF KCONJ KADV KLOC}', '{TV KPREP} _ STOP'), ('A',)); pick(amb.get('A/LOC', []), ('A', '{BE KD W:not} _', '_ NN'), ('LOC',))
    pick(amb['A/V'], ('A', '{BE KG W:so W:too W:really W:get W:got W:not W:feel W:look} _', f'{det} _ {{NN KA AA}}', '{KD} _', 'BE {SP KN AN} _', 'BE KD {KN AN NN} _', 'BE KD KA {KN AN} _'), ('V',))
    pick(ing, ('V', 'BE _', 'BE SP _'), ('N',)); pick(sf, ('N', det + ' _'), ('V', '{S3 KN AN KADV} _'), ('N',))
    work = 'W:work > W:work|N / {W:go W:goes W:went W:going W:drive W:drove W:drives W:come W:get W:got W:walked W:back W:bus W:train W:bike W:subway W:metro W:taxi W:car W:way} W:to _'; E.go(see2, work); pick(bare, ('N', det + ' _', '{TV AV HV} _', '_ BE'), ('V',))
    pick(['help'], ('INTJ', 'START _ STOP'), ('N', det + ' _', '{TV AV HV} _'), ('V',))
    pick(amb['A/ADV'], ('A', '{KD BE} _', '_ {NN}', 'KD KA _', 'BE SP _'), ('ADV',)); pick(['most'], ('F', '_ {KA AA KADV}'), ('D',)); pick([f for f in amb['ADV/D'] if f != 'most'], ('D', '_ {NN AN KA AA}'), ('ADV',)); pick(amb['ADV/LOC'], ('LOC',))
    pick(['home'], ('N', '{KD KA AA W:from W:of} _'), ('ADV',)); pick(['downtown'], ('ADV',)); pick(['glasses'], ('M', 'KNUM _', '_ W:of'), ('N',))
    pick(amb['ADV/PREP'], ('ADV', '_ {STOP com}'), ('PREP',)); pick(['left'], ('V', '{SP KN AN KNAME UNK HV} _'), ('LOC',))
    pick(['like'], ('PREP', '{BE W:is} _', '{W:looks W:look W:looked W:feel W:smells W:sounds} _', 'BE KD {KN AN} _'), ('V',)); pick(['no'], ('D', '_ {NN AN KA AA}'), ('INTJ',)); pick(['of course'], ('INTJ',))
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
    S['SUBJ1'] = S['SUB']; S['PLACE'] = [t for t in ('n:city', 'n:town', 'n:place', 'n:restaurant', 'n:country', 'n:beach', 'n:museum', 'n:hotel', 'n:street', 'n:neighborhood')]
    S['MOVE'] = ['v:come', 'v:leave', 'v:arrive', 'v:return', 'h:volver', 'h:salir']; S['TIMEW'] = S['N_t']
    # Greeting first, then the question: Hola, ¿cómo estás?
    go('MAIN', 'com > com startq / STQ {INTJ NAME UNK ADV:well CONJ} _'); go('START INTJ com NAME UNK CONJ ADV:well MAIN', 'startqc > startc / _ {INTJ NAME UNK ADV:well CONJ} com startq', 'startq > start / _ {INTJ NAME UNK ADV:well CONJ} com startq')
    S['SPREP'] = [T('s'+p) for p in S['PREP']]; go('MAIN', 'PREP > SPREP / _ qm'); go('MAIN', 'a:free > a:free2 / _ n:time', 'a:free > a:free2 / {SUB you Nh} v:be _', 'a:free > a:free2 / v:be {SUB you Nh} _')
    # Small words that depend on their neighbours
    go('MAIN', 'poss > = / _ N', 'poss > = / _ A N', 'poss > = / _ A A N', 'poss > = / _ NUM', f'poss > {be3} / UNK _', f'poss > {be3} / NAME _')
    go('MAIN', 'm:do > = / _ neg', f'm:do > {cl("do", "B", "P")} / {{to MODV c:que t:vamosa}} _', 'm:do > = / _ {SUB you}', 'm:do > = / {d:what d:howmany w:what} N _', 'm:do > = / {d:what d:howmany w:what} A N _', 'm:do > = / WH _', *[f'm:do > {cl("do", "B", "P")} / {c}' for c in ('{SUB you N NAME UNK ADV} _', 'STN _ {d:your d:the}', 'STN INTJ _ {d:your d:the}')], f'm:does > {cl("do", "3", "3")} / {{SUB N NAME UNK ADV}} _ {{D N A that it O t:esto}}', f'm:did > {cl("do", "D", "X")} / {{SUB you N NAME UNK}} _ {{D N A that it O}}')
    go('MAIN', 'v:be > h:hay / there _', 'v:be > h:hay / {STQ WH} _ there', 'v:be > h:hay / {STQ WH} _ neg there', 'v:be > h:hay / {d:what d:howmany} N _ there', 'v:be > h:hay / there M _', 'v:be > h:hay / there MODV _', 'v:be > h:hay / there M neg _')
    go('MAIN', 'there > 0 / _ h:hay', 'there > 0 / h:hay _', 'there > 0 / _ {M MODV}', 'there > LOC:there')
    go('MAIN', 'that > CONJ:that / V_c _ {SUB you it D N NAME UNK}', 'that > d:that_ / _ {N A NUM UNK}', 'that > d:that_ / _ v:be {d:the d:my d:your d:his d:our d:a}', 'that > CONJ:that / N _', 'that > t:eso',
       'd:this > = / _ {N A NUM G UNK}', *[f'd:this > = / {c}' for b in ('v:be', 'v:be neg') for c in (f'_ {b} {{d:the d:my d:your d:his d:our d:a her N NAME UNK}}',)], 'd:this > = / v:be _ {d:the d:my d:your d:his d:our d:a her}', 'd:this > t:esto', 'her > pa0 d:his / _ {N A NUM}', 'her > o:her')
    S['CLAUSE'] = ['PREP:before', 'PREP:after', 'PREP:until', 'PREP:since', 'PREP:like', 'PREP:as', 'PREP:than']; go('MAIN', 'PREP:as > g:so2 / _ {A ADV} PREP:as', 'd:a > 0 / w:what _', 'd:one > t:unode / _ PREP:of', 'PREP:into > PREP:to / {v:run v:go v:come v:walk v:jump} _')
    for w in ('you', 'it'):
        go('MAIN', f'{w} > s:{w} / CLAUSE _ {{V M}}', f'{w} > o:{w} / {{PREP LOC t:de t:en t:con t:a t:por}} _', f'{w} > s:{w} / {{v:be MODV M h:hay}} _', f'{w} > s:{w} / {{v:be MODV M}} neg _', f'{w} > s:{w} / v:have _ V', f'{w} > s:{w} / v:have _ ADV V', f'{w} > o:{w} / {{v:help v:let v:want v:make v:see v:hear}} _',
           f'{w} > s:{w} / _ {{V M}}', f'{w} > s:{w} / _ ADV {{V M}}', f'{w} > s:{w} / _ neg', f'{w} > o:{w} / {{V N ADV}} _', f'{w} > s:{w}')
    go('MAIN', 'to > = / _ V', 'to > = / _ ADV V', 'to > PREP:to')
    go('MAIN', 'ADV:too > g:too2 / _ {A ADV}', 'CONJ:so > g:so2 / _ {A ADV}', 'ADV:really > g:really2 / _ {A ADV}', 'a:pretty > g:pretty2 / _ A', 'ADV:more > g:more2 / _ A', 'w:how > g:how2 / _ {A ADV}')
    go('MAIN', 'v:be > v:ser / _ {d:this d:that_} {d:the d:a d:my d:your d:his d:our}', 'v:ask > v:make / _ d:a n:question', 'v:ask > v:make / _ O d:a n:question', 'ADV:home > LOC:at_home / v:stay _', 'PREP:for > PREP:by / _ NUM {n:euro:p n:dollar:p n:peso:p n:pound:p}')
    for m, v in (('breakfast', 'desayunar'), ('lunch', 'almorzar'), ('dinner', 'cenar')): go(f'V ADV:for_{m} STOP', f'{{v:have v:eat}} > h:{v} / _ ADV:for_{m}', f'ADV:for_{m} > 0 / h:{v} _')
    S['SURE'], S['GLAD'] = ['a:sure'], ['a:'+x for x in 'glad happy afraid surprised proud sad excited pleased'.split()]
    for c in ('_ SUB', '_ {you it}', '_ D N V', '_ {N NAME UNK} V'): go('MAIN', f'{{SURE GLAD}} > {{SURE GLAD}} t:deque / v:be {c}')
    S['DEFM'] = ['d:my', 'd:your', 'd:his', 'd:our']
    for a, b in (('before', 'antesde'), ('after', 'despuesde'), ('until', 'hastaque'), ('since', 'desdeque')): go('MAIN', f'PREP:{a} > t:{b} / _ SUB', f'PREP:{a} > t:{b} / _ D N V', f'PREP:{a} > t:{b} / _ {{N NAME UNK}} V')
    go('MAIN', 'v:think > v:believe / _ {SUB D N NAME UNK CONJ:that t:esto t:eso}', 'a:true > t:verdad / v:be _', 'a:true > t:verdad / v:be {t:eso t:esto s:it} _', 'v:meet > h:encontrar / m:will _', 'v:meet > h:encontrar / m:will SUB _', 'v:try > v:taste / _ {N O D}', 'v:do > v:wash / _ d:the {n:dish:p n:laundry}', 'n:child > n:son / DEFM _', 'n:child:p > n:son:p / DEFM _', 'n:child:p > n:son:p / v:have NUM _', 'n:child:p > n:son:p / d:howmany _', 'a:nice > a:pleasant / n:weather v:be _', 'a:free > a:free2 / {n:seat n:table n:room n:chair n:taxi} _')
    S['DEF'] = ['d:the', 'd:my', 'd:your', 'd:his', 'd:our']
    go('MAIN', 'd:howmany > = / _ {N A}', 'd:what > w:cual / _ {v:be M MODV}', 'd:howmany > q:cuanto', 'w:what > pa0 d:what / _ N', 'w:what > pa0 d:what / _ A N', 'w:what > w:cual / _ v:be DEF', 'w:what > = / {START PREP CONJ com} _', 'w:what > r:what / {V O} _',
       'w:when > = / {STQ PREP} _', 'w:when > = / {v:know v:ask} _', 'w:when > = / {v:know v:ask v:tell} O _', 'w:when > r:when', 'w:where > r:where / {N ADV} _', 'w:who > r:who / N _')
    # Verb forms
    front = ['STN V _', 'STN INTJ V _', 'STN INTJ com V _', 'STN {ADV CONJ} V _', 'STN {ADV CONJ} com V _', 'STN {UNK NAME} com V _', 'STN INTJ com INTJ V _']
    go('MAIN F', *[f'f:B > f:sub2 / {c.replace("V _", "m:do neg V _")}' for c in front], 'f:B > f:sub2 / STN ADV:never V _', 'f:B > f:sub2 / {CONJ com} m:do neg V _', *[f'f:B > f:imp / {c}' for c in front])
    go('F V CONJ SUB START STOP you M to', 'f:B > f:imp / f:imp CONJ:and V _', 'f:B > f:inf / f:B CONJ:and V _')
    seq = 'V F PREP LOC CONJ STOP com A WH to c:que M START'
    go(seq, 'v:be > v:go / _ F v:go f:G', *[f'v:be > {x} / _ F {x} f:G' for x in S['MOVE']]); go(seq, *[f'{x} f:G > 0 0 / {x} F _' for x in ['v:go'] + S['MOVE']])
    go(seq, 'f:G > f:ger / v:be F V _')
    see = 'V F SUB N NAME UNK STOP CONJ com to PREP c:que START M WH A LIT'
    S['PAST'] = ['f:D', 'f:N']
    go(see, 'v:have > h:haber / _ F V PAST', 'v:have > h:haber / _ F {SUB N NAME UNK} V PAST'); go(see, 'PAST > f:pp / h:haber F V _', 'PAST > f:pp / h:haber F {SUB N NAME UNK} V _', 'PAST > f:pp / v:be F V _')
    S['SAME'] = ['v:'+w for w in 'set put cut read hit hurt let cost fit'.split()]; S['ONE3'] = ['s:he', 's:she', 's:it'] + S['Nms'] + S['Nfs'] + S['NAME'] + S['UNK']; S['AGO'] = [t for t in S['ADV'] if t.split(':')[1].startswith(('last', 'yesterday', 'ago'))]
    go('SAME f:B ONE3 M MODV START STOP to v:help v:make v:see AGO', *[f'f:B > = / {c} SAME _' for c in ('{M MODV v:help v:make v:see} ONE3', '{M MODV to}')], 'f:B > f:D / ONE3 SAME _', ); go('SAME f:B M MODV STOP to AGO', 'f:B > = / {M MODV to} SAME _', 'f:B > f:D / SAME _ AGO')
    go('to V F M CONJ com STOP t:vamosa c:que WH START', 'f:B > f:inf / {to t:vamosa c:que} V _', 'f:B > f:inf / MODV F V _', 'f:B > f:fut / m:will V _', 'f:B > f:cond / m:would V _', 'f:B > f:pres / {m:do m:does} V _', 'f:B > f:D / m:did V _',
       'f:B > f:inf / {v:help v:let v:make v:see v:hear} F V _', 'f:B > f:impf / m:used V _', 'f:G > f:inf', 'f:B > f:pres'); go('F P', 'p:- > p:P / f:inf _')
    go('F V CONJ SUB N you STOP', 'f:pres > f:inf / f:inf CONJ:and V _', 'f:pres > f:inf / f:inf N CONJ:and V _')
    go('V F D MAIN', 'v:be > h:llegar / _ F {ADV:late ADV:early}'); go('V F D MAIN', 'f:D > f:pret / v:have _ d:a', 'f:D > f:impf / {V_w h:haber} _', '{f:D f:N} > f:pret', 'f:3 > f:pres')
    go('F V M neg', 'f:pres > f:subj / neg v:believe {f:pres f:subj} V _', 'f:pres > f:subj / neg v:believe {f:pres f:subj} V f:pres V _'); go('F V t:antesde t:hastaque', 'f:pres > f:subj / {t:antesde t:hastaque} V _'); go('F V GLAD t:deque', 'f:pres > f:subj / GLAD t:deque V _')
    go('V F D', 'f:ger > f:pp / h:estar F {v:sit v:stand} _')
    go('V F MAIN ns0', 'f:imp > f:subj / STN v:have _ d:a {a:good a:nice a:great a:safe}'); go('START V F ns0', 'ns0 > c:que / STN _ v:have f:subj')
    # Which Spanish verb: be, know, play, love and a few more
    go('V F N NAME UNK STOP CONJ PREP LOC A', 'v:be > h:estar / _ F V f:ger', 'v:be > h:estar / _ F {N NAME UNK} V f:ger')
    go('MAIN', 'v:be > v:cost / q:cuanto _')
    S['OLD'] = ['w:how_old']; S['AXL'] = [a for a in S['Ax'] if a not in ('a:hot', 'a:cold', 'a:sunny', 'a:windy')]; S['SKY'] = ['a:hot', 'a:cold', 'a:sunny', 'a:windy']; S['WHO'] = ['t:anyone', 't:alguien', 't:todos', 't:nadie'] + [x for x in S['SUB'] if x != 's:it'] + S['Nh'] + S['UNK'] + S['NAME'] + ['w:who']
    calm = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O SUB UNK START STOP to com c:que'
    go(calm, 'v:be > v:make / s:it _ SKY', 'v:be > v:make / _ s:it SKY', 'v:be > h:tener / {WHO START INTJ} _ Ax', 'v:be > h:tener / _ WHO Ax', 'v:be > h:tener / {N ADV} _ AXL', 'v:be > h:tener / _ N AXL', 'v:be > h:tener / _ NUM {n:year n:year:p}', 'v:be > h:tener / WHO _ NUM {STOP com CONJ PREP}', 'v:be > h:tener / OLD _')
    go(calm, 'Ax > X / {h:tener v:make} _', 'Ax > X / {h:tener v:make} {WHO N} _')
    go(calm, 'num > =', 'NUM > NUM t:anos / {START CONJ com t:que c:que} h:tener _ {STOP com CONJ}')
    go('G X', 'g:very > g:mucha / _ Xf', 'g:very > g:mucho / _ Xm', 'g:so2 > g:tanta / _ Xf', 'g:so2 > g:tanto / _ Xm', 'g:too2 > g:demasiada / _ Xf', 'g:really2 > g:mucha / _ Xf', 'g:really2 > g:mucho / _ Xm')
    noun = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O UNK START STOP to com c:que'
    S['EVENT'] = ['n:'+x for x in 'party trip movie film exam test meeting concert match game class flight dinner lunch wedding journey show lesson interview race festival presentation vacation surprise accident'.split() if has('n:'+x)]
    S['STILL'] = [x for x in ('PREP:from', 'PREP:for', 'PREP:of', 'PREP:about', 'PREP:like', 'PREP:by', 'PREP:than') if has(x)]; S['PLC'] = [p for p in S['PREP'] if p not in S['STILL']]; S['THING'] = S['N'] + S['NAME'] + S['UNK'] + ['t:esto', 't:eso', 't:todos']
    S['STATE'] = ['v:cover', 'v:close', 'v:fill', 'v:lock', 'v:park', 'v:hang', 'v:book']; go('V F', 'v:be > h:estar / _ F STATE f:pp')
    S['SPL'] = ['sPREP:on', 'sPREP:in', 'sPREP:at']; go(noun + ' SPREP', 'v:be > v:ser / w:where _ sPREP:from', 'v:be > v:ser / w:where _ {N NAME UNK} sPREP:from', 'v:be > h:estar / _ N SPL')
    go(noun, 'v:be > h:estar / {w:where w:how_far} _', 'v:be > = / _ A N', 'v:be > = / _ {N NAME UNK} STILL', 'v:be > = / _ STILL', 'v:be > h:estar / {w:where w:how} _', 'v:be > h:estar / _ {LOC PLC Ae}', 'v:be > h:estar / {STQ WH} _ THING {LOC PLC Ae}', 'v:be > h:estar / CONJ _ THING {LOC Ae}')
    go('F V SUB N NAME UNK WH STOP CONJ', 'f:W > f:pret / w:how h:estar _', 'f:W > f:impf / {h:estar h:tener h:hay v:make v:go} _', 'f:W > f:impf / WHO v:be _', 'f:W > f:impf / {START WH} v:be _ WHO', 'f:W > f:pret / EVENT v:be _', 'f:W > f:impf / N v:be _', 'f:W > f:pret')
    nod = 'V N A WH LOC PREP CONJ INTJ NUM NAME LIT O SUB UNK START STOP to com c:que ADV'
    S['NXX'] = [n for n in S['Nx'] if n not in S['N_t']]; S['BALL'] = ['n:soccer', 'n:football', 'n:basketball', 'n:tennis']
    go(calm, 'v:know > h:conocer / _ {Nh NAME UNK PLACE o:him o:her o:them}', 'v:know > h:conocer / _ A {Nh PLACE}'); go('N SUB NAME UNK V STOP CONJ', 'v:work > h:funcionar / {NXX} _'); go(nod, 'PREP:to > PREP:in / {v:be h:estar} _', 'v:get > h:poner / _ A', 'v:play > h:tocar / _ {N_i n:music n:song}', 'v:love > = / _ {O Nh UNK s:it}', 'v:love > = / STOP _', 'v:love > h:encantar', 'v:leave > h:dejar / _ {N O}', 'v:look > h:parecer / _ A', 'v:miss > h:perder / _ {n:bus n:train n:flight n:plane}',
       'v:spend > v:pass / _ {N_t n:time}', 'v:stop > h:dejar / _ V', 'v:get > h:recibir / _ {n:email n:letter n:message n:gift n:present}')
    S['GU'] = ['v:like', 'h:encantar']; 
    # Person: every verb learns its subject
    subj = [('s:I', '1s'), ('s:you', '2s'), ('{s:he s:it}', '3m'), ('s:she', '3f'), ('s:we', '1p'), ('s:they', '3pm'), ('Nms', '3m'), ('Nfs', '3f'), ('Nmp', '3pm'), ('Nfp', '3pf'), ('NAMEf', '3f'), ('{NAMEo UNK NUM t:alguien t:nadie t:todos t:esto t:eso t:mio}', '3m')]
    S['ONE'] = S['SUB'] + S['N'] + S['NAME'] + S['UNK']; S['AUXV'] = ['v:be', 'v:ser', 'h:preferir', 'h:estar', 'h:tener', 'h:poder', 'h:deber', 'h:haber', 'v:make', 'v:cost']; S['HOWN'] = ['d:what', 'd:howmany']; S['LEAD'] = S['STQ'] + S['WH'] + ['r:what']
    go('V F PQ', 'PQ > p:3m / h:hay F _', 'PQ > p:2s / V {f:imp f:sub2} _')
    S['NAMEo'] = [t for t in S['NAME'] if t not in S['NAMEf']]; see = 'SUB N NAME UNK NUM t:alguien t:nadie t:todos t:esto t:eso t:mio V F PQ STOP CONJ PREP START WH HOWN com q:cuanto r:what LOC'
    go(see, 'p:X > = / V {f:inf} _',
       *[f'Pu > p:{p} / {c} AUXV FF _ {s}' for s, p in subj for c in ('LEAD', 'q:cuanto', 'HOWN N', 'CONJ:and')], *[f'Pu > p:{p} / STQ V FF _ {s}' for s, p in subj], *[f'Pu > p:{p} / WH V FF _ {s}' for s, p in subj[:7]],
       'Pu > p:1p / ONE CONJ:and s:I V FF _', 'Pu > p:1p / s:I CONJ:and ONE V FF _', 'Pu > p:3pm / {START com CONJ} ONE CONJ:and ONE V FF _', 'Pu > p:3pm / LEAD AUXV FF _ ONE CONJ:and ONE', *[f'Pu > p:{p} / {s} CONJ:that ONE V F {x}V FF _' for s, p in subj if s[0] == 'N' for x in ('', 'PQ ', 'V F ', 'PQ V F ', 'PQ V F PQ ')],
       *[f'Pu > p:{p} / {s} {{PREP LOC}} {{N NAME UNK NUM}} V FF _' for s, p in subj if s[0] == 'N'], *[f'Pu > p:{p} / {s} V FF _' for s, p in subj], 'Pu > p:3m / {WH HOWN} V FF _')
    go('PQ STOP', *[f'Pu > p:{p} / p:{p} _' for p in ('1s', '2s', '3m', '3f', '1p', '3pm', '3pf')], 'Pu > p:3m')
    go('V P N STOP CONJ PREP', '{NF} > {NF+} / v:be {p:3f p:3pf} _'); go('V F P w:cual', 'w:cual > w:cuales / _ v:be F {p:3pm p:3pf}')
    for a, b in (('3f', 'ppfs'), ('1p', 'ppmp'), ('3pm', 'ppmp'), ('3pf', 'ppfp')): go('V F PQ', f'f:pp > f:{b} / {{v:be h:estar}} F p:{a} V _')
    # like and love turn around: me gusta el café
    who = {'1s': 'me', '2s': 'te', '3m': 'le', '3f': 'le', '1p': 'nos', '3pm': 'les', '3pf': 'les'}; refl = who | {'3m': 'se', '3f': 'se', '3pm': 'se', '3pf': 'se'}
    go('sl0 V F P', *[f'sl0 > c:{c} / _ GU F p:{p}' for p, c in who.items()])
    go('GU F P N V STOP CONJ WH HOWN', 'P > p:3pm / GU F _ {Nmp Nfp}', 'P > p:3pm / HOWN {Nmp Nfp} GU F _', 'P > p:3m / GU F _')
    go('MAIN pa0', 'pa0 > = / {D A NUM} _', *[f'pa0 > t:a / _ {n} {m}GU' for m in ('', 'ADV ', 'M ', 'M neg ', 'M ADV ') for n in ('D pa0 N', 'D A pa0 N', '{UNK N NAME}', '{t:nadie t:todos t:anyone t:alguien}')])
    go('SUB GU MAIN', *[f's:{a} > t:a t:{b} / _ {m}GU' for m in ('', 'M ', 'M neg ', 'ADV ', 'M ADV ') for a, b in (('he', 'el'), ('she', 'ella'), ('they', 'ellos'))])
    S['SUPER'] = [f'a:{x}' for x in 'best worst biggest oldest cheapest nicest tallest smallest largest fastest longest highest easiest prettiest funniest'.split()]; S['MEAL'] = ['n:breakfast', 'n:lunch', 'n:dinner']; go('X PREP MAIN', 'PREP:of > PREP:to / {x:afraid x:scared} _'); go('MAIN', 'PREP:about > PREP:by / A _', 'PREP:for > PREP:by / {n:birthday INTJ:thank_you INTJ:thanks INTJ:thank_you_very_much INTJ:thank_you_so_much INTJ:sorry INTJ:i\'m_sorry} _', 'PREP:for > PREP:by / _ d:his n:birthday', 'PREP:for > PREP:by / _ {d:my d:your} n:birthday', 'PREP:in > PREP:of / SUPER N _', 'n:people > n:person:p / NUM _')
    go('MAIN ds0', 'ds0 > d:the / GU _ N', 'ds0 > d:the / GU A _ N', 'ds0 > t:a d:the / v:play _ BALL', 'ds0 > d:the / START _ N', 'ds0 > d:the / {V STQ PREP} _ MEAL', 'ds0 > d:the / {X a:allergic} {PREP:of PREP:to} _ N', 'ds0 > d:the / PREP:to _ {n:work n:bed}', 'ds0 > d:the / PREP _ N NUM', 'ds0 > d:the / STQ MODV _ N')
    go('sl0 D N V MAIN', *[f'sl0 > c:{c} / d:{d} N_b _ v:hurt' for d, c in dict(my='me', your='te', his='le', our='nos').items()]); go('D N V MAIN', '{d:my d:your d:his d:our} > d:the / _ N_b v:hurt')
    # Object pronouns go before a finite verb and after an infinitive or a command
    S['VT'] = ['v:want', 'v:tell', 'v:ask', 'h:pedir', 'v:need']; S['WHEN'] = ['r:when', 'ADV:as_soon_as_possible']; go('MAIN', 'v:ask > h:pedir / _ O to')
    go('V F O to', 'f:inf > f:subj / VT F O to V _'); go('V F O to PQ', *[f'PQ > p:{p} / VT F PQ o:{o} to V f:subj _' for o, p in dict(me='1s', you='2s', us='1p', him='3m', her='3f', them='3pm', it='3m').items()])
    go('V O to', 'to > c:que / {v:tell h:pedir} O _ V', *[f'o:{o} to > c:que {t} / {{v:want v:need}} _ V' for o, t in dict(me='t:yo', him='t:el', her='t:ella', them='t:ellos').items()], 'O to > 0 c:que / {v:want v:need} _ V')
    go('V F N to', 'f:inf > f:subj / v:want F N to V _'); go('V F N to PQ su0', *[f'PQ > p:{p} / v:want F PQ su0 N{k} to V f:subj _' for k, p in dict(ms='3m', fs='3f', mp='3pm', fp='3pf').items()]); go('V su0 N to', 'su0 > c:que / v:want _ N to'); go('V N to', 'to > 0 / v:want N _')
    go('F r:when STOP V', 'f:pres > f:subj / {f:imp f:fut} r:when V _', 'f:pres > f:subj / r:when V _ V {f:imp f:fut}', 'f:pres > f:subj / v:hope {f:pres} V _')
    go('V F P O N_b D', *[f'v:{a} > h:{b} / _ F P DEF N_b' for a, b in (('break', 'romper'), ('cut', 'cortar'), ('burn', 'quemar'))], 'v:wash > h:lavar / _ F P DEF N_b', 'v:brush > h:cepillar / _ F P DEF N_b', 'DEF > d:the / {h:lavar h:cepillar h:romper h:cortar h:quemar} F P _ N_b'); go('V D N', 'DEF > d:the / {h:poner h:quitar h:probar} _')
    fin, non, obj = '{f:pres f:pret f:impf f:fut f:cond f:sub2 f:subj}', '{f:inf f:ger f:imp}', []
    for o, d, i in (('me', 'me', 'me'), ('you', 'te', 'te'), ('us', 'nos', 'nos'), ('him', 'lo', 'le'), ('her', 'la', 'le'), ('it', 'lo', 'lo'), ('them', 'los', 'les')): obj += [(f'o:{o}', 'V_d', i), (f'o:{o}', 'V', d)]
    two = [('o:me', 'me'), ('o:you', 'te'), ('o:us', 'nos'), ('{o:him o:her o:them}', 'se')]; S['HE'] = ['h:estar', 'h:haber']
    vis = 'V F P O sl0 su0 MAIN'
    go(vis, *[f'sl0 > c:{c} c:lo / _ V {fin} P su0 o:it PREP:to {o}' for o, c in two], *[f'sl0 > c:{c} / _ {h} P su0 sl0 {v} {f} P su0 {o}' for o, v, c in obj for h, f in (('h:estar F', 'f:ger'), ('h:haber F', 'f:pp'))], *[f'sl0 > c:{c} / _ {v} {fin} P su0 {o}' for o, v, c in obj])
    go(vis, *[f'su0 > e:{c} e:lo / V {non} P _ o:it PREP:to {o}' for o, c in two], *[f'su0 > e:{c} / {v} {{f:inf f:imp}} P _ {o}' for o, v, c in obj])
    go('sl0 su0 V F P O C', *[f'sl0 > c:{c} / _ {h} F p:{p} su0 sl0 V_r {f}' for p, c in refl.items() for h, f in (('h:estar', 'f:ger'), ('h:haber', 'f:pp'))], *[f'sl0 > c:{c} / _ V_r {fin} p:{p}' for p, c in refl.items()], *[f'su0 > e:{c} / V_r {{f:inf f:imp}} p:{p} _' for p, c in refl.items()])
    # Has the train left? The helper joins its verb: ¿El tren ha salido?
    go('START V F PQ N NAME UNK ns0', *[f'ns0 > h:haber f:{f} p:{p} / STQ ns0 h:haber f:{f} {{p:{p} p:{q}}} {{N NAME UNK}} _ V f:pp' for f in ('pres', 'impf') for p, q in (('3m', '3f'), ('3pm', '3pf'))]); go('START V F PQ N NAME UNK', 'h:haber F PQ > 0 0 0 / STQ _ {N NAME UNK} h:haber')
    go('F P EN', 'f:imp > f:impc / _ P EN')
    # Complement clauses, before pronouns go
    go('MAIN su0 V', *[f'su0 > c:que / V_c _ {x}' for x in ('SUB', 'O SUB', '{D} N V', 'N V', 'UNK V', 'NAME V', '{t:esto t:eso} V', 'd:that_ V', 'D A N V')])
    go('PREP O', *[f'o:{o} > t:{t} / {{PREP:than PREP:as PREP:like}} _' for o, t in dict(me='yo', you='tu', him='el', her='ella', us='nosotros', them='ellos').items()])
    go('V O PREP MAIN', 'PREP:to O > 0 0 / V o:it _', '{PREP:with t:con} o:me > t:conmigo 0', '{PREP:with t:con} o:you > t:contigo 0', *[f'o:{o} > t:{t} / {{PREP LOC t:de t:en t:con t:a t:por}} _' for o, t in dict(me='mi', you='ti', him='el', her='ella', us='nosotros', them='ellos', it='eso').items()])
    # I have already eaten: ya he comido. I have just eaten: acabo de comer
    go('V ADV SUB N', 'h:haber > h:acabar / _ ADV:just V', 'ADV:just > t:de / h:acabar _'); go('V F t:de', 'f:pp > f:inf / h:acabar F t:de V _')
    S['MOVEADV'] = ['ADV:ever', 'ADV:already', 'ADV:never', 'ADV:always', 'ADV:also', 'ADV:still', 'ADV:finally']; go('ns0 V ADV SUB', *[f'ns0 > {a} / _ {{h:haber h:poder h:estar}} {c}{a}' for a in S['MOVEADV'] for c in ('', 'ns0 ')]); go('MAIN', 'MOVEADV > 0 / {ADV:ever ADV:already ADV:never ADV:always ADV:also ADV:still ADV:finally} {h:haber h:poder h:estar} _')
    # No, to, and the word a verb puts before an infinitive
    go('ns0 M neg SUB N NAME UNK V STOP CONJ ADV:nothing D', 'ns0 > t:no / M neg _', 'ns0 > t:no / M neg {SUB N NAME UNK} _', 'ns0 > t:no / M neg D N _', 'ns0 > t:no / _ V neg', 'ns0 > t:no / _ V {ADV:nothing d:no}', 'ns0 > t:no / _ V {t:nadie}'); go('V d:no', 'd:no > d:any / V _'); go('t:no t:anyone STOP CONJ', 't:anyone > t:nadie / t:no _'); go('V MI MAIN', 'MI > = / v:be _', 'MI > = / v:be {t:esto t:eso} _', 'MI > EL')
    go('t:no ADV:anything STOP CONJ', 'ADV:anything > = / t:no _', 'ADV:anything > ADV:something')
    S['EASY'] = [f'a:{x}' for x in 'easy difficult hard important necessary possible impossible nice good better best fun great'.split()]
    go('MAIN ns0', 'ns0 > t:a / v:help O _ V'); go('MAIN', 'n:time > t:hora / _ to', 'to > t:a / {V_m v:go} _', 'to > t:a / v:go {SUB N NAME UNK} _', 'to > t:a / v:go D N _', 'to > t:a / v:help O _', 'to > 0 / {V WH START EASY} _', 'to > 0 / {V WH EASY} neg _', 'to > c:que / V O _', 'to > t:de / t:hora _', 'to > t:de / a:happy _', 'to > t:para / {N LOC ADV NAME UNK A O} _')
    go('ns0 V F MAIN', 'ns0 > t:a / {v:start v:begin} F _ V f:inf', 'ns0 > t:de / {h:dejar v:finish} F _ V f:inf')
    # Subjects that Spanish leaves out
    go('SUB V CONJ c:que N NAME STOP com', *[f'{s} > 0 / {s} {c} _' for s in ('s:he', 's:she', 's:they') for c in ('V {c:que CONJ}', 'V V {c:que CONJ}', 'V N {c:que CONJ}', 'V c:que CONJ', 'V N com CONJ', 'V V N {CONJ}')])
    alone = dict(me='yo', you='tu', him='el', her='ella', us='nosotros', them='ellos'); go('MAIN', *[f'o:{o} > t:{t} / {{START CONJ}} _ {{STOP com CONJ}}' for o, t in alone.items()], *[f's:{o} > t:{t} / {c}' for c in ('_ CONJ:and', 'START _ STOP') for o, t in dict(I='yo', you='tu', we='nosotros').items()])
    go('MAIN', 's:I > t:yo / CONJ:and _', 'SUB > 0 / WH _', 'SUB > 0 / WH M _', 'SUB > 0 / WH V _', 'SUB > 0 / N M _', 's:he > t:el', 's:she > t:ella', 's:they > t:ellos', '{s:I s:you s:we s:it} > 0')
    # Whose: my brother's car becomes el carro de mi hermano
    go('N NM poss ds0', 'ds0 > d:the / {N NM} poss _ N')
    go('D N NM poss cd0', *[f'cd0 > t:de {d} / {d} N cd0 poss d:the N _' for d in S['D']], 'cd0 > t:de / N cd0 poss d:the N _', 'cd0 > t:de / NM poss d:the N _')
    S['NX'] = [n for n in S['Nx'] if n not in S['N_t']] + ['n:morning', 'n:night', 'n:evening', 'n:weekend']; people = S['N'] + S['NM']
    E.digits(S['N'] + S['V'] + S['Aa'] + S['NM'])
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
    E.lift(S['Aa'], 'MAIN', '!N _', '!N A _', '_ CONJ:and N'); go('lo CONJ:and N av0', 'av0 > hs ls CONJ:and / lo CONJ:and N _'); go('lo CONJ:and N', 'CONJ:and > 0 / lo _ N'); E.land(S['Aa'])
    # Articles and agreement
    go('MAIN av0', 'av0 > t:mas / NUM ADV:more N _'); go('MAIN', 'ADV:more > 0 / NUM _ N', 'd:some > d:any / _ ADV:more', 'a:good > t:bien / {v:smell v:taste v:sound v:look v:feel} _')
    days = dict(monday='lunes', tuesday='martes', wednesday='miércoles', thursday='jueves', friday='viernes', saturday='sábado', sunday='domingo')
    for e in days.values(): lit('t:'+e, ' ' + e)
    go('MAIN', 'd:a > 0 / v:be _ N_j', 'd:a > 0 / v:be {SUB N} _ N_j'); go('MAIN', 'PREP:for > t:por / _ NUM N_t', 'PREP:for > t:por / _ d:a N_t', '{PREP:at t:a} > t:alas / _ NUM', *[f'NAME:{d} > t:{e} / {{v:be PREP:from PREP:to PREP:from}} _' for d, e in days.items()], 'NUM > t:eslas NUM / v:be _ oclock', 'NUM > t:hace NUM / _ N_t ADV:ago', 'd:a > t:hace d:a / _ N_t ADV:ago', 'd:few > t:hace d:few / _ N_t ADV:ago', 'd:many > t:hace d:many / _ N_t ADV:ago')
    go('V F P NUM oclock', 'P > p:3pm / v:be F _ NUM oclock'); go('N_t ADV:ago', 'ADV:ago > 0 / N_t _')
    go('D N UNK', *[f'D > D:{k} / {c}{k}' for c in ('_ N', '_ D N') for k in AGR], 'D > D:ms')
    go('d:the:fs d:a:fs MAIN Ab:fs', 'd:the:fs > d:the:ms / _ Nel', 'd:a:fs > d:a:ms / _ Nel')
    S['LANG'] = [f'a:{x}' for x in 'spanish english french italian japanese chinese german'.split()]; S['LANG:ms'] = forms(S['LANG'], 'ms')
    go('MAIN', *[f'LANG > LANG:ms / {c} _' for c in ('{v:speak v:study v:learn v:understand v:read v:write v:teach v:know PREP:in START PREP:to PREP:from CONJ}', 'ADV')], 'A > A:ms / {ADV:something ADV:anything ADV:nothing} _', *[f'A > A:{k} / N{k} {c}_' for c in ('', 'CONJ:and ') for k in AGR])
    go('PQ A STOP', *[f'A > A:{k} / {p} _' for p, k in (('{p:3f}', 'fs'), ('{p:1p p:3pm}', 'mp'), ('p:3pf', 'fp'))], 'A > A:ms')
    # People as objects take a
    S['NOA'] = ['v:be', 'v:have', 'h:tener', 'h:hay', 'h:estar', 'v:need', 'v:want', 'h:parecer', 'v:cost', 'h:nacer'] + S['GU']; S['VA'] = [v for v in S['V'] if v not in S['NOA']]; S['DD'] = [f'd:{d}:{k}' for d in 'the my your his our this that_'.split() for k in AGR]
    go('MAIN pa0 DD', 'pa0 > t:a / VA _ DD pa0 Nh', 'pa0 > t:a / VA _ unkc', 'pa0 > t:a / VA _ {NM t:nadie t:todos t:anyone t:alguien}')
    S['WHOM'] = S['DD'] + S['Nh'] + S['NM'] + ['unkc', 't:nadie', 't:todos', 't:anyone', 't:alguien']; go('sl0 su0 V F P C EN MAIN DD', f'sl0 > c:le / _ V_d {fin} P su0 t:a WHOM', f'su0 > e:le / V_d {non} P _ t:a WHOM'); go('F P EN', 'f:imp > f:impc / _ P EN')
    # A preposition left at the end goes to the front of the question
    go('WH V M SUB N NAME UNK START', 'w:who > PREP:to w:who / STQ _ {v:be h:estar M MODV h:haber} {SUB N NAME UNK} V', 'w:who > PREP:to w:who / STQ _ M SUB')
    S['WHX'] = S['WH'] + S['D:ms'][:0] + [f'd:what:{k}' for k in AGR]
    go('WHX SPREP STOP', *[f'WHX > PREP:{p} WHX / _ sPREP:{p} qm' for p in 'from with for about to in at on'.split()])
    # After a question word the verb stands before its subject
    S['WQ'] = S['WH'] + ['q:cuanto']; S['HOWK'] = [f'd:{d}:{k}' for d in ('what', 'howmany') for k in AGR]
    go('MAIN DD HOWK q:cuanto', *[f'M > cl0 mv0 mf0 mp0 cp / {c} _ {{DD N NAME UNK t:esto t:eso}}' for c in ('WQ', 'HOWK N')])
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
        for p in S['P']: groups[k + pp.get(p[2:], '3s') if k in ('pres', 'pret', 'impf', 'fut', 'cond', 'subj') else k].append((f, p))
    b = ''
    for k, fps in groups.items():
        m = E.mapping({g[v]: sp(forms[v][k]) for v in VERBS}); F = sorted({f for f, _ in fps}); P = [p for p in S['P'] if any(q == p for _, q in fps)]
        b += f"  sub {E.cls(S['V'])}' lookup {m} {E.cls(F)} {E.cls(P)};\n"
    E.raw(b, E.flag('V F P'))
    E.raw(''.join(f"  sub {g[t]} by {' '.join(sp(s))};\n" for t, s in TEXT.items() if s) + ''.join(f"  sub {g[t]} by {real(' ')};\n" for t in ('unk', 'unkc', 'num')))
    low, up = 'abcdefghijklmnñopqrstuvwxyzáéíóúü', 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ'; L = E.cls([real(c) for c in low]); allc = [real(c) for c in low + up + '0123456789$']; s = real(' '); flag = E.flag('START').replace('IgnoreBaseGlyphs ', '')
    stop = E.cls([real(c) for c in '.?!,']); E.raw(f"  ignore sub {stop} {E.cls(S['START'])} {s}';\n  sub {E.cls(S['START'])} {s}' lookup {E.mapping({s: [g['drop']]})};\n", flag)
    capm = E.mapping({real(a): [real(b)] for a, b in zip(low, up)}); st = E.cls(['startc', 'startqc', 'startxc']); E.raw(f"  sub {st} {L}' lookup {capm};\n  sub {st} {s} {L}' lookup {capm};\n", flag)
    q = E.mapping({c: [real('¿'), c] for c in allc}); st = E.cls(S['STQ']); A = E.cls(allc); E.raw(f"  sub {st} {A}' lookup {q};\n  sub {st} {s} {A}' lookup {q};\n", flag)
    q = E.mapping({c: [real('¡'), c] for c in allc}); st = E.cls(S['STX']); E.raw(f"  sub {st} {A}' lookup {q};\n  sub {st} {s} {A}' lookup {q};\n", flag)
